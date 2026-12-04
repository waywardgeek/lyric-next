#!/usr/bin/env python3
"""Adopt pinned Ryu d2s regression assertions using explicit exact rounding."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

SHA256 = 'bf5ac2ae6c54c172eee0c7e65b98f2ead6a2649d7614bbd867965e499037445b'
REVISION = '4c0618b0e44f7ef027ebae05d2cc7812048f7c8f'


def binary_value(bits):
    exponent, fraction = divmod(bits, 1 << 52)
    significand = fraction if exponent == 0 else fraction + (1 << 52)
    shift = -1074 if exponent == 0 else exponent - 1075
    return Fraction(significand << shift) if shift >= 0 else Fraction(significand, 1 << -shift)


def encode(literal):
    exact = Fraction(literal)
    negative = literal.startswith('-')
    exact = abs(exact)
    low, high = 0, 0x7ff0000000000000
    while low + 1 < high:
        middle = (low + high) // 2
        if binary_value(middle) <= exact:
            low = middle
        else:
            high = middle
    if high == 0x7ff0000000000000:
        candidates = [low]
    else:
        candidates = [low, high]
    selected = min(candidates, key=lambda bits: (abs(binary_value(bits) - exact), bits % 2))
    return selected | (0x8000000000000000 if negative else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    data = args.upstream.read_bytes()
    assert hashlib.sha256(data).hexdigest() == SHA256
    cases = []
    pattern = re.compile(r'ASSERT_D2S\("([^"]+)", (.+)\);')
    for number, line in enumerate(data.decode().splitlines(), 1):
        match = pattern.search(line)
        if not match:
            continue
        expected, literal = match.groups()
        case = {'source_line': number, 'input': literal, 'expected': expected}
        if literal.startswith('int64Bits2Double('):
            case['bits'] = int(literal[len('int64Bits2Double('):-1], 0)
        elif literal.startswith('ieeeParts2Double('):
            sign, field, mantissa = literal[len('ieeeParts2Double('):-1].split(', ')
            assert sign in ('false', 'true')
            fraction_bits = (1 << 53) - 1 if mantissa == 'maxMantissa' else int(mantissa.rstrip('u'), 0)
            case['bits'] = ((sign == 'true') << 63) | (int(field) << 52) | fraction_bits
        elif ' + ' in literal:
            left, right = literal.split(' + ')
            # These pinned expressions are positive. Round each literal first,
            # then add its exact binary value and round the sum, as C does.
            assert not left.startswith('-') and not right.startswith('-')
            exact_sum = binary_value(encode(left)) + binary_value(encode(right))
            case['bits'] = encode(str(exact_sum))
        elif re.fullmatch(r'-?[0-9]+(?:\.[0-9]*)?(?:[eE][+-]?[0-9]+)?f?', literal):
            case['bits'] = encode(literal)
        elif literal in ('INFINITY', 'std::numeric_limits<double>::infinity()'):
            case['bits'] = 0x7ff0000000000000
        elif literal in ('-INFINITY', '-std::numeric_limits<double>::infinity()'):
            case['bits'] = 0xfff0000000000000
        elif literal in ('NAN', 'std::numeric_limits<double>::quiet_NaN()'):
            case['bits'] = 0x7ff8000000000000
        else:
            raise AssertionError((number, literal))
        cases.append(case)
    assert cases
    result = {
        'attribution': 'Copyright 2018 Ulf Adams; adapted under Apache-2.0; see ../LICENSE-APACHE',
        'revision': REVISION,
        'source': 'ryu/tests/d2s_test.cc',
        'sha256': SHA256,
        'input_rounding': 'exact rational nearest binary64, ties even; sum operands rounded before addition; raw bit assembly preserved',
        'cases': cases,
    }
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(f'Imported {len(cases)} upstream assertions')


if __name__ == '__main__':
    main()
