#!/usr/bin/env python3
"""Retained ownership-boundary checks, aligned with Chapter 25 transfers.

Invoke with DOTNET COMPILER_DLL. Positive cases require exit 0 and empty streams;
negative cases require exit 1, empty stdout, and the located ownership diagnostic.
Compilation only: no fixture is executed by this grader.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

CASES = {
    # Chapter 25 consumes whole local owners; borrowed/projection cases still copy.
    "return-local": (True, "func f()->[u8] { let bytes=[1u8]; return bytes }"),
    "return-parameter": (False, "func f(bytes:[u8])->[u8] { return bytes }"),
    "return-field": (False, "struct Box { bytes:[u8] }; func f(box:Box)->[u8] { return box.bytes }"),
    "global-named": (True, "var saved:[u8]; func f() { let bytes=[1u8]; saved=bytes }"),
    "return-copy": (True, "func f(bytes:[u8])->[u8] { return copy bytes }"),
    "return-fresh": (True, "func f()->[u8] { return [1u8] }"),
    "global-copy": (True, "var saved:[u8]; func f() { let bytes=[1u8]; saved=copy bytes }"),
    "global-fresh": (True, "var saved:[u8]; func f() { saved=[1u8] }"),
    # Aggregate shape does not change the explicit owned-boundary contract.
    "return-struct": (False, "struct Box { bytes:[u8] }; func f(box:Box)->Box { return box }"),
    "return-struct-copy": (True, "struct Box { bytes:[u8] }; func f(box:Box)->Box { return copy box }"),
    "return-tuple": (False, "func f(pair:([u8],i32))->([u8],i32) { return pair }"),
    "return-tuple-copy": (True, "func f(pair:([u8],i32))->([u8],i32) { return copy pair }"),
    "global-struct": (False, "struct Box { bytes:[u8] }; var saved:Box; func f(box:Box) { saved=box }"),
    "global-struct-copy": (True, "struct Box { bytes:[u8] }; var saved:Box; func f(box:Box) { saved=copy box }"),
    "global-tuple": (False, "var saved:([u8],i32); func f(pair:([u8],i32)) { saved=pair }"),
    "global-tuple-copy": (True, "var saved:([u8],i32); func f(pair:([u8],i32)) { saved=copy pair }"),
    # Qualification must resolve the same owned global, not bypass admission.
    "global-qualified": (False, "package state; var saved:[u8]; func f(bytes:[u8]) { state.saved=bytes }"),
    "global-qualified-copy": (True, "package state; var saved:[u8]; func f(bytes:[u8]) { state.saved=copy bytes }"),
}


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: owned_boundaries.py DOTNET COMPILER_DLL")
    with tempfile.TemporaryDirectory(prefix="lyric-owned-boundaries-") as directory:
        for name, (accepted, text) in CASES.items():
            source = pathlib.Path(directory) / (name + ".ly")
            source.write_text(text + "\n", encoding="utf-8")
            result = subprocess.run(
                [*compiler, "--check-library", str(source)],
                capture_output=True, text=True, timeout=30,
            )
            if accepted:
                valid = result.returncode == 0 and not result.stdout and not result.stderr
            else:
                diagnostic = (
                    re.escape('"' + str(source) + '"')
                    + r":\d+:\d+: error LYC306: "
                    + re.escape("Existing aggregate storage requires explicit 'copy'.")
                )
                valid = (
                    result.returncode == 1
                    and not result.stdout
                    and re.search(diagnostic, result.stderr) is not None
                )
            if not valid:
                raise AssertionError(
                    f"{name}: accepted={accepted}, exit={result.returncode}\n"
                    f"stdout={result.stdout!r}\nstderr={result.stderr!r}"
                )
            print("PASS " + name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
