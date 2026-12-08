#!/usr/bin/env python3
"""Retained explicit-copy checks; supply DOTNET COMPILER_DLL.

Compile and execute each program at C -O0/-O2, requiring exit zero and
exact stdout. Optional --soa and --debug select runtime layouts.
These cases isolate explicit copying from the later default-borrow change.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("execution", ROOT / "graders/ch05/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
CASES = [
    ("copy-nested-independent", '''
func main() {
    var original: [[i32]] = [[1, 2], [3]]
    var duplicate = copy original
    duplicate[0][0] = 9
    assert(original[0][0] == 1)
    assert(duplicate[0][0] == 9)
    println("independent")
}
''', b'independent\n'),
    ("copy-selected-field", '''
struct Box { bytes: [u8] }
func main() {
    var original = Box { bytes: [65u8, 0u8, 255u8] }
    var duplicate = copy original.bytes
    duplicate[0] = 66u8
    assert(original.bytes[0] == 65u8)
    assert(duplicate[0] == 66u8)
    assert(duplicate[1] == 0u8)
    assert(duplicate[2] == 255u8)
    println("selected")
}
''', b'selected\n'),
    ("copy-contextual-empty", '''
func main() {
    var duplicate: [u8] = copy []
    assert(len(duplicate) == 0u64)
    println("empty")
}
''', b'empty\n'),
    ("copy-evaluates-once", '''
var calls: i32
func make() -> [i32] {
    calls += 1
    return [42]
}
func main() {
    var duplicate = copy make()
    assert(calls == 1)
    assert(duplicate[0] == 42)
    println("once")
}
''', b'once\n'),
]
if __name__ == "__main__":
    emission_options = []
    for option in ("--soa", "--debug"):
        if option in sys.argv:
            sys.argv.remove(option)
            emission_options.append(option)
    raise SystemExit(runner.main(
        cases=CASES, overflows=[], rejections=[],
        emission_options=emission_options))
