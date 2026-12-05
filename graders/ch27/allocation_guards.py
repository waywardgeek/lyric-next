#!/usr/bin/env python3
"""Check generated allocation guards, not allocator implementation details.

Usage: python3 graders/ch27/allocation_guards.py DOTNET ABSOLUTE_LYRIC_DLL
Requires a local C11 compiler (CC, default cc). Uses disposable temporary files.
The fake allocator always returns null. Unsafe probes inspect the null result;
they never dereference it or execute an overflowing allocation request.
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
                    assert (message in preprocessed.stdout) == (not unsafe), (unsafe, message)
                checks += 1
                for operation in ["new", "reserve"]:
                    # Include the actual emitted runtime, replacing only its external
                    # allocation boundary. stdlib is included before macro replacement.
                    setup = '''#include <stdlib.h>
static void *failed_malloc(size_t size) { (void)size; return NULL; }
static void *failed_realloc(void *old, size_t size) {
    (void)old; (void)size; return NULL;
}
#define malloc failed_malloc
#define realloc failed_realloc
#define main lyric_program_main
#include "generated.c"
#undef main
#undef malloc
#undef realloc
int main(void) {
'''
                    if operation == "new":
                        body = '    ly_array value = ly_array_new(1, 1, "probe", 1, 1);\n'
                    else:
                        body = '    ly_array value = {0};\n    ly_array_reserve(&value, 1, 1, "probe", 1, 1);\n'
                    harness.write_text(setup + body + "    return value.data == NULL ? 0 : 2;\n}\n")
                    for optimization in ["-O0", "-O2"]:
                        build = run(cc + ["-std=c11", optimization, str(harness), "-o", str(executable)])
                        assert build.returncode == 0, build.stderr
                        execution = run([str(executable)])
                        assert not execution.stdout, execution
                        if unsafe:
                            assert execution.returncode == 0 and not execution.stderr, execution
                        else:
                            assert execution.returncode == 1, execution
                            assert b"LYR008: out of memory" in execution.stderr, execution
                        checks += 1
    print(f"allocation guards: {checks}/{checks} passed")


if __name__ == "__main__":
    main()
