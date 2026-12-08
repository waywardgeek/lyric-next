#!/usr/bin/env python3
"""Retained canonical Result.Err construction checks; real emitted C at O0/O2."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("ch19_error_tuple_runner", ROOT / "graders/ch10/tuples.py")
assert spec and spec.loader
runner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runner
spec.loader.exec_module(runner)

CASES = [
    ("non_ok_error", '''func main() {
    let result = Result<i32>.Err(Status.error(StatusCode.InvalidArgument, "bad"))
    match result {
        Ok(value) => { print("wrong") }
        Err(error) => { print((const ref error).message()) }
    }
}''', b"bad"),
    ("ok_status_is_data", '''func main() {
    let result = Result<Status>.Ok(Status.ok())
    match result {
        Ok(value) => { if !(const ref value).is_ok() { print("mismatch") } }
        Err(error) => { print("wrong variant") }
    }
    print("data")
}''', b"data"),
]
RUNTIME_CASES = [
    ("explicit_err_ok", '''func obtain() -> Status { return Status.ok() }
func main() {
    let result = Result<i32>.Err(obtain())
    match result {
        Ok(value) => { print("wrong") }
        Err(error) => { print((const ref error).message()) }
    }
}''', None),
    ("implicit_err_ok", '''func obtain() -> Status { return Status.ok() }
func main() {
    let result: Result<i32> = obtain()
    match result {
        Ok(value) => { print("wrong") }
        Err(error) => { print((const ref error).message()) }
    }
}''', None),
]

if __name__ == "__main__":
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ("--soa", "--debug", "--unsafe"):
        options.append(sys.argv.pop(1))
    raise SystemExit(runner.main(
        cases=CASES,
        negative_cases=(),
        # Chapter 27 inspects invalid unsafe construction without executing it.
        runtime_cases=() if "--unsafe" in options else RUNTIME_CASES,
        runtime_diagnostic=b"LYR015: Result.Err requires a non-OK status",
        label="error-construction",
        emission_options=options))
