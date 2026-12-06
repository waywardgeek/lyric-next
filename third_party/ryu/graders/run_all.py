#!/usr/bin/env python3
"""Run the retained Ryu port checks with immutable candidate inputs and receipts."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from candidate_environment import compiler_environment_hashes

SUITES = [
    'arithmetic', 'f32_interval', 'f32_scaling', 'f32_shortest',
    'wide_arithmetic', 'f64_shortest', 'shortest_text',
    'precision_arithmetic', 'fixed_text', 'scientific_text',
    'general_text', 'precision_vectors', 'allocations',
]
LAYOUTS = [('aos', []), ('soa', ['--soa']), ('aos-debug', ['--debug']),
           ('soa-debug', ['--soa', '--debug'])]


def hashes(root):
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob('*')) if path.is_file() and '__pycache__' not in path.parts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--compiler', required=True, type=Path)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--receipts', required=True, type=Path)
    args = parser.parse_args()
    candidate = args.candidate.resolve()
    compiler = args.compiler.resolve()
    grader_root = Path(__file__).resolve().parent
    args.receipts.mkdir(parents=True, exist_ok=False)
    before = hashes(candidate)
    receipt = {'candidate_before': before, 'compiler_sha256': hashlib.sha256(compiler.read_bytes()).hexdigest(),
               'graders_before': hashes(grader_root),
               'compiler_environment_before': compiler_environment_hashes(compiler), 'checks': []}
    receipt_path = args.receipts / 'manifest.json'
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    with tempfile.TemporaryDirectory(prefix='ryu-retained-') as directory:
        frozen = Path(directory) / 'candidate'
        shutil.copytree(candidate, frozen)
        campaigns = [('table-bounds', [sys.executable, str(grader_root / 'f32_table_bounds.py')])]
        for layout, options in LAYOUTS:
            for suite in SUITES:
                campaigns.append((f'{layout}-{suite}', [sys.executable, str(grader_root / (suite + '.py')),
                                  '--candidate', str(frozen), '--dotnet', args.dotnet,
                                  '--compiler', str(compiler), *options]))
        for name, command in campaigns:
            print('BEGIN', name, flush=True)
            with (args.receipts / (name + '.log')).open('wb') as output:
                result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT)
            (args.receipts / (name + '.exit')).write_text(str(result.returncode) + '\n')
            receipt['checks'].append({'name': name, 'command': command, 'exit_code': result.returncode})
            receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
            if result.returncode:
                raise SystemExit(f'FAILED {name}; see {args.receipts / (name + ".log")}')
            print('PASS', name, flush=True)
        assert hashes(frozen) == before, 'Frozen candidate was modified'
    receipt['candidate_after'] = hashes(candidate)
    receipt['graders_after'] = hashes(grader_root)
    assert receipt['candidate_after'] == before, 'Original candidate changed during campaign'
    assert receipt['graders_after'] == receipt['graders_before'], 'Grader inputs changed during campaign'
    assert hashlib.sha256(compiler.read_bytes()).hexdigest() == receipt['compiler_sha256']
    receipt['compiler_environment_after'] = compiler_environment_hashes(compiler)
    assert receipt['compiler_environment_after'] == receipt['compiler_environment_before'], 'Compiler environment changed'
    receipt['complete'] = True
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print('PASS all retained port checks; hashes unchanged', flush=True)


if __name__ == '__main__':
    main()
