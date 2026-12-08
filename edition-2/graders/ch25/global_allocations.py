#!/usr/bin/env python3
"""Retained differential allocation check for whole-global ownership transfer.

Observe generated-TU allocator calls, not process memory or a speed guarantee.
Global values are explicitly cleared because Lyric has no global shutdown sweep.
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "global_transfer_allocation_observer", ROOT / "graders/ch23/static_storage.py")
OBSERVER = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(OBSERVER)

CASES = {
    "fresh": "saved = [7u8]",
    "named": "let path = [7u8]; saved = path",
    "grouped": "let path = [7u8]; saved = (path)",
    "copy": "let path = [7u8]; saved = copy path; assert(path[0] == 7)",
    "replacement": "saved = [3u8]; let path = [7u8]; saved = path",
}


def main() -> int:
    options = [arg for arg in sys.argv[1:] if arg in ("--soa", "--debug")]
    compiler = [arg for arg in sys.argv[1:] if arg not in options]
    if not compiler:
        raise SystemExit("usage: global_allocations.py COMPILER [ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric-global-transfer-") as temporary:
        work = pathlib.Path(temporary)
        for optimization in ("-O0", "-O2"):
            results = {}
            for name, statements in CASES.items():
                source = ("var saved:[u8]\nfunc main() {\n" + statements
                          + "\nassert(saved[0] == 7)\nsaved = []\n}\n")
                lyric = work / (name + ".ly")
                lyric.write_text(source, encoding="utf-8")
                emitted = OBSERVER.checked([
                    *compiler, "--emit-c", *options, str(lyric)])
                if emitted.stderr:
                    raise AssertionError(emitted.stderr)
                c_file = work / (name + ".c")
                c_file.write_bytes(
                    OBSERVER.HEADER.encode() + emitted.stdout
                    + OBSERVER.TRAILER.encode())
                executable = work / (name + optimization)
                OBSERVER.checked([
                    "cc", "-std=c11", optimization, str(c_file),
                    "-lm", "-o", str(executable)])
                result = OBSERVER.checked([str(executable)])
                fields = result.stderr.decode().strip().split()
                if (result.stdout or len(fields) != 2
                        or not all(item.isdecimal() for item in fields)):
                    raise AssertionError((result.stdout, result.stderr))
                results[name] = tuple(map(int, fields))
            assert results["fresh"] == (1, 1), results
            assert results["named"] == results["fresh"], results
            assert results["grouped"] == results["fresh"], results
            assert results["copy"] == (2, 2), results
            assert results["replacement"] == (2, 2), results
            print(f"PASS {optimization}: {results}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
