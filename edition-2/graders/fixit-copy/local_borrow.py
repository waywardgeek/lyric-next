#!/usr/bin/env python3
"""Retained local aggregate borrowing checks; supply DOTNET COMPILER_DLL.

Use the public Chapter 5 harness: C -O0/-O2, exit zero, exact stdout.
Optional --soa/--debug select layouts. These tests do not certify allocation
counts or lifetime rejection; those require separate checks.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("execution", ROOT / "graders/ch05/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

CASES = [
    ("index-observes-in-place-mutation", '''
func index(bytes:ref [u8])->u64 {
    bytes[0] = 9
    return 0
}
func main() {
    let bytes:[u8] = [1]
    assert(bytes[index(ref bytes)] == 9)
    println("updated")
}
''', b'updated\n'),
    ("index-observes-stable-descriptor-after-growth", '''
func index(bytes:ref [u8])->u64 {
    bytes.resize(9)
    bytes[0] = 7
    return 0
}
func main() {
    let bytes:[u8] = [1]
    assert(bytes[index(ref bytes)] == 7)
    println("grown")
}
''', b'grown\n'),
    ("copy-readonly-storage-is-writable", '''
func inspect(value:const ref [u8]) {
    let owned = copy value
    owned[0] = 9
    assert(value[0] == 1)
    assert(owned[0] == 9)
}
func main() {
    let bytes:[u8] = [1]
    inspect(ref bytes)
    println("readonly copy")
}
''', b'readonly copy\n'),
    ("temporary-field-remains-owned", '''
struct Box { bytes:[u8] }
func make()->Box { return Box { bytes:[1] } }
func main() {
    let bytes = make().bytes
    bytes[0] = 9
    assert(bytes[0] == 9)
    println("temporary")
}
''', b'temporary\n'),
    ("local-array-alias", '''
func main() {
    var owner = [1, 2]
    let alias = owner
    alias[0] = 9
    assert(owner[0] == 9)
    println("alias")
}
''', b'alias\n'),
    ("local-alias-replacement-writes-through", '''
func main() {
    var owner = [1, 2]
    let alias = owner
    alias = [3, 4]
    assert(owner[0] == 3)
    assert(owner[1] == 4)
    println("replacement")
}
''', b'replacement\n'),
    ("local-fresh-and-copy-let-writable", '''
func main() {
    let owner = [1, 2]
    owner[0] = 7
    let duplicate = copy owner
    duplicate[0] = 9
    assert(owner[0] == 7)
    assert(duplicate[0] == 9)
    println("owners")
}
''', b'owners\n'),
    ("local-struct-and-tuple-aliases", '''
struct Box { number: i32 }
func main() {
    var box = Box { number: 1 }
    let alias = box
    alias.number = 8
    assert(box.number == 8)
    var pair = (1, 2)
    let pair_alias = pair
    pair_alias.0 = 6
    assert(pair.0 == 6)
    println("aggregates")
}
''', b'aggregates\n'),
    ("local-scalar-stays-value", '''
func main() {
    var owner = 1
    let snapshot = owner
    owner = 2
    assert(snapshot == 1)
    println("scalar")
}
''', b'scalar\n'),
]

# Implicit payload wrapping constructs a distinct value; it cannot borrow an
# array address as though that address held the enclosing enum.
CASES.append(("implicit-wrapper-is-owned-not-storage-alias", """
enum Text { Bytes(value:[u8]); Empty }
func main() {
    let bytes = "old"
    let text: Text = bytes
    bytes[0] = 110u8
    match text {
        Bytes(value) => { print(value) }
        Empty => {}
    }
}
""", b"old"))

if __name__ == "__main__":
    emission_options = []
    for option in ("--soa", "--debug"):
        if option in sys.argv:
            sys.argv.remove(option)
            emission_options.append(option)
    raise SystemExit(runner.main(
        cases=CASES, overflows=[], rejections=[],
        emission_options=emission_options))
