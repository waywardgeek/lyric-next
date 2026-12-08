#!/usr/bin/env python3
"""Retained CLI module checking. Supply the compiler command (runtime and DLL).

Python owns fixtures and comparisons. No compiler solution files are modified.
Each invocation has a 60-second timeout. Success requires exit 0 and empty stdout
and stderr. Semantic/parser rejection requires exit 1, empty stdout, and exactly
one located text diagnostic on stderr with the specified code and JSON-quoted
absolute source path; message wording is not compared. I/O rejection uses the existing text protocol.
"""
import argparse
import re
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', nargs='+')
    args = parser.parse_args()
    total = 0
    executions = 0
    with tempfile.TemporaryDirectory(prefix='lyric-ch17-cli-') as directory:
        root = Path(directory)

        def check(name, files, entry='.', rejection=None, io_failure=False, mode='--check-library'):
            nonlocal total
            project = root / name
            project.mkdir()
            for relative, text in files.items():
                path = project / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding='utf-8')
            # Deliberately run outside the selected program root: cwd must not
            # decide how quoted module paths resolve.
            result = subprocess.run(
                [*args.compiler, mode, str(project / entry)],
                cwd=root, capture_output=True, text=True, timeout=60)
            if io_failure:
                assert result.returncode == 1, (name, result)
                assert result.stdout == '', (name, result.stdout)
                assert result.stderr == 'error LYC004: Cannot read source file.\n', (name, result.stderr)
            elif rejection is None:
                assert result.returncode == 0, (name, result.returncode, result.stdout, result.stderr)
                assert result.stdout == '' and result.stderr == '', (name, result.stdout, result.stderr)
            else:
                code, relative = rejection
                assert result.returncode == 1 and result.stdout == '', (name, result)
                reported_path, offset = json.JSONDecoder().raw_decode(result.stderr)
                expected_path = "<program>" if relative is None else str(project / relative)
                assert reported_path == expected_path, (name, reported_path)
                pattern = rf':[1-9][0-9]*:[1-9][0-9]*: error {code}: [^\n]+ \(byte [0-9]+\)\n'
                assert re.fullmatch(pattern, result.stderr[offset:]), (name, result.stderr)
            total += 1

        check('directory', {
            'first.ly': 'func first() -> i32 { return second() }\n',
            'second.ly': 'func second() -> i32 { return 7i32 }\n',
            'ignored/bad.ly': 'func (\n',
        })
        check('root-relative', {
            'main.ly': 'import "bridge"\nfunc answer() -> i32 { return bridge.answer() }\n',
            'bridge/bridge.ly': 'package bridge\nimport "common"\npub func answer() -> i32 { return common.value() }\n',
            'common/common.ly': 'package common\npub func value() -> i32 { return 7i32 }\n',
        })
        check('nontransitive', {
            'main.ly': 'import "bridge"\nfunc answer() -> i32 { return common.value() }\n',
            'bridge/bridge.ly': 'package bridge\nimport "common"\n',
            'common/common.ly': 'package common\npub func value() -> i32 { return 7i32 }\n',
        }, rejection=('LYC301', 'main.ly'))
        check('single-file', {
            'main.ly': 'import "common"\nfunc answer() -> i32 { return common.value() }\n',
            'scratch.ly': 'func (\n',
            'common/common.ly': 'package common\npub func value() -> i32 { return 7i32 }\n',
        }, entry='main.ly')
        check('imported-parse', {
            'main.ly': 'import "broken"\n',
            'broken/bad.ly': 'func (\n',
        }, rejection=('LYC201', 'broken/bad.ly'))
        check('missing-import', {'main.ly': 'import "absent"\n'}, io_failure=True)
        check('wrong-entry-package', {
            'a.ly': 'package other\nfunc main() {}\n',
        }, rejection=('LYC305', 'a.ly'), mode='--check')
        check('empty-library', {})
        check('empty-executable', {}, rejection=('LYC305', None), mode='--check')

        def execute(name, files, entry, expected):
            nonlocal executions
            project = root / name
            project.mkdir()
            for relative, text in files.items():
                path = project / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding='utf-8')
            result = subprocess.run(
                [*args.compiler, '--emit-c', str(project / entry)],
                cwd=root, capture_output=True, text=True, timeout=60)
            assert result.returncode == 0 and result.stderr == '', (name, result)
            c_source = project / 'program.c'
            c_source.write_text(result.stdout, encoding='utf-8')
            for optimization in ('-O0', '-O2'):
                executable = project / ('program' + optimization)
                built = subprocess.run(
                    ['cc', optimization, str(c_source), '-o', str(executable), '-lm'],
                    cwd=root, capture_output=True, text=True, timeout=60)
                assert built.returncode == 0, (name, built)
                ran = subprocess.run([str(executable)], cwd=root,
                                     capture_output=True, text=True, timeout=60)
                assert (ran.returncode, ran.stdout, ran.stderr) == (0, expected, ''), (name, ran)
                executions += 1

        # Both sort orders catch selection by first source or last emitted function.
        for first, last in (('a.ly', 'z.ly'), ('z.ly', 'a.ly')):
            execute('entry-order-' + first, {
                first: 'package other\nfunc main() { print("wrong") }\n',
                last: 'import "common"\nfunc main() { common.say() }\n',
                'common/code.ly': 'package common\npub func say() { print("D") }\n',
            }, '.', 'D')
        execute('explicit-file-entry', {
            'entry.ly': 'package app\nimport "other"\nfunc main() { print("S") }\n',
            'other/code.ly': 'func main() { print("wrong") }\n',
            'scratch.ly': 'func (\n',
        }, 'entry.ly', 'S')
    print(f'PASS ch17-cli-check: {total} checks, {executions} emitted-C executions')


if __name__ == '__main__':
    main()
