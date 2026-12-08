#!/usr/bin/env python3
"""Compile and run the rescue example against an explicitly supplied bootstrap.

This checks exact output in four layouts at two optimization levels, plus one
unsafe run. It does not rebuild the compiler or prove general memory safety.
"""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

EXPECTED = (
    "Aurora: rescued 8; fuel=12\n"
    "Kepler: distant mission refused; state unchanged\n"
    "Kepler: rescued 5; fuel=6\n"
    "Fleet: 13 people safe\n"
)


def run(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=90)
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed ({result.returncode}): {command!r}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path, help="Existing Lyric.dll")
    parser.add_argument("--dotnet", default="dotnet")
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    compiler = args.compiler.resolve(strict=True)
    source = Path(__file__).with_name("main.ly").resolve(strict=True)
    identities = {
        path: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (compiler, source)
    }

    layouts = [
        ("aos", []),
        ("soa", ["--soa"]),
        ("debug", ["--debug"]),
        ("soa-debug", ["--soa", "--debug"]),
    ]
    cases = [
        (name, flags, optimization)
        for name, flags in layouts
        for optimization in ("-O0", "-O2")
    ]
    # Unsafe erases assertions. Matching output checks that mission work was not
    # accidentally hidden inside assert expressions. It is not an invalid-input test.
    cases.append(("unsafe", ["--unsafe"], "-O2"))

    with tempfile.TemporaryDirectory(prefix="lyric-rescue-") as directory:
        work = Path(directory)
        for name, flags, optimization in cases:
            label = name + optimization
            emitted = run([
                args.dotnet, str(compiler), "--emit-c", *flags,
                optimization, str(source),
            ])
            c_file = work / (label + ".c")
            executable = work / label
            c_file.write_text(emitted.stdout)
            run([
                args.cc, "-std=c11", optimization,
                "-Wall", "-Wextra", "-Werror",
                "-Wno-unused-function", "-Wno-unused-parameter",
                "-Wno-unused-variable", "-Wno-unused-but-set-variable",
                "-Wno-unused-label", "-Wno-unused-value",
                "-Wno-parentheses-equality",
                str(c_file), "-o", str(executable), "-lm",
            ])
            result = run([str(executable)])
            if result.stdout != EXPECTED or result.stderr != "":
                raise RuntimeError(
                    f"{label}: unexpected report\n"
                    f"stdout: {result.stdout!r}\nstderr: {result.stderr!r}"
                )
            print(f"{label}: PASS", flush=True)

    for path, expected_hash in identities.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash:
            raise RuntimeError(f"Input changed while testing: {path}")
    print("9/9 passed; source and compiler unchanged")


if __name__ == "__main__":
    main()
