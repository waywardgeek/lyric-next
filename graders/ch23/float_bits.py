#!/usr/bin/env python3
"""Chapter 23 one-way IEEE bit extraction; exact output at C O0 and O2.

Usage: python3 graders/ch23/float_bits.py [--soa] [--debug] [--unsafe] COMPILER [ARG ...]
Expected representations are explicit IEEE binary32/binary64 constants, not
computed with the candidate's numeric conversions. No reverse bit cast is used.
Explicit mismatch output keeps operations observable when unsafe erases assertions.
"""
from pathlib import Path
import importlib.util
import sys

runner_path = Path(__file__).resolve().parents[1] / 'ch05' / 'run.py'
spec = importlib.util.spec_from_file_location('float_bits_runner', runner_path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

CASES = [
    ('float-bits-known-patterns', '''
func main() {
    if !(f32_bits(0.0f32) == 0u32) { println("FAIL") }
    if !(f32_bits(-0.0f32) == 2147483648u32) { println("FAIL") }
    if !(f32_bits(1.0f32) == 1065353216u32) { println("FAIL") }
    if !(f32_bits(-2.5f32) == 3223322624u32) { println("FAIL") }
    if !(f64_bits(0.0f64) == 0u64) { println("FAIL") }
    if !(f64_bits(-0.0f64) == 9223372036854775808u64) { println("FAIL") }
    if !(f64_bits(1.0f64) == 4607182418800017408u64) { println("FAIL") }
    if !(f64_bits(-2.5f64) == 13836183955189006336u64) { println("FAIL") }
    println("patterns")
}
''', b'patterns\n'),
    ('float-bits-original-width-subnormals', '''
func main() {
    if !(f32_bits(16777217f32) == 1266679808u32) { println("FAIL") }
    if !(f32_bits(0.000000000000000000000000000000000000000000001401298464324817f32) == 1u32) { println("FAIL") }
    if !(f64_bits(0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000049406564584124654f64) == 1u64) { println("FAIL") }
    println("width")
}
''', b'width\n'),
    ('float-bits-operand-once', '''
var visits:i32
func single() -> f32 {
    visits += 1
    return -0.0f32
}
func double() -> f64 {
    visits += 1
    return -0.0f64
}
func main() {
    if !(f32_bits(single()) == 2147483648u32) { println("FAIL") }
    if !(visits == 1) { println("FAIL") }
    if !(f64_bits(double()) == 9223372036854775808u64) { println("FAIL") }
    if !(visits == 2) { println("FAIL") }
    println("once")
}
''', b'once\n'),
]

if __name__ == '__main__':
    options = []
    for option in ('--soa', '--debug', '--unsafe'):
        if option in sys.argv:
            sys.argv.remove(option)
            options.append(option)
    raise SystemExit(runner.main(cases=CASES, overflows=[], rejections=[], emission_options=options))
