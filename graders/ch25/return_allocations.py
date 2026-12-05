#!/usr/bin/env python3
"""Retained differential allocation check for named-owner returns.

Use DOTNET COMPILER_DLL with optional --soa/--debug. Count real generated-TU
allocator/release calls, not process RSS. Both C -O0 and -O2 must preserve the
fresh-return baseline; an explicit copy must add allocation and release work.
"""
import importlib.util
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    'observer', ROOT / 'graders/ch23/static_storage.py')
observer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observer)

CASES = {
    'fresh': 'func produce()->[u8] { return [1u8, 2u8] }',
    'named': 'func produce()->[u8] { let bytes = [1u8, 2u8]; return bytes }',
    'grouped': 'func produce()->[u8] { let bytes = [1u8, 2u8]; return (bytes) }',
    'copied': 'func produce()->[u8] { let bytes = [1u8, 2u8]; return copy bytes }',
}
MAIN = '''
func main() {
    let bytes = produce()
    assert(len(bytes) == 2)
    assert(bytes[0] == 1)
    assert(bytes[1] == 2)
}
'''


def main():
    options = [arg for arg in sys.argv[1:] if arg in ('--soa', '--debug')]
    compiler = [arg for arg in sys.argv[1:] if arg not in options]
    if not compiler:
        raise SystemExit('supply compiler command')
    with tempfile.TemporaryDirectory(prefix='return-transfer-allocations-') as directory:
        root = Path(directory)
        for optimization in ('-O0', '-O2'):
            counts = {}
            for name, source in CASES.items():
                lyric = root / (name + '.ly')
                lyric.write_text(source + MAIN, encoding='utf-8')
                emitted = observer.checked([*compiler, '--emit-c', *options, str(lyric)])
                if emitted.stderr:
                    raise AssertionError(emitted.stderr)
                c_file = root / (name + '.c')
                c_file.write_bytes(
                    observer.HEADER.encode() + emitted.stdout + observer.TRAILER.encode())
                executable = root / (name + optimization)
                observer.checked([
                    'cc', '-std=c11', optimization, str(c_file), '-lm', '-o', str(executable)])
                result = observer.checked([str(executable)])
                fields = result.stderr.decode().strip().split()
                if result.stdout or len(fields) != 2 or not all(item.isdecimal() for item in fields):
                    raise AssertionError((result.stdout, result.stderr))
                counts[name] = tuple(map(int, fields))
            baseline = counts['fresh']
            if baseline[0] == 0 or baseline[0] != baseline[1]:
                raise AssertionError(('invalid or unbalanced fresh control', counts))
            for name in ('named', 'grouped'):
                if counts[name] != baseline:
                    raise AssertionError(('named return duplicates or leaks storage', counts))
            if any(counts['copied'][i] <= baseline[i] for i in (0, 1)):
                raise AssertionError(('explicit-copy sensitivity control failed', counts))
            print(f'PASS {optimization}: {counts}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
