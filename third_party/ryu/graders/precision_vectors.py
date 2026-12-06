#!/usr/bin/env python3
"""Execute all pinned precision fixtures; independently validate every expected result."""
import argparse
from candidate_environment import stage_candidate
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import fixed_text
import scientific_text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--compiler', required=True, type=Path)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--soa', action='store_true')
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    rows = json.loads((Path(__file__).parent / 'fixtures/precision-upstream.json').read_text())['rows']
    assert rows
    for row in rows:
        oracle = fixed_text if row['mode'] == 'fixed' else scientific_text
        assert oracle.expected(row['bits'], row['precision']) == row['expected'], row
    flags = (['--soa'] if args.soa else []) + (['--debug'] if args.debug else [])
    with tempfile.TemporaryDirectory(prefix='ryu-precision-vectors-') as temporary:
        root = Path(temporary)
        staged_compiler = stage_candidate(root, Path(args.compiler), args.candidate)
        source = ['alias std.ryu as ryu', 'const inputs: [(u64, u32, bool)] = [']
        for row in rows:
            fixed = 'true' if row['mode'] == 'fixed' else 'false'
            source.append(f'    ({row["bits"]}u64, {row["precision"]}u32, {fixed}),')
        source += [']', 'func main() {', '    var cursor: u64 = 0', '    while cursor < len(inputs) {',
                   '        let item = const ref inputs[cursor]', '        if item.2 {',
                   '            println(ryu.fixed64_bits(item.0, item.1))', '        } else {',
                   '            println(ryu.scientific64_bits(item.0, item.1))', '        }',
                   '        cursor += 1', '    }', '}']
        program = root / 'main.ly'
        program.write_text('\n'.join(source) + '\n')
        executable = root / 'precision'
        build = subprocess.run([args.dotnet, str(staged_compiler), str(program), '-o', str(executable)] + flags,
                               capture_output=True, timeout=300)
        assert build.returncode == 0 and not build.stdout and not build.stderr, build
        actual = subprocess.run([str(executable)], capture_output=True, timeout=120)
        assert actual.returncode == 0 and not actual.stderr, actual
        expected = ''.join(row['expected'] + '\n' for row in rows).encode()
        if actual.stdout != expected:
            lines = actual.stdout.decode().splitlines()
            for index, row in enumerate(rows):
                if index >= len(lines) or lines[index] != row['expected']:
                    raise AssertionError((row, lines[index] if index < len(lines) else 'missing'))
            raise AssertionError('extra output or newline mismatch')
    print(f'PASS: {len(rows)} pinned precision assertions, all independently cross-checked')


if __name__ == '__main__':
    main()
