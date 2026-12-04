#!/usr/bin/env python3
"""Retained scalar constant behavior; invoke with DOTNET COMPILER_DLL.

The shared runner compiles and executes at C -O0 and -O2, requiring exit zero
and exact stdout. These tests inspect observable behavior, not C spellings.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("execution", ROOT / "graders/ch05/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
runner.CASES = [
    ("constant-floating-representation", '''
const rounded: f32 = 16777217f32
const negative: f64 = -0.0f64
const forward: f64 = negative
func bits(value: const ref f64) -> u64 { return f64_bits(value) }
func main() {
    assert(f32_bits(rounded) == 1266679808u32)
    assert(f64_bits(negative) == 9223372036854775808u64)
    assert(bits(const ref forward) == 9223372036854775808u64)
    println("static floats")
}
''', b'static floats\n'),
    ("constant-integer-endpoints", '''
const low: i64 = -9223372036854775808i64
const high: u64 = 18446744073709551615u64
func main() { println(to_string(low)); println(to_string(high)) }
''', b'-9223372036854775808\n18446744073709551615\n'),
    ("constant-boolean", '''
const enabled: bool = true
func main() { if enabled { println("enabled") } else { println("wrong") } }
''', b'enabled\n'),
    ("constant-forward-reference", '''
const first: u64 = second
const second: u64 = 42u64
func main() { println(to_string(first)); println(to_string(second)) }
''', b'42\n42\n'),
    ("constant-readonly-borrow", '''
const answer: u64 = 42u64
func read(value: const ref u64) -> u64 { return value }
func main() {
    let alias = const ref answer
    println(to_string(read(const ref alias)))
}
''', b'42\n'),
]
runner.OVERFLOWS = []
if __name__ == "__main__":
    emission_options = []
    for option in ("--soa", "--debug"):
        if option in sys.argv:
            sys.argv.remove(option)
            emission_options.append(option)
    raise SystemExit(runner.main(
        cases=runner.CASES, overflows=[], rejections=[],
        emission_options=emission_options))
