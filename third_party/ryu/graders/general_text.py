#!/usr/bin/env python3
"""Exact rational scientific-decimal oracle, independent of Ryu block tables."""
import re
import argparse
from candidate_environment import stage_candidate
from fractions import Fraction
from pathlib import Path
import random
import shutil
import subprocess
import tempfile


def rounded_scientific(bits, precision):
    negative = bits >> 63
    field = (bits >> 52) & 2047
    fraction = bits & ((1 << 52) - 1)
    sign = '-' if negative else ''
    if field == 2047:
        return 'nan' if fraction else sign + 'inf'
    significand = fraction if field == 0 else fraction + (1 << 52)
    exponent = -1074 if field == 0 else field - 1075
    value = Fraction(significand << exponent) if exponent >= 0 else Fraction(significand, 1 << -exponent)
    decimal_exponent = 0
    if value:
        decimal_exponent = len(str(value.numerator)) - len(str(value.denominator))
        power = Fraction(10**decimal_exponent) if decimal_exponent >= 0 else Fraction(1, 10**-decimal_exponent)
        if value < power:
            decimal_exponent -= 1
    scale = precision - decimal_exponent
    scaled = value * (Fraction(10**scale) if scale >= 0 else Fraction(1, 10**-scale))
    quotient, remainder = divmod(scaled.numerator, scaled.denominator)
    if 2*remainder > scaled.denominator or (2*remainder == scaled.denominator and quotient % 2):
        quotient += 1
    if quotient >= 10**(precision + 1):
        quotient //= 10
        decimal_exponent += 1
    digits = str(quotient).rjust(precision + 1, '0')
    text = digits[0]
    if precision:
        text += '.' + digits[1:]
    return sign + text + 'e' + ('+' if decimal_exponent >= 0 else '-') + str(abs(decimal_exponent)).rjust(2, '0')


def expected(bits, precision):
    text = rounded_scientific(bits, precision - 1)
    if 'e' not in text:
        return text
    mantissa, exp_text = text.split('e')
    exponent = int(exp_text)
    sign = '-' if mantissa.startswith('-') else ''
    digits = mantissa.lstrip('-').replace('.', '').rstrip('0') or '0'
    if exponent < -4 or exponent >= precision:
        body = digits[0] + ('.' + digits[1:] if len(digits) > 1 else '')
        return sign + body + 'e' + exp_text
    point = exponent + 1
    if point <= 0:
        body = '0.' + '0' * -point + digits
    elif point >= len(digits):
        body = digits + '0' * (point - len(digits))
    else:
        body = digits[:point] + '.' + digits[point:]
    return sign + body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--compiler', required=True)
    parser.add_argument('--soa', action='store_true')
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    values = [0, 1, (1 << 52)-1, 1 << 52, (2047 << 52)-1,
              2047 << 52, (2047 << 52)+1]
    # Exact halves and decimal-carry neighborhoods, independent of float parsing.
    for field in [1019, 1020, 1021, 1022, 1023, 1024, 1025, 1026, 1027, 1074, 1075, 1076]:
        for fraction in [0, 1, 1 << 51, (1 << 52)-1]:
            values.append((field << 52) | fraction)
    rows = [(value | sign, precision) for value in values for sign in (0, 1 << 63)
            for precision in [1, 2, 3, 8, 9, 10, 17, 50, 324, 1074, 1080]]
    rng = random.Random(640009)
    rows.extend((rng.getrandbits(64), rng.choice([1,2,3,6,9,18,30,100,350])) for _ in range(1000))
    source = 'alias std.ryu as ryu\nconst inputs: [(u64,u32)] = [\n'
    source += ',\n'.join(f'({bits}u64,{precision}u32)' for bits, precision in rows)
    source += ''']
func main() {
    for input in inputs { println(ryu.general64_bits(input.0, input.1)) }
    println(ryu.general_f32(0.1f32, 9))
    println(ryu.general_f64(-0.0f64, 2))
}
'''
    wanted = [expected(bits, precision) for bits, precision in rows] + ['0.100000001', '-0']
    flags = (['--soa'] if args.soa else []) + (['--debug'] if args.debug else [])
    with tempfile.TemporaryDirectory(prefix='ryu-general-') as directory:
        root = Path(directory)
        staged_compiler = stage_candidate(root, Path(args.compiler), args.candidate)
        program = root / 'main.ly'
        program.write_text(source)
        executable = root / 'scientific'
        compiled = subprocess.run([args.dotnet, str(staged_compiler), str(program), '-o', str(executable)] + flags, capture_output=True, timeout=300)
        assert compiled.returncode == 0 and not compiled.stdout and not compiled.stderr, compiled
        actual = subprocess.run([str(executable)], capture_output=True, timeout=120)
        assert actual.returncode == 0 and not actual.stderr, actual
        lines = actual.stdout.decode('ascii').splitlines()
        assert len(lines) == len(wanted), (len(lines), len(wanted))
        for index, (observed, reference) in enumerate(zip(lines, wanted)):
            assert observed == reference, (rows[index] if index < len(rows) else index, observed, reference)
        program.write_text('alias std.ryu as ryu\nfunc main() { println(ryu.general64_bits(0, 0)) }\n')
        refused_build = subprocess.run([args.dotnet, str(staged_compiler), str(program), '-o', str(executable)] + flags, capture_output=True, timeout=300)
        assert refused_build.returncode == 0 and not refused_build.stdout and not refused_build.stderr, refused_build
        refused = subprocess.run([str(executable)], capture_output=True, timeout=30)
        assert refused.returncode == 1 and not refused.stdout, refused
        assert re.fullmatch(r'"[^"\n]+":\d+:\d+: runtime error LYR010: assertion failed\n(?:  in "[^"\n]+"\n)*', refused.stderr.decode()), refused
    print(f'PASS: {len(rows)} exact rational general renderings, 2 float API calls, and precision-zero refusal')


if __name__ == '__main__':
    main()
