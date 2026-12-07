"""Compile-only mandatory handling; explicit discard remains a visible opt-out."""
import importlib.util
import pathlib

path = pathlib.Path(__file__).resolve().parents[1] / "ch14" / "safety_calls.py"
spec = importlib.util.spec_from_file_location("mandatory_handling_runner", path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

IGNORED = "LYC304: Fallible value must be used or explicitly discarded with let _."
CASES = [
    ("write-only-status", "func test() { var outcome=Status.ok(); outcome=Status.ok(); }", IGNORED),
    ("nested-unused-status", "func test() { if true { let outcome=Status.ok(); } }", IGNORED),
    ("read-after-write", "func test() { var outcome=Status.ok(); outcome=Status.ok(); assert((const ref outcome).is_ok()) }", None),
    ("propagated-local", "func test() -> Status { let outcome=Status.ok(); outcome?; return }", None),
    ("ignored-status", "func test() { Status.ok(); }", IGNORED),
    ("ignored-result", "func test() { Result<i32>.Ok(7); }", IGNORED),
    ("unused-status-local", "func test() { let outcome=Status.ok(); }", IGNORED),
    ("unused-result-local", "func test() { let outcome=Result<i32>.Ok(7); }", IGNORED),
    ("explicit-status-discard", "func test() { let _=Status.ok(); }", None),
    ("explicit-result-discard", "func test() { let _=Result<i32>.Ok(7); }", None),
    ("read-status", "func test() { let outcome=Status.ok(); assert((const ref outcome).is_ok()) }", None),
    ("returned-result", "func test() -> Result<i32> { let outcome=Result<i32>.Ok(7); return outcome }", None),
]

if __name__ == "__main__":
    raise SystemExit(runner.main(CASES, "mandatory handling"))
