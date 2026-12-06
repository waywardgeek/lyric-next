#!/usr/bin/env python3
"""Independent rational search for nearest shortest binary64 decimal results."""
import argparse
from candidate_environment import stage_candidate
import json
from pathlib import Path
import random
import shutil
import tempfile
from fractions import Fraction
from f32_interval import run


def value(bits):
    # The encoding immediately after maximum finite denotes the virtual 2^1024
    # neighbor used for the overflow midpoint, not a literal infinity value.
    field = bits >> 52
    mantissa = bits & ((1 << 52) - 1)
    significand = mantissa if field == 0 else mantissa + (1 << 52)
    exponent = (1 if field == 0 else field) - 1075
    if exponent >= 0:
        return Fraction(significand << exponent)
    return Fraction(significand, 1 << -exponent)
from f32_scaling import power10


def shortest(bits):
    exact = value(bits)
    low = (value(bits - 1) + exact) / 2
    high = (exact + value(bits + 1)) / 2
    inclusive = bits % 2 == 0
    magnitude = len(str(exact.numerator)) - len(str(exact.denominator))
    while exact < power10(magnitude):
        magnitude -= 1
    while exact >= power10(magnitude + 1):
        magnitude += 1
    for digits in range(1, 18):
        choices = []
        # The interval may cross a decimal power boundary. Include neighboring
        # scales rather than assuming the central value's decimal binade wins.
        for exponent in range(magnitude - digits, magnitude - digits + 3):
            scale = power10(exponent)
            scaled_low = low / scale
            scaled_high = high / scale
            minimum = -(-scaled_low.numerator // scaled_low.denominator)
            maximum = scaled_high.numerator // scaled_high.denominator
            if not inclusive and scaled_low.denominator == 1:
                minimum += 1
            if not inclusive and scaled_high.denominator == 1:
                maximum -= 1
            minimum = max(minimum, 10 ** (digits - 1))
            maximum = min(maximum, 10 ** digits - 1)
            if minimum > maximum:
                continue
            target = exact / scale
            floor = target.numerator // target.denominator
            for candidate in {minimum, maximum, max(minimum, min(maximum, floor)),
                              max(minimum, min(maximum, floor + 1))}:
                distance = abs(candidate * scale - exact)
                choices.append((distance, candidate % 2, candidate, exponent))
        if choices:
            _, _, significand, exponent = min(choices)
            return significand, exponent
    raise AssertionError(f'no <=17-digit decimal for {bits}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--compiler', required=True)
    parser.add_argument('--soa', action='store_true')
    parser.add_argument('--debug', action='store_true')
    parser.add_argument('--random-cases', type=int, default=2000)
    args = parser.parse_args()
    cases = set()
    for field in range(2047):
        for mantissa in (0, 1, 2, 3, (1 << 51), (1 << 52) - 3, (1 << 52) - 2, (1 << 52) - 1):
            if field or mantissa:
                cases.add((field << 52) | mantissa)
    rng = random.Random(64025)
    cases.update(rng.randrange(1, 0x7ff0000000000000) for _ in range(args.random_cases))
    fixture = json.loads(Path(__file__).with_name('f64_upstream.json').read_text())
    upstream_count = 0
    for case in fixture['cases']:
        bits = case['bits'] & 0x7fffffffffffffff
        if bits == 0 or bits >= 0x7ff0000000000000:
            continue
        coefficient, exponent_text = case['expected'].lstrip('-').split('E')
        fractional_digits = len(coefficient.split('.')[1]) if '.' in coefficient else 0
        significand = int(coefficient.replace('.', ''))
        exponent = int(exponent_text) - fractional_digits
        while significand % 10 == 0:
            significand //= 10
            exponent += 1
        assert shortest(bits) == (significand, exponent), case
        cases.add(bits)
        upstream_count += 1
    ordered = sorted(cases)
    source = '''alias std.ryu as ryu
const encodings: [u64] = [DATA]
func main() {
    for encoding in encodings {
        let decimal = ryu.shortest64(encoding & 4_503_599_627_370_495u64, (encoding >> 52u32) as u32)
        println(f"{decimal.significand} {decimal.exponent}")
    }
}
'''.replace('DATA', ', '.join(f'{bits}u64' for bits in ordered))
    with tempfile.TemporaryDirectory(prefix='ryu-shortest-') as directory:
        root = Path(directory)
        staged_compiler = stage_candidate(root, Path(args.compiler), args.candidate)
        program = root / 'main.ly'
        program.write_text(source)
        executable = root / 'shortest'
        command = [args.dotnet, str(staged_compiler), str(program), '-o', str(executable)]
        if args.soa:
            command.append('--soa')
        if args.debug:
            command.append('--debug')
        assert run(command) == ''
        lines = run([str(executable)]).splitlines()
        assert len(lines) == len(ordered)
        for bits, line in zip(ordered, lines):
            wanted = shortest(bits)
            assert tuple(map(int, line.split())) == wanted, (bits, line, wanted)
    print(f'PASS: {len(ordered)} independently searched shortest decimals')


if __name__ == '__main__':
    main()
