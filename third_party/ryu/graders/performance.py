#!/usr/bin/env python3
"""Accept four matched unsafe/O3 workloads only after current numerical receipts.

This is a workload-specific elapsed-time gate, not a universal speed promise.
Run alone on an idle machine. Native formatting owns and frees its output too.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import run_all
from candidate_environment import compiler_environment_hashes


def validate_numerics(receipts: Path, candidate: Path, compiler: Path) -> None:
    """Require the full public suite and its unchanged source/compiler identity."""
    manifest = json.loads((receipts / 'manifest.json').read_text())
    expected = ['table-bounds']
    expected.extend(f'{layout}-{suite}' for layout, _ in run_all.LAYOUTS for suite in run_all.SUITES)
    checks = manifest['checks']
    if not manifest['complete'] or [check['name'] for check in checks] != expected:
        raise ValueError('numerical receipt does not contain the complete public suite')
    candidate_hashes = run_all.hashes(candidate)
    grader_hashes = run_all.hashes(Path(__file__).resolve().parent)
    for key, hashes in [('candidate', candidate_hashes), ('graders', grader_hashes)]:
        if manifest[f'{key}_before'] != hashes or manifest[f'{key}_after'] != hashes:
            raise ValueError(f'stale numerical receipt: {key} changed')
    if manifest['compiler_sha256'] != hashlib.sha256(compiler.read_bytes()).hexdigest():
        raise ValueError('stale numerical receipt: compiler changed')
    environment = compiler_environment_hashes(compiler)
    for key in ['compiler_environment_before', 'compiler_environment_after']:
        if manifest.get(key) != environment:
            raise ValueError('stale numerical receipt: compiler environment changed or absent')
    for check in checks:
        name = check['name']
        if check['exit_code'] != 0 or (receipts / f'{name}.exit').read_text().strip() != '0':
            raise ValueError(f'numerical check did not pass: {name}')
        if not (receipts / f'{name}.log').is_file():
            raise ValueError(f'missing numerical log: {name}')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True, help='library src directory')
    parser.add_argument('--compiler', type=Path, required=True, help='numerically verified Release lyric.dll')
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--upstream', type=Path, required=True, help='native Ryu directory containing d2s.c')
    parser.add_argument('--numerical-receipts', type=Path, required=True)
    parser.add_argument('--results', type=Path, required=True, help='new evidence directory')
    parser.add_argument('--seed', type=int, default=20261205)
    args = parser.parse_args()
    candidate = args.candidate.resolve()
    compiler = args.compiler.resolve()
    upstream = args.upstream.resolve()
    graders = Path(__file__).resolve().parent
    validate_numerics(args.numerical_receipts.resolve(), candidate, compiler)

    # Admission validates correctness before creating output or running timings.
    args.results.mkdir(parents=True, exist_ok=False)
    results = args.results.resolve()

    def snapshot() -> dict:
        return {
            'candidate': run_all.hashes(candidate),
            'graders': run_all.hashes(graders),
            'upstream': run_all.hashes(upstream),
            'compiler_sha256': hashlib.sha256(compiler.read_bytes()).hexdigest(),
            'compiler_environment': compiler_environment_hashes(compiler),
        }

    before = snapshot()
    receipt = {
        'complete': False,
        'passed': False,
        'threshold': 1.10,
        'samples': 9,
        'repeats': 2000,
        'seed': args.seed,
        'numerical_receipts': str(args.numerical_receipts.resolve()),
        'before': before,
        'commands': [],
    }
    try:
        for kind in ['core', 'text']:
            command = [
                sys.executable, str(graders / f'benchmark_{kind}.py'),
                '--candidate', str(candidate), '--compiler', str(compiler),
                '--dotnet', args.dotnet, '--upstream', str(upstream),
                '--unsafe', '--optimization', '3', '--samples', '9',
                '--repeats', '2000', '--seed', str(args.seed),
                '--artifacts', str(results / f'{kind}-build'),
                '--output', str(results / f'{kind}.json'),
            ]
            receipt['commands'].append(command)
            with (results / f'{kind}.log').open('w') as log:
                completed = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False)
            (results / f'{kind}.exit').write_text(f'{completed.returncode}\n')
            if completed.returncode != 0:
                raise RuntimeError(f'{kind} benchmark failed; inspect retained log')
        core = json.loads((results / 'core.json').read_text())
        text = json.loads((results / 'text.json').read_text())
        ratios = {
            'f32-shortest': core['widths']['32']['lyric_over_native'],
            'f64-shortest': core['widths']['64']['lyric_over_native'],
            'fixed-owned': text['results']['fixed']['lyric_over_native_owned'],
            'scientific-owned': text['results']['scientific']['lyric_over_native_owned'],
        }
        receipt['ratios'] = ratios
        receipt['complete'] = True
        receipt['passed'] = all(0 < ratio <= 1.10 for ratio in ratios.values())
    finally:
        receipt['after'] = snapshot()
        if receipt['after'] != before:
            receipt['passed'] = False
            receipt['input_error'] = 'comparison inputs changed during measurement'
        (results / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    for name, ratio in receipt['ratios'].items():
        print(f'{name}: {ratio:.4f}x native elapsed time (limit 1.1000x)')
    print('PASS' if receipt['passed'] else 'FAIL')
    return 0 if receipt['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
