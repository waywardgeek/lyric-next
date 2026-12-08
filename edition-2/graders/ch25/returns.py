#!/usr/bin/env python3
"""Retained return-transfer behavior; uses the public execution harness at O0/O2."""
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('execution', ROOT / 'graders/ch05/run.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

CASES = [
    ('nested-array-owner', '''
func produce()->[[u8]] {
    let rows = [[1u8, 2u8], [3u8]]
    return rows
}
func main() {
    let rows = produce()
    assert(rows[0][1] == 2)
    assert(rows[1][0] == 3)
    println("nested")
}
''', b'nested\n'),
    ('struct-owner', '''
struct Path { bytes:[u8] }
func produce()->Path {
    let path = Path{bytes:[1u8, 2u8]}
    return path
}
func main() {
    let path = produce()
    assert(path.bytes[1] == 2)
    println("struct")
}
''', b'struct\n'),
    ('tuple-owner', '''
func produce()->([u8], [u8]) {
    let pair = ([1u8], [2u8])
    return pair
}
func main() {
    let pair = produce()
    assert(pair.0[0] == 1)
    assert(pair.1[0] == 2)
    println("tuple")
}
''', b'tuple\n'),
    ('inline-struct-owner', '''
struct Point { x:i32; y:i32 }
func produce()->Point {
    let point = Point{x:3, y:4}
    return point
}
func main() {
    let point = produce()
    assert(point.x == 3)
    assert(point.y == 4)
    println("inline")
}
''', b'inline\n'),
]

if __name__ == '__main__':
    options = []
    for option in ('--soa', '--debug'):
        if option in sys.argv:
            sys.argv.remove(option)
            options.append(option)
    raise SystemExit(runner.main(
        cases=CASES, overflows=[], rejections=[], emission_options=options))
