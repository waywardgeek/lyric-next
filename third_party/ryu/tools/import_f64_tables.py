#!/usr/bin/env python3
"""Verify and translate pinned Ryu binary64 tables; never fetch inputs implicitly."""
import argparse
import hashlib
from pathlib import Path
import re

REVISION = '4c0618b0e44f7ef027ebae05d2cc7812048f7c8f'
SHA256 = '2618f6e5fae6c4443899b184efe3d08295dd267dc9f1a994c983c7caca59ebe6'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('header', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    raw = args.header.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHA256, 'not the pinned table header'
    text = raw.decode('utf-8')
    lines = ['// Copyright 2018 Ulf Adams',
             '// Apache-2.0; see ../LICENSE-APACHE and ../PROVENANCE.md.',
             f'// Generated from Ryu {REVISION} d2s_full_table.h.',
             f'// Input SHA-256: {SHA256}',
             '// Regenerate with tools/import_f64_tables.py; factors checked exactly.',
             'package ryu', '']
    for name, target, count, inverse in [
        ('DOUBLE_POW5_INV_SPLIT', 'double_inverse_factors', 342, True),
        ('DOUBLE_POW5_SPLIT', 'double_power_factors', 326, False),
    ]:
        match = re.search(r'\b' + name + r'\[[^;]+?=\s*\{(.*?)\};', text, re.S)
        assert match, name
        rows = [tuple(map(int, pair)) for pair in
                re.findall(r'\{\s*(\d+)u,\s*(\d+)u\s*\}', match.group(1))]
        assert len(rows) == count, name
        lines.append(f'const {target}: [(u64, u64)] = [')
        for index, (low, high) in enumerate(rows):
            power = 5 ** index
            bits = power.bit_length()
            if inverse:
                expected = (1 << (bits - 1 + 125)) // power + 1
            else:
                shift = bits - 125
                expected = power >> shift if shift >= 0 else power << -shift
            assert low + (high << 64) == expected, (name, index)
            lines.append(f'    ({low}u64, {high}u64),')
        lines.extend([']', ''])
    args.output.write_text('\n'.join(lines))
    print('Verified and generated 668 binary64 factors')


if __name__ == '__main__':
    main()
