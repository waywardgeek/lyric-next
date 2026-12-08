package std

alias std.relations as relations

// The table is a canonicalization authority, not a destruction owner. Both
// table and symbols deliberately retain their storage until process exit.
create_only class SymTab {
    func SymTab(self) {}

    func intern(self, text: [u8]) -> Sym {
        let existing = self.names.get(text)
        if existing != null {
            return existing!
        }
        return Sym(self, text)
    }
}

// Permanent identity makes copies cheap. The independently copied spelling
// never escapes except through another independent copy. Constructor privacy
// prevents callers from manufacturing noncanonical symbols.
pub create_only class Sym {
    name: [u8]
    hash: u64

    func Sym(self, table: SymTab, text: [u8]) {
        self.name = copy text
        self.hash = text.get_hash()
        let inserted = table.names.try_insert(self, text)
        assert(inserted)
    }

    pub func get_name(self) -> [u8] {
        return copy self.name
    }

    pub func get_hash(self) -> u64 {
        return self.hash
    }

    pub func equals(self, other: Sym) -> bool {
        return self == other
    }

    // HashIndex compares complete bytes after the fingerprint/hash filter.
    // This query reveals no writable access to the private spelling.
    pub func key_equals(self, text: [u8]) -> bool {
        return self.name.equals(text)
    }
}

relation relations.HashIndex<SymTab:names, Sym:table, [u8]> refs

// Inert null initialization needs no startup ordering or shutdown sweep.
// This initial implementation is single-threaded: permanence is not locking.
var symbol_table: SymTab?

pub func sym(text: [u8]) -> Sym {
    if symbol_table == null {
        symbol_table = SymTab()
    }
    let table = symbol_table!
    return table.intern(text)
}
