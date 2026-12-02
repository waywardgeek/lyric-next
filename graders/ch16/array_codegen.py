#!/usr/bin/env python3
"""Check direct array loops and distinguish element copies from source copies."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ch10'))
from tuples import main


def source(reference):
    binding = 'ref ' if reference else ''
    return f'''func main() {{
    var rows = [[1i32, 2i32], [3i32]]
    var total = 0i32
    for {binding}row in rows {{
        for number in row {{ total += number }}
    }}
    if total != 6i32 {{ let failure = 1i32 / (total - total) }}
}}
'''


def run():
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ('--soa', '--runtime-debug'):
        option = sys.argv.pop(1)
        options.append('--debug' if option == '--runtime-debug' else option)
    command = sys.argv[1:]
    if not command:
        raise SystemExit('usage: array_codegen.py [--soa] [--runtime-debug] DOTNET Lyric.dll')
    cases = []
    with tempfile.TemporaryDirectory(prefix='lyric-array-inline-') as directory:
        for reference in (False, True):
            name = 'array-inline-reference' if reference else 'array-inline-copy'
            program = source(reference)
            path = Path(directory) / (name + '.ly')
            path.write_text(program)
            result = subprocess.run(
                command + ['--emit-c'] + options + [str(path)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
            )
            if result.returncode:
                raise AssertionError(result.stderr.decode(errors='replace'))
            generated = result.stdout.decode()
            definitions = list(re.finditer(r'^static [^\n]+ ly_s\d+\([^\n]*\)\n\{', generated, re.M))
            # Library bodies are unrelated to this fixture's copy obligations.
            mains = [definition for definition in definitions
                     if r'"\"main\""' in generated[definition.end():definition.end() + 220]]
            if len(mains) != 1:
                raise AssertionError('Expected one identified source main.')
            start = mains[0].start()
            wrapper = generated.index('\nint main(void)', start)
            following = [definition.start() for definition in definitions
                         if definition.start() > start]
            body = generated[start:min(following + [wrapper])]
            # Setup moves freshly constructed arrays. Only the copied row needs
            # a deep copy; copying the outer depth-two array would be a defect.
            copies = [line for line in body.splitlines() if '= ly_array_copy(' in line]
            expected = 0 if reference else 1
            if len(copies) != expected:
                raise AssertionError(f'{name}: expected {expected} element copies, got {copies}')
            if copies and not re.search(r', 1, sizeof\(int32_t\)', copies[0]):
                raise AssertionError('The required copy must be the depth-one row, not the source array.')
            if len(re.findall(r'^\s*ly_ir\d+_condition: ;', body, re.M)) != 2:
                raise AssertionError('Expected two directly expanded array loops.')
            if re.search(r'\bly_s\d+\(', body[body.index('{') + 1:]):
                raise AssertionError('Array traversal must not introduce source-function calls.')
            print('PASS ' + name + ' structure')
            cases.append((name, program, b''))
    return main(cases, [], label='array inline', emission_options=tuple(options))


if __name__ == '__main__':
    raise SystemExit(run())
