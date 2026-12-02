#!/usr/bin/env python3
"""Retained CLI library-location checks. Usage: library_loading.py DOTNET Lyric.dll.

Copies the supplied compiler artifacts into a disposable deployment. Synthetic
library/program files are public fixtures, not an alternate compiler. Assertions
require exact exit/streams except syntax JSON, whose parsed root is inspected.
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: library_loading.py DOTNET Lyric.dll")
    dotnet = str(Path(sys.argv[1]).resolve())
    assembly = Path(sys.argv[2]).resolve()
    with tempfile.TemporaryDirectory(prefix="lyric-library-") as temporary:
        root = Path(temporary)
        deploy = root / "deploy"
        deploy.mkdir()
        for source in assembly.parent.iterdir():
            if source.is_file():
                shutil.copy2(source, deploy / source.name)
        program = root / "program"
        program.mkdir()
        elsewhere = root / "elsewhere"
        elsewhere.mkdir()
        source = program / "main.ly"
        source.write_text("func main() {}\n")
        command = [dotnet, str(deploy / assembly.name)]
        count = 0

        def check(label, arguments, code=0, output=b"", error=b""):
            nonlocal count
            result = subprocess.run(command + arguments, cwd=elsewhere,
                                    capture_output=True, timeout=60)
            assert (result.returncode, result.stdout, result.stderr) == (code, output, error), (
                label, result.returncode, result.stdout, result.stderr)
            count += 1
            print("PASS", label)

        check("missing adjacent library", ["--check", str(source)], 1,
              error=b"error LYC007: Standard library directory is missing beside the compiler.\n")
        result = subprocess.run(command + ["--inspect-syntax", str(source)], cwd=elsewhere,
                                capture_output=True, timeout=60)
        assert result.returncode == 0 and not result.stderr, (result.returncode, result.stdout, result.stderr)
        json.loads(result.stdout)
        count += 1
        print("PASS syntax independent of library")
        library = deploy / "stdlib"
        library.mkdir()
        (library / "core.ly").write_text("package std\n")
        check("adjacent library independent of cwd", ["--check", str(source)])
        helper = program / "helper"
        helper.mkdir()
        (helper / "value.ly").write_text("package helper\npub func value() -> i32 { return 7 }\n")
        source.write_text('import "helper"\nfunc main() { let value = helper.value() }\n')
        check("user import remains program-root relative", ["--check", str(source)])
        (library / "parts").mkdir()
        (library / "parts" / "part.ly").write_text("package std\nfunc hidden() {}\n")
        (library / "core.ly").write_text('package std\nimport "parts"\nimport "parts"\n')
        check("library imports use library root and deduplicate", ["--check", str(source)])
        (library / "core.ly").write_text(
            "package std\npub func library_value() -> i32 { return 7 }\n"
            "func secret_value() -> i32 { return 9 }\n")
        source.write_text("func main() { let value = library_value() }\n")
        check("public library name available unqualified", ["--check", str(source)])
        source.write_text("func main() { let value = std.library_value() }\n")
        check("public library name available qualified", ["--check", str(source)])
        negatives = [
            ("private", "func main() { let value = std.secret_value() }\n",
             1, 31, 30, "LYC301", "Unknown name 'secret_value'."),
            ("reserved", "package std\nfunc main() {}\n",
             1, 9, 8, "LYC302", "The std package family is reserved for the standard library."),
            ("shadow", "func library_value() -> i32 { return 1 }\nfunc main() {}\n",
             1, 6, 5, "LYC302", "Name 'library_value' is already visible."),
            ("bodyless-shadow", "func library_value() -> i32;\nfunc main() {}\n",
             1, 6, 5, "LYC302", "Declaration shadows a public standard-library name."),
        ]
        for label, text, line, column, offset, code, message in negatives:
            source.write_text(text)
            diagnostic = (f'"{source}":{line}:{column}: error {code}: '
                          f'{message} (byte {offset})\n').encode()
            check(label, ["--check", str(source)], 1, error=diagnostic)
        source.write_text("func main() { assert(library_value() == 7); println(\"library\") }\n")
        result = subprocess.run(command + ["--emit-c", str(source)], cwd=elsewhere,
                                capture_output=True, timeout=60)
        assert result.returncode == 0 and not result.stderr, (result.returncode, result.stderr)
        c_source = root / "library.c"
        c_source.write_bytes(result.stdout)
        for optimization in ["-O0", "-O2"]:
            executable = root / ("library" + optimization)
            built = subprocess.run(["cc", "-std=c11", optimization, str(c_source),
                                    "-o", str(executable)], capture_output=True, timeout=60)
            assert built.returncode == 0, built.stderr
            ran = subprocess.run([str(executable)], capture_output=True, timeout=60)
            assert (ran.returncode, ran.stdout, ran.stderr) == (0, b"library\n", b""), ran
            count += 1
            print("PASS public library call execution", optimization)
        print(f"library loading: {count} checks passed")


if __name__ == "__main__":
    main()
