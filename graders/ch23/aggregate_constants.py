#!/usr/bin/env python3
"""Retained recursive constant behavior; DOTNET DLL [--soa] [--debug].

The shared runner requires exact binary stdout and exit zero at C -O0 and -O2.
These are behavioral checks, not allocation or static-storage inspection.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('execution', ROOT / 'graders/ch05/run.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
CASES = [
    ('constant-recursive-type-finite-value', """
struct Tree { children:[Tree], value:i32 }
const tree:Tree = Tree { children:[Tree { children:[], value:9i32 }], value:7i32 }
func main() {
    var duplicate = copy tree
    duplicate.children[0].value = 11i32
    let original = const ref tree.children[0].value
    println(to_string(original))
    println(to_string(duplicate.children[0].value))
    println(to_string(duplicate.value))
}
""", b'9\n11\n7\n'),
    ('constant-tuple-independent-copy', """
const row: (i32, [u8]) = (7i32, [65u8, 66u8])
func main() {
    var duplicate = copy row
    duplicate.1[0] = 90u8
    let original = const ref row.1[0]
    println(to_string(original))
    println(to_string(duplicate.1[0]))
    println(to_string(duplicate.0))
}
""", b'65\n90\n7\n'),
    ('constant-struct-field-order-copy', """
struct Row { count:i32, bytes:[u8] }
const row:Row = Row { bytes:[65u8,66u8], count:7i32 }
func main() {
    var duplicate = copy row
    duplicate.bytes[0] = 90u8
    let original = const ref row.bytes[0]
    println(to_string(original))
    println(to_string(duplicate.bytes[0]))
    println(to_string(duplicate.count))
}
""", b'65\n90\n7\n'),
    ('constant-explicit-field-no-default', """
func initial() -> i32 { print("WRONG"); return 9i32 }
struct Row { value:i32 = initial() }
const row:Row = Row { value:7i32 }
func main() { println(to_string(row.value)) }
""", b'7\n'),
    ('constant-binary-bytes', r'''
const message: [u8] = "A\x00\xff"
func main() {
    print(message)
}
''', b'A\x00\xff'),
    ('constant-empty-and-forward-arrays', '''
const rows: [[u64]] = [empty, values]
const empty: [u64] = []
const values: [u64] = [42u64]
func main() {
    var duplicate = copy rows
    println(to_string(len(duplicate[0])))
    duplicate[1][0] = 99u64
    let cell = const ref rows[1][0]
    println(to_string(cell))
    println(to_string(duplicate[1][0]))
}
''', b'0\n42\n99\n'),
    ('constant-byte-value-copy', r'''
const message: [u8] = "ABC"
func main() {
    var duplicate = copy message
    duplicate[0] = 90u8
    println(duplicate)
    println(message)
}
''', b'ZBC\nABC\n'),
    ('constant-array-borrow', '''
const words: [u64] = [10u64, 42u64, 99u64]
func main() {
    let table = const ref words
    let cell = const ref table[1]
    println(to_string(cell))
}
''', b'42\n'),
    ('constant-nested-independent-copy', '''
const rows: [[u64]] = [[1u64, 2u64], [3u64, 4u64]]
func main() {
    var duplicate = copy rows
    duplicate[0][1] = 99u64
    println(to_string(duplicate[0][1]))
    let row = const ref rows[0]
    let cell = const ref row[1]
    println(to_string(cell))
}
''', b'99\n2\n'),
]

if __name__ == '__main__':
    options = []
    for option in ('--soa', '--debug'):
        if option in sys.argv:
            sys.argv.remove(option)
            options.append(option)
    raise SystemExit(runner.main(cases=CASES, overflows=[], rejections=[], emission_options=options))
