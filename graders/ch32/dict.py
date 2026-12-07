#!/usr/bin/env python3
"""Retained ordinary generic dictionary checks; SDK and DLL are positional args."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ch10"))
from tuples import main

CASES = [
    ("dict-update-identity", """
alias std.collections as collections
func main() {
    let dictionary = collections.Dict<i32, i32>()
    dictionary.set(7, 10)
    let first = dictionary.get(7)!
    dictionary.set(7, 20)
    let updated = dictionary.get(7)!
    println(f"{first == updated} {updated.value} {dictionary.len()}")
    updated.value = 30
    println(f"{first.value} {first.get_key()} {dictionary.has(8)}")
    let missing = dictionary.remove(8)
    let removed = dictionary.remove(7)
    println(f"{missing} {removed} {dictionary.len()}")
    dictionary.destroy()
}
""", b"true 20 1\n30 7 false\nfalse true 0\n"),
]
CASES.append(("dict-independent-byte-storage", """
alias std.collections as collections
func main() {
    let dictionary = collections.Dict<[u8], [u8]>()
    var key = "abc"
    var value = "one"
    dictionary.set(key, value)
    key[0] = 120
    value[0] = 120
    let entry = dictionary.get("abc")!
    var exposed_key = entry.get_key()
    exposed_key[0] = 121
    var keys = dictionary.keys()
    keys[0][0] = 122
    println(f"{entry.get_key()} {entry.value} {dictionary.has(\"abc\")} {dictionary.has(\"xbc\")}")
    dictionary.set("abc", "two")
    println(f"{entry.value} {dictionary.len()} {len(keys)}")
    let removed = dictionary.remove("abc")
    println(f"{removed} {dictionary.len()} {len(dictionary.keys())}")
    dictionary.destroy()
}
""", b"abc one true false\ntwo 1 1\ntrue 0 0\n"))

CASES.append(("dict-collisions-growth-removal", """
alias std.collections as collections
struct Key {
    number: i32
    pub func equals(self, other: Key) -> bool {
        return self.number == other.number
    }
    pub func get_hash(self) -> u64 {
        return 0
    }
}
func main() {
    let dictionary = collections.Dict<Key, i32>()
    var i: i32 = 0
    while i < 24 {
        dictionary.set(Key { number: i }, i * 2)
        i = i + 1
    }
    let before = dictionary.get(Key { number: 23 })!
    dictionary.set(Key { number: 23 }, 99)
    let after = dictionary.get(Key { number: 23 })!
    println(f"{before == after} {after.value} {dictionary.len()}")
    let removed = dictionary.remove(Key { number: 7 })
    let remaining = dictionary.get(Key { number: 23 })!
    let keys = dictionary.keys()
    var sum: i32 = 0
    var position: u64 = 0
    while position < len(keys) {
        sum = sum + keys[position].number
        position = position + 1
    }
    println(f"{removed} {remaining.value} {dictionary.len()} {sum}")
    dictionary.destroy()
}
""", b"true 99 24\ntrue 99 23 269\n"))

CASES.append(("dict-value-release-effects", """
alias std.collections as collections
value class Value {
    number: i32
    func Value(self, number: i32) {
        self.number = number
    }
    final func report(self) {
        println(f"drop {self.number}")
    }
}
func main() {
    let dictionary = collections.Dict<i32, Value>()
    dictionary.set(1, Value(10))
    println("inserted")
    dictionary.set(1, Value(20))
    println("updated")
    let removed = dictionary.remove(1)
    println(f"removed {removed}")
    dictionary.set(2, Value(30))
    dictionary.destroy()
    println("destroyed")
}
""", b"inserted\ndrop 10\nupdated\ndrop 20\nremoved true\ndrop 30\ndestroyed\n"))

NEGATIVE_CASES = [
    ("dict-key-private", CASES[0][1].replace(
        "updated.value = 30", "updated.key = 8"), "LYC301"),
    ("dict-float-key-rejected", """
alias std.collections as collections
func main() {
    let dictionary = collections.Dict<f64, i32>()
    dictionary.set(1.0, 1)
    dictionary.destroy()
}
""", "LYC303"),
]

# Both failures exercise the standard Hashable contract in the imported
# dictionary template. Public type-argument availability must not expose private
# operations, including equals inherited from Equatable.
NEGATIVE_CASES.extend([
    ("dict-private-key-hash", CASES[2][1].replace(
        "pub func get_hash", "func get_hash"), "LYC303"),
    ("dict-private-key-equality", CASES[2][1].replace(
        "pub func equals", "func equals"), "LYC303"),
])

if __name__ == "__main__":
    raise SystemExit(main(CASES, NEGATIVE_CASES))
