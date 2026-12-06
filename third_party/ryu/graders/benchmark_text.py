#!/usr/bin/env python3
"""Measure owned precision text against pinned native buffered/owned APIs.

No speed threshold. All timings include an identical byte checksum. Compilation,
startup, and printing are outside the timed interval. This is not a numerics grader.
"""
import argparse
from candidate_environment import stage_candidate
import hashlib
import json
from pathlib import Path
import platform
import random
import shutil
import statistics
import tempfile

from benchmark_core import TIMER, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--upstream', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repeats', type=int, default=16)
    parser.add_argument('--samples', type=int, default=5)
    parser.add_argument('--unsafe', action='store_true')
    parser.add_argument('--optimization', type=int, choices=range(4), default=2)
    parser.add_argument('--seed', type=int, default=20261205)
    parser.add_argument('--artifacts', type=Path)
    args = parser.parse_args()
    assert args.repeats > 0 and args.samples >= 3
    schedule = random.Random(args.seed)
    if args.artifacts:
        args.artifacts.mkdir(parents=True, exist_ok=False)
    generator = random.Random(72591)
    rows = []
    for index in range(256):
        # Broad finite magnitudes, both signs; no special spelling differences.
        exponent = (index * 37) % 2047
        bits = (generator.getrandbits(1) << 63) | (exponent << 52) | generator.getrandbits(52)
        precision = [0, 2, 6, 17, 50, 100][index % 6]
        rows.append((bits, precision))
    report = {
        'platform': platform.platform(),
        'cc': run(['cc', '--version']).splitlines()[0],
        'flags': ['-std=c11', f'-O{args.optimization}'],
        'lyric_flags': ['--emit-c', f'-O{args.optimization}', *(['--unsafe'] if args.unsafe else [])],
        'mode': ('unsafe' if args.unsafe else 'safe') + ' AoS; owned Lyric versus buffered and owned native',
        'includes': 'conversion, allocation/cleanup where owned, and every-byte checksum',
        'compiler_sha256': hashlib.sha256(args.compiler.read_bytes()).hexdigest(),
        'candidate_hashes': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.candidate.glob('*.ly'))},
        'upstream_hashes': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.upstream.iterdir()) if p.is_file()},
        'inputs': len(rows), 'repeats': args.repeats, 'samples': args.samples, 'results': {},
    }
    with tempfile.TemporaryDirectory(prefix='ryu-text-benchmark-') as directory:
        root = Path(directory)
        staged_compiler = stage_candidate(root, Path(args.compiler), args.candidate)
        shutil.copytree(args.upstream.resolve(), root / 'ryu')
        (root / 'timer.c').write_text(TIMER)
        for mode, native_name in [('fixed', 'd2fixed'), ('scientific', 'd2exp')]:
            lines = ['alias std.ryu as ryu', 'extern "C" func bench_nanoseconds() -> u64;',
                     'ffi func now() -> u64 { return bench_nanoseconds() }',
                     'const inputs: [(u64, u32)] = [']
            lines += [f'    ({bits}u64, {precision}u32),' for bits, precision in rows]
            lines += [']', 'func main() {', '    var checksum: u64 = 0', '    let start = now()',
                      '    var repeat: u32 = 0', f'    while repeat < {args.repeats}u32 {{',
                      '        var index: u64 = 0', '        while index < 256 {',
                      '            let item = const ref inputs[index]',
                      f'            let text = ryu.{mode}64_bits(item.0, item.1)',
                      '            for byte in text {', '                checksum = (checksum !* 33) !+ (byte as u64)',
                      '            }', '            index += 1', '        }', '        repeat += 1', '    }',
                      '    let elapsed = now() - start', '    println(to_string(elapsed))',
                      '    println(to_string(checksum))', '}']
            program = root / 'main.ly'
            program.write_text('\n'.join(lines) + '\n')
            emit_command = [args.dotnet, str(staged_compiler), '--emit-c', f'-O{args.optimization}']
            if args.unsafe:
                emit_command.append('--unsafe')
            emit_command.append(str(program))
            (root / 'candidate.c').write_text(run(emit_command))
            executables = {}
            for policy in ['buffered', 'owned']:
                # 309 integer digits + point + 100 fractional digits + sign/NUL
                # fit comfortably. Ryu's owned API chooses its own allocation.
                conversion = (f'char *text = {native_name}(value, precisions[index]);\n'
                              'size_t length = strlen(text);') if policy == 'owned' else (
                                  f'int length = {native_name}_buffered_n(value, precisions[index], buffer);\n'
                                  'char *text = buffer;')
                cleanup = 'free(text);' if policy == 'owned' else ''
                source = '\n'.join([
                    '#include <stdio.h>', '#include <inttypes.h>', '#include <string.h>',
                    '#include "ryu/d2fixed.c"', 'extern uint64_t bench_nanoseconds(void);',
                    'static const uint64_t inputs[] = {' + ','.join(f'UINT64_C({b})' for b, p in rows) + '};',
                    'static const uint32_t precisions[] = {' + ','.join(str(p) for b, p in rows) + '};',
                    'int main(void) {', 'uint64_t checksum = 0;', 'char buffer[512];',
                    'uint64_t start = bench_nanoseconds();',
                    f'for (uint32_t repeat = 0; repeat < {args.repeats}; ++repeat) {{',
                    'for (uint32_t index = 0; index < 256; ++index) {',
                    'double value; memcpy(&value, &inputs[index], sizeof(value));', conversion,
                    'for (size_t position = 0; position < (size_t)length; ++position) {',
                    'checksum = checksum * 33 + (unsigned char)text[position];', '}', cleanup, '}}',
                    'uint64_t elapsed = bench_nanoseconds() - start;',
                    'printf("%" PRIu64 "\\n%" PRIu64 "\\n", elapsed, checksum);', 'return 0;', '}',
                ])
                (root / f'{policy}.c').write_text(source + '\n')
            for label, filename in [('lyric', 'candidate.c'), ('buffered', 'buffered.c'), ('owned', 'owned.c')]:
                executable = root / label
                run(['cc', '-std=c11', f'-O{args.optimization}', '-I', str(root), str(root / filename), str(root / 'timer.c'), '-lm', '-o', str(executable)])
                executables[label] = executable
            observations = {label: [] for label in executables}
            checksum = None
            labels = list(executables)
            orders = []
            for iteration in range(args.samples + 1):
                order = labels.copy()
                schedule.shuffle(order)
                if iteration:
                    orders.append(order.copy())
                for label in order:
                    output = run([str(executables[label])]).splitlines()
                    assert len(output) == 2, output
                    elapsed, observed = map(int, output)
                    assert elapsed > 0
                    if checksum is None:
                        checksum = observed
                    assert observed == checksum, (mode, label, observed, checksum)
                    if iteration:
                        observations[label].append(elapsed)
            medians = {label: statistics.median(values) for label, values in observations.items()}
            report['results'][mode] = {
                'sample_orders': orders,
                'nanoseconds': observations, 'median_nanoseconds': medians, 'checksum': checksum,
                'lyric_over_native_buffered': medians['lyric'] / medians['buffered'],
                'lyric_over_native_owned': medians['lyric'] / medians['owned'],
            }
            print(mode, report['results'][mode], flush=True)
            if args.artifacts:
                shutil.copytree(root, args.artifacts / mode)
    report['unsafe'] = args.unsafe
    report['lyric_optimization'] = f'O{args.optimization}'
    report['c_optimization'] = f'O{args.optimization}'
    report['seed'] = args.seed
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print('Saved measured result:', args.output)


if __name__ == '__main__':
    main()
