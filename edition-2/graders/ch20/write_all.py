#!/usr/bin/env python3
"""write_all.py CANDIDATE_ROOT COMPILER [ARG ...]
POSIX/cc required. Four layouts, exact zero exit/stdout/empty stderr.
The working native sink exercises loop policy, not real POSIX error behavior.
The real adapter case independently checks filesystem bytes and closed state.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

LAYOUTS = ((), ("--soa",), ("--debug",), ("--soa", "--debug"))

SINK = r'''#include "lyric_native.h"
#include <stdint.h>
#include <string.h>
/* A bounded byte sink with short writes. Mode 1 fills after two bytes;
   mode 2 pauses after two bytes and reports no progress. */
static uint8_t sink[8];
static uint64_t used;
static int32_t mode;
static int32_t calls;
int32_t native_reset(int32_t selected)
{
    memset(sink, 0, sizeof sink);
    used = 0;
    calls = 0;
    mode = selected;
    return 0;
}
int32_t native_verify(uint64_t expected, int32_t expected_calls)
{
    const uint8_t bytes[] = {65, 0, 255, 66, 67};
    return used == expected && calls == expected_calls &&
        memcmp(sink, bytes, (size_t)used) == 0;
}
ly_native_main__NativeWrite lyric_file_write(
    int32_t descriptor, const uint8_t *bytes, uint64_t count, uint64_t offset)
{
    ++calls;
    ly_native_main__NativeWrite result = {0, 0};
    if (descriptor != 7 || offset != used || offset > count) {
        result.item1 = 1;
        return result;
    }
    uint64_t capacity = mode == 1 ? 2 : sizeof sink;
    if (mode == 2 && used == 2) {
        return result;
    }
    if (used == capacity) {
        result.item1 = 6;
        return result;
    }
    uint64_t accepted = count - offset;
    if (accepted > 2) {
        accepted = 2;
    }
    if (accepted > capacity - used) {
        accepted = capacity - used;
    }
    if (accepted != 0) {
        memcpy(sink + used, bytes + offset, (size_t)accepted);
    }
    used += accepted;
    result.item0 = accepted;
    return result;
}
/* Unused file operations refuse rather than pretending to open resources. */
ly_native_main__NativeOpen lyric_file_open(const uint8_t *p, uint64_t n, int32_t m)
{
    (void)p;
    (void)n;
    (void)m;
    ly_native_main__NativeOpen result = {-1, 1};
    return result;
}
ly_native_main__NativeRead lyric_file_read(int32_t d, uint8_t *p, uint64_t n)
{
    (void)d;
    (void)p;
    (void)n;
    ly_native_main__NativeRead result = {0, 1};
    return result;
}
int32_t lyric_file_close(int32_t d)
{
    (void)d;
    return 1;
}
'''

POLICY = '''extern "C" func native_reset(mode:i32)->i32;
extern "C" func native_verify(count:u64, calls:i32)->i32;
ffi func main() {
    let bytes:[u8] = [65u8, 0u8, 255u8, 66u8, 67u8]
    let _ = native_reset(0)
    let complete = write_all_descriptor(7, const ref bytes)
    assert((const ref complete.status).is_ok())
    assert(complete.written == 5)
    assert(native_verify(5, 3) == 1)
    let _ = native_reset(1)
    let full = write_all_descriptor(7, const ref bytes)
    assert(full.written == 2)
    match (const ref full.status).code() {
        ResourceExhausted => { }
        _ => {
            assert(false)
        }
    }
    assert(native_verify(2, 2) == 1)
    let _ = native_reset(2)
    let stalled = write_all_descriptor(7, const ref bytes)
    assert(stalled.written == 2)
    match (const ref stalled.status).code() {
        Unavailable => { }
        _ => {
            assert(false)
        }
    }
    assert(native_verify(2, 2) == 1)
    let _ = native_reset(0)
    let empty:[u8] = []
    let nothing = write_all_descriptor(7, const ref empty)
    assert((const ref nothing.status).is_ok())
    assert(nothing.written == 0)
    assert(native_verify(0, 0) == 1)
    println("write all policy")
}
'''

REAL = '''func exercise()->Status {
    let path = "complete.dat"
    let file = create_file(const ref path)?
    let bytes:[u8] = [65u8, 0u8, 255u8, 66u8, 67u8]
    let complete = file.write_all(const ref bytes)
    assert((const ref complete.status).is_ok())
    assert(complete.written == 5)
    let empty:[u8] = []
    let nothing = file.write_all(const ref empty)
    assert((const ref nothing.status).is_ok())
    assert(nothing.written == 0)
    file.close()?
    let closed = file.write_all(const ref empty)
    assert(closed.written == 0)
    match (const ref closed.status).code() {
        FailedPrecondition => { }
        _ => {
            assert(false)
        }
    }
    return Status.ok()
}
func main() {
    let status = exercise()
    assert((const ref status).is_ok())
    println("write all file")
}
'''


PIPE = '''extern "C" func native_report(count:u64)->i32;
ffi func main() {
    var bytes:[u8] = []
    bytes.resize(1048576)
    let progress = write_all_descriptor(1, const ref bytes)
    assert(progress.written > 0)
    assert(progress.written < len(bytes))
    match (const ref progress.status).code() {
        Unavailable => { }
        _ => {
            assert(false)
        }
    }
    assert(native_report(progress.written) == 0)
}
'''
REPORT = r'''#include "lyric_native.h"
#include <inttypes.h>
#include <stdio.h>
int32_t native_report(uint64_t count)
{
    return fprintf(stderr, "%" PRIu64 "\n", count) > 0 ? 0 : 1;
}
'''
def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: write_all.py CANDIDATE_ROOT COMPILER [ARG ...]")
    candidate = Path(sys.argv[1]).resolve()
    example = candidate / "examples/ch20/files"
    promoted = (candidate / "stdlib/io-files.ly").is_file()
    compiler = sys.argv[2:]
    with tempfile.TemporaryDirectory(prefix="lyric-write-all-") as temporary:
        root = Path(temporary)
        sink = root / "sink.c"
        sink_source = SINK
        policy = POLICY
        real = REAL
        pipe = PIPE
        real_adapter = example / "adapter.c"
        pipe_adapter = real_adapter
        if promoted:
            real_adapter = candidate / "stdlib/native/files.c"
            # The bounded sink is now a real fake resource acquired through
            # the public owner, rather than a private descriptor-loop call.
            sink_source = sink_source.replace("ly_native_main__", "ly_native_std_2eio__")
            sink_source = sink_source.replace("static int32_t calls;",
                                              "static int32_t calls;\nstatic int opened;")
            sink_source = sink_source.replace("descriptor != 7 ||", "!opened || descriptor != 7 ||")
            sink_source = sink_source.replace(
                "/* Unused file operations refuse rather than pretending to open resources. */",
                "/* One bounded sink can be opened; reads remain unsupported. */")
            sink_source = sink_source.replace(
                "ly_native_std_2eio__NativeOpen result = {-1, 1};",
                "ly_native_std_2eio__NativeOpen result = {-1, 1};\n"
                "    if (!opened && m == 0 && n == 4 && memcmp(p, \"sink\", 4) == 0) {\n"
                "        opened = 1;\n        result.item0 = 7;\n        result.item1 = 0;\n    }")
            sink_source = sink_source.replace(
                "    (void)d;\n    return 1;",
                "    if (!opened || d != 7) { return 1; }\n"
                "    opened = 0;\n    return 0;")
            policy = policy.replace("ffi func main() {",
                'ffi func exercise()->Status {\n    let path = "sink"\n'
                '    let file = std.io.open_file(ref path)?')
            policy = policy.replace("write_all_descriptor(7, ", "file.write_all(")
            policy = policy.replace('    println("write all policy")',
                '    file.close()?\n    println("write all policy")\n    return Status.ok()')
            policy += "\nfunc main() { let status = exercise(); assert((const ref status).is_ok()) }\n"
            real = real.replace("create_file(", "std.io.create_file(")
            pipe = pipe.replace("ffi func main() {",
                'ffi func exercise()->Status {\n    let path = "pipe"\n'
                '    let file = std.io.open_file(ref path)?')
            pipe = pipe.replace("write_all_descriptor(1, ", "file.write_all(")
            pipe = pipe.replace("    assert(native_report(progress.written) == 0)",
                "    assert(native_report(progress.written) == 0)\n"
                "    file.close()?\n    return Status.ok()")
            pipe += "\nfunc main() { let status = exercise(); assert((const ref status).is_ok()) }\n"
            pipe_adapter = root / "pipe-adapter.c"
            pipe_adapter.write_text(
                '#define lyric_file_open candidate_file_open\n#include '
                + json.dumps(str(real_adapter)) + '\n#undef lyric_file_open\n'
                'ly_native_std_2eio__NativeOpen lyric_file_open(\n'
                '    const uint8_t *path, uint64_t count, int32_t mode) {\n'
                '    (void)path; (void)count; (void)mode;\n'
                '    int descriptor = dup(1);\n'
                '    ly_native_std_2eio__NativeOpen result = {descriptor, 0};\n'
                '    if (descriptor < 0) { result.item1 = 8; }\n'
                '    return result;\n}\n')
        sink.write_text(sink_source)
        report = root / "report.c"
        report.write_text(REPORT)
        for index, flags in enumerate(LAYOUTS):
            for name, program, adapter in (
                ("policy", policy, sink),
                ("file", real, real_adapter),
                ("pipe", pipe, pipe_adapter),
            ):
                source = root / f"{name}{index}"
                source.mkdir()
                if not promoted:
                    (source / "files.ly").write_bytes((example / "files.ly").read_bytes())
                (source / "main.ly").write_text(program)
                output = root / f"run-{name}{index}"
                if promoted:
                    # Explicit C emission lets fault-injection tests choose a
                    # replacement adapter without linking the real one twice.
                    for option, filename in (("--emit-c", "program.c"),
                                             ("--emit-c-header", "lyric_native.h")):
                        emission_flags = flags if option == "--emit-c" else ()
                        emitted = subprocess.run(
                            [*compiler, option, *emission_flags, str(source)],
                            cwd=root, capture_output=True, timeout=60)
                        assert (emitted.returncode, emitted.stderr) == (0, b""), emitted
                        (root / filename).write_bytes(emitted.stdout)
                    command = ["cc", "-std=c11", "-O0", "-I", str(root),
                               str(root / "program.c"), str(adapter),
                               *([str(report)] if name == "pipe" else []),
                               "-lm", "-o", str(output)]
                else:
                    command = [*compiler, str(source), *flags, "--c-source", str(adapter),
                               *(["--c-source", str(report)] if name == "pipe" else []),
                               "-o", str(output)]
                compiled = subprocess.run(command, cwd=root, capture_output=True, timeout=60)
                assert (compiled.returncode, compiled.stdout, compiled.stderr) == (0, b"", b""), compiled
                if name == "pipe":
                    # No concurrent drain: the native writer must stop at EAGAIN.
                    # Supported test hosts have pipe capacity below one MiB.
                    reader, writer = os.pipe()
                    try:
                        os.set_blocking(writer, False)
                        result = subprocess.run(
                            [str(output)], cwd=root, stdout=writer,
                            stderr=subprocess.PIPE, timeout=10)
                        assert result.returncode == 0, result
                        os.close(writer)
                        writer = -1
                        chunks = []
                        while True:
                            chunk = os.read(reader, 65536)
                            if not chunk:
                                break
                            chunks.append(chunk)
                        data = b"".join(chunks)
                        assert 0 < len(data) < 1048576
                        assert data == bytes(len(data))
                        assert result.stderr == f"{len(data)}\n".encode(), result
                    finally:
                        os.close(reader)
                        if writer >= 0:
                            os.close(writer)
                    print(f"PASS layout {index}: real partial progress and would-block")
                    continue
                result = subprocess.run([str(output)], cwd=root, capture_output=True, timeout=10)
                expected = f"write all {name}\n".encode()
                assert (result.returncode, result.stdout, result.stderr) == (0, expected, b""), result
                if name == "file":
                    path = root / "complete.dat"
                    assert path.read_bytes() == b"A\0\xffBC"
                    path.unlink()
                print(f"PASS layout {index}: {name}")


if __name__ == "__main__":
    main()
