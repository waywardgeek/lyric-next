#!/usr/bin/env python3
"""Retained Chapter 18 global-storage behavior through the actual compiler.

Python owns the expected output. The shared harness emits and executes C at
-O0 and -O2; no implementation-specific inspection mode supplies answers.
"""
import importlib.util
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location(
    "tuple_grader", Path(__file__).resolve().parents[1] / "ch10" / "tuples.py")
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)

CASES = [
    ("shared-scalar-global", """
var total:i32
func add(amount:i32) { total = total + amount }
func main() {
    if total == 0i32 { print("zero\\n") }
    add(3i32)
    add(4i32)
    if total == 7i32 { print("seven\\n") }
}
""", b"zero\nseven\n"),
    ("recursive-global-defaults", """
class Object { func Object(self) {} }
struct Defaults { item:Object?, values:[i32], number:i32 = 7i32 }
enum Item { First(value:i32), Later(value:i32 | bool) }
var state:Defaults
var choice:Item
func main() {
    assert(state.item == null)
    assert(state.number == 0i32)
    state.values.push(8i32)
    assert(state.values[0u64] == 8i32)
    let constructed = Defaults { item:null, values:[] }
    assert(constructed.number == 7i32)
    let selected = match choice {
        First(value) => { value }
        Later(value) => { 99i32 }
    }
    assert(selected == 0i32)
    print("D")
}
""", b"D"),
    ("global-array-copy-and-replacement", """
var values:[i32]
func initialize() { values = [1i32, 2i32] }
func replace() { values = [9i32] }
func main() {
    initialize()
    let saved = copy values
    replace()
    assert(saved[0u64] == 1i32)
    assert(saved[1u64] == 2i32)
    assert(values[0u64] == 9i32)
    print("C")
}
""", b"C"),
    ("global-borrow-ends-before-replacement", """
var values:[i32]
func replace() { values = [9i32] }
func main() {
    values = [1i32]
    let element = ref values[0u64]
    assert(element == 1i32)
    replace()
    assert(values[0u64] == 9i32)
    print("L")
}
""", b"L"),
    ("global-counted-replacement-no-exit-finalizer", """
value class Item {
    func Item(self) {}
    final func finish(self) { print("F") }
}
var held:Item?
func fill() { held = Item() }
func clear() { held = null }
func main() {
    fill()
    clear()
    print("R")
    fill()
    print("E")
}
""", b"FRE"),
    ("global-mutation-unrelated-reference", """
var values:[i32]
func inspect(element:ref i32) {
    values = [9i32]
    assert(element == 4i32)
}
func main() {
    var local = 4i32
    inspect(ref local)
    print("U")
}
""", b"U"),
]


# Compile-only: never execute a potentially stale address, even if admitted.
NEGATIVE_CASES = [
    ("global-array-direct-stale-borrow", """
var values:[i32]
func inspect() {
    values = [1i32]
    let element = ref values[0u64]
    values = [9i32]
    let saved = element
}
func main() {}
""", "LYC326"),
    ("global-array-helper-stale-borrow", """
var values:[i32]
func replace() { values = [9i32] }
func inspect() {
    values = [1i32]
    let element = ref values[0u64]
    replace()
    let saved = element
}
func main() {}
""", "LYC326"),
    ("global-array-transitive-stale-borrow", """
var values:[i32]
func replace() { values = [9i32] }
func forward() { replace() }
func inspect() {
    values = [1i32]
    let element = ref values[0u64]
    forward()
    let saved = element
}
func main() {}
""", "LYC326"),
    ("global-mutation-aliases-reference-parameter", """
var values:[i32]
func inspect(element:ref i32) {
    values = [9i32]
    let saved = element
}
func main() {
    values = [1i32]
    inspect(ref values[0u64])
}
""", "LYC326"),
]


def main():
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ("--soa", "--debug"):
        options.append(sys.argv.pop(1))
    return harness.main(
        cases=CASES,
        negative_cases=NEGATIVE_CASES,
        emission_options=options,
        label="global-storage")


if __name__ == "__main__":
    sys.exit(main())
