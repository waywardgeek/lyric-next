#!/usr/bin/env python3
"""Retained Chapter 20 native-input checks against a supplied Lyric command.

Run: python3 graders/ch20/native_link.py DOTNET PATH/TO/Lyric.dll
Uses the real local cc/ar tools, never a mock compiler. Successful compilation
must not execute main. Existing output survives failed native linking. This
checks build integration, not the as-yet separate foreign-call language feature.
"""

import pathlib
import subprocess
import sys
import tempfile


def run(command, cwd):
    return subprocess.run(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        check=False,
    )


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: native_link.py COMPILER [COMPILER-ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric native link ") as temporary:
        root = pathlib.Path(temporary)
        include = root / "include files"
        libraries = root / "library files"
        include.mkdir()
        libraries.mkdir()
        (root / "main.ly").write_text('func main() { println("linked") }\n')
        (include / "answer.h").write_text("int native_answer(void);\n")
        (root / "answer.c").write_text("int native_answer(void) { return 42; }\n")
        # An unresolved reference in an ordinary object makes library omission
        # observable even before the language can call the wrapper function.
        (root / "bridge.c").write_text(
            '#include "answer.h"\n'
            "int native_bridge(void) { return native_answer(); }\n"
        )
        for command in (
            ["cc", "-c", "answer.c", "-o", "answer.o"],
            ["ar", "rcs", str(libraries / "libanswer.a"), "answer.o"],
        ):
            result = run(command, root)
            require(result.returncode == 0, f"native fixture setup failed: {result.stderr!r}")

        base = compiler + [str(root / "main.ly"), "-o", str(root / "output file")]
        source = ["--c-source", str(root / "bridge.c"), "-I", str(include)]
        library_cases = (
            ["--c-library", str(libraries / "libanswer.a")],
            ["-L", str(libraries), "-l", "answer"],
        )
        for library in library_cases:
            # Put library options first deliberately: the driver must still
            # place translation units before libraries at the native link step.
            result = run(base + library + source, root)
            require(result.returncode == 0, f"link failed: {result.stderr!r}")
            require(result.stdout == b"", "compilation executed the program or printed output")
            require(result.stderr == b"", f"unexpected successful-link diagnostic: {result.stderr!r}")
            execution = run([str(root / "output file")], root)
            require(
                (execution.returncode, execution.stdout, execution.stderr) == (0, b"linked\n", b""),
                f"executable mismatch: {execution}",
            )

        output = root / "output file"
        output.write_bytes(b"preserve existing destination\n")
        result = run(base + source + ["--c-library", str(root / "missing.a")], root)
        require(result.returncode == 1, f"missing library exit: {result.returncode}")
        require(b"LYC006" in result.stderr, f"missing native diagnostic: {result.stderr!r}")
        require(result.stdout == b"", "failed link wrote stdout")
        require(output.read_bytes() == b"preserve existing destination\n", "failed link replaced output")

        result = run(base + ["--c-source"], root)
        require(result.returncode == 2, f"missing option operand exit: {result.returncode}")
        require(b"usage:" in result.stderr and result.stdout == b"", "missing usage diagnostic")
        require(output.read_bytes() == b"preserve existing destination\n", "usage failure replaced output")
    print("PASS: 4 native-input checks; 2 separately executed programs")


if __name__ == "__main__":
    main()
