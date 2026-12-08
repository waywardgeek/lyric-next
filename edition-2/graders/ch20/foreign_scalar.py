#!/usr/bin/env python3
"""Retained scalar foreign-call execution against an independently supplied compiler.

Usage: foreign_scalar.py COMPILER [COMPILER-ARG ...]
Requires local cc. Compile succeeds silently and must not execute the program;
separate execution requires exit zero, exact stdout, and empty stderr.
"""

import pathlib
import subprocess
import sys
import tempfile


def run(command, cwd):
    return subprocess.run(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        check=False,
    )


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: foreign_scalar.py COMPILER [COMPILER-ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric foreign scalar ") as temporary:
        root = pathlib.Path(temporary)
        source = root / "main.ly"
        native = root / "answer.c"
        output = root / "program"
        # Unsigned values exceed the corresponding signed range; negative
        # signed values detect accidental unsigned widening at the boundary.
        scalar_cases = [
            ("i8", "int8_t", "-117"),
            ("u8", "uint8_t", "241"),
            ("i16", "int16_t", "-30001"),
            ("u16", "uint16_t", "60001"),
            ("i32", "int32_t", "-2000000001"),
            ("u32", "uint32_t", "4000000001"),
            ("i64", "int64_t", "-9000000000000000001"),
            ("u64", "uint64_t", "18000000000000000001"),
        ]
        declarations = ['extern "C" func native_order(a: i32, b: i32) -> i32']
        checks = ['    assert(native_order(19, 23) == 167)']
        c_definitions = [
            '#include <stdint.h>',
            '#include <limits.h>',
            '_Static_assert(CHAR_BIT == 8, "eight-bit bytes required");',
            'int32_t native_order(int32_t a, int32_t b) { return a * 10 - b; }',
        ]
        for lyric_type, c_type, value in scalar_cases:
            name = f"native_echo_{lyric_type}"
            declarations.append(
                f'extern "C" func {name}(value: {lyric_type}) -> {lyric_type}'
            )
            checks.append(f'    let value_{lyric_type}: {lyric_type} = {value}')
            checks.append(f'    assert({name}(value_{lyric_type}) == value_{lyric_type})')
            c_definitions.append(f'{c_type} {name}({c_type} value) {{ return value; }}')
        source.write_text(
            "\n".join(declarations) + "\nfunc check_scalars();\nffi func check_scalars() {\n" +
            "\n".join(checks) + '\n}\n' +
            'func main() { check_scalars(); println("foreign scalar") }\n',
            encoding="utf-8",
        )
        native.write_text("\n".join(c_definitions) + "\n", encoding="utf-8")
        result = run(
            compiler + [str(source), "--c-source", str(native), "-o", str(output)],
            root,
        )
        assert (result.returncode, result.stdout, result.stderr) == (0, b"", b""), (
            f"foreign compilation failed: {result.returncode}, "
            f"{result.stdout!r}, {result.stderr!r}"
        )
        execution = run([str(output)], root)
        assert (execution.returncode, execution.stdout, execution.stderr) == (
            0, b"foreign scalar\n", b""
        ), f"foreign execution mismatch: {execution}"
    print("PASS: eight scalar widths and argument order through trusted wrapper; 1 execution")


if __name__ == "__main__":
    main()
