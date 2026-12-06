#!/usr/bin/env python3
"""Count actual generated allocation calls and live bytes, not whole-process memory."""
import argparse
from candidate_environment import stage_candidate
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

SHIM = r'''
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
/* Header union preserves malloc's max_align_t alignment. Failure retains the
   old allocation exactly as realloc requires; accounting changes on success. */
typedef union { max_align_t alignment; struct { size_t size; } data; } probe_header;
static size_t probe_allocations, probe_reallocations, probe_frees;
static size_t probe_live, probe_bytes, probe_peak;
static void probe_account(size_t old_size, size_t new_size) {
    probe_bytes -= old_size;
    probe_bytes += new_size;
    if (probe_bytes > probe_peak) {
        probe_peak = probe_bytes;
    }
}
static void *probe_malloc(size_t size) {
    if (size > SIZE_MAX - sizeof(probe_header)) {
        return NULL;
    }
    probe_header *header = malloc(sizeof(probe_header) + size);
    if (!header) {
        return NULL;
    }
    header->data.size = size;
    ++probe_allocations;
    ++probe_live;
    probe_account(0, size);
    return header + 1;
}
static void probe_free(void *value) {
    if (!value) {
        return;
    }
    probe_header *header = (probe_header *)value - 1;
    probe_account(header->data.size, 0);
    --probe_live;
    ++probe_frees;
    free(header);
}
static void *probe_realloc(void *value, size_t size) {
    ++probe_reallocations;
    if (!value) {
        return probe_malloc(size);
    }
    if (!size) {
        probe_free(value);
        return NULL;
    }
    if (size > SIZE_MAX - sizeof(probe_header)) {
        return NULL;
    }
    probe_header *old = (probe_header *)value - 1;
    size_t old_size = old->data.size;
    probe_header *header = realloc(old, sizeof(probe_header) + size);
    if (!header) {
        return NULL;
    }
    header->data.size = size;
    probe_account(old_size, size);
    return header + 1;
}
#define malloc probe_malloc
#define realloc probe_realloc
#define free probe_free
#define main candidate_main
'''
FOOTER = r'''
#undef main
#undef malloc
#undef realloc
#undef free
int main(void) {
    int result = candidate_main();
    fprintf(stderr, "ALLOC %zu %zu %zu %zu %zu %zu\n", probe_allocations,
        probe_reallocations, probe_frees, probe_live, probe_bytes, probe_peak);
    return result;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--soa', action='store_true')
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    flags = (['--soa'] if args.soa else []) + (['--debug'] if args.debug else [])
    cases = {'core': '''var index: u32 = 1
    while index < 255 {
        let small = ryu.shortest32(1, index)
        assert(small.significand > 0)
        index += 1
    }
    var wide_index: u32 = 1
    while wide_index < 2047 {
        let large = ryu.shortest64(1, wide_index)
        assert(large.significand > 0)
        wide_index += 1
    }
    assert(ryu.shortest32(1, 0).significand > 0)
    assert(ryu.shortest64(1, 0).significand > 0)'''}
    for name, expression in {
        'shortest': 'ryu.shortest64_bits(1)',
        'fixed': 'ryu.fixed64_bits(1, 1080)',
        'scientific': 'ryu.scientific64_bits(1, 1080)',
        'general': 'ryu.general64_bits(1, 1080)',
    }.items():
        cases[name] = 'let text = ' + expression + '\n    assert(len(text) > 0)'
    with tempfile.TemporaryDirectory(prefix='ryu-allocations-') as directory:
        root = Path(directory)
        staged_compiler = stage_candidate(root, Path(args.compiler), args.candidate)
        for name, body in cases.items():
            program = root / 'main.ly'
            program.write_text('alias std.ryu as ryu\nfunc main() {\n    ' + body + '\n}\n')
            emitted = subprocess.run([args.dotnet, str(staged_compiler), '--emit-c'] + flags + [str(program)],
                                     capture_output=True, text=True, timeout=300)
            assert emitted.returncode == 0 and not emitted.stderr, emitted
            text = emitted.stdout
            # Includes must precede macros, so C library declarations are not
            # renamed. This is the same boundary used by Chapter 23's grader.
            includes = list(re.finditer(r'^#include[^\n]*\n', text, re.M))
            assert includes
            position = includes[-1].end()
            instrumented = text[:position] + SHIM + text[position:] + FOOTER
            source = root / 'probe.c'
            source.write_text(instrumented)
            executable = root / 'probe'
            compiled = subprocess.run(['cc', '-std=c11', '-O2', str(source), '-lm', '-o', str(executable)], capture_output=True, timeout=300)
            assert compiled.returncode == 0, compiled
            run = subprocess.run([str(executable)], capture_output=True, text=True, timeout=60)
            assert run.returncode == 0 and not run.stdout, run
            match = re.fullmatch(r'ALLOC (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)\n', run.stderr)
            assert match, run
            allocations, reallocations, frees, live, live_bytes, peak = map(int, match.groups())
            assert live == 0 and live_bytes == 0, (name, match.groups())
            if name == 'core':
                assert allocations == reallocations == frees == peak == 0, match.groups()
            else:
                assert allocations > 0 and frees == allocations and peak > 0, match.groups()
            print(f'PASS {name}: allocations={allocations} reallocations={reallocations} frees={frees} peak-generated-bytes={peak}')


if __name__ == '__main__':
    main()
