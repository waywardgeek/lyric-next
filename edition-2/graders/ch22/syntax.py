#!/usr/bin/env python3
"""Retained literal-option syntax checks against a supplied compiler command."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    if len(sys.argv) < 2:
        raise SystemExit('usage: syntax.py COMPILER [ARG ...]')
    cases = json.loads(Path(__file__).with_suffix('.json').read_text())
    with tempfile.TemporaryDirectory(prefix='lyric-format-syntax-') as temporary:
        for case in cases:
            source = Path(temporary) / (case['id'] + '.ly')
            source.write_text(case['source'])
            result = subprocess.run(
                [*sys.argv[1:], '--inspect-expression', str(source)],
                capture_output=True, text=True, timeout=20)
            if case['accept']:
                assert result.returncode == 0, (case['id'], result.stderr)
                assert result.stdout and not result.stderr, (case['id'], result)
            else:
                assert result.returncode == 1, (case['id'], result)
                assert not result.stdout, (case['id'], result.stdout)
                if case.get('phase') == 'lexer':
                    expected = (f'"{source}":1:9: error LYC104: '
                                'Malformed interpolation format options. (byte 8)\n')
                    assert result.stderr == expected, (case['id'], result.stderr)
                else:
                    assert 'error LYC201:' in result.stderr, (case['id'], result.stderr)
            print('PASS', case['id'])
    print(f'{len(cases)}/{len(cases)} handwritten syntax fixtures passed')


if __name__ == '__main__':
    main()
