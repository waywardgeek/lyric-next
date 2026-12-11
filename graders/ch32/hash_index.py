#!/usr/bin/env python3
"""Retained Chapter 32 hash-index checks, native O0/O2.
Usage: python3 graders/ch32/hash_index.py DOTNET COMPILER_DLL
Imports the compiler-adjacent library; no embedded table implementation.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ch10"))
from tuples import main

CASES = [
    ('hash-index-growth-removal', """
alias std.relations as relations
class Table<K> { func Table(self) {} }
class Entry<K> {
    key: K
    func Entry(self, table: Table<K>, key: K) {
        self.key = copy key
        let inserted = table.index.try_insert(self, key)
        assert(inserted)
    }
    pub func get_hash(self) -> u64 { return self.key.get_hash() }
    pub func key_equals(self, other: K) -> bool { return self.key.equals(other) }
}
relation<K: Hashable> relations.HashIndex<Table<K>:index, Entry<K>:owner, K> owns

func main() {
    var table = Table<i32>()
    var first = Entry<i32>(table, 0)
    var key = 1i32
    while key < 24i32 {
        var added = Entry<i32>(table, key)
        key = key + 1i32
    }
    println(f"{table.index.get_length()} {table.index.get(0) == first}")
    let middle = table.index.get(7)!
    middle.destroy()
    println(f"{table.index.get(7) == null} {table.index.get(23) != null}")
    table.destroy()
}
""", b'24 true\ntrue true\n'),
    ('hash-index-owned-byte-key', """
alias std.relations as relations
class Table<K> { func Table(self) {} }
class Entry<K> {
    key: K
    func Entry(self, table: Table<K>, key: K) {
        self.key = copy key
        let inserted = table.index.try_insert(self, key)
        assert(inserted)
    }
    pub func get_hash(self) -> u64 { return self.key.get_hash() }
    pub func key_equals(self, other: K) -> bool { return self.key.equals(other) }
}
relation<K: Hashable> relations.HashIndex<Table<K>:index, Entry<K>:owner, K> owns

func main() {
    var table = Table<[u8]>()
    var original = "alpha"
    var entry = Entry<[u8]>(table, original)
    original[0u64] = 122u8
    var lookup = "alpha"
    println(f"{table.index.get(lookup) == entry} {table.index.get(original) == null}")
    table.destroy()
}
""", b'true true\n'),
    ('hash-index-real-collision', """
alias std.relations as relations
class Table<K> { func Table(self) {} }
class Entry<K> {
    key: K
    func Entry(self, table: Table<K>, key: K) {
        self.key = copy key
        let inserted = table.index.try_insert(self, key)
        assert(inserted)
    }
    pub func get_hash(self) -> u64 { return self.key.get_hash() }
    pub func key_equals(self, other: K) -> bool { return self.key.equals(other) }
}
relation<K: Hashable> relations.HashIndex<Table<K>:index, Entry<K>:owner, K> owns
struct CollisionKey {
    value: i32
    pub func get_hash(self) -> u64 { return 0 }
    pub func equals(self, other: CollisionKey) -> bool {
        return self.value == other.value
    }
}
func main() {
    let table = Table<CollisionKey>()
    var i: i32 = 0
    while i < 24 {
        let entry = Entry<CollisionKey>(table, CollisionKey { value: i })
        i = i + 1
    }
    var all_found = true
    i = 0
    while i < 24 {
        let found = table.index.get(CollisionKey { value: i as i32 })
        if found == null { all_found = false }
        i = i + 1
    }
    let removed = table.index.get(CollisionKey { value: 7 })!
    table.index.remove(removed)
    removed.destroy()
    let missing = table.index.get(CollisionKey { value: 7 })
    let survivor = table.index.get(CollisionKey { value: 23 })
    println(f"{all_found} {missing == null} {survivor != null} {table.index.get_length()}")
    table.destroy()
}
""", b'true true true 23\n'),
    ('hash-index-duplicate-atomic', """

alias std.relations as relations
class Table<K> { func Table(self) {} }
class Entry<K> {
    key: K
    func Entry(self, table: Table<K>, key: K) {
        self.key = copy key
        let inserted = table.index.try_insert(self, key)
        assert(inserted)
    }
    pub func get_hash(self) -> u64 { return self.key.get_hash() }
    pub func key_equals(self, other: K) -> bool { return self.key.equals(other) }
}
relation<K: Hashable> relations.HashIndex<Table<K>:index, Entry<K>:owner, K> owns

func main() {
    let table = Table<i32>()
    let original = Entry<i32>(table, 7)
    table.index.remove(original)
    let replacement = Entry<i32>(table, 7)
    let admitted = table.index.try_insert(original, 7)
    let owner: Table<i32>? = original.owner.get_parent()
    let detached = owner == null
    let found = table.index.get(7)
    println(f"{admitted} {detached} {table.index.get_length()} {found == replacement}")
    original.destroy()
    table.destroy()
}
""", b'false true 1 true\n'),
]

# The generic collision case above already admits a struct substituted for K.
# Spell that same type directly in the relation binding to exercise the separate
# concrete-argument resolver. Constant hashes force full-key equality on lookup.
DIRECT_STRUCT_CASE = """
alias std.relations as relations
struct CollisionKey {
    value: i32
    pub func get_hash(self) -> u64 { return 0 }
    pub func equals(self, other: CollisionKey) -> bool {
        return self.value == other.value
    }
}
class Table { func Table(self) {} }
class Entry {
    key: CollisionKey
    func Entry(self, table: Table, key: CollisionKey) {
        self.key = copy key
        let inserted = table.index.try_insert(self, key)
        assert(inserted)
    }
    pub func get_hash(self) -> u64 { return self.key.get_hash() }
    pub func key_equals(self, other: CollisionKey) -> bool {
        return self.key.equals(other)
    }
}
relation relations.HashIndex<Table:index, Entry:owner, CollisionKey> owns
func main() {
    let table = Table()
    var i: i32 = 0
    while i < 24 {
        let entry = Entry(table, CollisionKey { value: i })
        i = i + 1
    }
    var all_found = true
    i = 0
    while i < 24 {
        let found = table.index.get(CollisionKey { value: i })
        if found == null { all_found = false }
        i = i + 1
    }
    let removed = table.index.get(CollisionKey { value: 7 })!
    table.index.remove(removed)
    removed.destroy()
    let missing = table.index.get(CollisionKey { value: 7 })
    let survivor = table.index.get(CollisionKey { value: 23 })
    println(f"{all_found} {missing == null} {survivor != null} {table.index.get_length()}")
    table.destroy()
}
"""
CASES.append(("hash-index-direct-struct-key", DIRECT_STRUCT_CASE,
              b"true true true 23\n"))

# Enumerate survivors after growth and deletion, without depending on slot order.
# Every child's visit flag is checked independently; count/sum alone could hide
# a duplicate visit paired with a missing child.
ENUMERATION_CASE = """
alias std.relations as relations
struct Key {
    value: i32
    pub func get_hash(self) -> u64 { return 0u64 }
    pub func equals(self, other: Key) -> bool { return self.value == other.value }
}
class Table { func Table(self) {} }
class Entry {
    key: Key
    visited: bool
    func Entry(self, table: Table, key: Key) {
        self.key = copy key
        self.visited = false
        let inserted = table.index.try_insert(self, key)
        assert(inserted)
    }
    pub func get_hash(self) -> u64 { return self.key.get_hash() }
    pub func key_equals(self, key: Key) -> bool { return self.key.equals(key) }
}
relation relations.HashIndex<Table:index, Entry:owner, Key> owns
func main() {
    let table = Table()
    assert(table.index.get_first() == null)
    var key = 0i32
    while key < 32i32 {
        let added = Entry(table, Key { value: key })
        key = key + 1i32
    }
    let removed = table.index.get(Key { value: 7i32 })!
    table.index.remove(removed)
    assert(removed.owner.get_next() == null)
    removed.destroy()
    let second = table.index.get(Key { value: 18i32 })!
    second.destroy()
    var count = 0u64
    var sum = 0i32
    var cursor: Entry? = table.index.get_first()
    while cursor != null {
        let child: Entry = cursor!
        assert(!child.visited)
        assert(child.owner.get_parent() == table)
        child.visited = true
        count = count + 1u64
        sum = sum + child.key.value
        cursor = child.owner.get_next()
    }
    assert(count == 30u64)
    assert(sum == 471i32)
    assert(table.index.get_length() == 30u64)
    key = 0i32
    while key < 32i32 {
        let found = table.index.get(Key { value: key })
        if key == 7i32 || key == 18i32 {
            assert(found == null)
        } else {
            assert(found != null)
            assert(found!.visited)
        }
        key = key + 1i32
    }
    table.destroy()
    println("enumerated")
}
"""
CASES.append(("hash-index-enumeration", ENUMERATION_CASE, b"enumerated\n"))

NEGATIVE_CASES = [
    # Ordinary type arguments may be structs; relationship participants may not.
    ("hash-index-struct-participant", DIRECT_STRUCT_CASE.replace(
        "Table:index, Entry:owner", "CollisionKey:index, Entry:owner"),
     "LYC304"),
    ("hash-index-private-attach", CASES[0][1].replace("try_insert(self, key)", "attach(self)"), "LYC301"),
    ("hash-index-private-hash", CASES[0][1].replace("pub func get_hash(self)", "func get_hash(self)"), "LYC301"),
    ("hash-index-private-equality", CASES[0][1].replace("pub func key_equals(self,", "func key_equals(self,"), "LYC301"),
]

if __name__ == "__main__":
    raise SystemExit(main(CASES, NEGATIVE_CASES))
