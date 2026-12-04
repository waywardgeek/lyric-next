#!/usr/bin/env python3
"""Retained: compiler-selected formatting helpers must match their internal contract."""
from __future__ import annotations

import pathlib
import re
import shutil
import sys
import tempfile

from stdlib_io import require, run

CASES = {
    "format_signed": 'func sample() { let text = f"{1}"; }',
    "format_unsigned": 'func sample() { let text = f"{1u64}"; }',
    "format_bytes": 'func sample() { let text = to_string("bytes"); }',
    "format_bool": 'func sample() { let text = to_string(true); }',
    "join_fields": 'func sample() { let text = f"literal"; }',
}


def main() -> int:
    require(len(sys.argv) == 3, "usage: library_boundary.py DOTNET COMPILER.dll")
    dotnet = sys.argv[1]
    compiler = pathlib.Path(sys.argv[2]).resolve()
    with tempfile.TemporaryDirectory(prefix="lyric-format-library-") as temporary:
        root = pathlib.Path(temporary)
        installed = root / "installed"
        shutil.copytree(compiler.parent, installed)
        library = installed / "stdlib" / "format.ly"
        original = library.read_text()
        source = root / "case.ly"
        for helper, program in CASES.items():
            declaration = f"func {helper}("
            require(original.count(declaration) == 1, f"expected one {helper} declaration")
            renamed = original.replace(declaration, f"func unused_{helper}(", 1)
            for mode in ("missing", "incompatible"):
                replacement = renamed
                if mode == "incompatible":
                    replacement += f'\nfunc {helper}() -> [u8] {{ return "wrong contract"; }}\n'
                library.write_text(replacement)
                source.write_text(program + "\n")
                result = run([dotnet, str(installed / compiler.name),
                              "--check-library", str(source)], root)
                missing = ("String formatting requires the standard-library formatter."
                           if helper == "join_fields" else
                           "String formatting requires the standard-library formatter.")
                if helper in ("format_bytes", "format_bool"):
                    missing = "Standard library formatting implementation is unavailable."
                message = (missing if mode == "missing" else
                           f"Standard-library formatting helper '{helper}' has an incompatible signature.")
                diagnostic = re.fullmatch(
                    re.escape('"' + str(source) + '"') + r":1:[0-9]+: error LYC306: "
                    + re.escape(message) + r" \(byte [0-9]+\)\n",
                    result.stderr.decode("utf-8"))
                require(result.returncode == 1 and result.stdout == b"" and diagnostic,
                        f"{helper}/{mode}: expected located LYC306, got "
                        f"exit={result.returncode}, stdout={result.stdout!r}, stderr={result.stderr!r}")
                print(f"PASS {helper}/{mode}")
    print("10/10 formatting library-boundary cases passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
