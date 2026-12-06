#!/usr/bin/env python3
"""Measured core-only comparison; no universal speed threshold or speed claim."""
import argparse
from candidate_environment import stage_candidate
import hashlib
import json
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import tempfile

TIMER = '''#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <time.h>
#include <stdlib.h>
uint64_t bench_nanoseconds(void) {
    struct timespec timestamp;
    if (clock_gettime(CLOCK_MONOTONIC, &timestamp) != 0) abort();
    return (uint64_t)timestamp.tv_sec * UINT64_C(1000000000) + (uint64_t)timestamp.tv_nsec;
}
'''


def run(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=300)
    assert result.returncode == 0 and not result.stderr, result
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--upstream', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repeats', type=int, default=128)
    parser.add_argument('--samples', type=int, default=5)
    parser.add_argument('--unsafe', '--unsafe-diagnostic', dest='unsafe', action='store_true')
    parser.add_argument('--optimization', type=int, choices=range(4), default=2)
    parser.add_argument('--seed', type=int, default=20261205)
    parser.add_argument('--artifacts', type=Path)
    args = parser.parse_args()
    assert args.repeats > 0 and args.samples >= 3
    schedule = random.Random(args.seed)
    if args.artifacts:
        args.artifacts.mkdir(parents=True, exist_ok=False)
    report = dict(platform=platform.platform(), machine=platform.machine(),
                  compiler_sha256=hashlib.sha256(args.compiler.read_bytes()).hexdigest(),
                  cc=run(['cc', '--version']).splitlines()[0], c_flags=['-std=c11', f'-O{args.optimization}'], lyric_flags=['--emit-c', f'-O{args.optimization}', *(['--unsafe'] if args.unsafe else [])],
                  lyric_mode=('unsafe AoS' if args.unsafe else 'safe AoS'), repetitions=args.repeats,
                  inputs=2048, samples=args.samples, widths={},
                  candidate_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.candidate.glob('*.ly'))},
                  upstream_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.upstream.glob('*')) if p.is_file()})
    with tempfile.TemporaryDirectory(prefix='ryu-core-benchmark-') as directory:
        root = Path(directory)
        staged_compiler = stage_candidate(root, Path(args.compiler), args.candidate)
        shutil.copytree(args.upstream.resolve(), root / 'ryu')
        (root / 'timer.c').write_text(TIMER)
        for width, fraction_bits, exponent_limit, source_file, native_type, native_func in [
            (32, 23, 255, 'f2s.c', 'floating_decimal_32', 'f2d'),
            (64, 52, 2047, 'd2s.c', 'floating_decimal_64', 'd2d'),
        ]:
            generator = random.Random(0x7259 + width)
            rows = []
            for index in range(2048):
                exponent = index % exponent_limit
                mantissa = generator.getrandbits(fraction_bits)
                if exponent == 0 and mantissa == 0:
                    mantissa = 1
                rows.append((mantissa, exponent))
            lyric = ['alias std.ryu as ryu', 'extern "C" func bench_nanoseconds() -> u64;',
                     'ffi func now() -> u64 { return bench_nanoseconds() }',
                     f'const inputs: [(u{width}, u32)] = [']
            lyric += [f'    ({m}u{width}, {e}u32),' for m,e in rows]
            lyric += [']', 'func main() {', '    var checksum: u64 = 0', '    let start = now()',
                      '    var repeat: u32 = 0', f'    while repeat < {args.repeats}u32 {{',
                      '        var index: u64 = 0', '        while index < 2048 {',
                      '            let item = const ref inputs[index]',
                      f'            let answer = ryu.shortest{width}(item.0, item.1)',
                      '            checksum !+= answer.significand as u64',
                      '            checksum !+= (answer.exponent + 400) as u64',
                      '            index += 1', '        }', '        repeat += 1', '    }',
                      '    let elapsed = now() - start', '    println(to_string(elapsed))',
                      '    println(to_string(checksum))', '}']
            program = root / 'main.ly'
            program.write_text('\n'.join(lyric) + '\n')
            emitted = run([args.dotnet, str(staged_compiler), '--emit-c', f'-O{args.optimization}'] + (['--unsafe'] if args.unsafe else []) + [str(program)])
            (root / 'candidate.c').write_text(emitted)
            native = ['#include <stdio.h>', '#include <inttypes.h>', f'#include "ryu/{source_file}"',
                      'extern uint64_t bench_nanoseconds(void);',
                      f'static const uint{width}_t mantissas[] = {{' + ','.join(str(m) for m,e in rows) + '};',
                      'static const uint32_t exponents[] = {' + ','.join(str(e) for m,e in rows) + '};',
                      'int main(void) {', 'uint64_t checksum = 0;', 'uint64_t start = bench_nanoseconds();',
                      f'for (uint32_t repeat = 0; repeat < {args.repeats}; ++repeat) {{',
                      'for (uint32_t index = 0; index < 2048; ++index) {',
                      f'{native_type} answer = {native_func}(mantissas[index], exponents[index]);',
                      'checksum += answer.mantissa;', 'checksum += (uint64_t)(answer.exponent + 400);', '}}',
                      'uint64_t elapsed = bench_nanoseconds() - start;',
                      'printf("%" PRIu64 "\\n%" PRIu64 "\\n", elapsed, checksum);', 'return 0;', '}']
            (root / 'native.c').write_text('\n'.join(native) + '\n')
            executables = {}
            for label, c_file in [('lyric', 'candidate.c'), ('native', 'native.c')]:
                executable = root / label
                run(['cc', '-std=c11', f'-O{args.optimization}', '-I', str(root), str(root / c_file), str(root / 'timer.c'), '-lm', '-o', str(executable)])
                executables[label] = executable
            values = dict(lyric=[], native=[])
            orders = []
            checksum = None
            # Warm each executable once; randomize measured order to reduce
            # systematic drift. No timer or speed result is a correctness test.
            for iteration in range(args.samples + 1):
                order = ['lyric', 'native']
                schedule.shuffle(order)
                if iteration:
                    orders.append(order.copy())
                for label in order:
                    lines = run([str(executables[label])]).splitlines()
                    assert len(lines) == 2
                    elapsed, observed = map(int, lines)
                    assert elapsed > 0
                    if checksum is None:
                        checksum = observed
                    assert checksum == observed, (width, label, observed, checksum)
                    if iteration:
                        values[label].append(elapsed)
            medians = {label:statistics.median(items) for label,items in values.items()}
            entry = dict(nanoseconds=values, median_nanoseconds=medians,
                         lyric_over_native=medians['lyric']/medians['native'], checksum=checksum)
            entry['sample_orders'] = orders
            report['widths'][str(width)] = entry
            if args.artifacts:
                shutil.copytree(root, args.artifacts / f'f{width}')
            print(f'{width}-bit: Lyric/native median ratio {entry["lyric_over_native"]:.3f}; matching checksum {checksum}', flush=True)
    report['unsafe'] = args.unsafe
    report['lyric_optimization'] = f'O{args.optimization}'
    report['c_optimization'] = f'O{args.optimization}'
    report['seed'] = args.seed
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print('Saved measured result:', args.output)


if __name__ == '__main__':
    main()
