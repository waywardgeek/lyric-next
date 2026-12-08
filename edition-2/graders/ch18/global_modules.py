#!/usr/bin/env python3
"""Retained global binding identity and package privacy checks.

Usage: python3 graders/ch18/global_modules.py DOTNET Lyric.dll
Uses the supplied compiler, system cc, and disposable files only.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def run(command):
    return subprocess.run(command, capture_output=True, timeout=60)


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("supply compiler command")
    with tempfile.TemporaryDirectory(prefix="lyric-global-modules-") as directory:
        root = Path(directory)
        (root / "shared").mkdir()
        shared = root / "shared" / "state.ly"
        shared.write_text(
            "package state\npub var total:i32\n"
            "pub func add() { total += 3i32 }\n", encoding="utf-8")
        source = root / "main.ly"
        source.write_text(
            'import "shared"\nalias state as s\nfunc main() {\n'
            ' if s.total == 0i32 { print("zero\\n") }\n'
            ' s.add()\n s.total += 4i32\n'
            ' if s.total == 7i32 { print("seven\\n") }\n}\n', encoding="utf-8")
        emitted = run(compiler + ["--emit-c", str(source)])
        assert emitted.returncode == 0 and emitted.stderr == b"", emitted.stderr
        c_source = root / "program.c"
        c_source.write_bytes(emitted.stdout)
        # Both functions must observe the same canonical storage, not local copies.
        for optimization in ("-O0", "-O2"):
            executable = root / "program"
            built = run(["cc", optimization, str(c_source), "-o", str(executable)])
            assert built.returncode == 0, built.stderr
            result = run([str(executable)])
            assert (result.returncode, result.stdout, result.stderr) == (
                0, b"zero\nseven\n", b""), result
        # Loading a module and aliasing its package must not authorize private data.
        shared.write_text(shared.read_text(encoding="utf-8").replace("pub var", "var"),
                          encoding="utf-8")
        rejected = run(compiler + ["--check", str(source)])
        expected = (f'"{source}":4:7: error LYC301: Unknown global \'total\'. '
                    '(byte 53)\n').encode("utf-8")
        assert (rejected.returncode, rejected.stdout, rejected.stderr) == (
            1, b"", expected), rejected
        # Qualification and a helper call must preserve the global's storage identity.
        shared.write_text(
            "package shared\npub var values:[i32]\n"
            "pub func replace() { values=[9] }\n", encoding="utf-8")
        for stale in (False, True):
            operations = ("s.replace(); value=7" if stale
                          else "value=7; s.replace()")
            source.write_text(
                'import "shared"\nalias shared as s\n'
                'func main() {}\n'
                'func probe() { s.values=[1]; let value=ref s.values[0]; '
                + operations + ' }\n', encoding="utf-8")
            checked = run(compiler + ["--check", str(source)])
            if stale:
                diagnostic = (
                    rb'"[^"\n]+":\d+:\d+: error LYC326: '
                    rb'Borrowed storage may have been invalidated\. \(byte \d+\)\n')
                assert checked.returncode == 1 and checked.stdout == b"", checked
                assert re.fullmatch(diagnostic, checked.stderr), checked.stderr
            else:
                assert (checked.returncode, checked.stdout, checked.stderr) == (
                    0, b"", b""), checked
    print("global modules: 2 emitted-C executions, 1 exact privacy rejection, "
          "and 2 qualified lifetime checks PASS")


if __name__ == "__main__":
    main()
