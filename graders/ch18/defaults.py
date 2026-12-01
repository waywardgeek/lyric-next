#!/usr/bin/env python3
"""Retained Chapter 18 inert-default checks through real array growth.

Accepts COMPILER [ARG ...]; reuses the public emitted-C comparison contract.
Construction defaults must not run for newly live defaulted elements.
"""
import importlib.util
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location(
    "tuple_grader", Path(__file__).resolve().parents[1] / "ch10" / "tuples.py")
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)

CASES = [
    ("recursive-null-and-empty-defaults", """
class Object { func Object(self) {} }
struct Defaults { item:Object?, values:[i32] }
func main() {
    var rows:[Defaults] = []
    rows.resize(1)
    assert(rows[0u64].item == null)
    rows[0u64].values.push(7i32)
    rows.truncate(0)
    rows.resize(1)
    assert(rows[0u64].item == null)
    rows[0u64].values.push(8i32)
    print("N")
}
""", b"N"),
    ("struct-inert-default-and-regrowth", """
func initialValue() -> i32 {
    print("I")
    return 7i32
}
struct Record { value:i32 = initialValue() }
func main() {
    let constructed = Record {}
    assert(constructed.value == 7i32)
    var records:[Record] = []
    records.resize(1)
    assert(records[0u64].value == 0i32)
    records[0u64] = Record { value:9i32 }
    records.truncate(0)
    records.resize(1)
    assert(records[0u64].value == 0i32)
    print("S")
}
""", b"IS"),
    ("enum-active-default-and-regrowth", """
enum Item { First(value:i32), Later(value:i32 | bool) }
func main() {
    var items:[(Item,)] = []
    items.resize(1)
    let first = match items[0u64].0 {
        First(value) => { value }
        Later(value) => { 99i32 }
    }
    assert(first == 0i32)
    items[0u64] = (Item.First(9i32),)
    items.truncate(0)
    items.resize(1)
    let again = match items[0u64].0 {
        First(value) => { value }
        Later(value) => { 99i32 }
    }
    assert(again == 0i32)
    print("E")
}
""", b"E"),
]

# Positive counterparts of the Chapter-10-only struct-growth restrictions.
CASES.extend([
    ('default-plain-struct', r'''struct Point { x:i32 }
func main() {
    var rows:[Point]=[]
    rows.resize(1)
    assert(rows[0].x==0)
    print("plain")
}''', b'plain'),
    ('default-empty-struct', r'''struct Empty {}
func main() {
    var rows:[Empty]=[]
    rows.resize(1)
    rows.resize(0)
    rows.resize(1)
    print("empty")
}''', b'empty'),
    ('default-tuple-struct', r'''struct Point { x:i32=7 }
func main() {
    var rows:[(bool,(Point,))]=[]
    rows.resize(1)
    assert(rows[0].0==false)
    assert(rows[0].1.0.x==0)
    print("nested")
}''', b'nested'),
])

RUNTIME_CASES = [
    ("anonymous-union-has-no-default", """
func main() {
    var rows:[(i32 | bool,)] = []
    rows.resize(1)
}
""", None),
    ("enum-first-payload-has-no-default", """
enum Item { First(value:i32 | bool), Later(value:i32) }
func main() {
    var rows:[(Item,)] = []
    rows.resize(1)
}
""", None),
]

if __name__ == "__main__":
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ("--soa", "--debug"):
        options.append(sys.argv.pop(1))
    sys.exit(harness.main(
        cases=CASES,
        negative_cases=(),
        runtime_cases=RUNTIME_CASES,
        runtime_diagnostic=b"LYR011: array element has no default value",
        emission_options=options,
        label="inert-default"))
