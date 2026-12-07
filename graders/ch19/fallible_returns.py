#!/usr/bin/env python3
"""Retained propagation behavior through the real emitted-C pipeline.

Each case distinguishes once-only operand evaluation, success continuation,
and failure return. Explicit returns isolate ? from implicit unit success.
"""
from pathlib import Path
import importlib.util
import sys

spec = importlib.util.spec_from_file_location(
    "tuples", Path(__file__).resolve().parents[1] / "ch10" / "tuples.py")
tuples = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tuples)

CASES = [
    ("implicit-fallible-success", r'''
value class Guard {
    func Guard(self) {}
    final func finish(self) { print("F") }
}
func status_bare() -> Status { let guard = Guard(); print("A"); return }
func status_fallthrough() -> Status { let guard = Guard(); print("B") }
func result_bare() -> Result<unit> { let guard = Guard(); print("C"); return }
func result_fallthrough() -> Result<unit> { let guard = Guard(); print("D") }
func main() {
    let bare = status_bare()
    assert((const ref bare).is_ok())
    let fallthrough = status_fallthrough()
    assert((const ref fallthrough).is_ok())
    match result_bare() { Ok(value) => { print("O") }; Err(error) => { print("X") } }
    match result_fallthrough() { Ok(value) => { print("O") }; Err(error) => { print("X") } }
}
''', b"AFBFCFODFO"),
]

if __name__ == "__main__":
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ("--soa", "--debug"):
        options.append(sys.argv.pop(1))
    raise SystemExit(tuples.main(CASES, [], emission_options=options))
