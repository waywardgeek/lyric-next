#!/usr/bin/env python3
"""Run the public Sym contract in all supported object representations.

Usage: python3 graders/ch33/symbol_layouts.py DOTNET LYRIC_DLL
The shared execution harness still checks native O0/O2 and exact diagnostics.
Compiler switches belong after --emit-c, supplied via emission_options rather
than appended to the compiler command prefix.
"""
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
SUITE = runpy.run_path(str(HERE / "symbols.py"))
LAYOUTS = (
    ("default", []),
    ("debug", ["--debug"]),
    ("soa", ["--soa"]),
    ("soa-debug", ["--soa", "--debug"]),
)


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    for label, options in LAYOUTS:
        print(f"=== Sym representation: {label} ===", flush=True)
        result = SUITE["main"](
            SUITE["CASES"],
            SUITE["NEGATIVE_CASES"],
            emission_options=options,
        )
        if result != 0:
            return result
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
