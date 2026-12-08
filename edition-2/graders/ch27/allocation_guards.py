#!/usr/bin/env python3
"""Check generated allocation guards, not allocator implementation details.

Usage: python3 graders/ch27/allocation_guards.py DOTNET ABSOLUTE_LYRIC_DLL
Requires a local C11 compiler (CC, default cc). Uses disposable temporary files.
The fake allocator returns null at the real allocation boundary. Both safe and
unsafe modes must reject allocation failure and size overflow before dereferencing
storage. Ordinary assertion/IEEE validation policy remains independent.
"""
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


def run(command):
    return subprocess.run(command, capture_output=True, timeout=60)


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit(__doc__)
    cc = shlex.split(os.environ.get("CC", "cc"))
    checks = 0
    with tempfile.TemporaryDirectory(prefix="lyric-allocation-guards-") as directory:
        root = Path(directory)
        source = root / "main.ly"
        source.write_text("func main() {}\n")
        generated = root / "generated.c"
        harness = root / "harness.c"
        executable = root / "probe"
        for layout in [[], ["--soa"]]:
            for unsafe in [False, True]:
                options = ["--unsafe"] if unsafe else []
                emission = run(compiler + ["--emit-c"] + options + layout + [str(source)])
                assert emission.returncode == 0 and not emission.stderr, emission
                generated.write_bytes(emission.stdout)
                # Test preprocessing, before C optimization can erase dead checks.
                preprocessed = run(cc + ["-std=c11", "-E", "-P", str(generated)])
                assert preprocessed.returncode == 0, preprocessed.stderr
                for message in [
                    b"LYR007: array allocation size overflow",
                    b"LYR008: out of memory",
                    b"requires IEEE binary32 integer-compatible bit encoding",
                    b"requires IEEE binary64 integer-compatible bit encoding",
                    b"static ly_unit ly_assert(",
                ]:
                    allocation_guard = message.startswith((b"LYR007:", b"LYR008:"))
                    required = allocation_guard or not unsafe
                    assert (message in preprocessed.stdout) == required, (unsafe, message)
                checks += 1
                for operation in ["new", "reserve", "new-overflow", "reserve-overflow", "empty"]:
                    # Include the real emitted runtime. The fake controls allocation
                    # failure without huge requests; overflow must never reach it.
                    setup = '''#include <stdlib.h>
static int allocation_calls;
static void *failed_malloc(size_t size) {
    (void)size;
    allocation_calls += 1;
    return NULL;
}
static void *failed_realloc(void *old, size_t size) {
    (void)old;
    (void)size;
    allocation_calls += 1;
    return NULL;
}
#define malloc failed_malloc
#define realloc failed_realloc
#define main lyric_program_main
#include "generated.c"
#undef main
#undef malloc
#undef realloc
static ly_array value;
static void *old_data;
static int expected_calls;
static void observe_exit(void) {
    int preserved = value.data == old_data && value.length == 1 && value.capacity == 1;
    int calls_match = allocation_calls == expected_calls;
    puts(preserved && calls_match ? "preserved" : "corrupt");
}
int main(void) {
'''
                    expected_output = b""
                    if operation.startswith("reserve"):
                        # Real malloc initializes the old buffer. Failed realloc
                        # must leave that allocation and its descriptor intact.
                        body = '''    old_data = malloc(1);
    if (old_data == NULL) return 3;
    value = (ly_array){old_data, 1, 1};
    if (atexit(observe_exit) != 0) return 4;
'''
                        expected_output = b"preserved\n"
                        overflow = operation.endswith("overflow")
                        body += f"    expected_calls = {0 if overflow else 1};\n"
                        count = "UINT64_MAX" if overflow else "2"
                        size = "2" if overflow else "1"
                        body += f'    ly_array_reserve(&value, {count}, {size}, "probe", 1, 1);\n'
                    elif operation == "empty":
                        body = '''    value = ly_array_new(0, 1, "probe", 1, 1);
    ly_array_reserve(&value, 0, 1, "probe", 1, 1);
    return value.data == NULL && value.length == 0 && value.capacity == 0 && allocation_calls == 0 ? 0 : 5;
'''
                    else:
                        count = "UINT64_MAX" if operation.endswith("overflow") else "1"
                        size = "2" if operation.endswith("overflow") else "1"
                        body = f'    value = ly_array_new({count}, {size}, "probe", 1, 1);\n'
                    harness.write_text(setup + body + "    return 2;\n}\n")
                    for optimization in ["-O0", "-O2"]:
                        build = run(cc + ["-std=c11", optimization, str(harness), "-o", str(executable)])
                        assert build.returncode == 0, build.stderr
                        execution = run([str(executable)])
                        assert execution.stdout == expected_output, execution
                        if operation == "empty":
                            assert execution.returncode == 0 and not execution.stderr, execution
                        else:
                            diagnostic = b"LYR007: array allocation size overflow" if operation.endswith("overflow") else b"LYR008: out of memory"
                            assert execution.returncode == 1, execution
                            assert diagnostic in execution.stderr, execution
                        checks += 1
    print(f"allocation guards: {checks}/{checks} passed")


if __name__ == "__main__":
    main()
