#!/usr/bin/env python3
"""Retained production-SoA Status size check against actual emitted C.

Usage: status_layout.py DOTNET Lyric.dll. Requires cc. The probe locates the
ordinary ok function via emitted source-frame metadata, then adds a C11
static assertion about its actual return type. It does not replace any body.
"""
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def checked(command):
    result = subprocess.run(command, capture_output=True, timeout=120)
    if result.returncode != 0 or result.stderr:
        raise AssertionError((command, result.returncode, result.stdout, result.stderr))
    return result.stdout


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: status_layout.py DOTNET Lyric.dll")
    compiler = [str(Path(arg).resolve()) for arg in sys.argv[1:]]
    with tempfile.TemporaryDirectory(prefix="lyric-status-layout-") as directory:
        root = Path(directory)
        source = root / "main.ly"
        source.write_text("func main() { let status = Status.ok(); assert((const ref status).is_ok()) }\n")
        code = checked(compiler + ["--emit-c", "--soa", str(source)]).decode()
        # The emitter's frame metadata is an existing source identity, not a
        # guessed generated symbol number. Refuse ambiguity or missing metadata.
        functions = re.findall(
            r'static (ly_struct\d+) ly_s\d+\(void\)\n\{\n'
            r'    /\* Body emitted from validated structured IR\. \*/\n'
            r'    ly_frame ly_activation = \{"\\"ok\\""', code)
        if len(functions) != 1:
            raise AssertionError(("expected one ok definition", functions))
        code += '\n_Static_assert(sizeof(' + functions[0] + ') == 4, "Status must be four bytes in production SoA");\n'
        emitted = root / "program.c"
        emitted.write_text(code)
        for optimization in ("-O0", "-O2"):
            executable = root / ("program" + optimization)
            checked(["cc", "-std=c11", optimization, str(emitted), "-o", str(executable)])
            if checked([str(executable)]) != b"":
                raise AssertionError("unexpected program output")
    print("PASS production-SoA Status sizeof=4 at C -O0/-O2")


if __name__ == "__main__":
    main()
