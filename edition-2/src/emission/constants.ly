package compiler;
import "common";

func EmissionConstant.EmissionConstant(self, compilation: Compilation, spelling: Sym) {
    self.spelling = spelling;
    self.ordinal = compilation.constants.get_length();
    let inserted = compilation.constants.try_insert(self, spelling);
    assert(inserted);
}

pub func EmissionConstant.get_hash(self) -> u64 {
    return self.spelling.get_hash();
}

pub func EmissionConstant.key_equals(self, key: Sym) -> bool {
    return self.spelling == key;
}

func emission_constant(compilation: Compilation, bytes: [u8]) -> EmissionConstant {
    let spelling = std.sym(bytes);
    let existing = compilation.constants.get(spelling);
    if existing != null {
        return existing!;
    }
    return EmissionConstant(compilation, spelling);
}
