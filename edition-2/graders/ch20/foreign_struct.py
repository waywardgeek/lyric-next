#!/usr/bin/env python3
"""Retained native POD struct ABI checks; invoke with COMPILER [ARG ...].

Requires cc on PATH. Uses only disposable files. All successful subprocesses
must exit zero with empty stderr; output comparisons are exact bytes.
The measurement-only C control structs are never passed or cast to Lyric types.
"""
from pathlib import Path
import subprocess
import sys
import tempfile


SOURCE = '''struct Leaf { small:u8; wide:i64 }
struct Packet { tag:u16; leaf:Leaf; tail:u32 }
struct A_B { value:i32 }
struct A_5fB { value:i64 }
struct Café { value:u16 }
extern "C" func unused_native(value:A_B, other:A_5fB)->Café;
extern "C" func native_packet(value:Packet)->Packet;
ffi func check_packet()->i32 {
  let before = Packet { tag:513, leaf:Leaf { small:231, wide:-7000000001 }, tail:4000000001 }
  let after = native_packet(before)
  if before.leaf.wide != -7000000001 { return 1 }
  if after.tag != 514 { return 2 }
  if after.leaf.small != 232 { return 3 }
  if after.leaf.wide != -7000000003 { return 4 }
  if after.tail != 4000000004 { return 5 }
  return 0
}
func main() { if check_packet() == 0 { println("native struct") } else { println("failed") } }
'''

ADAPTER = '''#include "lyric_native.h"
#include <stddef.h>
#include <stdint.h>

/* Unused signatures still publish their types; escaping must not merge names. */
_Static_assert(sizeof(((ly_native_main__A_5fB *)0)->item0) == sizeof(int32_t), "underscore name");
_Static_assert(sizeof(((ly_native_main__A_5f5fB *)0)->item0) == sizeof(int64_t), "escape-like name");
_Static_assert(sizeof(((ly_native_main__Caf_c3_a9 *)0)->item0) == sizeof(uint16_t), "UTF-8 name");

/* Independent layout controls only: no ABI call uses either control type. */
struct expected_leaf { uint8_t small; int64_t wide; };
struct expected_packet { uint16_t tag; struct expected_leaf leaf; uint32_t tail; };
_Static_assert(sizeof(ly_native_main__Leaf) == sizeof(struct expected_leaf), "leaf size");
_Static_assert(_Alignof(ly_native_main__Leaf) == _Alignof(struct expected_leaf), "leaf alignment");
_Static_assert(offsetof(ly_native_main__Leaf, item0) == offsetof(struct expected_leaf, small), "small offset");
_Static_assert(offsetof(ly_native_main__Leaf, item1) == offsetof(struct expected_leaf, wide), "wide offset");
_Static_assert(sizeof(ly_native_main__Packet) == sizeof(struct expected_packet), "packet size");
_Static_assert(_Alignof(ly_native_main__Packet) == _Alignof(struct expected_packet), "packet alignment");
_Static_assert(offsetof(ly_native_main__Packet, item0) == offsetof(struct expected_packet, tag), "tag offset");
_Static_assert(offsetof(ly_native_main__Packet, item1) == offsetof(struct expected_packet, leaf), "leaf offset");
_Static_assert(offsetof(ly_native_main__Packet, item2) == offsetof(struct expected_packet, tail), "tail offset");

ly_native_main__Packet native_packet(ly_native_main__Packet value)
{
    value.item0 += 1;
    value.item1.item0 += 1;
    value.item1.item1 -= 2;
    value.item2 += 3;
    return value;
}
'''


def run(command, label, expected=b''):
    result = subprocess.run(command, capture_output=True, timeout=90)
    if result.returncode != 0 or result.stderr != b'':
        raise AssertionError(
            f'{label}: exit={result.returncode}, stdout={result.stdout!r}, stderr={result.stderr!r}')
    if expected is not None and result.stdout != expected:
        raise AssertionError(f'{label}: unexpected stdout {result.stdout!r}')
    return result.stdout


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit('usage: foreign_struct.py COMPILER [ARG ...]')
    with tempfile.TemporaryDirectory(prefix='lyric native struct ') as directory:
        root = Path(directory)
        program = root / 'program.ly'
        adapter = root / 'adapter.c'
        program.write_text(SOURCE, encoding='utf-8')
        adapter.write_text(ADAPTER, encoding='utf-8')
        header = run(compiler + ['--emit-c-header', str(program)], 'header emission', None)
        if not header:
            raise AssertionError('header emission: empty header')
        (root / 'lyric_native.h').write_bytes(header)
        # This compile proves that the inspection header is independently usable.
        run(['cc', '-std=c11', '-c', str(adapter), '-o', str(root / 'adapter.o')],
            'header layout control')
        # Native builds must supply their own header, not accidentally reuse this one.
        (root / 'lyric_native.h').unlink()
        for name, flags in [('aos', []), ('soa', ['--soa']),
                            ('debug', ['--debug']),
                            ('soa-debug', ['--soa', '--debug'])]:
            executable = root / name
            run(compiler + [str(program)] + flags + ['--c-source', str(adapter),
                                   '-o', str(executable)], name + ' native compile')
            run([str(executable)], name + ' by-value execution', b'native struct\n')
    print('PASS native POD header/layout and nested by-value round trip in four layouts')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, subprocess.TimeoutExpired) as error:
        print('FAIL', error)
        raise SystemExit(1)
