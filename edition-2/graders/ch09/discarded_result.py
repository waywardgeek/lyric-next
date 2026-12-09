#!/usr/bin/env python3
"""Retained unit-region regression; compiler command follows script directly.

Unterminated branch expressions must execute even when their results are discarded.
Semicolon-terminated calls take a different path and did not expose the old defect. Check native O0/O2;
exit zero, exact stdout and empty stderr are required, not merely compilation.
"""
import pathlib
import subprocess
import sys
import tempfile

SOURCE = '''func number() -> i32 { println("called"); return 7i32; }
func main() {
    if true { number() }
    if false { number() } else { number() }
    println("after");
}
'''


def main():
    command = sys.argv[1:]
    if not command:
        raise SystemExit("usage: discarded_result.py COMPILER [ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric discard ") as directory:
        root = pathlib.Path(directory)
        source = root / "main.ly"
        source.write_text(SOURCE)
        result = subprocess.run([*command, "--emit-c", str(source)],
                                capture_output=True, text=True, timeout=120)
        if result.returncode != 0 or result.stderr:
            raise AssertionError(f"emission exit={result.returncode}: {result.stderr}")
        emitted = root / "main.c"
        emitted.write_text(result.stdout)
        for mode in ("-O0", "-O2"):
            binary = root / "program"
            build = subprocess.run(["cc", "-std=c11", mode, str(emitted),
                                    "-lm", "-o", str(binary)],
                                   capture_output=True, text=True, timeout=120)
            if build.returncode or build.stdout or build.stderr:
                raise AssertionError(f"native build: {build}")
            run = subprocess.run([str(binary)], capture_output=True,
                                 text=True, timeout=30)
            if run.returncode or run.stderr or run.stdout != "called\ncalled\nafter\n":
                raise AssertionError(f"native execution: {run}")
            print(f"PASS discarded result {mode}")


if __name__ == "__main__":
    main()
