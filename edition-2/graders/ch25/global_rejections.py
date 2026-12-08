#!/usr/bin/env python3
"""Retained: global ownership transfer forbids reuse and stealing borrows.

Run with DOTNET COMPILER_DLL. Every case must exit 1, print no stdout,
and report the specified located diagnostic. A crash is never a refusal pass.
"""
import pathlib
import subprocess
import sys
import tempfile

CASES = [
    ("read-after-transfer", """
var saved: [u8]
func probe() -> u64 {
    let path = [1u8]
    saved = path
    return len(path)
}
""", "LYC307", "transferred"),
    ("borrowed-call-after-transfer", """
var saved:[u8]
func inspect(bytes:[u8]) { assert(len(bytes) == 1) }
func probe() { let path = [1u8]; saved = path; inspect(path) }
""", "LYC307", "Aggregate owner was transferred and must be reinitialized before use."),
    ("writable-reference-after-transfer", """
var saved:[u8]
func probe() { let path = [1u8]; saved = path; let alias = ref path; alias[0] = 2 }
""", "LYC307", "Aggregate owner was transferred and must be reinitialized before use."),
    ("readonly-reference-after-transfer", """
var saved:[u8]
func probe() { let path = [1u8]; saved = path; let alias = const ref path; let size = len(alias) }
""", "LYC307", "Aggregate owner was transferred and must be reinitialized before use."),
    ("scalar-index-after-transfer", """
var saved:[u8]
func probe() { let path = [1u8]; saved = path; let first = path[0] }
""", "LYC307", "Aggregate owner was transferred and must be reinitialized before use."),
    ("second-transfer", """
var saved:[u8]
func probe() { let path = [1u8]; saved = path; saved = path }
""", "LYC307", "Aggregate owner was transferred and must be reinitialized before use."),
    ("element-write-after-transfer", """
var saved: [u8]
func probe() {
    let path = [1u8]
    saved = path
    path[0] = 2u8
}
""", "LYC307", "transferred"),
    ("alias-after-transfer", """
var saved: [u8]
func probe() -> u64 {
    let path = [1u8]
    let alias = path
    saved = path
    return len(alias)
}
""", "LYC326", ""),
    ("one-branch-consumes", """
var saved: [u8]
func probe(take: bool) -> u64 {
    let path = [1u8]
    if take { saved = path }
    return len(path)
}
""", "LYC307", "transferred"),
    ("loop-backedge-consumes", """
var saved: [u8]
func probe(again: bool) {
    let path = [1u8]
    while again { saved = path }
}
""", "LYC307", "transferred"),
    ("loop-exit-may-be-consumed", """
var saved: [u8]
func probe(again: bool) -> u64 {
    let path = [1u8]
    while again { saved = path; break }
    return len(path)
}
""", "LYC307", "transferred"),
    ("borrowed-parameter", """
var saved: [u8]
func probe(path: [u8]) { saved = path }
""", "LYC306", "Existing aggregate storage requires explicit 'copy'."),
    ("borrowed-alias", """
var saved: [u8]
func probe() {
    let path = [1u8]
    let alias = path
    saved = alias
}
""", "LYC306", "Existing aggregate storage requires explicit 'copy'."),
    ("old-alias-not-revived", """
var saved:[u8]
func probe()->u64 {
    let path = [1u8]
    let alias = path
    saved = path
    path = [2u8]
    return len(alias)
}
""", "LYC326", ""),
    ("copy-cannot-reinitialize-consumed-source", """
var saved:[u8]
func probe() {
    let path = [1u8]
    saved = path
    path = copy path
}
""", "LYC307", "transferred"),
    ("continue-before-reinitialization", """
var saved:[u8]
func probe(again:bool) {
    let path = [1u8]
    while again { saved = path; continue }
}
""", "LYC307", "transferred"),

]


def main():
    command = sys.argv[1:]
    if not command:
        raise SystemExit("usage: global_rejections.py DOTNET COMPILER_DLL")
    failures = []
    with tempfile.TemporaryDirectory(prefix="lyric-ch25-global-refusal-") as temporary:
        for name, source, code, message in CASES:
            path = pathlib.Path(temporary) / (name + ".ly")
            path.write_text(source)
            result = subprocess.run(command + ["--check-library", str(path)],
                                    capture_output=True, text=True)
            located = str(path) + '\":'
            if (result.returncode != 1 or result.stdout or code not in result.stderr
                    or message not in result.stderr or located not in result.stderr):
                failures.append((name, result.returncode, result.stdout, result.stderr))
    for failure in failures:
        print(failure)
    print(f"{len(CASES) - len(failures)} / {len(CASES)} global-transfer refusals passed")
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
