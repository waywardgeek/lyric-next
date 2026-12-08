#!/usr/bin/env python3
"""Development POSIX file grader: posix_files.py CANDIDATE_ROOT COMPILER [ARG ...].
Requires POSIX, cc, and a low-descriptor-count process (observes fds 0..255).
Compilation and execution require exit 0, exact stdout, and empty stderr.
Uses disposable real files; neither mocks close nor reads compiler internals.
"""
from pathlib import Path
import subprocess
import sys
import tempfile

LAYOUTS = ((), ("--soa",), ("--debug",), ("--soa", "--debug"))

OBSERVER = '''#include "lyric_native.h"
#include <fcntl.h>
#include <unistd.h>
static int replacement = -1;
int32_t native_open_replacement(void)
{
    replacement = open("binary.dat", O_RDONLY);
    return replacement >= 0;
}
int32_t native_finish_replacement(void)
{
    int32_t survived = replacement >= 0 && fcntl(replacement, F_GETFD) >= 0;
    if (replacement >= 0) { (void)close(replacement); }
    replacement = -1;
    return survived;
}
int32_t native_open_count(void)
{
    int32_t count = 0;
    for (int descriptor = 0; descriptor < 256; ++descriptor) {
        if (fcntl(descriptor, F_GETFD) >= 0) { ++count; }
    }
    return count;
}
'''

MAIN = '''extern "C" func native_open_count()->i32;
ffi func open_count()->i32 { return native_open_count() }
extern "C" func native_open_replacement()->i32;
extern "C" func native_finish_replacement()->i32;
ffi func open_replacement()->i32 { return native_open_replacement() }
ffi func finish_replacement()->i32 { return native_finish_replacement() }

func read_and_close()->Status {
    let path = "binary.dat"
    let file = open_file(const ref path)?
    let alias = file
    let forbidden = "no"
    match file.write_once(const ref forbidden) {
        Ok(unexpected_write) => { assert(false) }
        Err(error) => {
            match (const ref error).code() {
                InvalidArgument => { }
                _ => { assert(false) }
            }
        }
    }
    var bytes:[u8] = [9u8, 9u8, 9u8, 9u8, 9u8]
    let count = file.read(ref bytes)?
    assert(count == 3)
    assert(bytes[0] == 65u8)
    assert(bytes[1] == 0u8)
    assert(bytes[2] == 255u8)
    // A short read leaves the unused tail unchanged.
    assert(bytes[3] == 9u8)
    assert(bytes[4] == 9u8)
    let eof = alias.read(ref bytes)?
    assert(eof == 0)
    var empty:[u8] = []
    let zero = file.read(ref empty)?
    assert(zero == 0)
    file.close()?
    alias.close()?
    match alias.read(ref bytes) {
        Ok(unexpected_count) => { assert(false) }
        Err(error) => {
            match (const ref error).code() {
                FailedPrecondition => { }
                _ => { assert(false) }
            }
        }
    }
    // The old owner must not close a newly opened descriptor on finalization.
    assert(open_replacement() == 1)
    return Status.ok()
}

func automatic_close(before:i32)->Status {
    let path = "binary.dat"
    let file = open_file(const ref path)?
    assert(open_count() == before + 1)
    // No explicit close: last counted owner must finalize on return.
    return Status.ok()
}

func create_exclusive()->Status {
    let fresh = "created.dat"
    let file = create_file(const ref fresh)?
    let bytes:[u8] = [65u8, 0u8, 255u8]
    let written = file.write_once(const ref bytes)?
    assert(written == 3)
    let empty:[u8] = []
    let zero = file.write_once(const ref empty)?
    assert(zero == 0)
    file.close()?
    match file.write_once(const ref bytes) {
        Ok(unexpected_write) => { assert(false) }
        Err(error) => {
            match (const ref error).code() {
                FailedPrecondition => { }
                _ => { assert(false) }
            }
        }
    }
    let existing = "binary.dat"
    match create_file(const ref existing) {
        Ok(unexpected_file) => { assert(false) }
        Err(error) => {
            match (const ref error).code() {
                AlreadyExists => { }
                _ => { assert(false) }
            }
        }
    }
    return Status.ok()
}

func rejected_paths() {
    let missing = "does-not-exist"
    match open_file(const ref missing) {
        Ok(file) => { assert(false) }
        Err(error) => {
            match (const ref error).code() {
                NotFound => { }
                _ => { assert(false) }
            }
        }
    }
    let embedded:[u8] = [98u8, 0u8, 120u8]
    match open_file(const ref embedded) {
        Ok(file) => { assert(false) }
        Err(error) => {
            match (const ref error).code() {
                InvalidArgument => { }
                _ => { assert(false) }
            }
        }
    }
}

func main() {
    let before = open_count()
    assert(before < 250)
    let read_status = read_and_close()
    assert((const ref read_status).is_ok())
    assert(open_count() == before + 1)
    assert(finish_replacement() == 1)
    assert(open_count() == before)
    let cleanup_status = automatic_close(before)
    assert((const ref cleanup_status).is_ok())
    assert(open_count() == before)
    let create_status = create_exclusive()
    assert((const ref create_status).is_ok())
    assert(open_count() == before)
    rejected_paths()
    assert(open_count() == before)
    println("owned files")
}
'''


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: posix_files.py CANDIDATE_ROOT COMPILER [ARG ...]")
    candidate = Path(sys.argv[1]).resolve()
    example = candidate / "examples/ch20/files"
    promoted = (candidate / "stdlib/io-files.ly").is_file()
    compiler = sys.argv[2:]
    with tempfile.TemporaryDirectory(prefix="lyric-posix-files-") as temporary:
        root = Path(temporary)
        (root / "binary.dat").write_bytes(b"A\0\xff")
        observer = root / "observer.c"
        observer.write_text(OBSERVER)
        for index, flags in enumerate(LAYOUTS):
            source = root / f"case{index}"
            source.mkdir()
            native_arguments = []
            client = MAIN
            if promoted:
                client = client.replace("open_file(", "std.io.open_file(")
                client = client.replace("create_file(", "std.io.create_file(")
            else:
                (source / "files.ly").write_bytes((example / "files.ly").read_bytes())
                native_arguments = ["--c-source", str(example / "adapter.c")]
            (source / "main.ly").write_text(client)
            output = root / f"files{index}"
            compiled = subprocess.run(
                [*compiler, str(source), *flags, *native_arguments,
                 "--c-source", str(observer), "-o", str(output)],
                cwd=root, capture_output=True, timeout=60)
            assert (compiled.returncode, compiled.stdout, compiled.stderr) == (0, b"", b""), compiled
            result = subprocess.run([str(output)], cwd=root, capture_output=True, timeout=10)
            assert (result.returncode, result.stdout, result.stderr) == (0, b"owned files\n", b""), result
            assert (root / "binary.dat").read_bytes() == b"A\0\xff"
            created = root / "created.dat"
            assert created.read_bytes() == b"A\0\xff"
            assert created.stat().st_mode & 0o077 == 0
            created.unlink()
            print(f"PASS layout {index}: binary/short/EOF, shared close, paths, finalization, exclusive create, owned writes")


if __name__ == "__main__":
    main()
