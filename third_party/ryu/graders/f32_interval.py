#!/usr/bin/env python3
"""Grade exact binary32 rounding intervals against rational neighbor midpoints."""
import argparse
from candidate_environment import stage_candidate
from fractions import Fraction
from pathlib import Path
import random
import re
import shutil
import subprocess
import tempfile


def value(bits):
    exponent, fraction = divmod(bits, 1 << 23)
    if exponent == 0:
        return Fraction(fraction, 1 << 149)
    significand = (1 << 23) + fraction
    shift = exponent - 150
    if shift >= 0:
        return Fraction(significand << shift)
    return Fraction(significand, 1 << -shift)


def run(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    if result.returncode != 0 or result.stderr:
        raise AssertionError(f"command failed: {command}\n{result.stdout}\n{result.stderr}")
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--compiler', required=True)
    parser.add_argument('--soa', action='store_true')
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    cases = {1, 2, (1 << 23) - 1, 1 << 23, 0x7f7fffff}
    for exponent in range(255):
        for fraction in (0, 1, 2, (1 << 22), (1 << 23) - 2, (1 << 23) - 1):
            bits = (exponent << 23) | fraction
            if bits:
                cases.add(bits)
    random_source = random.Random(32023)
    cases.update(random_source.randrange(1, 0x7f800000) for _ in range(400))
    ordered = sorted(cases)
    data = ', '.join(f'{bits}u32' for bits in ordered)
    source = '''alias std.ryu as ryu
const encodings: [u32] = [DATA]
func main() {
    for encoding in encodings {
        let interval = ryu.binary32_interval(encoding & 8_388_607u32, encoding >> 23u32)
        println(f"{interval.lower} {interval.central} {interval.upper} {interval.binary_exponent} {interval.accepts_endpoints}")
    }
}
'''.replace('DATA', data)
    with tempfile.TemporaryDirectory(prefix='ryu-interval-') as directory:
        root = Path(directory)
        staged_compiler = stage_candidate(root, Path(args.compiler), args.candidate)
        program = root / 'main.ly'
        program.write_text(source)
        executable = root / 'interval'
        command = [args.dotnet, str(staged_compiler), str(program), '-o', str(executable)]
        if args.soa:
            command.append('--soa')
        if args.debug:
            command.append('--debug')
        assert run(command) == '', 'compiler emitted unexpected stdout'
        output = run([str(executable)]).splitlines()
        assert len(output) == len(ordered)
        for bits, line in zip(ordered, output):
            fields = line.split()
            assert len(fields) == 5
            lower, central, upper, exponent = map(int, fields[:4])
            scale = Fraction(2 ** exponent) if exponent >= 0 else Fraction(1, 2 ** -exponent)
            expected = value(bits)
            # value(max-finite+1) intentionally supplies the virtual 2^128
            # neighbor used for the overflow rounding midpoint, not infinity.
            assert central * scale == expected, (bits, line, 'central')
            assert lower * scale == (value(bits - 1) + expected) / 2, (bits, line, 'lower')
            assert upper * scale == (expected + value(bits + 1)) / 2, (bits, line, 'upper')
            assert fields[4] == ('true' if bits % 2 == 0 else 'false'), (bits, line, 'ties')
            assert 0 < lower < central < upper < (1 << 26)
        invalid = [(8_388_608, 1), (1, 255), (0, 0)]
        for mantissa, exponent_field in invalid:
            program.write_text(
                'alias std.ryu as ryu\nfunc main() {\n'
                f'    let rejected = ryu.binary32_interval({mantissa}u32, {exponent_field}u32)\n'
                '    println(f"{rejected.central}")\n}\n')
            executable.unlink()
            assert run(command) == ''
            rejected = subprocess.run([str(executable)], capture_output=True,
                                      text=True, timeout=120)
            assert rejected.returncode == 1, rejected
            assert rejected.stdout == '', rejected.stdout
            diagnostic_lines = rejected.stderr.splitlines()
            assert diagnostic_lines and re.fullmatch(
                r'"[^"]+":\d+:\d+: runtime error LYR010: assertion failed',
                diagnostic_lines[0]), diagnostic_lines
            assert all(re.fullmatch(r'  in "[^"]+"', line)
                       for line in diagnostic_lines[1:]), diagnostic_lines
    print(f'PASS: {len(ordered)} exact neighbor intervals; 3 intended rejections')


if __name__ == '__main__':
    main()
