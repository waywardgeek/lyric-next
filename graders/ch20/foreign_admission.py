#!/usr/bin/env python3
"""Independent, retained compile-only checks for the initial scalar C boundary.

Invocation: python3 foreign_admission.py COMPILER [ARG ...]
Each case requires exit 1, empty stdout, and the specified diagnostic code and
message fragment on stderr. A crash or an unrelated rejection is not a pass.
"""
import pathlib
import subprocess
import sys
import tempfile

CASES = [
    ("ordinary-missing-body", "func missing() -> i32;", "LYC342", "exactly one body"),
    ("untrusted-call", 'extern "C" func native_value() -> i32;\nfunc main() { let _ = native_value(); }', "LYC306", "trusted ffi function"),
    ("untrusted-separate-body", 'extern "C" func native_value() -> i32;\nffi func wrapper() -> i32;\nfunc wrapper() -> i32 { return native_value(); }', "LYC306", "trusted ffi function"),
    ("unsupported-abi", 'extern "Rust" func native_value() -> i32;', "LYC306", "Only the C foreign ABI"),
    ("foreign-body", 'extern "C" func native_value() -> i32 { return 1; }', "LYC306", "cannot have a Lyric implementation"),
    ("foreign-method", 'struct Holder { extern "C" func native_value() -> i32; }', "LYC306", "top-level"),
    ("foreign-unicode-name", 'extern "C" func café() -> i32;', "LYC306", "C identifier"),
    ("foreign-c-keyword", 'extern "C" func auto() -> i32;', "LYC306", "reserved"),
    ("foreign-c-reserved-name", 'extern "C" func _native_value() -> i32;', "LYC306", "reserved"),
    ("foreign-runtime-name", 'extern "C" func ly_native_value() -> i32;', "LYC306", "reserved"),
    ("foreign-nonbyte-array", 'extern "C" func native_value(value: [i32]) -> i32;', "LYC306", "fixed-width integer"),
    ("foreign-ref", 'extern "C" func native_value(value: ref i32) -> i32;', "LYC306", "fixed-width integer"),
    ("foreign-generic", 'extern "C" func native_value<T>(value: T) -> T;', "LYC306", "cannot be generic"),
    ("foreign-empty-struct", 'struct Empty {}\nextern "C" func native_value(value: Empty) -> i32;', "LYC306", "fixed-width integer"),
    ("foreign-bool-field", 'struct Record { value: bool; }\nextern "C" func native_value(value: Record) -> i32;', "LYC306", "fixed-width integer"),
    ("foreign-array-field", 'struct Record { value: [u8]; }\nextern "C" func native_value(value: Record) -> i32;', "LYC306", "fixed-width integer"),
    ("foreign-tuple-field", 'struct Record { value: (i32, i32); }\nextern "C" func native_value(value: Record) -> i32;', "LYC306", "fixed-width integer"),
    ("foreign-borrowed-field", 'struct Record { value: ref i32; }\nextern "C" func native_value(value: Record) -> i32;', "LYC306", "fixed-width integer"),
    ("foreign-nested-array-field", 'struct Inner { bytes: [u8]; }\nstruct Outer { inner: Inner; }\nextern "C" func native_value(value: Outer) -> i32;', "LYC306", "fixed-width integer"),
    ("trusted-missing-body", 'ffi func missing() -> i32;', "LYC342", "exactly one body"),
]


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: foreign_admission.py COMPILER [ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric-foreign-admission-") as directory:
        for name, source, code, message in CASES:
            path = pathlib.Path(directory) / (name + ".ly")
            path.write_text(source + "\n", encoding="utf-8")
            result = subprocess.run(
                [*compiler, "--check-library", str(path)],
                capture_output=True, text=True, timeout=30,
            )
            if result.returncode != 1 or result.stdout or code not in result.stderr or message not in result.stderr:
                raise AssertionError(
                    f"{name}: expected exit 1, empty stdout, {code}: {message}\n"
                    f"exit={result.returncode}\nstdout={result.stdout}\nstderr={result.stderr}"
                )
            print("PASS " + name)
    print(f"PASS foreign admission: {len(CASES)} specified rejections")


if __name__ == "__main__":
    main()
