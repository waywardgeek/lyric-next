#!/usr/bin/env python3
"""Retained unsafe float conversion checks: unsafe.py COMPILER [ARG ...].

Valid inputs execute at C -O0/-O2 in all four layouts. Invalid unsafe inputs
are emission-only: C gives no portable result, so executing them proves nothing.
CC defaults to cc. Each subprocess has a 30-second timeout.
"""
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


VALID = '''
var calls: i32;
func value() -> f64 {
    calls += 1;
    return -128.75;
}
func narrow(x: f64) -> i8 { return x as i8; }
func unsigned(x: f64) -> u64 { return x as u64; }
func wide(x: f32) -> i64 { return x as i64; }
func main() {
    if !(narrow(value()) == -128i8) { println("mismatch"); }
    if !(calls == 1) { println("mismatch"); }
    if !(narrow(127.75) == 127i8) { println("mismatch"); }
    if !(unsigned(-0.75) == 0u64) { println("mismatch"); }
    if !(unsigned(18446744073709549568.0) == 18446744073709549568u64) { println("mismatch"); }
    if !(wide(-9223372036854775808.0f32) == -9223372036854775808i64) { println("mismatch"); }
    if !(wide(42.75f32) == 42i64) { println("mismatch"); }
    println("valid unsafe conversions");
}
'''

# Every value is invalid after truncation. Safe mode must reject the direct
# constant expression; unsafe emission must not reintroduce conversion guards.
INVALID = {
    "range": "128.0 as i8",
    "negative-unsigned": "(-1.0) as u64",
    "infinity": "(1.0 / 0.0) as i32",
    "nan": "(0.0 / 0.0) as i32",
}


def run(command):
    return subprocess.run(command, capture_output=True, timeout=30)


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit(__doc__)
    cc = shlex.split(os.environ.get("CC", "cc"))
    checks = 0
    with tempfile.TemporaryDirectory(prefix="lyric-unsafe-floats-") as temporary:
        root = Path(temporary)
        source = root / "valid.ly"
        source.write_text(VALID)
        for layout in ([], ["--soa"], ["--debug"], ["--soa", "--debug"]):
            safe = run(compiler + ["--emit-c", *layout, str(source)])
            assert safe.returncode == 0 and not safe.stderr, safe.stderr
            assert b"trunc((double)" in safe.stdout
            assert b"        ly_conversion(" in safe.stdout
            unsafe = run(compiler + ["--emit-c", "--unsafe", *layout, str(source)])
            assert unsafe.returncode == 0 and not unsafe.stderr, unsafe.stderr
            assert b"trunc((double)" not in unsafe.stdout
            assert b"        ly_conversion(" not in unsafe.stdout
            # Unsupported floating targets remain compile-time errors even when
            # user-bug checks are omitted; unsafe is not fast-math permission.
            assert b"__FAST_MATH__" in unsafe.stdout
            checks += 1
            c_source = root / "valid.c"
            c_source.write_bytes(unsafe.stdout)
            for optimization in ("-O0", "-O2"):
                binary = root / "valid"
                built = run(cc + ["-std=c11", optimization, str(c_source), "-lm", "-o", str(binary)])
                assert built.returncode == 0, built.stderr
                executed = run([str(binary)])
                assert (executed.returncode, executed.stdout, executed.stderr) == (
                    0, b"valid unsafe conversions\n", b""
                ), executed
                checks += 1
            print(f"PASS valid execution and guard omission: {layout or ['default']}")
        for name, expression in INVALID.items():
            source = root / f"{name}.ly"
            source.write_text(f"func main() {{ let value = {expression}; }}\n")
            safe = run(compiler + ["--emit-c", str(source)])
            assert safe.returncode == 1 and not safe.stdout, (name, safe.returncode, safe.stderr)
            assert b"error LYC318:" in safe.stderr, safe.stderr
            assert f'"{source}":1:'.encode() in safe.stderr, safe.stderr
            unsafe = run(compiler + ["--emit-c", "--unsafe", str(source)])
            assert unsafe.returncode == 0 and not unsafe.stderr and unsafe.stdout, (name, unsafe.returncode, unsafe.stderr)
            assert b"trunc((double)" not in unsafe.stdout
            assert b"        ly_conversion(" not in unsafe.stdout
            # Deliberately do not compile or execute undefined conversions.
            checks += 1
            print(f"PASS safe rejection / unsafe emission only: {name}")
    print(f"{checks}/{checks} unsafe float checks passed")


if __name__ == "__main__":
    main()
