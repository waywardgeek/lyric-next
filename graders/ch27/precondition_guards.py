#!/usr/bin/env python3
"""Inspect count-overflow, Result.Err, and array-growth precondition guards.

Usage: python3 graders/ch27/precondition_guards.py DOTNET ABSOLUTE_LYRIC_DLL
Requires no native execution: invalid unsafe preconditions must not be run.
Safe Err failure behavior is exercised by graders/ch19/error_construction.py.
Temporary sources are removed on success or failure.
"""
from pathlib import Path
import subprocess
import sys
import tempfile


SOURCE = '''value class Box {
    n:u32
    func Box(self) { self.n=7 }
}
func runtime_ok() -> Status { return Status.ok() }
func main() {
    let box=Box()
    var boxes:[Box]=[]
    boxes.resize(1)
    let _ = Result<i32>.Err(runtime_ok())
}
'''


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit(__doc__)
    checks = 0
    with tempfile.TemporaryDirectory(prefix="lyric-precondition-guards-") as directory:
        source = Path(directory) / "main.ly"
        source.write_text(SOURCE)
        for layout in [[], ["--soa"]]:
            for unsafe in [False, True]:
                options = ["--unsafe"] if unsafe else []
                result = subprocess.run(
                    compiler + ["--emit-c"] + options + layout + [str(source)],
                    capture_output=True,
                    timeout=60,
                )
                assert result.returncode == 0 and not result.stderr, result.stderr
                # Inspect emitted branches before a native optimizer can erase
                # unreachable code. Never execute this invalid Err construction.
                for diagnostic in [
                    b"LYR012: object reference count overflow",
                    b"LYR015: Result.Err requires a non-OK status",
                    b"LYR011: array element has no default value",
                ]:
                    assert (diagnostic in result.stdout) == (not unsafe), (unsafe, diagnostic)
                    checks += 1
    print(f"precondition guards: {checks}/{checks} passed")


if __name__ == "__main__":
    main()
