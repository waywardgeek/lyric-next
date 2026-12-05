#!/usr/bin/env python3
"""Union initialization contracts, using the retained exact LYR011 harness.

Run from the repository root: union_defaults.py [--soa] [--runtime-debug]
COMPILER [ARG ...]. Each case is compiled at C O0/O2 in safe and unsafe modes.
The internal empty tag is cleanup state, never a source-level default value.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ch10'))
from tuples import main

CASES = [
    ('union-default-empty-array-boundary', '''func main() {
        var rows:[([(i32|bool,i32)],i32)]=[]
        rows.resize(1)
        if !(len(rows[0].0)==0u64) { println("mismatch"); }
        if !(rows[0].1==0) { println("mismatch"); }
        print("empty")
    }''', b'empty'),
]
RUNTIME_CASES = [
    ('union-default-growth-forbidden', '''func main() {
        var rows:[(i32|bool,i32)]=[]
        rows.resize(1)
    }''', None),
    ('union-default-regrowth-forbidden', '''func main() {
        let item:i32|bool=42
        var rows=[(item,7)]
        rows.truncate(0)
        rows.resize(1)
    }''', None),
]

if __name__ == '__main__':
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ('--soa', '--runtime-debug'):
        option = sys.argv.pop(1)
        options.append('--debug' if option == '--runtime-debug' else option)
    for unsafe in (False, True):
        mode = (*options, '--unsafe') if unsafe else tuple(options)
        # Chapter 27 omits dynamic precondition guards under unsafe. These
        # invalid growth cases must not execute there; safe still requires LYR011.
        runtime_cases = [] if unsafe else RUNTIME_CASES
        result = main(CASES, [], label='union initialization',
                      runtime_cases=runtime_cases, emission_options=mode)
        if result:
            raise SystemExit(result)
