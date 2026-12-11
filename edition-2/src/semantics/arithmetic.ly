package compiler
import "common"

// Assignment operator spans include a final equals sign. Compare their arithmetic
// portion in place so checking and emission share the ordinary numeric rules.
func semantic_operator(source: SourceFile, node: SyntaxNode, text: [u8]) -> bool {
    var length = node.text_length
    if node.kind is SyntaxKind.Assignment {
        if length == 0u64 || source.bytes[node.text_offset + length - 1u64] != 61u8 {
            return false
        }
        length -= 1u64
    }
    if !node.has_text || length != len(text) {
        return false
    }
    var index = 0u64
    while index < length {
        if source.bytes[node.text_offset + index] != text[index] {
            return false
        }
        index += 1u64
    }
    return true
}

func semantic_comparison(source: SourceFile, node: SyntaxNode) -> bool {
    return ((node.kind is SyntaxKind.Binary) &&
        (semantic_operator(source, node, "==") || semantic_operator(source, node, "!=") ||
        semantic_operator(source, node, "<") || semantic_operator(source, node, "<=") ||
        semantic_operator(source, node, ">") || semantic_operator(source, node, ">=")))
}

func semantic_shift(source: SourceFile, node: SyntaxNode) -> bool {
    return semantic_operator(source, node, "<<") || semantic_operator(source, node, ">>")
}

// Value-only conversion to the low bits of the mathematical integer. Wrapping
// subtraction is defined even for a negative magnitude of 2^63.
func semantic_low_bits(value: IntegerConstant) -> u64 {
    if value.negative {
        return 0u64 !- value.magnitude
    }
    return value.magnitude
}

// Recover sign/magnitude at the selected width, never shifting by 64.
func semantic_from_bits(bits: u64, kind: ScalarKind) -> IntegerConstant {
    let width = semantic_integer_width(kind)
    var mask = 18446744073709551615u64
    if width < 64u64 {
        mask = (1u64 << width) - 1u64
    }
    let low = bits & mask
    let negative = semantic_signed(kind) && ((low & (1u64 << (width - 1u64))) != 0u64)
    var magnitude = low
    if negative {
        magnitude = (low ^ mask) + 1u64
    }
    return IntegerConstant { present: true, negative: negative, magnitude: magnitude }
}

// Convert only after integer typing. Unsafe invalid constants remain unfolded.
func semantic_cast_fact(analysis: SemanticAnalysis, source: SourceFile,
    node: SyntaxNode, operand: SemanticFact, target: SemanticType) -> Result<SemanticFact> {
    if semantic_integer_width(operand.semantic_type.kind) == 0u64 || semantic_integer_width(target.kind) == 0u64 {
        return Result<SemanticFact>.Err(semantic_error(analysis, source,
            semantic_position(source, node), 307u32, "Invalid cast."))
    }
    var integer = copy operand.integer
    if integer.present {
        if semantic_operator(source, node, "!as") {
            integer = semantic_from_bits(semantic_low_bits(integer), target.kind)
        } else if !semantic_represents(target.kind, integer) {
            if analysis.compilation.get_parent()!.unsafe_mode {
                integer.present = false
                return Result<SemanticFact>.Ok(SemanticFact(target, ValueCategory.Value, integer))
            }
            let name = semantic_type_name(target.kind)
            return Result<SemanticFact>.Err(semantic_error(analysis, source,
                semantic_position(source, node), 318u32, f"Integer conversion is outside {name} range."))
        }
    }
    return Result<SemanticFact>.Ok(SemanticFact(target, ValueCategory.Value, integer))
}

// Child facts are checked left-to-right. Comparisons do not choose a common
// integer type: even i64 versus u64 has a mathematical ordering.
func semantic_binary_fact(analysis: SemanticAnalysis, source: SourceFile,
    node: SyntaxNode, left: SemanticFact, right: SemanticFact) -> Result<SemanticFact> {
    let left_type = left.semantic_type
    let right_type = right.semantic_type
    if semantic_comparison(source, node) {
        let equality = semantic_operator(source, node, "==") || semantic_operator(source, node, "!=")
        let booleans = (left_type.kind is ScalarKind.Bool) && (right_type.kind is ScalarKind.Bool)
        let integers = (semantic_integer_width(left_type.kind) != 0u64 &&
            semantic_integer_width(right_type.kind) != 0u64)
        if !(integers || (equality && booleans)) {
            return Result<SemanticFact>.Err(semantic_error(analysis, source,
                semantic_position(source, node), 313u32,
                "Comparison requires compatible numeric operands."))
        }
        let table = analysis.compilation.get_parent()!.types.get_parent()!
        let boolean_type = canonical_type(table, ScalarKind.Bool)
        let absent = IntegerConstant { present: false, negative: false, magnitude: 0u64 }
        return Result<SemanticFact>.Ok(SemanticFact(boolean_type, ValueCategory.Value, absent))
    }
    if semantic_shift(source, node) {
        let kind = left.semantic_type.kind
        if semantic_integer_width(kind) == 0u64 || semantic_integer_width(right.semantic_type.kind) == 0u64 {
            return Result<SemanticFact>.Err(semantic_error(analysis, source,
                semantic_position(source, node), 312u32, "Integer arithmetic requires integer operands."))
        }
        let width = semantic_integer_width(kind)
        if right.integer.present && (right.integer.negative || right.integer.magnitude >= width) {
            if analysis.compilation.get_parent()!.unsafe_mode {
                let absent = IntegerConstant { present: false, negative: false, magnitude: 0u64 }
                return Result<SemanticFact>.Ok(SemanticFact(left_type, ValueCategory.Value, absent))
            }
            return Result<SemanticFact>.Err(semantic_error(analysis, source,
                semantic_position(source, node), 317u32, "Integer shift count is outside operand width."))
        }
        var result = IntegerConstant { present: false, negative: false, magnitude: 0u64 }
        if left.integer.present && right.integer.present {
            let count = right.integer.magnitude
            var mask = 18446744073709551615u64
            if width < 64u64 {
                mask = (1u64 << width) - 1u64
            }
            let bits = semantic_low_bits(left.integer) & mask
            var shifted = 0u64
            if semantic_operator(source, node, "<<") {
                shifted = bits << count
            } else {
                shifted = bits >> count
                // Fill only the selected width; count zero must not shift by 64.
                if left.integer.negative && count != 0u64 {
                    shifted = shifted | (mask ^ (mask >> count))
                }
            }
            result = semantic_from_bits(shifted, kind)
        }
        return Result<SemanticFact>.Ok(SemanticFact(left.semantic_type, ValueCategory.Value, result))
    }
    let bitwise = (semantic_operator(source, node, "&") ||
        semantic_operator(source, node, "|") || semantic_operator(source, node, "^"))
    let wrapping = (semantic_operator(source, node, "!+") ||
        semantic_operator(source, node, "!-") || semantic_operator(source, node, "!*"))
    if (semantic_integer_width(left_type.kind) == 0u64 ||
        semantic_integer_width(right_type.kind) == 0u64) {
        return Result<SemanticFact>.Err(semantic_error(analysis, source,
            semantic_position(source, node), 312u32,
            "Arithmetic requires compatible numeric operands; wrapping and remainder require integers."))
    }
    let selected = semantic_arithmetic_type(left_type, right_type)
    if selected == null {
        let left_name = semantic_type_name(left_type.kind)
        let right_name = semantic_type_name(right_type.kind)
        return Result<SemanticFact>.Err(semantic_error(analysis, source,
            semantic_position(source, node), 312u32,
            f"No integer arithmetic type contains both {left_name} and {right_name}."))
    }
    let division = semantic_operator(source, node, "/")
    let remainder = semantic_operator(source, node, "%")
    // A known zero divisor is invalid even if the dividend is not constant.
    if (division || remainder) && right.integer.present && right.integer.magnitude == 0u64 {
        // Do not evaluate undefined arithmetic inside the compiler itself.
        if analysis.compilation.get_parent()!.unsafe_mode {
            let absent = IntegerConstant { present: false, negative: false, magnitude: 0u64 }
            return Result<SemanticFact>.Ok(SemanticFact(selected!, ValueCategory.Value, absent))
        }
        return Result<SemanticFact>.Err(semantic_error(analysis, source,
            semantic_position(source, node), 316u32,
            "Integer division or remainder by zero."))
    }
    var value = IntegerConstant { present: false, negative: false, magnitude: 0u64 }
    if left.integer.present && right.integer.present {
        value.present = true
        let a = left.integer.magnitude
        let b = right.integer.magnitude
        let left_negative = left.integer.negative
        var right_negative = right.integer.negative
        let operation = source.bytes[node.text_offset]
        var oversized = false
        if wrapping || bitwise {
            let left_bits = semantic_low_bits(left.integer)
            let right_bits = semantic_low_bits(right.integer)
            var bits = 0u64
            if semantic_operator(source, node, "!+") {
                bits = left_bits !+ right_bits
            } else if semantic_operator(source, node, "!-") {
                bits = left_bits !- right_bits
            } else if semantic_operator(source, node, "!*") {
                bits = left_bits !* right_bits
            } else if operation == 38u8 {
                bits = left_bits & right_bits
            } else if operation == 124u8 {
                bits = left_bits | right_bits
            } else {
                bits = left_bits ^ right_bits
            }
            value = semantic_from_bits(bits, selected!.kind)
        } else if division {
            // Unsigned magnitudes avoid signed-minimum/-1 host overflow.
            value.negative = left_negative != right_negative
            value.magnitude = a / b
        } else if remainder {
            value.negative = left_negative
            value.magnitude = a % b
        } else if operation == 42u8 {
            // Multiplication: a zero result has no sign. Guard before multiplying.
            value.negative = left_negative != right_negative
            if b != 0u64 && a > 18446744073709551615u64 / b {
                oversized = true
            } else {
                value.magnitude = a * b
            }
        } else {
            if operation == 45u8 && b != 0u64 {
                right_negative = !right_negative
            }
            if left_negative == right_negative {
                value.negative = left_negative
                if a > 18446744073709551615u64 - b {
                    oversized = true
                } else {
                    value.magnitude = a + b
                }
            } else if a >= b {
                value.negative = left_negative
                value.magnitude = a - b
            } else {
                value.negative = right_negative
                value.magnitude = b - a
            }
        }
        if value.magnitude == 0u64 {
            value.negative = false
        }
        if oversized || !semantic_represents(selected!.kind, value) {
            if analysis.compilation.get_parent()!.unsafe_mode {
                value.present = false
                return Result<SemanticFact>.Ok(SemanticFact(selected!, ValueCategory.Value, value))
            }
            let name = semantic_type_name(selected!.kind)
            return Result<SemanticFact>.Err(semantic_error(analysis, source,
                semantic_position(source, node), 311u32,
                f"Integer constant operation is outside {name} range."))
        }
    }
    return Result<SemanticFact>.Ok(SemanticFact(selected!, ValueCategory.Value, value))
}
