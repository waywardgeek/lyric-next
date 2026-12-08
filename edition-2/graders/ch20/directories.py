#!/usr/bin/env python3
"""Retained POSIX directory checks; invoke with CANDIDATE_ROOT COMPILER [ARG...].

Successful compile/run: exit 0, exact unordered entry lines, empty stderr.
No filesystem ordering assumption; symlink targets must not be enumerated here.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

SOURCE = r'''
package main
extern "C" func directory_test_fail() -> i32
extern "C" func directory_test_count() -> i32
ffi func descriptor_count() -> i32 { return directory_test_count() }
func automatic_close(path: const ref [u8]) -> Status {
    let before = descriptor_count()
    let opened = open_directory(const ref path)?
    require(descriptor_count() == before + 1)
    let _ = opened.next()?
    return Status.ok()
}
ffi func fail(message: [u8]) { println(message); let _ = directory_test_fail() }
func require(ok: bool) { if !ok { fail("directory contract") } }
struct Flags { ok: bool }
enum Box { Item(flags: Flags); }
func regression(value: i32) -> Box {
    return Box.Item(Flags { ok: value == 1 })
}
func exercise() -> Status {
    let _ = regression(1)
    let path: [u8] = "tree"
    let directory = open_directory(const ref path)?
    let alias = directory
    var names: [[u8]] = []
    var kinds: [i32] = []
    var done = false
    while !done {
        let step = directory.next()?
        match step {
            DirectoryStep.Entry(entry) => {
                names.push(entry.name)
                var kind: i32 = 0
                if entry.is_directory { kind = 1 }
                if entry.is_symlink { kind = 2 }
                kinds.push(kind)
            }
            DirectoryStep.End => { done = true }
        }
    }
    match directory.next()? {
        DirectoryStep.End => { }
        DirectoryStep.Entry(unexpected) => { fail("entry after EOF") }
    }
    directory.close()?
    alias.close()?
    match alias.next() {
        Result.Ok(unexpected) => { fail("read after close") }
        Result.Err(error) => {
            match (const ref error).code() {
                StatusCode.FailedPrecondition => { }
                _ => { fail("wrong closed error") }
            }
        }
    }
    // Printing only after close checks independent ownership of copied names.
    var index: u64 = 0
    while index < len(names) {
        if kinds[index] == 1 { print("D:") }
        if kinds[index] == 2 { print("L:") }
        if kinds[index] == 0 { print("F:") }
        println(names[index])
        index = index + 1
    }
    let missing: [u8] = "absent"
    match open_directory(const ref missing) {
        Result.Ok(unexpected) => { fail("opened missing directory") }
        Result.Err(error) => {
            match (const ref error).code() {
                StatusCode.NotFound => { }
                _ => { fail("wrong missing error") }
            }
        }
    }
    let invalid: [u8] = [116, 0, 114]
    match open_directory(const ref invalid) {
        Result.Ok(unexpected) => { fail("accepted NUL") }
        Result.Err(error) => {
            match (const ref error).code() {
                StatusCode.InvalidArgument => { }
                _ => { fail("wrong NUL error") }
            }
        }
    }
    return Status.ok()
}
func main() {
    let baseline = descriptor_count()
    let status = exercise()
    require((const ref status).is_ok())
    require(descriptor_count() == baseline)
    let empty: [u8] = "empty"
    let automatic = automatic_close(const ref empty)
    require((const ref automatic).is_ok())
    require(descriptor_count() == baseline)
    println("WALK")
    let root: [u8] = "tree"
    let walked = walk_directory(const ref root, 4)
    require((const ref walked).is_ok())
    require(descriptor_count() == baseline)
    println("DEPTH")
    let limited = walk_directory(const ref root, 0)
    match (const ref limited).code() {
        StatusCode.OutOfRange => { }
        _ => { fail("wrong depth result") }
    }
    require(descriptor_count() == baseline)
    println("CLEAN")
}
'''


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: directories.py CANDIDATE_ROOT COMPILER [ARG...]")
    compiler = sys.argv[2:]
    candidate = pathlib.Path(sys.argv[1]).resolve()
    example = candidate / "examples/ch20/directories"
    promoted = (candidate / "stdlib/io-directories.ly").is_file()
    with tempfile.TemporaryDirectory(prefix="lyric-directories-") as temporary:
        root = pathlib.Path(temporary)
        source = root / "source"
        source.mkdir()
        client = SOURCE
        walker = (example / "walk.ly").read_text()
        native_arguments = []
        if promoted:
            # Keep traversal in the candidate application, not the library.
            for name in ("open_directory", "DirectoryStep", "EntryKind"):
                client = client.replace(name, "std.io." + name)
                # Chapter 22 clients already qualify these public names.
                walker = re.sub(r"(?<![\w.])" + name + r"\b", "std.io." + name, walker)
        else:
            (source / "directories.ly").write_bytes((example / "directories.ly").read_bytes())
            native_arguments = ["--c-source", str(example / "adapter.c")]
        (source / "main.ly").write_text(client)
        (source / "walk.ly").write_text(walker)
        observer = root / "observer.c"
        observer.write_text("#include <stdint.h>\n#include <stdlib.h>\n#include <fcntl.h>\n"
                            "int32_t directory_test_fail(void) { exit(97); }\n"
                            "int32_t directory_test_count(void) { int32_t n = 0; "
                            "for (int fd = 0; fd < 256; ++fd) { "
                            "if (fcntl(fd, F_GETFD) != -1) { ++n; } } return n; }\n")
        (root / "empty").mkdir()
        tree = root / "tree"
        tree.mkdir()
        (tree / "plain").write_bytes(b"binary\x00\xff")
        (tree / "space name").write_bytes(b"")
        (tree / "sub").mkdir()
        (tree / "sub/child").write_bytes(b"nested")
        (tree / "link").symlink_to("sub", target_is_directory=True)
        (tree / "dangling").symlink_to("missing")
        expected = sorted([b"F:plain", b"F:space name", b"D:sub", b"L:link", b"L:dangling"])
        for flags in ([], ["--soa"], ["--debug"], ["--soa", "--debug"]):
            output = root / "program"
            command = compiler + [str(source), *native_arguments, "--c-source", str(observer), "-o", str(output)] + flags
            built = subprocess.run(command, cwd=root, capture_output=True, timeout=90)
            assert built.returncode == 0, (command, built.stdout, built.stderr)
            assert built.stdout == b"" and built.stderr == b"", (built.stdout, built.stderr)
            ran = subprocess.run([str(output)], cwd=root, capture_output=True, timeout=20)
            assert ran.returncode == 0, (flags, ran.returncode, ran.stdout, ran.stderr)
            assert ran.stderr == b"", ran.stderr
            entries, separator, walked = ran.stdout.partition(b"WALK\n")
            assert separator, ran.stdout
            assert sorted(entries.splitlines()) == expected, entries
            expected_walk = sorted([b"tree/plain", b"tree/space name", b"tree/sub",
                                    b"tree/sub/child", b"tree/link", b"tree/dangling"])
            full_walk, depth_marker, limited_walk = walked.partition(b"DEPTH\n")
            assert depth_marker, walked
            assert sorted(full_walk.splitlines()) == expected_walk, full_walk
            limited_lines = limited_walk.splitlines()
            assert limited_lines[-1:] == [b"CLEAN"], limited_walk
            assert b"tree/sub" in limited_lines, limited_walk
            assert all(line in expected_walk and line != b"tree/sub/child"
                       for line in limited_lines[:-1]), limited_walk
            print("PASS directories " + repr(flags))


if __name__ == "__main__":
    main()
