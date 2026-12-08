#!/usr/bin/env python3
"""Retained target checks. Usage: target.py COMPILER [ARG ...]. CC defaults to cc.

Normal builds must execute with exact stdout and empty stderr. Forbidden compiler
modes must fail compilation with Lyric's target diagnostic, not an arbitrary error.
This checks the host toolchain, not every target or mutable floating environment.
"""
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


def run(command):
    return subprocess.run(command, capture_output=True, timeout=30)


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit(__doc__)
    cc = shlex.split(os.environ.get("CC", "cc"))
    with tempfile.TemporaryDirectory(prefix="lyric-float-target-") as temporary:
        root = Path(temporary)
        source = root / "target.ly"
        source.write_text('func main() { let x = 1.5f32; if x == 1.5f32 { println("target"); } }\n')
        emitted = run(compiler + ["--emit-c", str(source)])
        assert emitted.returncode == 0 and not emitted.stderr and emitted.stdout, emitted
        c_source = root / "target.c"
        c_source.write_bytes(emitted.stdout)
        for optimization in ("-O0", "-O2"):
            binary = root / "target"
            built = run(cc + ["-std=c11", optimization, str(c_source), "-lm", "-o", str(binary)])
            assert built.returncode == 0, built.stderr
            executed = run([str(binary)])
            assert (executed.returncode, executed.stdout, executed.stderr) == (0, b"target\n", b""), executed
            print(f"PASS normal {optimization}")
        diagnostic = b"Lyric requires IEEE floating behavior; fast-math and finite-math-only are unsupported"
        for flag in ("-ffast-math", "-ffinite-math-only"):
            built = run(cc + ["-std=c11", flag, "-c", str(c_source), "-o", str(root / "forbidden.o")])
            assert built.returncode > 0 and diagnostic in built.stderr, built
            print(f"PASS rejected {flag}")
    print("4/4 target checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
