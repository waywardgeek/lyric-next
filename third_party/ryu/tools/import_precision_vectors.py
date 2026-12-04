#!/usr/bin/env python3
"""Adopt the pinned Apache-2.0 Ryu precision regressions, without C evaluation."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from import_f64_vectors import encode

REVISION = '4c0618b0e44f7ef027ebae05d2cc7812048f7c8f'
HASH = 'a39eebf9f11087785556e917259e42dd2bc8626518dc8145c20b2e7938df7b9d'
STRINGS = r'(?:"[^"\n]*"\s*)+'


def input_bits(literal):
    specials = {'NAN': 0x7ff8000000000000, 'INFINITY': 0x7ff0000000000000, '-INFINITY': 0xfff0000000000000}
    if literal in specials:
        return specials[literal]
    match = re.fullmatch(r'int64Bits2Double\((0x[0-9a-fA-F]+|[0-9]+)\)', literal)
    if match:
        return int(match[1], 0)
    parts = re.fullmatch(r'ieeeParts2Double\((false|true),\s*(\d+),\s*(0x[0-9a-fA-F]+|[0-9]+)[uU]?\)', literal)
    if parts:
        fraction = int(parts[3], 16) if parts[3].startswith('0x') else int(parts[3])
        return ((parts[1] == 'true') << 63) | (int(parts[2]) << 52) | fraction
    assert re.fullmatch(r'-?[0-9]+(?:\.[0-9]*)?(?:[eE][+-]?[0-9]+)?', literal), literal
    return encode(literal)


def text_value(text):
    return ''.join(json.loads(s) for s in re.findall(r'"[^"\n]*"', text))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    raw = args.source.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == HASH, 'unexpected upstream revision bytes'
    source = raw.decode()
    rows = []

    def add(mode, literal, precision, expected, offset, origin):
        text = text_value(expected)
        # The only presentation difference from upstream is special spelling.
        normalized = {'NaN': 'nan', 'Infinity': 'inf', '-Infinity': '-inf'}.get(text, text)
        rows.append(dict(mode=mode, literal=literal.strip(), bits=input_bits(literal.strip()),
                         precision=int(precision), upstream_text=text, expected=normalized,
                         line=source.count('\n', 0, offset) + 1, origin=origin))

    arrays = list(re.finditer(r'const test_case (\w+)\[\] = \{(.*?)\n\};', source, re.S))
    assert [array[1] for array in arrays] == ['all_powers_of_ten', 'all_binary_exponents']
    record_pattern = re.compile(r'\{\s*([^,{}]+),\s*(\d+),\s*(' + STRINGS + r'),\s*(\d+),\s*(' + STRINGS + r')\}', re.S)
    for array in arrays:
        body = array.group(2)
        matches = list(record_pattern.finditer(body))
        assert len(matches) == body.count('{'), ('unparsed record', array.group(1))
        for match in matches:
            offset = array.start(2) + match.start()
            add('fixed', match[1], match[2], match[3], offset, array[1])
            add('scientific', match[1], match[4], match[5], offset, array[1])

    # Parse only actual direct calls, not #define lines or the array-based tc loops.
    for line in re.finditer(r'^\s+EXPECT_(FIXED|SCI)\(', source, re.M):
        tail = source[line.end():]
        if tail.startswith('tc.'):
            continue
        match = re.match(r'(.*?),\s*(\d+)\s*,\s*(' + STRINGS + r')\s*\);', tail, re.S)
        assert match, ('unparsed assertion', source.count('\n', 0, line.start()) + 1)
        add('fixed' if line[1] == 'FIXED' else 'scientific', match[1], match[2], match[3], line.start(), 'direct')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(revision=REVISION, source_sha256=HASH,
        license='Apache-2.0', attribution='Copyright 2018 Ulf Adams',
        normalization='NaN/Infinity/-Infinity to nan/inf/-inf only', rows=rows), indent=2) + '\n')
    print(f'PASS: imported {len(rows)} precision assertions from two complete arrays and direct calls')


if __name__ == '__main__':
    main()
