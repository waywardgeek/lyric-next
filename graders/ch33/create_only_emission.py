#!/usr/bin/env python3
"""Retained Chapter 33 lifetime-helper and representation checks.

Usage: python3 graders/ch33/create_only_emission.py DOTNET LYRIC_DLL
Four public --soa/--debug combinations, native O0/O2. Compiler stderr must
be empty; executables must exit zero with exact stdout and empty stderr.
The counted control proves the helper detector recognizes the emitted ABI.
This checks generated code, not process-exit reclamation by the OS.
"""
from pathlib import Path
import os
import re
import shlex
import subprocess
import sys
import tempfile

SOURCE = """POLICY class Name {
    code:i32
    func Name(self, code:i32) { self.code=code }
}
func main() {
    let name=Name(7)
    let names=[name,name]
    assert(names[0]==names[1])
    print(f"{names[1].code}")
}
"""


def run(command):
    return subprocess.run(command, capture_output=True, timeout=30)


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit(__doc__)
    passed = 0
    with tempfile.TemporaryDirectory(prefix='lyric-create-only-emission-') as directory:
        root = Path(directory)
        for flags in ([], ['--debug'], ['--soa'], ['--soa', '--debug']):
            for policy in ('create_only', 'value'):
                label = policy + '-' + ('-'.join(flags) or 'default')
                try:
                    source = root / (label + '.ly')
                    source.write_text(SOURCE.replace('POLICY', policy), encoding='utf-8')
                    emitted = run(compiler + ['--emit-c', *flags, str(source)])
                    assert emitted.returncode == 0, emitted.stderr
                    assert emitted.stderr == b'', emitted.stderr
                    # Select the actual class runtime stem, not a fixture-specific ID.
                    allocation_lines = [
                        line for line in emitted.stdout.splitlines()
                        if source.name.encode() in line and b'_allocate(' in line
                    ]
                    stems = re.findall(rb'\b(ly_\w+)_allocate\(', b'\n'.join(allocation_lines))
                    assert stems, 'no fixture class allocator found'
                    stem = set(stems)
                    assert len(stem) == 1, stem
                    name = next(iter(stem))
                    for suffix in (b'_destroy', b'_destroy_body', b'_retain', b'_release'):
                        present = re.search(rb'\b' + re.escape(name + suffix) + rb'\(', emitted.stdout) is not None
                        assert present == (policy == 'value'), (suffix, present)
                    c_source = root / (label + '.c')
                    c_source.write_bytes(emitted.stdout)
                    for optimization in ('-O0', '-O2'):
                        executable = root / (label + optimization)
                        built = run(shlex.split(os.environ.get('CC', 'clang')) +
                                    ['-std=c11', optimization, str(c_source), '-o', str(executable)])
                        assert built.returncode == 0, built.stderr
                        result = run([str(executable)])
                        assert (result.returncode, result.stdout, result.stderr) == (0, b'7', b''), result
                    print('PASS', label)
                    passed += 1
                except (AssertionError, subprocess.TimeoutExpired) as error:
                    print('FAIL', label, str(error))
    print(f'{passed}/8 create-only emission/layout checks passed')
    return 0 if passed == 8 else 1


if __name__ == '__main__':
    raise SystemExit(main())
