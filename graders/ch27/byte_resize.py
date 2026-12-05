#!/usr/bin/env python3
"""Verify byte resize initialization without relying on erased unsafe assertions."""
import argparse
from pathlib import Path
import subprocess
import tempfile


SOURCE = '''func main() {
    let bytes: [u8] = []
    bytes.resize(0)
    bytes.reserve(128)
    bytes.resize(0)
    bytes.resize(80)
    var index: u64 = 0
    while index < len(bytes) {
        if bytes[index] != 0 { println("bad initial byte") }
        bytes[index] = 37
        index += 1
    }
    bytes.resize(3)
    bytes.resize(70)
    index = 0
    while index < len(bytes) {
        if index < 3 {
            if bytes[index] != 37 { println("bad prefix") }
        } else {
            if bytes[index] != 0 { println("bad regrown byte") }
        }
        index += 1
    }
    bytes.resize(70)
    if bytes[0] != 37 { println("bad equal size") }
    bytes.resize(0)
    bytes.resize(1)
    if bytes[0] != 0 { println("bad fresh byte") }
    let words: [i32] = []
    words.resize(3)
    words[0] = 123
    words[2] = 456
    words.resize(1)
    words.resize(3)
    if words[0] != 123 { println("bad word prefix") }
    if words[1] != 0 { println("bad word default") }
    if words[2] != 0 { println("bad word regrowth") }
    println("resize ok")
}
'''


def run(command):
    result = subprocess.run(command, text=True, capture_output=True)
    if result.returncode != 0:
        raise AssertionError(f"{command}\n{result.stdout}\n{result.stderr}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--compiler', required=True)
    args = parser.parse_args()
    compiler = [args.dotnet, str(Path(args.compiler).resolve())]
    executions = 0
    with tempfile.TemporaryDirectory(prefix='lyric-byte-resize-') as directory:
        root = Path(directory)
        fixture = root / 'resize.ly'
        fixture.write_text(SOURCE)
        for unsafe in (False, True):
            for optimization in (0, 3):
                for soa in (False, True):
                    for debug in (False, True):
                        options = [f'-O{optimization}']
                        if unsafe:
                            options.append('--unsafe')
                        if soa:
                            options.append('--soa')
                        if debug:
                            options.append('--debug')
                        emitted = run(compiler + ['--emit-c', *options, str(fixture)])
                        c_file = root / 'resize.c'
                        c_file.write_text(emitted.stdout)
                        executable = root / 'resize'
                        run(['cc', '-std=c11', f'-O{optimization}', str(c_file),
                             '-lm', '-o', str(executable)])
                        result = run([str(executable)])
                        assert result.stdout == 'resize ok\n', result.stdout
                        assert result.stderr == '', result.stderr
                        executions += 1
    print(f'byte resize: {executions} executions passed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
