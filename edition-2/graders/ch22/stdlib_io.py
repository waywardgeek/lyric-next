#!/usr/bin/env python3
"""Retained std.io packaging and automatic-link checks.

Usage: python3 graders/ch22/stdlib_io.py DOTNET CANDIDATE_LYRIC_DLL
Copies only the supplied candidate output tree. No reference source fallback.
Requires the host C compiler and the candidate's supported POSIX platform.
"""

import pathlib
import shutil
import subprocess
import sys
import tempfile


def run(command, cwd):
    return subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        timeout=60,
        check=False,
    )


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: stdlib_io.py DOTNET CANDIDATE_LYRIC_DLL")
    dotnet = sys.argv[1]
    assembly = pathlib.Path(sys.argv[2]).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="lyric std io ") as temporary:
        root = pathlib.Path(temporary)
        installed = root / "relocated compiler"
        shutil.copytree(assembly.parent, installed)
        work = root / "unrelated working directory"
        work.mkdir()
        # This must never replace the compiler-adjacent library.
        (work / "stdlib").mkdir()
        (work / "stdlib" / "broken.ly").write_text("not valid Lyric\n")
        compiler = [dotnet, str(installed / assembly.name)]
        source = work / "main.ly"
        source.write_text('''func exercise() -> Status {
    let path = "result.bin"
    let file = std.io.create_file(ref path)?
    let bytes = [65u8, 0u8, 255u8]
    let progress = file.write_all(ref bytes)
    assert(progress.written == 3u64)
    progress.status?
    file.close()?
    return
}

func main() {
    let status = exercise()
    assert((const ref status).is_ok())
    println("file written")
}
''')
        data = work / "result.bin"
        executable = work / "file client"
        layouts = ([], ["--soa"], ["--debug"], ["--soa", "--debug"])
        for layout in layouts:
            # No --c-source: installed std.io must supply its own adapter path.
            built = run(compiler + [str(source), "-o", str(executable)] + layout, work)
            require(
                (built.returncode, built.stdout, built.stderr) == (0, b"", b""),
                f"native build {layout}: exit={built.returncode}, stderr={built.stderr!r}",
            )
            require(not data.exists(), "compilation executed the file client")
            execution = run([str(executable)], work)
            require(
                (execution.returncode, execution.stdout, execution.stderr)
                == (0, b"file written\n", b""),
                f"file client {layout}: {execution}",
            )
            require(data.read_bytes() == b"A\x00\xff", "file contents differ")
            data.unlink()

        # Merely installing std.io must not require explicit native options for
        # programs that do not use it either.
        source.write_text('func main() { println("plain") }\n')
        built = run(compiler + [str(source), "-o", str(executable)], work)
        require(
            (built.returncode, built.stdout, built.stderr) == (0, b"", b""),
            f"plain native build: {built.stderr!r}",
        )
        execution = run([str(executable)], work)
        require(
            (execution.returncode, execution.stdout, execution.stderr)
            == (0, b"plain\n", b""),
            f"plain client: {execution}",
        )
    print("PASS: 4 std.io layouts and plain client; relocated candidate; no implicit execution")


if __name__ == "__main__":
    main()
