#!/usr/bin/env python3
"""Development probe, NOT a Lyric implementation grader.

Run from any directory with Python 3 and a POSIX C11 compiler named cc.
Uses only disposable files and an anonymous pipe. Tests a proposed native-integer
normalization recipe against real headers; does not certify compiler lowering.
"""
import pathlib
import subprocess
import tempfile

SOURCE = r'''
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>

/* This experiment deliberately refuses targets outside the supported envelope.
   These assertions are prerequisites, not runtime range checks. */
_Static_assert(CHAR_BIT == 8, "eight-bit bytes required");
_Static_assert(sizeof(size_t) == sizeof(uint64_t), "probe requires 64-bit size_t");
_Static_assert(sizeof(ssize_t) == sizeof(int64_t), "probe requires 64-bit ssize_t");
_Static_assert((size_t)-1 > 0, "size_t must be unsigned");
_Static_assert((ssize_t)-1 < 0, "ssize_t must be signed");

/* Refusal leaves caller storage unchanged. No cast precedes the fit check. */
static int to_size(uint64_t source, size_t *destination)
{
    if (source > (uint64_t)SIZE_MAX) {
        return 0;
    }
    *destination = (size_t)source;
    return 1;
}

static int to_u32(int64_t source, uint32_t *destination)
{
    if (source < 0 || (uint64_t)source > UINT32_MAX) {
        return 0;
    }
    *destination = (uint32_t)source;
    return 1;
}

int main(void)
{
    size_t native_length = 19;
    if (!to_size(UINT32_MAX, &native_length)
        || native_length != (size_t)UINT32_MAX) {
        return 10;
    }
    printf("u32-to-size:ok\n");

    uint32_t result = 73;
    if (to_u32(-1, &result) || result != 73) {
        return 11;
    }
    if (to_u32((int64_t)UINT32_MAX + 1, &result) || result != 73) {
        return 12;
    }
    if (!to_u32(UINT32_MAX, &result) || result != UINT32_MAX) {
        return 13;
    }
    if (!to_u32(0, &result) || result != 0) {
        return 14;
    }
    printf("signed-to-u32:boundaries-and-preservation\n");

    /* A native output pointer must target native storage, never a cast pointer
       to a narrower Lyric destination. This models checked copy-back. */
    size_t native_output = (size_t)UINT32_MAX + 1;
    result = 73;
    uint64_t normalized_output = (uint64_t)native_output;
    if (normalized_output <= UINT32_MAX) {
        result = (uint32_t)normalized_output;
    }
    if (result != 73) {
        return 15;
    }
    printf("native-output:checked-before-store\n");

    int descriptors[2];
    if (pipe(descriptors) != 0) {
        return 16;
    }
    const uint8_t bytes[] = {65, 0, 255};
    if (!to_size(sizeof bytes, &native_length)) {
        return 17;
    }
    /* Real header supplies const void*, size_t and ssize_t; no replacement
       write prototype and no pointer casts. The call is evaluated once. */
    ssize_t native_result = write(descriptors[1], bytes, native_length);
    int saved_error = native_result < 0 ? errno : 0;
    int64_t normalized_result = (int64_t)native_result;
    if (saved_error != 0 || normalized_result != 3) {
        return 18;
    }
    uint8_t received[3];
    if (read(descriptors[0], received, sizeof received) != 3) {
        return 19;
    }
    if (received[0] != 65 || received[1] != 0 || received[2] != 255) {
        return 20;
    }
    if (close(descriptors[0]) != 0 || close(descriptors[1]) != 0) {
        return 21;
    }
    printf("write:binary-round-trip\n");

    native_result = write(-1, bytes, native_length);
    saved_error = native_result < 0 ? errno : 0;
    normalized_result = (int64_t)native_result;
    if (normalized_result != -1 || saved_error != EBADF) {
        return 22;
    }
    printf("write:error-captured\n");
    return 0;
}
'''

EXPECTED = ("u32-to-size:ok\n"
            "signed-to-u32:boundaries-and-preservation\n"
            "native-output:checked-before-store\n"
            "write:binary-round-trip\n"
            "write:error-captured\n")

with tempfile.TemporaryDirectory(prefix="lyric-native-conversion-") as directory:
    root = pathlib.Path(directory)
    source = root / "probe.c"
    source.write_text(SOURCE, encoding="utf-8")
    for optimization in ("-O0", "-O2"):
        executable = root / "probe"
        build = subprocess.run(
            ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", optimization,
             str(source), "-o", str(executable)],
            capture_output=True, text=True, timeout=30)
        assert build.returncode == 0, (build.returncode, build.stdout, build.stderr)
        assert build.stdout == "" and build.stderr == "", (build.stdout, build.stderr)
        run = subprocess.run([str(executable)], capture_output=True, text=True, timeout=10)
        assert (run.returncode, run.stdout, run.stderr) == (0, EXPECTED, ""), (
            run.returncode, run.stdout, run.stderr)
        print(f"PASS native conversion recipe {optimization}: five observation groups")
