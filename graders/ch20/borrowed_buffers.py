#!/usr/bin/env python3
"""Independent borrowed-buffer execution grader; compiler support under development.

Usage: borrowed_buffers.py COMPILER [COMPILER-ARG ...]
Requires cc and the candidate's adjacent standard library. No user files touched.
Compilation: exit 0, empty stdout/stderr. Execution: exit 0, exact success marker,
empty stderr. Every timeout or unexpected diagnostic fails, rather than counting
as an expected rejection. Native code observes buffers only during each call.
"""
import pathlib
import subprocess
import sys
import tempfile

LYRIC = '''extern "C" func native_buffers(tag: i32, input: [u8], output: ref [u8], tail: i32) -> i32
extern "C" func native_empty(input: [u8], output: ref [u8]) -> i32
extern "C" func native_alias(input: [u8], output: ref [u8]) -> i32

ffi func exercise_buffers() {
    let input: [u8] = [65, 0, 255]
    var output: [u8] = [9, 9, 9]
    assert(native_buffers(17, input, ref output, 29) == 46)
    assert(input[0] == 65)
    assert(input[1] == 0)
    assert(input[2] == 255)
    assert(output[0] == 255)
    assert(output[1] == 0)
    assert(output[2] == 65)
    // A computed readonly array remains alive until the native call returns.
    assert(native_buffers(17, [65u8, 0u8, 255u8], ref output, 29) == 46)
    // The readonly view must observe writes through the writable alias.
    assert(native_alias(output, ref output) == 1)
    assert(output[0] == 91)
    let empty_input: [u8] = []
    var empty_output: [u8] = []
    assert(native_empty(empty_input, ref empty_output) == 71)
}

func main() {
    exercise_buffers()
    println("borrowed buffers")
}
'''

NATIVE = '''#include "lyric_native.h"

/* Generated declarations must agree with this flattened ABI. No Lyric array
   descriptor or ownership metadata is exposed. const expresses read permission;
   this trusted adapter neither retains pointers nor changes allocation. */
int32_t native_buffers(int32_t tag, const uint8_t *input, uint64_t input_length,
                       uint8_t *output, uint64_t output_length, int32_t tail)
{
    if (tag != 17 || tail != 29 || input_length != 3 || output_length != 3) {
        return -1;
    }
    if (input[0] != 65 || input[1] != 0 || input[2] != 255) {
        return -2;
    }
    output[0] = input[2];
    output[1] = input[1];
    output[2] = input[0];
    return tag + tail;
}

/* Nonexclusive borrows may alias. A hidden readonly copy fails this check. */
int32_t native_alias(const uint8_t *input, uint64_t input_length,
                     uint8_t *output, uint64_t output_length)
{
    if (input_length != 3 || output_length != 3) {
        return 0;
    }
    output[0] = 91;
    return input[0] == 91;
}

int32_t native_empty(const uint8_t *input, uint64_t input_length,
                     uint8_t *output, uint64_t output_length)
{
    /* Empty pointers may be null or nonnull; neither may be dereferenced. */
    (void)input;
    (void)output;
    return input_length == 0 && output_length == 0 ? 71 : -3;
}
'''


def run(command, root):
    return subprocess.run(command, cwd=root, capture_output=True, timeout=90)


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: borrowed_buffers.py COMPILER [COMPILER-ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric borrowed buffers ") as directory:
        root = pathlib.Path(directory)
        source = root / "main.ly"
        source.write_text(LYRIC, encoding="utf-8")
        adapter = root / "adapter.c"
        adapter.write_text(NATIVE, encoding="utf-8")
        negatives = [
            ("untrusted", 'extern "C" func consume(bytes: [u8]) -> i32\nfunc main() { consume([1u8]) }', "LYC306", "trusted ffi"),
            ("missing-ref", 'extern "C" func fill(bytes: ref [u8]) -> i32\nffi func inspect() { var bytes=[1u8]; fill(bytes) }\nfunc main() {}', "LYC325", "explicit ref"),
            ("immutable-write", 'extern "C" func fill(bytes: ref [u8]) -> i32\nffi func inspect() { let owner=[1u8]; let bytes=const ref owner; fill(ref bytes) }\nfunc main() {}', "LYC308", "immutable"),
        ]
        for writable in (False, True):
            mode = "ref " if writable else ""
            source_text = (f'extern "C" func consume(bytes: {mode}[u8], tail: i32) -> i32\n'
                      'func grow(bytes: ref [u8]) -> i32 { bytes.resize(20u64); return 0i32 }\n'
                      f'ffi func inspect() {{ var bytes=[1u8]; consume({mode}bytes, grow(ref bytes)) }}\n'
                      'func main() {}')
            negatives.append(("later-growth-" + str(writable), source_text, "LYC326", ""))
        for name, source_text, code, message in negatives:
            rejected = root / (name + ".ly")
            rejected.write_text(source_text)
            result = run([*compiler, "--check-library", str(rejected)], root)
            if (result.returncode != 1 or result.stdout
                    or code.encode() not in result.stderr or message.encode() not in result.stderr):
                raise AssertionError(f"{name}: expected {code} {message}: "
                                     f"{result.returncode}: {result.stdout!r} {result.stderr!r}")
            print("PASS borrowed buffer rejection", name)
        for flags in ([], ["--soa"], ["--debug"], ["--soa", "--debug"]):
            output = root / "program"
            built = run(compiler + [str(source), *flags, "--c-source", str(adapter),
                                    "-o", str(output)], root)
            assert (built.returncode, built.stdout, built.stderr) == (0, b"", b""), (
                flags, built.returncode, built.stdout, built.stderr)
            executed = run([str(output)], root)
            assert (executed.returncode, executed.stdout, executed.stderr) == (
                0, b"borrowed buffers\n", b""), (
                flags, executed.returncode, executed.stdout, executed.stderr)
            print("PASS borrowed buffers " + (" ".join(flags) or "default"))


if __name__ == "__main__":
    main()
