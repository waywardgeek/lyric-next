"""Compile-only propagation admission: canonical types and valid return targets."""
import importlib.util
import pathlib

path = pathlib.Path(__file__).resolve().parents[1] / "ch14" / "safety_calls.py"
spec = importlib.util.spec_from_file_location("propagation_admission_runner", path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

OPERAND = "LYC304: Propagation requires Status or Result<T>."
CONTEXT = "LYC304: Propagation requires a Status or Result<T> function result."
CASES = [
    ("ordinary-bare-return", "func test() -> i32 { return }", "LYC304: Expected i32, got unit."),
    ("result-value-bare-return", "func test() -> Result<i32> { return }", "LYC304: Expected Result, got unit."),
    ("result-value-fallthrough", "func test() -> Result<i32> {}", "LYC309: Function 'test' may finish without returning Result."),
    ("integer-operand", "func test() -> Status { let n=7; n?; return Status.ok() }", OPERAND),
    ("shape-is-not-identity", """
        enum Box<T> { Ok(value:T); Err(error:Status) }
        func test(value:Box<i32>) -> Status { value?; return Status.ok() }
    """, OPERAND),
    ("ordinary-result", "func test() -> i32 { Status.ok()?; return 7 }", CONTEXT),
    ("final-hook", """
        value class Guard {
            func Guard(self) {}
            final func finish(self) { Status.ok()? }
        }
    """, CONTEXT),
    ("field-initializer", "struct Holder { value:unit = Status.ok()? }", CONTEXT),
    ("status-context", "func test() -> Status { Status.ok()?; return Status.ok() }", None),
    ("result-context", "func test() -> Result<i32> { Status.ok()?; return Result<i32>.Ok(7) }", None),
]

if __name__ == "__main__":
    raise SystemExit(runner.main(CASES, "propagation admission"))
