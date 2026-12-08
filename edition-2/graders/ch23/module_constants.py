#!/usr/bin/env python3
"""Retained constant visibility checks; supply DOTNET and candidate DLL."""
import pathlib
import re
import subprocess
import sys
import tempfile

CASES = [
    ('public-read', 'import "library"\nfunc value() -> i32 { return library.limit; }', 'pub const limit: i32 = 42;', None),
    ('qualified-initializer', 'import "library"\nconst answer: i32 = library.limit;\nfunc value() -> i32 { return answer; }', 'pub const limit: i32 = 42;', None),
    ('qualified-readonly-borrow', 'import "library"\nfunc value() -> i32 { let alias = const ref library.limit; return alias; }', 'pub const limit: i32 = 42;', None),
    ('private-read', 'import "library"\nfunc value() -> i32 { return library.limit; }', 'const limit: i32 = 42;', 'LYC301'),
    ('private-initializer', 'import "library"\nconst answer: i32 = library.limit;', 'const limit: i32 = 42;', 'LYC301'),
    ('unimported-read', 'func value() -> i32 { return library.limit; }', 'pub const limit: i32 = 42;', 'LYC301'),
    ('qualified-write', 'import "library"\nfunc change() { library.limit = 7; }', 'pub const limit: i32 = 42;', 'LYC308'),
    ('qualified-writable-borrow', 'import "library"\nfunc change() { let alias = ref library.limit; }', 'pub const limit: i32 = 42;', 'LYC308'),
]


def main():
    if len(sys.argv) != 3:
        raise SystemExit('usage: module_constants.py DOTNET CANDIDATE_DLL')
    command = [str(pathlib.Path(arg).resolve()) for arg in sys.argv[1:]]
    failures = 0
    with tempfile.TemporaryDirectory(prefix='lyric-constants-modules-') as directory:
        root = pathlib.Path(directory)
        for name, source, library, code in CASES:
            case = root / name
            (case / 'library').mkdir(parents=True)
            (case / 'main.ly').write_text(source + '\n', encoding='utf-8')
            (case / 'library' / 'data.ly').write_text('package library\n' + library + '\n', encoding='utf-8')
            result = subprocess.run(command + ['--check-library', str(case)], capture_output=True, text=True, timeout=30)
            if code is None:
                passed = result.returncode == 0 and not result.stdout and not result.stderr
            else:
                pattern = rf'^"[^"\n]+":\d+:\d+: error {code}: [^\n]+ \(byte \d+\)\n$'
                passed = result.returncode == 1 and not result.stdout and re.fullmatch(pattern, result.stderr) is not None
            print(('PASS' if passed else 'FAIL') + ' ' + name)
            if not passed:
                failures += 1
                print(f'exit={result.returncode}\n{result.stdout}{result.stderr}', end='')
    print(f'{len(CASES) - failures}/{len(CASES)} module constant checks passed')
    return int(failures != 0)


if __name__ == '__main__':
    raise SystemExit(main())
