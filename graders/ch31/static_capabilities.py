#!/usr/bin/env python3
"""Retained static-capability behavior; uses the independent public native harness."""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ch10"))
from tuples import main

CONTRACT = """interface HasCode<Self> {
    class Self {
        func code(self) -> u64;
    }
}
func read_code<T>(value:T) -> u64 where T: HasCode {
    return value.code()
}
"""

CASES = [
    ("structural-method-constraint", CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self) -> u64 { return 7u64 }
}
func main() {
    let key = Key()
    println(f"{read_code<Key>(key)}")
}
""", b"7\n"),
]

# LYC303 is the generic-admission diagnostic. A crash or unrelated parser
# rejection does not satisfy these cases.
REFERENCE_CONTRACT = """pub interface HasCode<Self> {
    class Self { pub func code(self, value: ref u64) -> u64; }
}
func read_code<T>(value: T, number: ref u64) -> u64 where T: HasCode {
    return value.code(ref number)
}
"""

CASES.append(("structural-reference-mode", REFERENCE_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, value: ref u64) -> u64 { value = value + 1u64; return value }
}
func main() { var number:u64 = 6u64; println(f"{read_code<Key>(Key(), ref number)}"); println(f"{number}") }
""", b"7\n7\n"))

NEGATIVE_CASES = [
    ("missing-required-method", CONTRACT + """
value class Key { func Key(self) {} }
func main() { let key = Key(); let code = read_code<Key>(key) }
""", "LYC303"),
    ("wrong-required-result", CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self) -> i32 { return 7 }
}
func main() { let key = Key(); let code = read_code<Key>(key) }
""", "LYC303"),
    ("unknown-required-contract", """
func identity<T>(value:T) -> T where T: MissingContract { return value }
func main() { let value = identity<i32>(7) }
""", "LYC303"),
]

NEGATIVE_CASES.append(("structural-reference-mode-mismatch", REFERENCE_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, value: u64) -> u64 { return value }
}
func main() { var number:u64 = 6u64; println(f"{read_code<Key>(Key(), ref number)}") }
""", "LYC303"))

# Borrow modes are part of the contract, not merely equal underlying types.
CONST_CONTRACT = REFERENCE_CONTRACT.replace("ref u64", "const ref u64")
CASES.append(("structural-const-reference", CONST_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, value: const ref u64) -> u64 { return value }
}
func main() {
    var number:u64 = 6u64
    println(f"{read_code<Key>(Key(), ref number)}")
}
""", b"6\n"))

AGGREGATE_CONTRACT = """interface HasCode<Self> {
    class Self { func code(self, values: [u64]) -> u64; }
}
func read_code<T>(value:T, numbers:[u64]) -> u64 where T: HasCode {
    return value.code(numbers)
}
"""
CASES.append(("structural-default-aggregate-borrow", AGGREGATE_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, values:[u64]) -> u64 {
        values[0] = values[0] + 1u64
        return values[0]
    }
}
func main() {
    var numbers = [6u64]
    println(f"{read_code<Key>(Key(), numbers)}")
    println(f"{numbers[0]}")
}
""", b"7\n7\n"))

NEGATIVE_CASES.extend([
    ("structural-const-requires-const", CONST_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, value: ref u64) -> u64 { return value }
}
func main() { var number:u64 = 6u64; let result = read_code<Key>(Key(), ref number) }
""", "LYC303"),
    ("structural-aggregate-mode-mismatch", AGGREGATE_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, values:const ref [u64]) -> u64 { return values[0] }
}
func main() { var numbers = [6u64]; let result = read_code<Key>(Key(), numbers) }
""", "LYC303"),
])

CASES.extend([
    ("struct-default-receiver-borrows", """struct Point {
    x: i32
    func translate(self, dx: i32) { self.x = self.x + dx }
}
func main() {
    var point = Point { x: 1 }
    point.translate(3)
    var independent = copy point
    independent.translate(5)
    println(f"{point.x};{independent.x}")
}
""", b"4;9\n"),
    ("struct-receiver-observes-later-update", """struct Box {
    value: i32
    func read(self, ignored: i32) -> i32 { return self.value }
}
func change(value: Box) -> i32 { value.value = 9; return 0 }
func main() {
    var box = Box { value: 4 }
    println(f"{box.read(change(box))};{box.value}")
}
""", b"9;9\n"),
    ("struct-fresh-receiver", """struct Box {
    values: [i32]
    func update(self) -> i32 { self.values[0] = self.values[0] + 1; return self.values[0] }
}
func make() -> Box { return Box { values: [6] } }
func main() { println(f"{make().update()}") }
""", b"7\n"),
    ("struct-constrained-receiver", CONTRACT + """struct Key {
    value: u64
    func code(self) -> u64 { self.value = self.value + 1; return self.value }
}
func main() {
    var key = Key { value: 6 }
    println(f"{read_code<Key>(key)};{key.value}")
}
""", b"7;7\n"),
])

NEGATIVE_CASES.extend([
    ("struct-default-receiver-read-only", """struct P {
    x: i32
    func get(self) -> i32 { return self.x }
}
func main() { let owner = P { x: 1 }; let view = const ref owner; view.get() }
""", "LYC308"),
    ("struct-default-receiver-invalidated", """struct P {
    x: i32
    func get(self, ignored: i32) -> i32 { return self.x }
}
func grow(values: [P]) -> i32 { values.resize(8); return 0 }
func main() { var values = [P { x: 1 }]; values[0].get(grow(values)) }
""", "LYC326"),
])

if __name__ == "__main__":
    raise SystemExit(main(CASES, NEGATIVE_CASES, "Chapter 31 static capabilities"))
