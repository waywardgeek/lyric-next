#!/usr/bin/env python3
"""Retained POSIX write adapter checks. Usage: posix_write.py CANDIDATE_ROOT COMPILER [ARG ...].
Requires a POSIX host, C compiler, and nonblocking pipes. Uses actual write(2).
Every process must exit zero with exact stdout and empty stderr. No normalization.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

LAYOUTS = ((), ("--soa",), ("--debug",), ("--soa", "--debug"))


def compile_case(compiler, example, root, name, main, flags, promoted):
    source = root / name
    source.mkdir()
    # Chapter 20 constructs the wrapper locally; Chapter 22 promotes it to
    # the candidate's installed library. Neither route uses reference sources.
    native_arguments = []
    if promoted:
        main = main.replace("match write_once(", "match std.io.write_once(")
    else:
        (source / "write.ly").write_bytes((example / "write.ly").read_bytes())
        native_arguments = ["--c-source", str(example / "adapter.c")]
    (source / "main.ly").write_text(main)
    output = root / (name + ".out")
    result = subprocess.run(
        [*compiler, str(source), *flags, *native_arguments,
         "-o", str(output)], cwd=root, capture_output=True, timeout=60)
    assert (result.returncode, result.stdout, result.stderr) == (0, b"", b""), result
    return output


def success(result, expected):
    assert (result.returncode, result.stdout, result.stderr) == (0, expected, b""), result


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: posix_write.py CANDIDATE_ROOT COMPILER [ARG ...]")
    candidate = Path(sys.argv[1]).resolve()
    example = candidate / "examples/ch20/write"
    promoted = (candidate / "stdlib/io-write.ly").is_file()
    compiler = sys.argv[2:]
    with tempfile.TemporaryDirectory(prefix="lyric-posix-write-") as temporary:
        root = Path(temporary)
        for index, flags in enumerate(LAYOUTS):
            binary = compile_case(compiler, example, root, f"binary{index}",
                                  (example / "main.ly").read_text(), flags, promoted)
            success(subprocess.run([str(binary)], capture_output=True, timeout=10), b"A\0\xff")

            # A large request to an empty nonblocking pipe must make partial
            # progress on supported test hosts. No reader drains it during write.
            short = compile_case(compiler, example, root, f"short{index}", '''func main() {
    var bytes:[u8] = []
    bytes.resize(1048576)
    match write_once(1, const ref bytes) {
        Ok(count) => { assert(count > 0); assert(count < len(bytes)) }
        Err(error) => { assert(false) }
    }
    // After the short write fills the pipe, another byte must report would-block.
    let extra:[u8] = [7u8]
    match write_once(1, const ref extra) {
        Ok(count) => { assert(false) }
        Err(error) => {
            match (const ref error).code() {
                Unavailable => { }
                _ => { assert(false) }
            }
        }
    }
}''', flags, promoted)
            reader, writer = os.pipe()
            try:
                os.set_blocking(writer, False)
                result = subprocess.run([str(short)], stdout=writer, stderr=subprocess.PIPE, timeout=10)
                assert result.returncode == 0 and result.stderr == b"", result
                os.close(writer)
                writer = -1
                chunks = []
                while True:
                    chunk = os.read(reader, 65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
                data = b"".join(chunks)
                assert 0 < len(data) < 1048576 and data == bytes(len(data)), len(data)
            finally:
                os.close(reader)
                if writer >= 0:
                    os.close(writer)

            broken = compile_case(compiler, example, root, f"broken{index}", '''func main() {
    let extra:[u8] = [7u8]
    match write_once(1, const ref extra) {
        Ok(count) => { assert(false) }
        Err(error) => {
            match (const ref error).code() {
                FailedPrecondition => { }
                _ => { assert(false) }
            }
        }
    }
}''', flags, promoted)
            reader, writer = os.pipe()
            os.close(reader)
            try:
                result = subprocess.run([str(broken)], stdout=writer, stderr=subprocess.PIPE, timeout=10)
                assert result.returncode == 0 and result.stderr == b"", result
            finally:
                os.close(writer)
            print(f"PASS layout {index}: binary, bad descriptor, short write, would-block, broken pipe")


if __name__ == "__main__":
    main()
