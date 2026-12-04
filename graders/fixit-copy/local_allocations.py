#!/usr/bin/env python3
"""Retained local alias allocation differential: DOTNET DLL [--soa] [--debug].

Real generated-C allocator calls only, not process-wide memory or speed.
At both C -O0 and -O2, alias counts must equal owner-only counts; explicit
copy must add allocations and releases. Scalar borrowed observations avoid
conflating binding behavior with ordinary indexing, a separate work item.
"""
import importlib.util
from pathlib import Path
import sys
import tempfile

SPEC = importlib.util.spec_from_file_location(
    'storage_observer', Path(__file__).resolve().parents[1] / 'ch23' / 'static_storage.py'
)
observer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(observer)

CASES = {
    'owner-only': '''
func main() {
    let bytes:[u8] = [1,2,3]
    let observed = const ref bytes[0]
    assert(observed == 1)
}
''',
    'default-alias': '''
func main() {
    let bytes:[u8] = [1,2,3]
    let alias = bytes
    alias[0] = 9
    let observed = const ref bytes[0]
    assert(observed == 9)
}
''',
    'ordinary-length': '''
func main() {
    let bytes:[u8] = [1,2,3]
    assert(len(bytes) == 3)
    assert(len(bytes) == 3)
}
''',
    'ordinary-index': '''
func main() {
    let bytes:[u8] = [1,2,3]
    assert(bytes[0] == 1)
    assert(bytes[2] == 3)
}
''',
    'tuple-scalar-field': '''
func main() {
    let pair:([u8], i32) = ([1, 2, 3], 7)
    assert(pair.1 == 7)
    assert(pair.1 == 7)
}
''',
    'scalar-field': '''
struct Packet { bytes:[u8]; tag:u32 }
func main() {
    let packet = Packet{bytes:[1u8,2u8,3u8], tag:7u32}
    assert(packet.tag == 7)
    assert(packet.tag == 7)
}
''',
    'computed-scalar-field': '''
struct Packet { bytes:[u8]; tag:u32 }
var calls:u32
func make_packet()->Packet {
    calls += 1
    return Packet{bytes:[1u8,2u8,3u8], tag:7u32}
}
func main() {
    assert(make_packet().tag == 7)
    assert(calls == 1)
}
''',
    'computed-length': '''
var calls:u32
func make_bytes()->[u8] {
    calls += 1
    return [1u8,2u8,3u8]
}
func main() {
    assert(len(make_bytes()) == 3)
    assert(calls == 1)
}
''',
    'nested-scalar-field': '''
struct Packet { bytes:[u8]; tag:u32 }
struct Envelope { packet:Packet }
func main() {
    let owner = Envelope{packet:Packet{bytes:[1u8,2u8,3u8],tag:7u32}}
    assert(owner.packet.tag == 7)
    assert(owner.packet.tag == 7)
}
''',
    'computed-nested-scalar-field': '''
struct Packet { bytes:[u8]; tag:u32 }
struct Envelope { packet:Packet }
var calls:u32
func make_envelope()->Envelope {
    calls += 1
    return Envelope{packet:Packet{bytes:[1u8,2u8,3u8],tag:7u32}}
}
func main() {
    assert(make_envelope().packet.tag == 7)
    assert(calls == 1)
}
''',
    'borrowed-parameter': '''
func change(bytes:[u8]) { bytes[0] = 9 }
func main() {
    let bytes:[u8] = [1,2,3]
    change(bytes)
    assert(bytes[0] == 9)
}
''',
    'fresh-parameter': '''
var calls:u32
func make_bytes()->[u8] { calls += 1; return [1u8,2u8,3u8] }
func change(bytes:[u8])->u8 { bytes[0] = 9; return bytes[0] }
func main() {
    assert(change(make_bytes()) == 9)
    assert(calls == 1)
}
''',
    'fresh-generator-parameter': '''
var calls:u32
func make_bytes()->[u8] { calls += 1; return [1u8,2u8,3u8] }
func change(bytes:[u8])->gen u8 {
    bytes[0] = 9
    yield bytes[0]
    assert(bytes[0] == 9)
}
func main() {
    for value in change(make_bytes()) { assert(value == 9) }
    assert(calls == 1)
}
''',
    'explicit-copy': '''
func main() {
    let bytes:[u8] = [1,2,3]
    let independent = copy bytes
    independent[0] = 9
    let original = const ref bytes[0]
    let changed = const ref independent[0]
    assert(original == 1)
    assert(changed == 9)
}
''',
}


def main():
    options = [arg for arg in sys.argv[1:] if arg in ('--soa', '--debug')]
    compiler = [arg for arg in sys.argv[1:] if arg not in options]
    if not compiler:
        raise SystemExit('supply compiler command')
    with tempfile.TemporaryDirectory(prefix='local-borrow-allocations-') as directory:
        root = Path(directory)
        for optimization in ('-O0', '-O2'):
            counts = {}
            for name, source in CASES.items():
                lyric = root / (name + '.ly')
                lyric.write_text(source, encoding='utf-8')
                emitted = observer.checked([*compiler, '--emit-c', *options, str(lyric)])
                if emitted.stderr:
                    raise AssertionError(emitted.stderr)
                c_file = root / (name + '.c')
                c_file.write_bytes(observer.HEADER.encode() + emitted.stdout + observer.TRAILER.encode())
                executable = root / (name + optimization)
                observer.checked(['cc', '-std=c11', optimization, str(c_file), '-lm', '-o', str(executable)])
                result = observer.checked([str(executable)])
                fields = result.stderr.decode().strip().split()
                if result.stdout or len(fields) != 2 or not all(item.isdecimal() for item in fields):
                    raise AssertionError((result.stdout, result.stderr))
                counts[name] = tuple(map(int, fields))
            baseline = counts['owner-only']
            for field_case in ('tuple-scalar-field', 'scalar-field', 'computed-scalar-field',
                               'nested-scalar-field', 'computed-nested-scalar-field'):
                if counts[field_case] != baseline:
                    raise AssertionError(
                        f'{field_case} allocated/copied storage: '
                        f'{counts[field_case]} != {baseline}')
            if counts['default-alias'] != baseline:
                raise AssertionError(('alias adds allocator activity', counts))
            if counts['ordinary-length'] != baseline:
                raise AssertionError(('len adds allocator activity', counts))
            if counts['ordinary-index'] != baseline:
                raise AssertionError(('scalar indexing adds allocator activity', counts))
            if counts['computed-length'] != baseline:
                raise AssertionError(('computed len duplicates storage or misses cleanup', counts))
            for call_case in ('borrowed-parameter', 'fresh-parameter',
                              'fresh-generator-parameter'):
                if counts[call_case] != baseline:
                    raise AssertionError(
                        f'{call_case} copied storage or missed cleanup: '
                        f'{counts[call_case]} != {baseline}')
            copied = counts['explicit-copy']
            if copied[0] <= baseline[0] or copied[1] <= baseline[1]:
                raise AssertionError(('copy control did not add allocation and cleanup', counts))
            print(f'PASS {optimization}: {counts}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
