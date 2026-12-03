#!/usr/bin/env python3
"""Retained injected readdir error/EOF contract: CANDIDATE_ROOT COMPILER [ARG...].

The actual adapter runs with a narrow readdir fake. Open/close remain real.
Success requires compile/run exit zero, exact stdout and empty stderr.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

SOURCE = r'''
package main
extern "C" func directory_test_arm() -> i32
extern "C" func directory_test_fail() -> i32
ffi func arm() { let _ = directory_test_arm() }
ffi func fail() { let _ = directory_test_fail() }
func exercise() -> Status {
    let path: [u8] = "empty"
    let directory = open_directory(const ref path)?
    arm()
    match directory.next() {
        Result.Ok(unexpected) => { fail() }
        Result.Err(error) => {
            match error.code() {
                StatusCode.Unknown => { }
                _ => { fail() }
            }
        }
    }
    match directory.next()? {
        DirectoryStep.End => { }
        DirectoryStep.Entry(unexpected) => { fail() }
    }
    directory.close()?
    return Status.ok()
}
func main() {
    let status = exercise()
    if !status.is_ok() { fail() }
    println("read error then EOF")
}
'''


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: directory_errors.py CANDIDATE_ROOT COMPILER [ARG...]")
    compiler = sys.argv[2:]
    example = pathlib.Path(sys.argv[1]).resolve() / "examples/ch20/directories"
    with tempfile.TemporaryDirectory(prefix="lyric-directory-errors-") as temporary:
        root = pathlib.Path(temporary)
        source = root / "source"
        source.mkdir()
        (root / "empty").mkdir()
        (source / "directories.ly").write_bytes((example / "directories.ly").read_bytes())
        (source / "main.ly").write_text(SOURCE)
        adapter = root / "injected.c"
        # Include platform declarations before the macro. Only calls in the
        # production adapter are substituted; the fake delegates to real libc.
        adapter.write_text(r'''
#include <dirent.h>
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
static int fail_next;
int32_t directory_test_arm(void) { fail_next = 1; return 0; }
int32_t directory_test_fail(void) { exit(97); }
static struct dirent *test_readdir(DIR *stream) {
    if (fail_next) {
        fail_next = 0;
        errno = EIO;
        return NULL;
    }
    /* Successful reads deliberately leave stale errno. EOF must be determined
       using errno freshly cleared by the adapter, not this previous value. */
    struct dirent *entry = readdir(stream);
    if (entry != NULL) {
        errno = EIO;
    }
    return entry;
}
#define readdir test_readdir
''' + "\n#include " + json.dumps(str(example / "adapter.c")) + "\n")
        for flags in ([], ["--soa"], ["--debug"], ["--soa", "--debug"]):
            executable = root / "program"
            built = subprocess.run(compiler + [str(source), *flags, "--c-source", str(adapter),
                                               "-o", str(executable)], cwd=root,
                                   capture_output=True, timeout=90)
            assert built.returncode == 0, built.stderr.decode(errors="replace")
            assert built.stdout == b"" and built.stderr == b"", (built.stdout, built.stderr)
            ran = subprocess.run([str(executable)], cwd=root, capture_output=True, timeout=20)
            assert (ran.returncode, ran.stdout, ran.stderr) == (0, b"read error then EOF\n", b""), ran
            print("PASS injected directory error/EOF", flags)


if __name__ == "__main__":
    main()
