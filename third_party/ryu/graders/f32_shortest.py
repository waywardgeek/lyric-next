#!/usr/bin/env python3
"""Independent rational search for nearest shortest binary32 decimal results."""
import argparse
from candidate_environment import stage_candidate
import json
from pathlib import Path
import random
import shutil
import tempfile
from f32_interval import value, run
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
    for digits in range(1, 10):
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
    raise AssertionError(f'no <=9-digit decimal for {bits}')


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
    for field in range(255):
        for mantissa in (0, 1, 2, 3, (1 << 22), (1 << 23) - 3, (1 << 23) - 2, (1 << 23) - 1):
            if field or mantissa:
                cases.add((field << 23) | mantissa)
    rng = random.Random(32025)
    cases.update(rng.randrange(1, 0x7f800000) for _ in range(args.random_cases))
    fixture = json.loads(Path(__file__).with_name('f32_upstream.json').read_text())
    upstream_count = 0
    for case in fixture['cases']:
        bits = case['bits'] & 0x7fffffff
        if bits == 0 or bits >= 0x7f800000:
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
const encodings: [u32] = [DATA]
func main() {
    for encoding in encodings {
        let decimal = ryu.shortest32(encoding & 8_388_607u32, encoding >> 23u32)
        println(f"{decimal.significand} {decimal.exponent}")
    }
}
'''.replace('DATA', ', '.join(f'{bits}u32' for bits in ordered))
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
    print(f'PASS: {len(ordered)} independently searched shortest decimals; {upstream_count} upstream finite assertions cross-checked')


if __name__ == '__main__':
    main()
