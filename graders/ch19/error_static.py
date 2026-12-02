#!/usr/bin/env python3
"""Known-OK construction is a semantic error, unlike unknown dynamic status."""
import importlib.util
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "ch14/safety_calls.py"
spec = importlib.util.spec_from_file_location("safety_calls", path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

ERROR = "LYC304: Result.Err requires a non-OK status."
CASES = [
    ("qualified_known_ok", "func bad() -> Result<i32> { return Result<i32>.Err(std.status_ok()) }", ERROR),
    ("grouped_known_ok", "func bad() -> Result<i32> { return Result<i32>.Err((status_ok())) }", ERROR),
    ("explicit_known_ok", "func bad() -> Result<i32> { return Result<i32>.Err(status_ok()) }", ERROR),
    ("implicit_known_ok", "func bad() -> Result<i32> { return status_ok() }", ERROR),
    ("known_error", 'func good() -> Result<i32> { return status_error(StatusCode.NotFound, "missing") }', None),
    ("ok_status_data", "func good() -> Result<Status> { return Result<Status>.Ok(status_ok()) }", None),
]

if __name__ == "__main__":
    raise SystemExit(runner.main(cases=CASES))
