#!/usr/bin/env python3
"""Generate immutable source bans from pinned Unicode 16.0 data, not compiler code."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'unicode' / '16.0.0'
ranges = []
for filename, wanted in [('DerivedCoreProperties.txt', 'Default_Ignorable_Code_Point'), ('PropList.txt', 'Bidi_Control')]:
    for line in (DATA / filename).read_text().splitlines():
        fields = line.partition('#')[0].split(';')
        if len(fields) < 2 or fields[1].strip() != wanted:
            continue
        ends = fields[0].strip().split('..')
        ranges.append((int(ends[0], 16), int(ends[-1], 16)))
for line in (DATA / 'UnicodeData.txt').read_text().splitlines():
    fields = line.split(';')
    scalar = int(fields[0], 16)
    if fields[2] == 'Cc' and scalar not in (9, 10, 13):
        ranges.append((scalar, scalar))
merged = []
for low, high in sorted(ranges):
    if merged and low <= merged[-1][1] + 1:
        merged[-1] = (merged[-1][0], max(high, merged[-1][1]))
    else:
        merged.append((low, high))
text = '''// Generated from pinned Unicode 16.0.0; do not edit by hand.
// Unicode license: ../../../unicode/LICENSE.txt from this file.
package compiler;
// Immutable scalar values, not object-reference relationships.
const forbidden_ranges: [u32] = [
'''
text += ''.join(f'    {low}u32, {high}u32,\n' for low, high in merged)
text += '];\n'
(ROOT / 'src/source/ranges.ly').write_text(text)
print(f'Generated {len(merged)} source-ban ranges.')
