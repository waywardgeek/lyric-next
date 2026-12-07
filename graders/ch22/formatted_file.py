#!/usr/bin/env python3
"""Retained eager formatting -> public std.io integration.

Usage: python3 graders/ch22/formatted_file.py DOTNET CANDIDATE_LYRIC_DLL
Requires the candidate-supported POSIX host and native C compiler. Only the
supplied installed output tree is used, copied to disposable storage.
"""
import pathlib
import shutil
import sys
import tempfile

from stdlib_io import require, run


SOURCE = '''func exercise() -> Status {
    let binary:[u8] = [65, 0, 255]
    let number:i16 = -42
    let text = f"bytes={binary}|number={number:06d}|ready={true}|hex={255u8:X}\\n"
    let path = "formatted.bin"
    let file = std.io.create_file(ref path)?
    let progress = file.write_all(ref text)
    assert(progress.written == len(text))
    progress.status?
    file.close()?
    return
}
func main() {
    let status = exercise()
    assert((const ref status).is_ok())
    println("formatted file written")
}
'''
EXPECTED = b"bytes=A\x00\xff|number=-00042|ready=true|hex=FF\n"


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: formatted_file.py DOTNET CANDIDATE_LYRIC_DLL")
    assembly = pathlib.Path(sys.argv[2]).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="lyric formatted file ") as temporary:
        root = pathlib.Path(temporary)
        installed = root / "relocated compiler"
        shutil.copytree(assembly.parent, installed)
        work = root / "unrelated cwd"
        work.mkdir()
        compiler = [sys.argv[1], str(installed / assembly.name)]
        source = work / "main.ly"
        source.write_text(SOURCE)
        executable = work / "formatted client"
        data = work / "formatted.bin"
        for layout in ([], ["--soa"], ["--debug"], ["--soa", "--debug"]):
            built = run(compiler + [str(source), "-o", str(executable)] + layout, work)
            require(
                (built.returncode, built.stdout, built.stderr) == (0, b"", b""),
                f"native build {layout}: {built}",
            )
            require(not data.exists(), "compilation executed the client")
            executed = run([str(executable)], work)
            require(
                (executed.returncode, executed.stdout, executed.stderr)
                == (0, b"formatted file written\n", b""),
                f"execution {layout}: {executed}",
            )
            require(data.read_bytes() == EXPECTED, f"wrong file bytes: {layout}")
            data.unlink()
            print(f"PASS formatted file {layout}")
    print("4/4 formatted-file layouts passed")


if __name__ == "__main__":
    main()
