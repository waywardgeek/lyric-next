#!/usr/bin/env python3
"""Retained typed-format admission checks; no formatting execution claim."""
import pathlib
import re
import subprocess
import sys
import tempfile

# Each case is an independent library, so admission does not need a main function.
POSITIVE = {
    "to-string-alias": 'func render()->[u8] { var bytes:[u8]=[65]; let view=ref bytes; return to_string(view); }',
    "bytes-default": 'func render(value:[u8])->[u8] { return f"{value}"; }',
    "bytes-alignment": 'func render(value:[u8])->[u8] { return f"{value:<12s}"; }',
    "bool-alignment": 'func render(value:bool)->[u8] { return f"{value:>8}"; }',
    "integer-options": 'func render(value:i64)->[u8] { return f"{value:+08d} {value:x} {value:X} {value:o} {value:b}"; }',
    "float-options": 'func render(value:f32)->[u8] { return f"{value} {value:9.3f} {value:.0e} {value:.4} {value:.1g}"; }',
    "all-widths": 'func render(a:i8,b:u8,c:i16,d:u16,e:i32,f:u32,g:i64,h:u64,i:f32,j:f64)->[u8] { return f"{a}{b}{c}{d}{e}{f}{g}{h}{i}{j}"; }',
    "maximum-width": 'func render(value:i32)->[u8] { return f"{value:4294967295}"; }',
    "maximum-precision": 'func render(value:f64)->[u8] { return f"{value:.4294967295f}"; }',
    "reference-alias-value": 'func render()->[u8] { var bytes:[u8] = [65]; let view = ref bytes; return f"{view}"; }',
    "explicit-conversion": 'struct Item { value:i32; }; func describe(value:Item)->[u8] { return "item"; }; func render(value:Item)->[u8] { return f"{describe(value)}"; }',
}
NEGATIVE = {
    "to-string-float": ('func render(value:f64)->[u8] { return to_string(value); }', "Floating-point formatting is not implemented."),
    "to-string-reference": ('func render()->[u8] { var bytes:[u8]=[65]; return to_string((ref bytes)); }', "Formatting requires a value, not a reference acquisition."),
    "to-string-const-acquisition": (
        'func inspect()->[u8] { let bytes:[u8]=[65]; return to_string((const ref bytes)); }',
        "Formatting requires a value, not a reference acquisition."),
    "to-string-record": ('struct Item { value:i32; }; func render(value:Item)->[u8] { return to_string(value); }', "Formatting requires bytes, bool, or a numeric value."),
    "to-string-bool-array": ('func render(value:[bool])->[u8] { return to_string(value); }', "Formatting requires bytes, bool, or a numeric value."),
    "grouped-reference-acquisition": ('func render()->[u8] { var bytes:[u8] = [65]; return f"{(ref bytes)}"; }', "Interpolation cannot format a reference acquisition expression."),
    "reference-acquisition": ('func render()->[u8] { var bytes:[u8] = [65]; return f"{ref bytes}"; }', "Interpolation cannot format a reference acquisition expression."),
    "const-reference-acquisition": ('func render()->[u8] { let bytes:[u8] = [65]; return f"{const ref bytes}"; }', "Interpolation cannot format a reference acquisition expression."),
    "record-field": ('struct Item { value:i32; }; func render(value:Item)->[u8] { return f"{value}"; }', "Interpolation requires bytes, bool, an integer, or a floating-point value."),
    "array-field": ('func render(value:[i32])->[u8] { return f"{value}"; }', "Interpolation requires bytes, bool, an integer, or a floating-point value."),
    "width-overflow": ('i32', '4294967296', "Format width exceeds u32."),
    "precision-overflow": ('f64', '.4294967296f', "Format precision exceeds u32."),
    "zero-without-width": ('i32', '0', "Zero padding requires a width and no explicit alignment."),
    "zero-alignment": ('i32', '>08d', "Zero padding requires a width and no explicit alignment."),
    "integer-precision": ('i32', '.2d', "Format options are incompatible with the interpolated type."),
    "integer-float-presentation": ('i32', 'f', "Format options are incompatible with the interpolated type."),
    "float-integer-presentation": ('f64', 'd', "Format options are incompatible with the interpolated type."),
    "bytes-precision": ('[u8]', '.2s', "Format options are incompatible with the interpolated type."),
    "bytes-sign": ('[u8]', '+s', "Format options are incompatible with the interpolated type."),
    "bool-presentation": ('bool', 's', "Format options are incompatible with the interpolated type."),
    "bool-padding": ('bool', '08', "Format options are incompatible with the interpolated type."),
    "general-zero-precision": ('f64', '.0g', "General float precision must be at least one."),
    "implicit-general-zero-precision": ('f32', '.0', "General float precision must be at least one."),
}


# Real decimal conversion arrives with Chapter 23's pinned library. These are
# deliberate capability checks, not permission to return placeholder text.
for name in ("float-options", "maximum-precision", "all-widths"):
    NEGATIVE[name] = (POSITIVE.pop(name),
                      "Floating-point formatting is not implemented.")
POSITIVE["integer-widths"] = (
    'func render(a:i8,b:u8,c:i16,d:u16,e:i32,f:u32,g:i64,h:u64)->[u8] '
    '{ return f"{a}{b}{c}{d}{e}{f}{g}{h}"; }'
)


# Arity is diagnosed at the callee before argument/type checking.
ARITY = {
    "to-string-no-arguments": (
        'func inspect()->[u8] { return to_string(); }',
        "Function 'to_string' expects 1 argument(s), got 0."),
    "to-string-two-arguments": (
        'func inspect()->[u8] { return to_string(1, 2); }',
        "Function 'to_string' expects 1 argument(s), got 2."),
}

def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: semantics.py COMPILER [ARG ...]")
    failures = []
    with tempfile.TemporaryDirectory(prefix="lyric-format-semantics-") as temporary:
        cases = [*POSITIVE.items(), *NEGATIVE.items(), *ARITY.items()]
        for name, case in cases:
            expected = None
            if name in POSITIVE:
                source = case
            elif len(case) == 2:
                source, expected = case
            else:
                value_type, options, expected = case
                source = 'func render(value:' + value_type + ')->[u8] { return f"{value:' + options + '}"; }'
            path = pathlib.Path(temporary) / (name + ".ly")
            path.write_text(source + "\n", encoding="utf-8")
            result = subprocess.run(
                [*compiler, "--check-library", str(path)],
                capture_output=True, text=True, timeout=30,
            )
            if expected is None:
                passed = result.returncode == 0 and not result.stdout and not result.stderr
            else:
                code = "LYC303" if name in ARITY else "LYC306"
                diagnostic = re.escape('"' + str(path) + '"') + rf":1:\d+: error {code}: " + re.escape(expected) + r" \(byte \d+\)\n"
                passed = result.returncode == 1 and not result.stdout and re.fullmatch(diagnostic, result.stderr) is not None
            print(("PASS " if passed else "FAIL ") + name)
            if not passed:
                failures.append(f"{name}: exit={result.returncode}, stdout={result.stdout!r}, stderr={result.stderr!r}")
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"{len(cases)}/{len(cases)} passed")


if __name__ == "__main__":
    main()
