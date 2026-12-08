#!/usr/bin/env python3
"""Check optimization policy independently of compiler build configuration.

Preprocessing proves trace removal before the C optimizer runs. Real C compilation
and execution check generated programs; a recording cc wrapper forwards every
invocation to the real compiler to verify the native driver's selected level.
"""
import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile


def run(command, **kwargs):
    return subprocess.run(command, text=True, capture_output=True, **kwargs)


def require_ok(result):
    assert result.returncode == 0, result.stdout + result.stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--compiler', required=True)
    args = parser.parse_args()
    compiler = [args.dotnet, str(Path(args.compiler).resolve())]
    cc = shutil.which('cc')
    assert cc, 'cc is required'
    with tempfile.TemporaryDirectory(prefix='lyric-ch27-optimization-') as temporary:
        root = Path(temporary)
        source = root / 'probe.ly'
        source.write_text('func helper() { println("ok") }\nfunc main() { helper() }\n')
        c_path = root / 'probe.c'
        executable = root / 'probe'
        count = 0
        for level in range(4):
            for unsafe in (False, True):
                for soa in (False, True):
                    for debug in (False, True):
                        options = [f'-O{level}']
                        if unsafe:
                            options.append('--unsafe')
                        if soa:
                            options.append('--soa')
                        if debug:
                            options.append('--debug')
                        emitted = run(compiler + ['--emit-c', *options, str(source)])
                        require_ok(emitted)
                        c_path.write_text(emitted.stdout)
                        preprocessed = run([cc, '-E', '-P', str(c_path)])
                        require_ok(preprocessed)
                        trace_expected = level == 0 or debug
                        assert ('ly_current_frame' in preprocessed.stdout) == trace_expected
                        require_ok(run([cc, f'-O{level}', str(c_path), '-o', str(executable)]))
                        result = run([str(executable)])
                        require_ok(result)
                        assert result.stdout == 'ok\n' and result.stderr == ''
                        count += 1
        # Safe failure keeps its location at every level. Debug restores the
        # explicit Lyric call chain independently of C optimizer inlining.
        source.write_text('func helper() { assert(false) }\nfunc main() { helper() }\n')
        for options, trace_expected in (([], True), (['-O3'], False), (['-O3', '--debug'], True)):
            emitted = run(compiler + ['--emit-c', *options, str(source)])
            require_ok(emitted)
            c_path.write_text(emitted.stdout)
            require_ok(run([cc, '-O3', str(c_path), '-o', str(executable)]))
            result = run([str(executable)])
            assert result.returncode != 0
            assert 'LYR010' in result.stderr and 'probe.ly' in result.stderr
            assert ('  in "helper"' in result.stderr) == trace_expected, result.stderr
        for options in (['-O4'], ['-O1', '-O2'], ['-O0', '-O0']):
            result = run(compiler + ['--emit-c', *options, str(source)])
            assert result.returncode == 2 and result.stdout == ''
        result = run(compiler + ['--check', '-O2', str(source)])
        assert result.returncode == 2
        # The wrapper is a real compiler boundary, not a scripted success fake.
        source.write_text('func main() { println("native") }\n')
        bin_dir = root / 'bin'
        bin_dir.mkdir()
        log = root / 'cc-arguments'
        wrapper = bin_dir / 'cc'
        wrapper.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > ' + shlex.quote(str(log))
                           + '\nexec ' + shlex.quote(cc) + ' "$@"\n')
        wrapper.chmod(0o755)
        environment = dict(os.environ)
        environment['PATH'] = str(bin_dir) + os.pathsep + environment['PATH']
        for level in range(4):
            result = run(compiler + [str(source), f'-O{level}', '-o', str(executable)], env=environment)
            require_ok(result)
            assert f'-O{level}' in log.read_text().splitlines()
            result = run([str(executable)])
            require_ok(result)
            assert result.stdout == 'native\n' and result.stderr == ''
        require_ok(run(compiler + [str(source), '-o', str(executable)], env=environment))
        assert '-O0' in log.read_text().splitlines()
        result = run(compiler + [str(source), '-O1', '-O2', '-o', str(executable)], env=environment)
        assert result.returncode == 2
        print(f'PASS {count} emission configurations, 3 failure traces, 5 refusals, 5 native builds')


if __name__ == '__main__':
    main()
