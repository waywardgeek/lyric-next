#!/usr/bin/env python3
"""Adopt pinned Ryu f2s regression assertions without a binary64 parsing step."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

SHA256 = '4902239b121a39eb67c04b2c2d294aa4e75afa370f5ba8524ae863ec9145377c'
REVISION = '4c0618b0e44f7ef027ebae05d2cc7812048f7c8f'


def binary_value(bits):
    exponent, fraction = divmod(bits, 1 << 23)
    significand = fraction if exponent == 0 else fraction + (1 << 23)
    shift = -149 if exponent == 0 else exponent - 150
    return Fraction(significand << shift) if shift >= 0 else Fraction(significand, 1 << -shift)


def encode(literal):
    exact = Fraction(literal.rstrip('f'))
    negative = literal.startswith('-')
    exact = abs(exact)
    low, high = 0, 0x7f800000
    while low + 1 < high:
        middle = (low + high) // 2
        if binary_value(middle) <= exact:
            low = middle
        else:
            high = middle
    if high == 0x7f800000:
        candidates = [low]
    else:
        candidates = [low, high]
    selected = min(candidates, key=lambda bits: (abs(binary_value(bits) - exact), bits % 2))
    return selected | (0x80000000 if negative else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    data = args.upstream.read_bytes()
    assert hashlib.sha256(data).hexdigest() == SHA256
    cases = []
    pattern = re.compile(r'ASSERT_F2S\("([^"]+)", (.+)\);')
    for number, line in enumerate(data.decode().splitlines(), 1):
        match = pattern.search(line)
        if not match:
            continue
        expected, literal = match.groups()
        case = {'source_line': number, 'input': literal, 'expected': expected}
        if literal.startswith('int32Bits2Float('):
            case['bits'] = int(literal[len('int32Bits2Float('):-1], 0)
        elif re.fullmatch(r'-?[0-9]+(?:\.[0-9]*)?(?:[eE][+-]?[0-9]+)?f?', literal):
            case['bits'] = encode(literal)
        elif literal in ('INFINITY', 'std::numeric_limits<float>::infinity()'):
            case['bits'] = 0x7f800000
        elif literal in ('-INFINITY', '-std::numeric_limits<float>::infinity()'):
            case['bits'] = 0xff800000
        elif literal in ('NAN', 'std::numeric_limits<float>::quiet_NaN()'):
            case['bits'] = 0x7fc00000
        else:
            raise AssertionError((number, literal))
        cases.append(case)
    assert cases
    result = {
        'attribution': 'Copyright 2018 Ulf Adams; adapted under Apache-2.0; see ../LICENSE-APACHE',
        'revision': REVISION,
        'source': 'ryu/tests/f2s_test.cc',
        'sha256': SHA256,
        'input_rounding': 'exact rational nearest binary32, ties even; both conditional regression spellings retained',
        'cases': cases,
    }
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(f'Imported {len(cases)} upstream assertions')


if __name__ == '__main__':
    main()
