#!/usr/bin/env python3
"""Retained compile-only contract: generators are not ordinary callable values."""

import pathlib
import re
import subprocess
import sys
import tempfile


MESSAGE = b"Generators may only be consumed directly by a for loop."
CASES = (
    ("explicit", "produce<u32>(1u32)"),
    ("inferred", "produce(1u32)"),
    # Refuse the call form before inferring types or checking its argument.
    ("before-argument-checking", "produce(unknownArgument)"),
)


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: call_admission.py COMPILER [COMPILER_ARG ...]")
    compiler = sys.argv[1:]
    passed = 0
    with tempfile.TemporaryDirectory(prefix="lyric-generator-calls-") as directory:
        for name, call in CASES:
            source = pathlib.Path(directory) / (name + ".ly")
            source.write_text(
                "func produce<T>(value: T) -> gen T { yield value }\n"
                f"func main() {{ {call} }}\n",
                encoding="utf-8",
            )
            try:
                result = subprocess.run(
                    compiler + ["--emit-c", str(source)],
                    capture_output=True,
                    timeout=30,
                    check=False,
                )
                assert result.returncode == 1, (result.returncode, result.stderr)
                assert result.stdout == b"", result.stdout
                diagnostic = re.search(
                    rb":2:\d+: error LYC306: " + re.escape(MESSAGE) + rb" \(byte \d+\)\r?\n?$",
                    result.stderr,
                )
                assert diagnostic is not None, result.stderr
                passed += 1
                print("PASS", name)
            except (AssertionError, subprocess.TimeoutExpired) as error:
                print("FAIL", name, str(error))
    print(f"{passed}/{len(CASES)} generator call-admission cases passed")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
