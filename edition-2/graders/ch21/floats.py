#!/usr/bin/env python3
"""Retained Chapter 21 float execution checks.

Usage: python3 graders/ch21/floats.py COMPILER [ARG ...]
Uses the public Chapter 5 runner: generated C must compile and execute at
-O0 and -O2, exit zero, and produce the exact stated stdout. No float
formatting is required: exact binary fractions and boolean assertions expose
real arithmetic through ordinary function parameters.
"""
from pathlib import Path
import importlib.util
import sys

runner_path = Path(__file__).resolve().parents[1] / 'ch05' / 'run.py'
spec = importlib.util.spec_from_file_location('float_execution_runner', runner_path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

CASES = [
    ('literal-width-and-comparison', '''
func rounded() -> f32 {
    return 16777217f32;
}
func precise() -> f64 {
    return 16777217f64;
}
func main() {
    assert(rounded() == 16777216f32);
    assert(precise() != 16777216f64);
    assert(0.000000000000000000000000000000000000000000001f32 > 0.0f32);
    assert(1.25 < 1.5);
    println("20");
}
''', b'20\n'),
    ('mixed-width-and-compound', '''
func combine(a: f32, b: f64) -> f64 { return a + b; }
func main() {
    var value = 1.5f32;
    value += 0.5f32;
    value *= 4.0f32;
    value -= 2.0f32;
    value /= 3.0f32;
    assert(value == 2.0f32);
    assert(combine(value, 0.25f64) == 2.25f64);
    println("25");
}
''', b'25\n'),
    ('f32-arithmetic', '''
func calculate(a: f32, b: f32) -> f32 {
    return (a + b) * b - a / b;
}
func main() {
    assert(calculate(1.5f32, 2.0f32) == 6.25f32);
    println("21");
}
''', b'21\n'),
    ('f64-arithmetic', '''
func calculate(a: f64, b: f64) -> f64 {
    return (a + b) * b - a / b;
}
func main() {
    assert(calculate(1.5f64, 2.0f64) == 6.25f64);
    println("22");
}
''', b'22\n'),
    ('explicit-f64-default-literal-and-widening', '''
func widen(value: f32) -> f64 { return value; }
func main() {
    let default_value: f64 = 1.5;
    let float = 1.5;
    assert(float == default_value);
    assert(default_value == widen(1.5f32));
    assert(-default_value < 0.0);
    println("23");
}
''', b'23\n'),
    ('ieee-zero-infinity-nan', '''
func divide(a: f64, b: f64) -> f64 { return a / b; }
func main() {
    let positive_zero = 0.0;
    let negative_zero = -positive_zero;
    assert(positive_zero == negative_zero);
    let positive_infinity = divide(1.0, positive_zero);
    let negative_infinity = divide(1.0, negative_zero);
    assert(positive_infinity > 1.0);
    assert(negative_infinity < -1.0);
    let not_a_number = divide(positive_zero, positive_zero);
    assert(not_a_number != not_a_number);
    assert(!(not_a_number == not_a_number));
    assert(!(not_a_number < 0.0));
    assert(!(not_a_number <= 0.0));
    assert(!(not_a_number > 0.0));
    assert(!(not_a_number >= 0.0));
    println("24");
}
''', b'24\n'),
]

# Explicit casts exercise truncation before range checking, not rounded maxima.
CASES.append(('explicit-numeric-casts', r"""
func signed(value: f64) -> i8 { return value as i8; }
func unsigned(value: f64) -> u8 { return value as u8; }
func round_integer(value: i64) -> f32 { return value as f32; }
func narrow(value: f64) -> f32 { return value as f32; }
func main() {
    assert(signed(-128.75) == -128i8);
    assert(signed(127.75) == 127i8);
    assert(unsigned(-0.75) == 0u8);
    assert(unsigned(255.75) == 255u8);
    assert(round_integer(16777217i64) == 16777216f32);
    assert(narrow(1.25) == 1.25f32);
    assert(narrow(10000000000000000000000000000000000000000.0) > 1.0f32);
    let minimum = -9223372036854775808.0;
    assert((minimum as i64) == -9223372036854775808i64);
    println("26");
}
""", b'26\n'))

# The shared runner checks exact LYR005, location, exit 1 and empty stdout.
CAST_FAILURES = []
for name, expression, target in [
    ('cast-i8-upper', '128.0', 'i8'),
    ('cast-i8-lower', '-129.0', 'i8'),
    ('cast-u8-negative', '-1.0', 'u8'),
    ('cast-i64-upper', '9223372036854775808.0', 'i64'),
    ('cast-u64-upper', '18446744073709551616.0', 'u64'),
    ('cast-nan', '0.0 / 0.0', 'i32'),
    ('cast-infinity', '1.0 / 0.0', 'u32'),
]:
    source = f'func main() {{ let value = {expression}; let result = value as {target}; }}'
    column = source.index(' as ') + 2
    CAST_FAILURES.append((name, source, column,
        f'LYR005: integer conversion outside {target} range', ['main']))

# Require intended located diagnostics, not arbitrary compiler failures.
# Float storage must retain ordinary recursive value copying and inert growth.
CASES.extend([
    ("float-array-copy-and-regrowth", """
func values() -> [f32] { return [1.5f32, 2.5f32] }
func main() {
    let original = values()
    var copied = copy original
    copied[0] = 9.5f32
    copied.truncate(1)
    copied.resize(2)
    if original[0] == 1.5f32 && original[1] == 2.5f32 && copied[0] == 9.5f32 && copied[1] == 0f32 {
        println("29")
    }
}
""", b"29\n"),
    ("nested-float-array-independent-values", """
func main() {
    let original: [[f64]] = [[1.25f64], [2.5f64]]
    var copied = copy original
    copied[0][0] = 8.5f64
    if original[0][0] == 1.25f64 && copied[0][0] == 8.5f64 {
        println("30")
    }
}
""", b"30\n"),
])

# Retained aggregate cases verify payload values and independent copied storage.
CASES.extend([
    ('float-enum-scalar-payload', """enum Measurement { Value(amount:f64); Empty }
func main() {
    let item = Measurement.Value(2.5f64);
    match item {
        Value(amount) => { assert(amount == 2.5f64); print("scalar") }
        Empty => { assert(false) }
    }
}
""", b'scalar'),
    ('float-enum-array-payload-copy', """enum Samples { Values(items:[f32]); Empty }
func main() {
    var source:[f32] = [1.25f32, 2.5f32];
    let item = Samples.Values(source);
    source[0] = 9.0f32;
    match item {
        Values(items) => { assert(items[0] == 1.25f32); print("array") }
        Empty => { assert(false) }
    }
}
""", b'array'),
    ('float-record-independent-values', """struct Reading { amount:f64; samples:[f32] }
func main() {
    let original = Reading { amount:2.5f64, samples:[1.25f32] };
    var duplicate = copy original;
    duplicate.amount = 9.0f64;
    duplicate.samples[0] = 8.0f32;
    assert(original.amount == 2.5f64);
    assert(original.samples[0] == 1.25f32);
    assert(duplicate.amount == 9.0f64);
    assert(duplicate.samples[0] == 8.0f32);
    print("record")
}
""", b'record'),
])

REJECTIONS = []
for name, source, operator in [
    ('float-remainder', 'func main() { let x = 1.0 % 0.5; }', '%'),
    ('float-wrapping', 'func main() { let x = 1.0 !+ 0.5; }', '!+'),
    ('mixed-variable-arithmetic',
     'func main() { let i = 1; let x = i + 0.5; }', '+'),
]:
    column = source.index(' ' + operator + ' ') + 2
    REJECTIONS.append((name, source, column,
        'LYC312: Arithmetic requires compatible numeric operands; wrapping and remainder require integers.'))

# Static range checks retain truncation semantics through groups and negation.
CASES.append(('literal-cast-truncation', """
func main() {
    assert(((-128.75f64) as i8) == -128i8);
    assert(((-0.75f32) as u8) == 0u8);
    assert((255.75f64 as u8) == 255u8);
    println("27");
}
""", b'27\n'))
for name, expression, target in [
    ('literal-i8-upper', '128f64', 'i8'),
    ('literal-i8-lower', '(-129f32)', 'i8'),
    ('literal-u8-negative', '(-1f64)', 'u8'),
    ('literal-i64-upper', '9223372036854775808f64', 'i64'),
    ('literal-u64-upper', '18446744073709551616f64', 'u64'),
]:
    source = f'func main() {{ let value = {expression} as {target}; }}'
    column = source.index(' as ') + 2
    REJECTIONS.append((name, source, column,
        f'LYC318: Integer conversion is outside {target} range.'))

# Direct constant expressions use compile-time diagnostics, not runtime traps.
for name, expression, target in [
    ('constant-sum-upper', '(127f64 + 1f64)', 'i8'),
    ('constant-nan', '(0f64 / 0f64)', 'i32'),
    ('constant-infinity', '(1f32 / 0f32)', 'u32'),
    ('constant-narrow-rounded-upper', '(2147483647f64 as f32)', 'i32'),
    ('constant-integer-rounded-upper', '(2147483647i64 as f32)', 'i32'),
]:
    source = f'func main() {{ let value = {expression} as {target}; }}'
    column = source.rindex(' as ') + 2
    REJECTIONS.append((name, source, column,
        f'LYC318: Integer conversion is outside {target} range.'))

CASES.append(('constant-width-truncation', """
func main() {
    assert((((16777216f32 + 1f32) - 16777216f32) as i8) == 0i8);
    assert(((127f64 + 0.75f64) as i8) == 127i8);
    println("28");
}
""", b'28\n'))

# Tuple copies and expanded generator yields preserve ordinary float values.
CASES.extend([
    ('float-tuple-independent-values', r'''
func snapshot() -> (f64, [f32]) { return (1.25f64, [2.5f32]); }
func main() {
    let original = snapshot();
    var duplicate = copy original;
    duplicate.1[0] = 9f32;
    if original.0 == 1.25f64 && original.1[0] == 2.5f32 && duplicate.1[0] == 9f32 { println("36"); }
}
''', b'36\n'),
    ('float-generator-tuple-values', r'''
func samples() -> gen (f64, [f32]) {
    var values = [2.5f32];
    var index: i32 = 0;
    while index < 2 {
        yield (index as f64, values);
        values[0] = 3.5f32;
        index += 1;
    }
}
func main() {
    var total: f64 = 0f64;
    for item in samples() {
        var duplicate = copy item;
        duplicate.1[0] = 99f32;
        total += item.0 + (item.1[0] as f64);
    }
    if total == 7f64 { println("37"); }
}
''', b'37\n'),
])

# Cover canonical generic substitution and ordinary object/global storage.
CASES.extend([
    ('float-generic-values', r"""
func identity<T>(value:T)->T { return copy value; }
func main() {
    let small=identity(1.25f32);
    let wide=identity(2.5f64);
    let values=identity([3.75f32]);
    if small==1.25f32 && wide==2.5f64 && values[0]==3.75f32 { println("38"); }
}
""", b'38\n'),
    ('float-counted-fields', r"""
value class Sample {
    value:f32
    func Sample(self, value:f32) { self.value=value; }
    func read(self)->f32 { return self.value; }
    func change(self, value:f32) { self.value=value; }
}
func main() {
    let sample=Sample(1.25f32);
    let alias=sample;
    alias.change(2.5f32);
    if sample.read()==2.5f32 { println("39"); }
}
""", b'39\n'),
    ('float-global-defaults', r"""
struct Samples { small:f32; wide:f64; }
var small:f32
var wide:f64
var samples:Samples
func main() {
    if small==0f32 && wide==0f64 && samples.small==0f32 && samples.wide==0f64 {
        small=1.25f32;
        wide=2.5f64;
        if small==1.25f32 && wide==2.5f64 { println("40"); }
    }
}
""", b'40\n'),
])

# Mixed-width comparison preserves the wider operand instead of narrowing it.
CASES.append(("mixed-width-comparisons", r"""func main() {
    let narrow = 16777216f32;
    let wide = 16777217f64;
    if narrow < wide && wide > narrow && narrow != wide && narrow <= 16777216f64 && 16777216f64 >= narrow && narrow == 16777216f64 {
        println("41");
    }
}
""", b"41\n"))

# Numeric categories remain explicit, even for exactly representable literals.
REJECTIONS.extend([
    ("no-built-in-float-alias", "func main() { let value: float = 1.5; }\n", 26,
     "LYC301: Unknown type 'float'."),
    ("implicit-float-narrowing", "func main() { let wide=1.25f64; let small:f32=wide; }\n", 47,
     "LYC304: Expected f32, got f64."),
    ("integer-literal-is-not-float", "func main() { let value:f64=1; }\n", 29,
     "LYC304: Expected f64, got i32."),
    ("float-condition-is-not-bool", 'func main() { if 1f64 { println("bad"); } }\n', 18,
     "LYC304: Expected bool, got f64."),
    ("mixed-integer-float-comparison", "func main() { let a=1; let b=1f64; let equal=a==b; }\n", 47,
     "LYC313: Comparison requires compatible numeric operands."),
])

if __name__ == '__main__':
    # Layout switches belong after --emit-c, not in the compiler command.
    emission_options = []
    for option in ('--soa', '--debug'):
        if option in sys.argv:
            sys.argv.remove(option)
            emission_options.append(option)
    raise SystemExit(runner.main(
        cases=CASES, overflows=(), rejections=REJECTIONS,
        runtime_failures=CAST_FAILURES, emission_options=emission_options))
