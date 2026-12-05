#!/usr/bin/env python3
"""Retained whole-local return boundary checks; compile-only, never run hazards."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

CASES = {
    'contained-reference-owner': ("""struct Borrowed { target:ref i32 }
        func f()->Borrowed {
            var number = 7
            let holder = Borrowed{target:ref number}
            return holder
        }""", 'LYC343'),
    'borrowed-parameter': ('func f(bytes:[u8])->[u8] { return bytes }', 'LYC306'),
    'borrowed-local': ('''func f()->[u8] {
        let owner = [1u8]
        let alias = owner
        return alias
    }''', 'LYC306'),
    'readonly-borrow': ('''func f()->[u8] {
        let owner = [1u8]
        let alias = const ref owner
        return alias
    }''', 'LYC306'),
    'partial-field': ('''struct Box { bytes:[u8] }
        func f()->[u8] {
            let box = Box{bytes:[1u8]}
            return box.bytes
        }''', 'LYC306'),
    'global-source': ('''var bytes:[u8]
        func f()->[u8] { return bytes }''', 'LYC306'),
}


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit('supply compiler command')
    with tempfile.TemporaryDirectory(prefix='return-transfer-rejections-') as directory:
        for name, (source, code) in CASES.items():
            path = Path(directory) / (name + '.ly')
            path.write_text(source, encoding='utf-8')
            result = subprocess.run(
                [*compiler, '--check-library', str(path)], capture_output=True, timeout=60)
            diagnostic = result.stderr.decode('utf-8', errors='replace')
            located = re.search(r':\d+:\d+: error ' + code + r':', diagnostic)
            message = ("Function results must not contain borrowed references."
                       if code == 'LYC343'
                       else "Existing aggregate storage requires explicit 'copy'.")
            if (result.returncode != 1 or result.stdout or not located
                    or message not in diagnostic):
                raise AssertionError((name, result.returncode, result.stdout, diagnostic))
            print('PASS', name)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
