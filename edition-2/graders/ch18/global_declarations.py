#!/usr/bin/env python3
"""Retained global type-admission checks, independent of executable lowering.

Supply the compiler command after this script. Success requires exit zero and
empty streams. Rejection requires exit one, empty stdout, and the exact located
text diagnostic; no crash or arbitrary nonzero exit counts as a rejection.
"""
from pathlib import Path
import subprocess
import sys
import tempfile

CASES = [
    ("scalar", "var total:i32\n", None),
    ("array", "var values:[i32]\n", None),
    ("tuple", "var pair:(i32,bool)\n", None),
    ("union", "var choice:i32|bool\n", (1, 12, 11)),
    ('nullable', 'class Object {}\nvar value:Object?\n', None),
    ('empty-nondefaultable-elements', 'class Object {}\nvar value:[Object]\n', None),
    ('nonnullable', 'class Object {}\nvar value:Object\n', (2, 11, 26)),
    ('recursive-nonnullable', 'class Object {}\nstruct Holder { item:Object }\nvar value:Holder\n', (3, 11, 56)),
    ('enum-first-defaultable', 'enum Choice { First(value:i32), Later(value:i32|bool) }\nvar value:Choice\n', None),
    ('enum-first-nondefaultable', 'enum Choice { First(value:i32|bool), Later(value:i32) }\nvar value:Choice\n', (2, 11, 66)),
]


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: global_declarations.py COMPILER [ARG ...]")
    passed = 0
    with tempfile.TemporaryDirectory(prefix="lyric-global-types-") as directory:
        for identifier, source, location in CASES:
            path = Path(directory) / (identifier + ".ly")
            path.write_text(source, encoding="utf-8")
            result = subprocess.run(
                [*compiler, "--check-library", str(path)],
                capture_output=True, timeout=30)
            expected_error = b""
            expected_status = 0
            if location is not None:
                line, column, offset = location
                expected_status = 1
                expected_error = (
                    f'"{path}":{line}:{column}: error LYC304: '
                    "Global storage requires a type with an inert default value. "
                    f"(byte {offset})\n").encode("utf-8")
            if (result.returncode != expected_status
                    or result.stdout != b""
                    or result.stderr != expected_error):
                print(f"FAIL {identifier}: exit={result.returncode}, "
                      f"stdout={result.stdout!r}, stderr={result.stderr!r}")
                continue
            passed += 1
            print(f"PASS {identifier}")
    print(f"{passed}/{len(CASES)} global declaration cases passed")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
