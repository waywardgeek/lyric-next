#!/usr/bin/env python3
"""Retained primitive arithmetic safety checks; SDK and compiler DLL are arguments.

Uses the independent scalar runner's exact stdout/status/diagnostic contract at
native O0 and O2. Undefined unsafe overflow is deliberately never executed.
"""
from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("scalar_runner", ROOT / "graders/ch05/run.py")
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)

CASES = [
    ("arithmetic-operator-regression", 'func main() { let a: i32 = 7; let b: i32 = 3; println(f"{a + b} {a * b} {a - b} {a / b}") }', b"10 21 4 2\n"),
]
RUNTIME_FAILURES = []
for name, kind, initial, method, argument, operation in [
    ("primitive-add-overflow", "i32", "2147483647", "add", "1", "addition"),
    ("primitive-mul-overflow", "u32", "4294967295", "mul", "2", "multiplication"),
]:
    source = f'func main() {{ let value: {kind} = {initial}; let result = value.{method}({argument}); println(f"{{result}}") }}'
    # Primitive call diagnostics identify the selected method token.
    column = source.index(method + "(") + 1
    RUNTIME_FAILURES.append((name, source, column,
        f"LYR001: integer overflow in {kind} {operation}", ('main',)))

if __name__ == "__main__":
    raise SystemExit(runner.main(CASES, (), (), RUNTIME_FAILURES))
