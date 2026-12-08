"""Check-only propagation cleanup effects; never execute the unsafe programs."""
import importlib.util
import pathlib

path = pathlib.Path(__file__).resolve().parents[1] / "ch14" / "safety_calls.py"
spec = importlib.util.spec_from_file_location("propagation_safety_runner", path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

PREFIX = """
class Node { count:i32; func Node(self) { self.count=7 } }
var root:Node?
func remove() { root!.destroy(); root=null }
value class Releaser {
    func Releaser(self) {}
    final func finish(self) { remove() }
}
func finish_on_failure(state:Status) -> Status {
    let guard=Releaser()
    state?
    return Status.ok()
}
"""
CASES = []
for stale in (False, True):
    call = 'let _=finish_on_failure(Status.error(StatusCode.NotFound, "missing"))'
    operations = call + '\nvalue=9' if stale else 'value=9\n' + call
    CASES.append((
        "propagation-cleanup-" + ("stale" if stale else "last-use"),
        PREFIX + 'func use() { root=Node(); let value=ref root!.count;\n'
        + operations + '\n}',
        runner.INVALID if stale else None,
    ))

if __name__ == "__main__":
    raise SystemExit(runner.main(CASES, "propagation cleanup"))
