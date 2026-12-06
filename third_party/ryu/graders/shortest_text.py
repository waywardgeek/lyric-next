#!/usr/bin/env python3
"""Exact bytes for shortest rendering; numerical pairs use independent oracles."""
import argparse
from candidate_environment import stage_candidate
import json
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import f32_shortest
import f64_shortest


def expected(bits, width):
    fraction_width, exponent_width = (23, 8) if width == 32 else (52, 11)
    sign = '-' if bits >> (width - 1) else ''
    magnitude = bits & ((1 << (width - 1)) - 1)
    field = magnitude >> fraction_width
    fraction = magnitude & ((1 << fraction_width) - 1)
    if field == (1 << exponent_width) - 1:
        return 'nan' if fraction else sign + 'inf'
    if magnitude == 0:
        return sign + '0'
    oracle = f32_shortest if width == 32 else f64_shortest
    significand, exponent = oracle.shortest(magnitude)
    digits = str(significand)
    point = len(digits) + exponent
    if point <= 0:
        fixed = '0.' + '0' * -point + digits
    elif point >= len(digits):
        fixed = digits + '0' * (point - len(digits))
    else:
        fixed = digits[:point] + '.' + digits[point:]
    scientific = digits[0]
    if len(digits) > 1:
        scientific += '.' + digits[1:]
    scientific += f'e{point - 1:+03d}'
    return sign + (fixed if len(fixed) <= len(scientific) else scientific)


def run(command):
    result = subprocess.run(command, capture_output=True, timeout=300)
    assert result.returncode == 0, (command, result.returncode, result.stderr.decode())
    assert not result.stderr, result.stderr
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--compiler', required=True)
    parser.add_argument('--soa', action='store_true')
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    rng = random.Random(324064)
    groups = {}
    for width, fraction_width, exponent_width in ((32, 23, 8), (64, 52, 11)):
        maximum_field = (1 << exponent_width) - 1
        positive = {0, 1, (maximum_field << fraction_width) - 1,
                    maximum_field << fraction_width,
                    (maximum_field << fraction_width) + 1,
                    (maximum_field << fraction_width) + (1 << (fraction_width - 1))}
        for field in range(maximum_field):
            positive.add(field << fraction_width)
            positive.add((field << fraction_width) | ((1 << fraction_width) - 1))
        fixture = json.loads(Path(__file__).with_name(f'f{width}_upstream.json').read_text())
        positive.update(case['bits'] & ((1 << (width - 1)) - 1) for case in fixture['cases'])
        positive.update(rng.randrange(1 << (width - 1)) for _ in range(300))
        groups[width] = sorted(positive | {value | (1 << (width - 1)) for value in positive})
    source = 'alias std.ryu as ryu\n'
    for width, values in groups.items():
        source += f'const inputs{width}: [u{width}] = [' + ','.join(f'{value}u{width}' for value in values) + ']\n'
    source += '''func main() {
    for input32 in inputs32 { println(ryu.shortest32_bits(input32)) }
    for input64 in inputs64 { println(ryu.shortest64_bits(input64)) }
    println(ryu.shortest_f32(0.1f32))
    println(ryu.shortest_f64(-0.0f64))
    println(ryu.shortest_f64(100000.0f64))
}
'''
    wanted = ''.join(expected(value, width) + '\n' for width, values in groups.items() for value in values)
    wanted += '0.1\n-0\n1e+05\n'
    with tempfile.TemporaryDirectory(prefix='ryu-text-') as directory:
        root = Path(directory)
        staged_compiler = stage_candidate(root, Path(args.compiler), args.candidate)
        program = root / 'main.ly'
        program.write_text(source)
        executable = root / 'render'
        command = [args.dotnet, str(staged_compiler), str(program), '-o', str(executable)]
        if args.soa:
            command.append('--soa')
        if args.debug:
            command.append('--debug')
        assert run(command) == b''
        actual = run([str(executable)])
        expected_bytes = wanted.encode('ascii')
        if actual != expected_bytes:
            actual_lines = actual.splitlines()
            wanted_lines = expected_bytes.splitlines()
            for index, (actual_line, wanted_line) in enumerate(zip(actual_lines, wanted_lines)):
                assert actual_line == wanted_line, (index, actual_line, wanted_line)
            raise AssertionError(('output length', len(actual), len(expected_bytes)))
    print(f'PASS: {sum(map(len, groups.values()))} encoding renderings and 3 float API calls')


if __name__ == '__main__':
    main()
