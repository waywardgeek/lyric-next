#!/usr/bin/env python3
"""Retained static-constant refusals; no candidate implementation is imported.

Each case must fail semantic checking with exit 1, empty stdout, and a located
language diagnostic of the specified category. A crash or the pre-implementation
'Unsupported semantic construct: Constant' diagnostic is not a passing refusal.
"""
import pathlib
import re
import subprocess
import sys
import tempfile


CASES = {
    'f32-bits-wide': (
        'func test() { let result = f32_bits(1.0f64); }', 'LYC304'
    ),
    'f32-bits-integer': (
        'func test() { let result = f32_bits(1i32); }', 'LYC304'
    ),
    'f64-bits-bool': (
        'func test() { let result = f64_bits(true); }', 'LYC304'
    ),
    'f64-bits-integer': (
        'func test() { let result = f64_bits(1i64); }', 'LYC304'
    ),
    'f32-bits-missing': (
        'func test() { let result = f32_bits(); }', 'LYC303'
    ),
    'f64-bits-missing': (
        'func test() { let result = f64_bits(); }', 'LYC303'
    ),
    'f32-bits-extra': (
        'func test() { let result = f32_bits(1.0f32,2.0f32); }', 'LYC303'
    ),
    'f64-bits-extra': (
        'func test() { let result = f64_bits(1.0f64,2.0f64); }', 'LYC303'
    ),
    "static-class-handle": (
        "class Box { value:i32 }\nconst item:Box = Box { value:1 }", "LYC306"
    ),
    "static-native-pointer": (
        "const item:ptr<u8> = null", "LYC306"
    ),
    "static-reference-field": (
        "struct View { item:ref i32 }\nconst view:View = View {}", "LYC306"
    ),
    "static-recursive-handle-field": (
        "class Box {}\nstruct Tree { children:[Tree], box:Box }\n"
        "const tree:Tree = Tree { children:[], box:Box {} }", "LYC306"
    ),
    "record-omitted-default": (
        "struct Row { value:i32 = 9i32 }; const row:Row = Row {};",
        "LYC306",
    ),
    "nested-record-omitted-default": (
        "struct Row { value:i32 = 9i32 }; const rows:[Row] = [Row {}];",
        "LYC306",
    ),
    "record-runtime-field": (
        "func compute()->i32 { return 42i32; }; struct Row { value:i32 }; const row:Row = Row { value:compute() };",
        "LYC306",
    ),
    "tuple-runtime-field": (
        "func compute()->i32 { return 42i32; }; const row:(i32,bool) = (compute(),true);",
        "LYC306",
    ),
    "record-field-write": (
        "struct Row { value:i32 }; const row:Row = Row { value:42i32 }; func change() { row.value = 7i32; }",
        "LYC308",
    ),
    "record-array-writable-borrow": (
        "struct Row { values:[u8] }; const row:Row = Row { values:[1u8] }; func change() { let value = ref row.values[0]; }",
        "LYC308",
    ),
    "array-element-write": (
        "const values:[u64] = [42u64]; func change() { values[0] = 7u64; }",
        "LYC308",
    ),
    "array-writable-borrow": (
        "const values:[u64] = [42u64]; func change() { let alias = ref values; }",
        "LYC308",
    ),
    "array-runtime-element": (
        "func compute()->u64 { return 42u64; }; const values:[u64] = [compute()];",
        "LYC306",
    ),
    "array-reference-cycle": (
        "const first:[u64] = second; const second:[u64] = first;",
        "LYC306",
    ),
    "constant-write": (
        "const answer:i32 = 42; func change() { answer = 7; }",
        "LYC308",
    ),
    "writable-borrow": (
        "const answer:i32 = 42; func change() { let alias = ref answer; }",
        "LYC308",
    ),
    "unsigned-negative": ("const answer:u8 = -1;", "LYC310"),
    "unsigned-overflow": ("const answer:u8 = 256;", "LYC310"),
    "runtime-call": (
        "func compute()->i32 { return 42; }; const answer:i32 = compute();",
        "LYC306",
    ),
    "mutable-source": ("var source:i32; const answer:i32 = source;", "LYC306"),
    "self-cycle": ("const answer:i32 = answer;", "LYC306"),
    "mutual-cycle": ("const first:i32 = second; const second:i32 = first;", "LYC306"),
}


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: scalar_rejections.py COMPILER [ARG ...]")
    failures = []
    with tempfile.TemporaryDirectory(prefix="lyric-constant-refusals-") as directory:
        for name, (source, code) in CASES.items():
            path = pathlib.Path(directory) / (name + ".ly")
            path.write_text(source + "\n", encoding="utf-8")
            result = subprocess.run(
                [*compiler, "--check-library", str(path)],
                capture_output=True, text=True, timeout=30,
            )
            pattern = (
                re.escape('"' + str(path) + '"')
                + rf":[1-9]\d*:[1-9]\d*: error {code}: [^\n]+ \(byte \d+\)\n"
            )
            passed = (
                result.returncode == 1
                and result.stdout == ""
                and re.fullmatch(pattern, result.stderr) is not None
                and "Unsupported semantic construct: Constant" not in result.stderr
            )
            if name in {"record-omitted-default", "nested-record-omitted-default"}:
                passed = passed and "Static record initializers require every field explicitly." in result.stderr
            if name.startswith("static-"):
                passed = passed and "This static initializer type is not implemented." in result.stderr
            print(("PASS " if passed else "FAIL ") + name)
            if not passed:
                failures.append(
                    f"{name}: exit={result.returncode}, "
                    f"stdout={result.stdout!r}, stderr={result.stderr!r}"
                )
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"{len(CASES)}/{len(CASES)} passed")


if __name__ == "__main__":
    main()
