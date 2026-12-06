#!/usr/bin/env python3
"""Compare candidate decimal interval state with exact rational arithmetic."""
import argparse
from candidate_environment import stage_candidate
from fractions import Fraction
from pathlib import Path
import random
import shutil
import tempfile
from f32_interval import run, value


def power10(exponent):
    return Fraction(10 ** exponent) if exponent >= 0 else Fraction(1, 10 ** -exponent)


def expected(bits):
    field, mantissa = divmod(bits, 1 << 23)
    e2 = max(1, field) - 152
    significand = mantissa if field == 0 else (1 << 23) + mantissa
    central_binary = 4 * significand
    lower_binary = central_binary - (2 if mantissa or field <= 1 else 1)
    upper_binary = central_binary + 2
    accept = bits % 2 == 0
    q = len(str(2 ** e2)) - 1 if e2 >= 0 else len(str(5 ** -e2)) - 1
    decimal_exponent = q if e2 >= 0 else q + e2
    scale = power10(decimal_exponent)
    exact = value(bits)
    lower_exact = (value(bits - 1) + exact) / 2
    upper_exact = (value(bits + 1) + exact) / 2
    lower = int(lower_exact // scale)
    central = int(exact // scale)
    upper = int(upper_exact // scale)
    last = 0
    if q and (upper - 1) // 10 <= lower // 10:
        last = int(exact // (scale / 10)) % 10
    lower_zeros = False
    central_zeros = False
    if e2 >= 0:
        if q <= 9:
            if central_binary % 5 == 0:
                central_zeros = central_binary % (5 ** q) == 0
            elif accept:
                lower_zeros = lower_binary % (5 ** q) == 0
            elif upper_binary % (5 ** q) == 0:
                upper -= 1
    elif q <= 1:
        central_zeros = True
        if accept:
            lower_zeros = bool(mantissa or field <= 1)
        else:
            upper -= 1
    elif q < 31:
        central_zeros = central_binary % (2 ** (q - 1)) == 0
    return [lower, central, upper, decimal_exponent, accept, lower_zeros, central_zeros, last]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--compiler', required=True)
    parser.add_argument('--soa', action='store_true')
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    cases = set()
    for field in range(255):
        for mantissa in (0, 1, 2, 3, (1 << 22), (1 << 23) - 3, (1 << 23) - 2, (1 << 23) - 1):
            if field or mantissa:
                cases.add((field << 23) | mantissa)
    rng = random.Random(32024)
    cases.update(rng.randrange(1, 0x7f800000) for _ in range(2000))
    ordered = sorted(cases)
    source = '''alias std.ryu as ryu
const encodings: [u32] = [DATA]
func main() {
    for encoding in encodings {
        let state = ryu.decimal32_interval(encoding & 8_388_607u32, encoding >> 23u32)
        println(f"{state.lower} {state.central} {state.upper} {state.decimal_exponent} {state.accepts_endpoints} {state.lower_trailing_zeros} {state.central_trailing_zeros} {state.last_removed_digit}")
    }
}
'''.replace('DATA', ', '.join(f'{bits}u32' for bits in ordered))
    with tempfile.TemporaryDirectory(prefix='ryu-scaling-') as directory:
        root = Path(directory)
        staged_compiler = stage_candidate(root, Path(args.compiler), args.candidate)
        program = root / 'main.ly'
        program.write_text(source)
        executable = root / 'scaling'
        command = [args.dotnet, str(staged_compiler), str(program), '-o', str(executable)]
        if args.soa:
            command.append('--soa')
        if args.debug:
            command.append('--debug')
        assert run(command) == ''
        lines = run([str(executable)]).splitlines()
        assert len(lines) == len(ordered)
        for bits, line in zip(ordered, lines):
            wanted = ' '.join(str(item).lower() for item in expected(bits))
            assert line == wanted, (bits, line, wanted)
    print(f'PASS: {len(ordered)} exact decimal interval states')


if __name__ == '__main__':
    main()
