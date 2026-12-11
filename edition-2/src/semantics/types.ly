package compiler;
import "common";

func CanonicalTypes.CanonicalTypes(self) {}

func semantic_type_key(kind: ScalarKind) -> TypeKey {
    match kind {
        ScalarKind.Unit => {
            return TypeKey{tag: 0u64};
        }
        ScalarKind.Bool => {
            return TypeKey{tag: 1u64};
        }
        ScalarKind.I8 => {
            return TypeKey{tag: 2u64};
        }
        ScalarKind.I16 => {
            return TypeKey{tag: 3u64};
        }
        ScalarKind.I32 => {
            return TypeKey{tag: 4u64};
        }
        ScalarKind.I64 => {
            return TypeKey{tag: 5u64};
        }
        ScalarKind.U8 => {
            return TypeKey{tag: 6u64};
        }
        ScalarKind.U16 => {
            return TypeKey{tag: 7u64};
        }
        ScalarKind.U32 => {
            return TypeKey{tag: 8u64};
        }
        ScalarKind.U64 => {
            return TypeKey{tag: 9u64};
        }
        ScalarKind.F32 => {
            return TypeKey{tag: 10u64};
        }
        ScalarKind.F64 => {
            return TypeKey{tag: 11u64};
        }
        ScalarKind.ByteArray => {
            return TypeKey{tag: 12u64};
        }
    }
}

pub func TypeKey.get_hash(self) -> u64 {
    return self.tag;
}
pub func SemanticType.get_hash(self) -> u64 {
    let key = semantic_type_key(self.kind);
    return key.get_hash();
}
pub func SemanticType.key_equals(self, key: TypeKey) -> bool {
    let own_key = semantic_type_key(self.kind);
    return own_key.tag == key.tag;
}

func SemanticType.SemanticType(self, table: CanonicalTypes, kind: ScalarKind) {
    self.kind = kind;
    // Never put this mutation inside assert: unsafe compilation elides assert.
    let key = semantic_type_key(kind);
    let inserted = table.entries.try_insert(self, key);
    assert(inserted);
}

func canonical_type(table: CanonicalTypes, kind: ScalarKind) -> SemanticType {
    let key = semantic_type_key(kind);
    let existing = table.entries.get(key);
    if existing != null {
        return existing!;
    }
    return SemanticType(table, kind);
}

func SemanticFact.SemanticFact(self, semantic_type: SemanticType,
    category: ValueCategory, integer: IntegerConstant) {
    self.semantic_type = semantic_type;
    self.category = category;
    self.integer = copy integer;
}

func semantic_integer_width(kind: ScalarKind) -> u64 {
    if kind is ScalarKind.I8 || kind is ScalarKind.U8 {
        return 8u64;
    }
    if kind is ScalarKind.I16 || kind is ScalarKind.U16 {
        return 16u64;
    }
    if kind is ScalarKind.I32 || kind is ScalarKind.U32 {
        return 32u64;
    }
    if kind is ScalarKind.I64 || kind is ScalarKind.U64 {
        return 64u64;
    }
    return 0u64;
}

func semantic_signed(kind: ScalarKind) -> bool {
    return (kind is ScalarKind.I8 || kind is ScalarKind.I16 ||
        kind is ScalarKind.I32 || kind is ScalarKind.I64);
}

func semantic_float(kind: ScalarKind) -> bool {
    return kind is ScalarKind.F32 || kind is ScalarKind.F64;
}

func semantic_represents(kind: ScalarKind, value: IntegerConstant) -> bool {
    if !value.present {
        return false;
    }
    let width = semantic_integer_width(kind);
    if width == 0u64 {
        return false;
    }
    if semantic_signed(kind) {
        let sign_magnitude = 1u64 << (width - 1u64);
        if value.negative {
            return value.magnitude <= sign_magnitude;
        }
        return value.magnitude < sign_magnitude;
    }
    if value.negative && value.magnitude != 0u64 {
        return false;
    }
    // Every stored magnitude fits u64. Avoid an invalid shift by 64.
    if width == 64u64 {
        return true;
    }
    return value.magnitude < (1u64 << width);
}

func semantic_can_widen(source: SemanticType, destination: SemanticType) -> bool {
    if source == destination {
        return true;
    }
    let source_width = semantic_integer_width(source.kind);
    let destination_width = semantic_integer_width(destination.kind);
    if source_width != 0u64 && destination_width != 0u64 {
        let source_signed = semantic_signed(source.kind);
        let destination_signed = semantic_signed(destination.kind);
        if source_signed == destination_signed {
            return source_width <= destination_width;
        }
        // Signed values include negatives; an unsigned destination cannot
        // contain them. A signed destination needs one additional sign bit.
        return !source_signed && destination_signed && source_width < destination_width;
    }
    return source.kind is ScalarKind.F32 && destination.kind is ScalarKind.F64;
}

func semantic_arithmetic_type(left: SemanticType, right: SemanticType) -> SemanticType? {
    let integers = (semantic_integer_width(left.kind) != 0u64 &&
        semantic_integer_width(right.kind) != 0u64);
    let floats = semantic_float(left.kind) && semantic_float(right.kind);
    if !integers && !floats {
        return null;
    }
    if semantic_can_widen(left, right) {
        return right;
    }
    if semantic_can_widen(right, left) {
        return left;
    }
    return null;
}

func semantic_type_name(kind: ScalarKind) -> [u8] {
    return match kind {
        Unit => { "unit" }
        Bool => { "bool" }
        I8 => { "i8" }
        I16 => { "i16" }
        I32 => { "i32" }
        I64 => { "i64" }
        U8 => { "u8" }
        U16 => { "u16" }
        U32 => { "u32" }
        U64 => { "u64" }
        F32 => { "f32" }
        F64 => { "f64" }
        ByteArray => { "[u8]" }
    }
}
