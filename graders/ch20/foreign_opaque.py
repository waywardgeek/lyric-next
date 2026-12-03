#!/usr/bin/env python3
"""Retained opaque-pointer transport test; requires an absolute compiler command and cc.

Compile must exit zero with empty stdout/stderr. Separate execution must exit
zero, print exactly 'opaque transport\n', and leave stderr empty. Timeouts fail.
Static native objects stay alive throughout every pointer comparison; this does
not establish that pointers to ended-lifetime resources remain comparable.
"""

import pathlib
import subprocess
import sys
import tempfile


def run(command, cwd):
    return subprocess.run(
        command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=60, check=False,
    )


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: foreign_opaque.py COMPILER [COMPILER-ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric opaque ") as temporary:
        root = pathlib.Path(temporary)
        source = root / "main.ly"
        native = root / "resource.c"
        output = root / "program"
        source.write_text('''extern "C" opaque Directory;
extern "C" func native_directory(which:i32) -> ptr<Directory>;
extern "C" func native_directory_value(resource:ptr<Directory>) -> i32;
struct Holder { handle:ptr<Directory> }
var global_handle:ptr<Directory>
var global_holder:Holder
var grown:[ptr<Directory>]
ffi func acquire(which:i32) -> ptr<Directory> { return native_directory(which) }
ffi func value(handle:ptr<Directory>) -> i32 { return native_directory_value(handle) }
func relay(handle:ptr<Directory>) -> ptr<Directory> { return handle }
func main() {
    let first = acquire(1)
    let second = acquire(2)
    let absent:ptr<Directory> = null
    assert(first != null)
    assert(absent == null)
    assert(acquire(0) == absent)
    assert(first == acquire(1))
    assert(first != second)
    let holder = Holder{handle:relay(first)}
    let handles = [holder.handle, second, absent]
    assert(handles[0] == first)
    assert(handles[1] == second)
    assert(handles[2] == null)
    assert(value(handles[0]) == 41)
    assert(value(handles[1]) == 73)
    assert(global_handle == null)
    assert(global_holder.handle == null)
    grown.resize(2)
    assert(grown[0] == null)
    assert(grown[1] == null)
    grown[1] = first
    grown.truncate(1)
    grown.resize(2)
    assert(grown[1] == null)
    global_handle = second
    assert(value(global_handle) == 73)
    println("opaque transport")
}
''', encoding="utf-8")
        native.write_text('''#include "lyric_native.h"
struct ly_native_main__Directory { int32_t value; };
static ly_native_main__Directory first = {41};
static ly_native_main__Directory second = {73};
ly_native_main__Directory *native_directory(int32_t which)
{
    if (which == 1) { return &first; }
    if (which == 2) { return &second; }
    return 0;
}
int32_t native_directory_value(ly_native_main__Directory *value)
{
    return value->value;
}
''', encoding="utf-8")
        for flags in ([], ["--soa"], ["--debug"], ["--soa", "--debug"]):
            compilation = run(
                compiler + [str(source)] + flags
                + ["--c-source", str(native), "-o", str(output)], root,
            )
            assert (compilation.returncode, compilation.stdout, compilation.stderr) == (
                0, b"", b""
            ), f"opaque compilation {flags}: {compilation}"
            execution = run([str(output)], root)
            assert (execution.returncode, execution.stdout, execution.stderr) == (
                0, b"opaque transport\n", b""
            ), f"opaque execution {flags}: {execution}"
    print("PASS: opaque pointer transport and valid equality; 4 layouts")


if __name__ == "__main__":
    main()
