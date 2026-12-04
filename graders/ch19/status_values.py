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
    ("qualified-static-status-methods", '''
func main() {
    let success = std.Status.ok()
    assert(success.is_ok())
    assert((Status.ok()).is_ok())
    assert((std.Status.ok()).is_ok())
    let failure = std.Status.error(StatusCode.NotFound, "qualified")
    assert(failure.code() is StatusCode.NotFound)
    println(failure.message())
}
''', b"qualified\n"),
    ("status-copy-and-message-independence", '''
func main() {
    let success = Status.ok()
    assert(success.is_ok())
    assert(success.code() is StatusCode.Ok)
    let failure = Status.error(StatusCode.NotFound, "missing")
    let copied = copy failure
    assert(!copied.is_ok())
    assert(copied.code() is StatusCode.NotFound)
    var message = copied.message()
    message[0u64] = 88u8
    println(message)
    println(failure.message())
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
        Err(error) => { println(error.message()) }
    }
}
''', b"done\nbad input\n"),
]

if __name__ == "__main__":
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ("--soa", "--debug"):
        options.append(sys.argv.pop(1))
    raise SystemExit(tuples.main(CASES, [], emission_options=options))
