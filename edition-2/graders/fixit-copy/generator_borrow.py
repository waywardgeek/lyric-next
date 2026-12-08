#!/usr/bin/env python3
"""Retained explicit aggregate-generator borrow prerequisites for default borrowing.

Uses the public native harness: exact stdout, exit zero, C O0 and O2.
Reference parameters must preserve caller storage across producer/consumer yields.
"""
import importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("execution", ROOT / "graders/ch05/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

CASES = [
    ('generator-mutable-aggregate-capture', '''func change(values: ref [u32]) -> gen u32 {
    values[0] = 7u32
    yield values[0]
    values[0] = 9u32
}
func main() {
    let values = [1u32, 2u32]
    for number in change(ref values) {
        if number == 7u32 { print("Y") }
        values[1] = 8u32
    }
    if values[0] == 9u32 && values[1] == 8u32 { print("A") }
}
''', b'YA'),
    ('generator-readonly-aggregate-capture', '''func inspect(values: const ref [u32]) -> gen u32 {
    yield values[0]
    if values[0] == 8u32 { print("P") }
}
func main() {
    let values = [3u32]
    for number in inspect(ref values) {
        if number == 3u32 { print("Y") }
        values[0] = 8u32
    }
    if values[0] == 8u32 { print("A") }
}
''', b'YPA'),
    ('generator-borrow-break-leaves-owner', '''func inspect(values: ref [u32]) -> gen u32 {
    yield values[0]
    print("BAD")
}
func main() {
    let values = [4u32]
    for number in inspect(ref values) {
        if number == 4u32 { print("Y") }
        break
    }
    values.push(5u32)
    if len(values) == 2u64 && values[0] == 4u32 { print("A") }
}
''', b'YA'),
]
# Keep explicit acquisitions above as compatibility controls. These variants
# exercise the same producer/consumer behavior with the new default mode.
for name, source, expected in list(CASES):
    CASES.append((
        name + "-default",
        source.replace("values: ref [u32]", "values: [u32]")
              .replace("(ref values)", "(values)"),
        expected,
    ))

CASES.append(('generator-fresh-owner-once', '''var calls:u32
func make_values()->[u32] {
    calls += 1u32
    return [4u32]
}
func change(values:[u32])->gen u32 {
    values[0] = 7u32
    yield values[0]
    values.push(9u32)
    if len(values) == 2u64 { print("P") }
}
func main() {
    for value in change(make_values()) {
        if value == 7u32 { print("Y") }
    }
    if calls == 1u32 { print("A") }
}
''', b'YPA'))

if __name__ == '__main__':
    raise SystemExit(runner.main(cases=CASES, overflows=[], rejections=[]))
