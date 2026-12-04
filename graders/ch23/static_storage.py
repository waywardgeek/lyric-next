#!/usr/bin/env python3
"""Retained static-backing allocation checks: DOTNET DLL [--soa] [--debug].

Intercept allocation calls in emitted C, not libc internals. Real allocation
wrappers count calls; a value-copy control proves instrumentation is active.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HEADER = r'''
#include <stdlib.h>
#include <stdio.h>
static unsigned allocations, releases;
static void *observed_malloc(size_t size) {
    allocations++;
    return malloc(size);
}
static void *observed_realloc(void *pointer, size_t size) {
    allocations++;
    return realloc(pointer, size);
}
static void observed_free(void *pointer) {
    if (pointer != NULL) { releases++; }
    free(pointer);
}
#define malloc observed_malloc
#define realloc observed_realloc
#define free observed_free
#define main generated_main
'''
TRAILER = r'''
#undef main
int main(void) {
    generated_main();
    fprintf(stderr, "%u %u\n", allocations, releases);
    return 0;
}
'''
PREFIX = '''
struct Row { bytes:[u8], count:i32 }
const rows:[Row] = [Row { bytes:[65u8,66u8], count:2i32 }]
'''
CASES = {
    'borrow-static': PREFIX + '''
func main() {
    let byte = const ref rows[0].bytes[1]
    let count = const ref rows[0].count
    assert(byte == 66u8)
    assert(count == 2i32)
}
''',
    'owned-copy-control': PREFIX + '''
func main() {
    var duplicate = copy rows
    duplicate[0].bytes[1] = 90u8
    let byte = const ref rows[0].bytes[1]
    assert(byte == 66u8)
    assert(duplicate[0].bytes[1] == 90u8)
}
''',
}


def checked(command):
    result = subprocess.run(command, capture_output=True, timeout=90)
    if result.returncode != 0:
        raise RuntimeError(f'{command!r}: exit {result.returncode}\n{result.stderr.decode(errors="replace")}')
    return result


def main():
    arguments = sys.argv[1:]
    options = [arg for arg in arguments if arg in ('--soa', '--debug')]
    compiler = [arg for arg in arguments if arg not in options]
    if not compiler:
        raise SystemExit('supply compiler command')
    with tempfile.TemporaryDirectory(prefix='ch23-storage-') as temporary:
        root = Path(temporary)
        for name, source in CASES.items():
            lyric = root / (name + '.ly')
            lyric.write_text(source)
            emitted = checked([*compiler, '--emit-c', *options, str(lyric)])
            if emitted.stderr:
                raise AssertionError(emitted.stderr)
            c_file = root / (name + '.c')
            c_file.write_bytes(HEADER.encode() + emitted.stdout + TRAILER.encode())
            for optimization in ('-O0', '-O2'):
                executable = root / (name + optimization)
                checked(['cc', '-std=c11', optimization, str(c_file), '-lm', '-o', str(executable)])
                result = checked([str(executable)])
                if result.stdout:
                    raise AssertionError(result.stdout)
                counts = result.stderr.decode().strip().split()
                if len(counts) != 2 or not all(value.isdecimal() for value in counts):
                    raise AssertionError(result.stderr)
                allocated, released = map(int, counts)
                if name == 'borrow-static':
                    assert (allocated, released) == (0, 0), counts
                else:
                    assert allocated > 0 and released > 0, counts
                print(f'PASS {name} {optimization}: allocations={allocated} releases={released}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
