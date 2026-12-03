#!/usr/bin/env python3
"""Retained generated-C byte-width enforcement; COMPILER [ARG ...].

Requires cc with include_next support (the current GCC/Clang toolchain).
The controlled limits.h override tests the guard, not a real 16-bit-byte host.
"""
import pathlib
import subprocess
import sys
import tempfile


def run(command):
    return subprocess.run(command, capture_output=True, timeout=60)


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: byte_width.py COMPILER [ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric-byte-width-") as temporary:
        root = pathlib.Path(temporary)
        source = root / "main.ly"
        source.write_text("func main() {}\n", encoding="utf-8")
        emitted = run([*compiler, "--emit-c", str(source)])
        assert emitted.returncode == 0 and not emitted.stderr, emitted
        generated = root / "program.c"
        generated.write_bytes(emitted.stdout)
        control = run(["cc", "-std=c11", "-c", str(generated), "-o", str(root / "normal.o")])
        assert control.returncode == 0 and not control.stdout and not control.stderr, control
        headers = root / "controlled-headers"
        headers.mkdir()
        (headers / "limits.h").write_text(
            '#include_next <limits.h>\n#undef CHAR_BIT\n#define CHAR_BIT 16\n',
            encoding="utf-8",
        )
        rejection = run([
            "cc", "-std=c11", "-I", str(headers), "-c", str(generated),
            "-o", str(root / "rejected.o"),
        ])
        diagnostic = b"Lyric requires eight-bit bytes"
        assert rejection.returncode != 0 and not rejection.stdout and diagnostic in rejection.stderr, (
            f"expected byte-width rejection, got {rejection.returncode}: {rejection.stderr!r}"
        )
    print("PASS byte width: native control and controlled CHAR_BIT=16 rejection")


if __name__ == "__main__":
    main()
