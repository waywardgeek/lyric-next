#!/usr/bin/env python3
"""Retained ordinary Status/Result values; no propagation claim.

Uses the public emitted-C harness at both C optimization levels. Leading
--soa and --debug select representation modes before the compiler command.
"""
from pathlib import Path
import importlib.util
import sys

spec = importlib.util.spec_from_file_location(
    "tuples", Path(__file__).resolve().parents[1] / "ch10" / "tuples.py")
tuples = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tuples)

CASES = [
    # A const field borrow must use the original Status, not a mutable copy.
    ("status-readonly-field-receiver", '''
struct Report { status: Status }
func main() {
    let report = Report { status: Status.error(StatusCode.NotFound, "field") }
    assert(!(const ref report.status).is_ok())
    assert((const ref report.status).code() is StatusCode.NotFound)
    println((const ref report.status).message())
}
''', b"field\n"),
    ("qualified-static-status-methods", '''
func main() {
    let success = std.Status.ok()
    assert((const ref success).is_ok())
    let local_success = Status.ok()
    assert((const ref local_success).is_ok())
    let qualified_success = std.Status.ok()
    assert((const ref qualified_success).is_ok())
    let failure = std.Status.error(StatusCode.NotFound, "qualified")
    assert((const ref failure).code() is StatusCode.NotFound)
    println((const ref failure).message())
}
''', b"qualified\n"),
    ("status-copy-and-message-independence", '''
func main() {
    let success = Status.ok()
    assert((const ref success).is_ok())
    assert((const ref success).code() is StatusCode.Ok)
    let failure = Status.error(StatusCode.NotFound, "missing")
    let copied = copy failure
    assert(!(const ref copied).is_ok())
    assert((const ref copied).code() is StatusCode.NotFound)
    var message = (const ref copied).message()
    message[0u64] = 88u8
    println(message)
    println((const ref failure).message())
}
''', b"Xissing\nmissing\n"),
    ("ordinary-result-values", '''
func number() -> Result<i32> {
    return Result<i32>.Ok(7)
}
func done() -> Result<unit> {
    return Result<unit>.Ok(())
}
func failed() -> Result<i32> {
    return Result<i32>.Err(Status.error(StatusCode.InvalidArgument, "bad input"))
}
func main() {
    match number() {
        Ok(value) => { assert(value == 7) }
        Err(error) => { assert(false) }
    }
    match done() {
        Ok(value) => { println("done") }
        Err(error) => { assert(false) }
    }
    match failed() {
        Ok(value) => { assert(false) }
        Err(error) => { println((const ref error).message()) }
    }
}
''', b"done\nbad input\n"),
]

if __name__ == "__main__":
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ("--soa", "--debug"):
        options.append(sys.argv.pop(1))
    raise SystemExit(tuples.main(CASES, [], emission_options=options))
