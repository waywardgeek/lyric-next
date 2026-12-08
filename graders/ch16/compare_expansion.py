#!/usr/bin/env python3
"""Reproducible generator/handwritten comparisons; timings are not grading gates.

Supply an empty output directory: retained Lyric/C/executables and JSON are evidence.
Static helper call-site counts are NOT dynamic allocation or reference-count totals.
Process timings include startup, list construction, and teardown in both variants.
"""
import argparse
import json
import os
import re
import statistics
import subprocess
import time
from pathlib import Path

from generators import MAINTAINED_LIST


def sources(scale):
    numeric_prefix = '''func numbers(stop:u32) -> gen u32 {
    var index=0u32
    while index<stop { yield index; index+=1u32 }
}
'''
    numeric_body = 'total+=number%7u32'
    numeric_loops = {
        'generator': 'for number in numbers(1000000u32) { ' + numeric_body + ' }',
        'handwritten': '''var number=0u32
        while number<1000000u32 {
            ''' + numeric_body + '''
            number+=1u32
        }''',
    }
    traversal_loops = {
        'generator': 'for child in children(parent) { total+=child.number }',
        'handwritten': '''var current=parent.first
        while current!=null {
            let child=current!
            total+=child.number
            current=current!.next
        }''',
    }
    result = {}
    for variant, loop in numeric_loops.items():
        result[('numeric', variant)] = numeric_prefix + '''func main() {
    var total=0u32
    ''' + loop + '''
    if total==2999997u32 { print("OK") }
}
'''
    for variant, loop in traversal_loops.items():
        result[('list', variant)] = MAINTAINED_LIST + '''func main() {
    let parent=Parent()
    var index=0u32
    while index<1000u32 {
        parent.append(Child(index%7u32))
        index+=1u32
    }
    var total=0u32
    var repetition=0u32
    while repetition<1000u32 {
        ''' + loop + '''
        repetition+=1u32
    }
    if total==2997000u32 { print("OK") }
    parent.destroy()
}
'''
    # Same copied child binding and traversal; only membership ownership differs.
    for variant in traversal_loops:
        ordinary = result[('list', variant)]
        if ordinary.count('class Child {') != 1 or ordinary.count(
                'relation DoublyLinkedList<Parent,Child> owns') != 1:
            raise RuntimeError('maintained-list fixture contract changed')
        counted = ordinary.replace('class Child {', 'value class Child {')
        counted = counted.replace('relation DoublyLinkedList<Parent,Child> owns',
                                  'relation DoublyLinkedList<Parent,Child> refs')
        result[('counted-list', variant)] = counted
    numeric_count = 1000000 * scale
    numeric_sum = (numeric_count // 7) * 21 + sum(range(numeric_count % 7))
    for key, source in result.items():
        if key[0] == 'numeric':
            source = source.replace('1000000u32', f'{numeric_count}u32')
            source = source.replace('2999997u32', f'{numeric_sum}u32')
        else:
            source = source.replace('repetition<1000u32',
                                    f'repetition<{1000 * scale}u32')
            source = source.replace('2997000u32', f'{2997000 * scale}u32')
        result[key] = source
    return result


def checked(command, **kwargs):
    result = subprocess.run(command, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=120, **kwargs)
    if result.returncode != 0:
        raise RuntimeError(f'{command!r}: exit {result.returncode}\n'
                           + result.stderr.decode(errors='replace'))
    return result


def inspect_c(text):
    # Preserve exact helper names for inspection, rather than treating a regex
    # category as proof of dynamic ownership behavior or abstraction overhead.
    definitions = re.findall(r'^static [^\n;{}]+ (ly_s\d+)\([^\n]*\)\n\{',
                             text, re.MULTILINE)
    calls = re.findall(r'\b(ly_\w+)\s*\(', text)
    return {
        'source_function_definitions': len(definitions),
        'helper_occurrences_including_declarations': {
            name: calls.count(name) for name in sorted(set(calls))
            if any(part in name for part in ('alloc', 'retain', 'release', 'ref'))
        },
        'c_bytes': len(text.encode()),
    }


def instrument(text):
    """Count real calls in a separate diagnostic binary, never in timed code.

    Wrappers precede the macros so their own libc calls do not recurse. Source
    entry counting includes constructors/destructors, making identical setup and
    teardown important. Count actual refcount changes, not empty-holder releases.
    """
    prefix = '''#include <stdio.h>
#include <stdlib.h>
static unsigned long long allocation_calls;
static unsigned long long source_calls;
static unsigned long long retain_operations;
static unsigned long long release_operations;
static void *counted_malloc(size_t size) {
    allocation_calls++;
    return malloc(size);
}
static void *counted_realloc(void *pointer, size_t size) {
    allocation_calls++;
    return realloc(pointer, size);
}
#define malloc counted_malloc
#define realloc counted_realloc
'''
    text = re.sub(
        r'(^static [^\n;{}]+ ly_s\d+\([^\n]*\)\n\{)',
        r'\1\n    source_calls++;', text, flags=re.MULTILINE,
    )
    # Instrument the actual operations after null/overflow guards. Initial count
    # and finalization hold restoration are not retain operations.
    text = text.replace('*references += 1;',
                        '*references += 1; retain_operations++;')
    text = text.replace('*references -= 1;',
                        '*references -= 1; release_operations++;')
    # Register reporting at entry so it observes normal generated-main cleanup.
    marker = 'int main(void)\n{'
    if text.count(marker) != 1:
        raise RuntimeError('expected one generated main wrapper')
    reporter = '''static void comparison_report(void) {
    fprintf(stderr, "COUNTS %llu %llu %llu %llu\\n", allocation_calls, source_calls,
            retain_operations, release_operations);
}
'''
    text = text.replace(marker, reporter + marker + '\n    atexit(comparison_report);')
    return prefix + text


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--soa', action='store_true')
    parser.add_argument('--samples', type=int, default=7)
    parser.add_argument('--scale', type=int, default=1)
    parser.add_argument('compiler', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.compiler
    if command and command[0] == '--':
        command = command[1:]
    if not command or args.samples < 1 or not 1 <= args.scale <= 100:
        parser.error('compiler command, positive samples, and scale 1..100 required')
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        parser.error('output directory must be empty to preserve earlier evidence')
    report = {'layout': 'soa' if args.soa else 'aos',
              'samples': args.samples, 'scale': args.scale,
              'compiler': command, 'cases': {},
              'timing_scope': 'whole process, including setup and teardown',
              'clang': checked(['clang', '--version']).stdout.decode()}
    options = ['--soa'] if args.soa else []
    for (workload, variant), source in sources(args.scale).items():
        stem = f'{workload}-{variant}'
        path = args.output / (stem + '.ly')
        path.write_text(source)
        emitted = checked(command + ['--emit-c'] + options + [str(path)])
        if emitted.stderr:
            raise RuntimeError(emitted.stderr.decode(errors='replace'))
        c_path = path.with_suffix('.c')
        c_path.write_bytes(emitted.stdout)
        entry = inspect_c(emitted.stdout.decode())
        instrumented_path = args.output / (stem + '-instrumented.c')
        instrumented_path.write_text(instrument(emitted.stdout.decode()))
        instrumented_executable = args.output / (stem + '-instrumented')
        checked(['clang', '-std=c11', '-O0', str(instrumented_path),
                 '-o', str(instrumented_executable), '-lm'])
        observed = checked([str(instrumented_executable)])
        counts = re.fullmatch(rb'COUNTS ([0-9]+) ([0-9]+) ([0-9]+) ([0-9]+)\n', observed.stderr)
        if observed.stdout != b'OK' or counts is None:
            raise RuntimeError(f'{stem}: instrumented checksum/counter mismatch')
        entry['dynamic_counts'] = {
            'malloc_realloc_calls': int(counts[1]),
            'source_function_entries': int(counts[2]),
            'retain_operations': int(counts[3]),
            'release_operations': int(counts[4]),
        }
        if workload == 'counted-list' and (int(counts[3]) == 0 or int(counts[4]) == 0):
            raise RuntimeError('counted fixture did not exercise ownership counters')
        entry['optimization'] = {}
        for optimization in ('-O0', '-O2'):
            executable = args.output / (stem + optimization)
            checked(['clang', '-std=c11', optimization, str(c_path),
                     '-o', str(executable), '-lm'], env=os.environ.copy())
            times = []
            # One untimed warmup also verifies expected output before timing.
            for sample in range(args.samples + 1):
                start = time.perf_counter()
                outcome = checked([str(executable)])
                elapsed = time.perf_counter() - start
                if outcome.stdout != b'OK' or outcome.stderr:
                    raise RuntimeError(f'{stem} {optimization}: checksum/output mismatch')
                if sample != 0:
                    times.append(elapsed)
            entry['optimization'][optimization] = {
                'seconds': times, 'median_seconds': statistics.median(times),
            }
        report['cases'][stem] = entry
        print(f'PASS {stem}: checksum at O0/O2', flush=True)
    (args.output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    for workload in ('numeric', 'list', 'counted-list'):
        for optimization in ('-O0', '-O2'):
            measurements = [report['cases'][f'{workload}-{variant}']['optimization']
                            [optimization]['median_seconds']
                            for variant in ('generator', 'handwritten')]
            print(f'{workload} {optimization}: generator {measurements[0]:.6f}s; '
                  f'handwritten {measurements[1]:.6f}s; '
                  f'ratio {measurements[0] / measurements[1]:.3f}')
    return 0


if __name__ == '__main__':
    raise SystemExit(run())
