#!/usr/bin/env python3
"""Retained ordinary enum unit-payload construction, return and match checks."""
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('tuple_harness', ROOT / 'graders/ch10/tuples.py')
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)

CASES = [
    ('unit-enum-payload', '''
enum Completed { Done(value:unit) }
func complete() -> Completed { return Completed.Done(()) }
func main() {
    let result = complete()
    match result { Done(value) => { print("ordinary") } }
}
''', b'ordinary'),
    ('unit-generic-enum-payload', '''
enum Box<T> { Item(value:T) }
func wrap() -> Box<unit> { return Box<unit>.Item(()) }
func main() {
    let result = wrap()
    match result { Item(value) => { print("generic") } }
}
''', b'generic'),
]

if __name__ == '__main__':
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ('--soa', '--debug'):
        options.append(sys.argv.pop(1))
    raise SystemExit(harness.main(CASES, [], emission_options=options))
