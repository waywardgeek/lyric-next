#!/usr/bin/env python3
"""Retained C-backend check for direct scalar generator expansion.

The candidate supplies C through --emit-c. This intentionally tests the current
C backend's documented inspection vocabulary (ly_sN source functions), not an
arbitrary alternate backend. Runtime behavior is independently tested at O0/O2.
No producer/callback source function, indirect call, or allocation may appear in
this allocation-free numerical caller. This is not a timing benchmark.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ch10'))
from tuples import main

SOURCE = '''func numbers(stop:u32) -> gen u32 {
    var index=0u32
    while index<stop { yield index; index+=1u32 }
}
func once<T>(value:T) -> gen T { yield value }
func main() {
    var total=0u32
    for number in numbers(4u32) { total+=number }
    if total!=6u32 { let failure=1u32/(total-total) }
    for copied in once(total) {
        if copied!=6u32 { let failure=1u32/(copied-copied) }
    }
}
'''


def run():
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ('--soa', '--runtime-debug'):
        option = sys.argv.pop(1)
        options.append('--debug' if option == '--runtime-debug' else option)
    command = sys.argv[1:]
    if not command:
        raise SystemExit('usage: inline_codegen.py [--soa] [--runtime-debug] DOTNET Lyric.dll')
    with tempfile.TemporaryDirectory(prefix='lyric-generator-inline-') as directory:
        source = Path(directory) / 'numeric.ly'
        source.write_text(SOURCE)
        result = subprocess.run(
            command + ['--emit-c'] + options + [str(source)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
        if result.returncode != 0 or result.stderr:
            print('FAIL generator-inline: emission failed', result.stderr.decode(errors='replace'))
            return 1
        text = result.stdout.decode('utf-8')
        # Generated runtime helpers precede source functions. Inspect definitions,
        # not prototypes; the runtime wrapper main calls the sole source main.
        definitions = list(re.finditer(
            r'^static [^\n;{}]+ (ly_s\d+)\([^\n]*\)\n\{', text, re.MULTILINE,
        ))
        if len(definitions) != 1:
            print('FAIL generator-inline: expected only the source main definition')
            return 1
        start = definitions[0].end()
        wrapper = text.find('\nint main(void)', start)
        if wrapper < 0:
            print('FAIL generator-inline: missing runtime main wrapper')
            return 1
        body = text[start:wrapper]
        calls = re.findall(r'\b([A-Za-z_]\w*)\s*\(', body)
        # Only checked numeric arithmetic is needed by this body. No source
        # function, allocation, callback, or runtime generator operation is needed.
        permitted = {'if', 'UINT64_C', 'ly_u32_add', 'ly_u32_sub', 'ly_u32_div'}
        unexpected = sorted(set(calls) - permitted)
        if unexpected or re.search(r'\(\s*\*', body):
            print('FAIL generator-inline: unexpected calls', unexpected)
            return 1
        if not re.search(r'\buint32_t\b', body) or not re.search(r'goto ly_ir\d+_condition;', body):
            print('FAIL generator-inline: numeric storage or inline loop missing')
            return 1
        print('PASS generator-inline: one source function, inline loop, no producer call/frame/allocation')
    return main(
        [('generator-inline-numeric', SOURCE, b'')], [],
        label='generator-inline', emission_options=tuple(options),
    )


if __name__ == '__main__':
    raise SystemExit(run())
