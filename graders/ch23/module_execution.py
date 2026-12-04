#!/usr/bin/env python3
"""Retained imported-constant execution; DOTNET DLL [--soa] [--debug].

Requires cc. Compilation and execution each have a 60-second bound. Compilation
must exit zero with empty streams; execution must exit zero with exact bytes and
empty stderr. Fixtures and executables live only in a disposable directory.
"""
import pathlib
import subprocess
import sys
import tempfile


CASES = [
    ('imported-read', 'func main() { println(to_string(library.limit)); }'),
    ('imported-initializer', 'const answer: i32 = library.limit;\nfunc main() { println(to_string(answer)); }'),
    ('imported-borrow', 'func main() { let alias = const ref library.limit; println(to_string(alias)); }'),
]


def main():
    if len(sys.argv) < 3 or any(arg not in ('--soa', '--debug') for arg in sys.argv[3:]):
        raise SystemExit('usage: module_execution.py DOTNET CANDIDATE_DLL [--soa] [--debug]')
    command = [str(pathlib.Path(arg).resolve()) for arg in sys.argv[1:3]]
    options = sys.argv[3:]
    failures = 0
    with tempfile.TemporaryDirectory(prefix='lyric-constant-native-') as directory:
        root = pathlib.Path(directory)
        for name, source in CASES:
            case = root / name
            (case / 'library').mkdir(parents=True)
            (case / 'main.ly').write_text('import "library"\n' + source + '\n', encoding='utf-8')
            (case / 'library' / 'data.ly').write_text(
                'package library\npub const limit: i32 = 42;\n', encoding='utf-8')
            executable = root / (name + '-output')
            compiled = subprocess.run(command + [str(case)] + options + ['-o', str(executable)],
                                      cwd=root, capture_output=True, timeout=60)
            passed = (compiled.returncode, compiled.stdout, compiled.stderr) == (0, b'', b'')
            if passed and executable.is_file():
                executed = subprocess.run([str(executable)], cwd=root, capture_output=True, timeout=60)
                passed = (executed.returncode, executed.stdout, executed.stderr) == (0, b'42\n', b'')
                if not passed:
                    print(f'execution: {executed!r}')
            else:
                passed = False
                print(f'compilation: {compiled!r}')
            print(('PASS' if passed else 'FAIL') + ' ' + name)
            failures += not passed
    print(f'{len(CASES) - failures}/{len(CASES)} imported constant executions passed')
    return int(failures != 0)


if __name__ == '__main__':
    raise SystemExit(main())
