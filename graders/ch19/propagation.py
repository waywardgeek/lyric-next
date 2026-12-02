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

CASES = []
for source_result in (False, True):
    for target_result in (False, True):
        source_type = "Result<i32>" if source_result else "Status"
        target_type = "Result<bool>" if target_result else "Status"
        success = "Result<i32>.Ok(7)" if source_result else "status_ok()"
        failure = "Result<i32>.Err(error)" if source_result else "error"
        target_success = "Result<bool>.Ok(true)" if target_result else "status_ok()"
        consume = "let value = produce(fail)?\n    assert(value == 7)" if source_result else "produce(fail)?"
        check = '''
    match forward(false) {
        Ok(value) => { assert(value) }
        Err(error) => { assert(false) }
    }
    match forward(true) {
        Ok(value) => { assert(false) }
        Err(error) => {
            assert(status_code(error) is StatusCode.NotFound)
            println(status_message(error))
        }
    }
''' if target_result else '''
    assert(status_is_ok(forward(false)))
    let error = forward(true)
    assert(status_code(error) is StatusCode.NotFound)
    println(status_message(error))
'''
        source = f'''
func produce(fail:bool) -> {source_type} {{
    println("operand")
    if fail {{
        let error = status_error(StatusCode.NotFound, "missing")
        return {failure}
    }}
    return {success}
}}
func forward(fail:bool) -> {target_type} {{
    {consume}
    println("continued")
    return {target_success}
}}
func main() {{
{check}
}}
'''
        name = f"{'result' if source_result else 'status'}-to-{'result' if target_result else 'status'}"
        CASES.append((name, source, b"operand\ncontinued\noperand\nmissing\n"))

# Final hooks make cleanup order observable without inspecting compiler internals.
CASES.extend([
    ("propagation-local-cleanup", '''
value class Guard {
    func Guard(self) {}
    final func finish(self) { print("F") }
}
func attempt(fail:bool) -> Status {
    if fail { return status_error(StatusCode.NotFound, "missing") }
    return status_ok()
}
func guarded(fail:bool) -> Status {
    let guard = Guard()
    attempt(fail)?
    print("C")
    return status_ok()
}
func main() {
    print("A")
    assert(!status_is_ok(guarded(true)))
    print("B")
    assert(status_is_ok(guarded(false)))
    print("E")
}
''', b"AFBCFE"),
    ("propagation-counted-success-payload", '''
value class Item {
    func Item(self) {}
    final func finish(self) { print("F") }
}
func produce() -> Result<Item> { return Result<Item>.Ok(Item()) }
func consume() -> Status {
    let item = produce()?
    print("C")
    return status_ok()
}
func main() {
    assert(status_is_ok(consume()))
    print("E")
}
''', b"CFE"),
])

if __name__ == "__main__":
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ("--soa", "--debug"):
        options.append(sys.argv.pop(1))
    raise SystemExit(tuples.main(CASES, [], emission_options=options))
