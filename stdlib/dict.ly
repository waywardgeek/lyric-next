package std.collections

alias std.relations as relations

// An ordinary owning dictionary. The index owns entries; rehashing moves only
// borrowed slot handles, so updating or growing does not replace an entry.
pub class Dict<K, V> {
    pub func Dict(self) {}

    pub func set(self, key: K, value: V) {
        let existing = self.index.get(key)
        if existing != null {
            existing!.value = copy value
        } else {
            let entry = DictEntry<K, V>(self, key, value)
        }
    }

    pub func get(self, key: K) -> DictEntry<K, V>? {
        return self.index.get(key)
    }

    pub func has(self, key: K) -> bool {
        return self.index.get(key) != null
    }

    pub func remove(self, key: K) -> bool {
        let entry = self.index.get(key)
        if entry == null {
            return false
        }
        entry!.destroy()
        return true
    }

    pub func len(self) -> i32 {
        return self.index.get_length() as i32
    }

    // Enumeration is independent of hash placement. The non-owning dense list
    // may reorder entries on removal; the API promises no key ordering.
    pub func keys(self) -> [K] {
        var result: [K] = []
        var position: u64 = 0
        while position < self.entries.get_length() {
            let entry = self.entries.get_at(position)
            result.push(entry.get_key())
            position = position + 1
        }
        return result
    }
}

// Key storage is private and independent of the caller's aggregate storage.
// The constructor initializes both values before publishing this entry through
// the owning relationship. A failed duplicate admission is an invariant error.
pub class DictEntry<K, V> {
    key: K
    pub value: V

    func DictEntry(self, dictionary: Dict<K, V>, key: K, value: V) {
        self.key = copy key
        self.value = copy value
        let inserted = dictionary.index.try_insert(self, key)
        assert(inserted)
        dictionary.entries.append(self)
    }

    pub func get_key(self) -> K {
        return copy self.key
    }

    pub func get_hash(self) -> u64 {
        return self.key.get_hash()
    }

    pub func key_equals(self, key: K) -> bool {
        return self.key.equals(key)
    }
}

relation<K: Hashable, V> relations.HashIndex<Dict<K, V>:index, DictEntry<K, V>:owner, K> owns

// This second relationship enumerates the same identities but does not own
// them. Explicit entry destruction detaches it as well as the owning index.
relation<K, V> relations.ArrayList<Dict<K, V>:entries, DictEntry<K, V>:enumeration> refs
