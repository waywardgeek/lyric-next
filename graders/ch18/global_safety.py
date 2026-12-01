"""Retained global object-lifetime checks; never execute these programs.

Reuse the strict check-only runner: exact located LYC326 for stale uses,
exit zero and empty streams for use-before-destruction controls.
"""
import importlib.util
import pathlib

runner_path = pathlib.Path(__file__).resolve().parents[1] / "ch14" / "safety_calls.py"
spec = importlib.util.spec_from_file_location("global_safety_runner", runner_path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

PREFIX = """
class Node { count:i32; func Node(self) { self.count=7 } }
var root:Node?
func remove() { root!.destroy(); root=null }
func forward() { remove() }
"""
CASES = []
for helper in ("remove", "forward"):
    for stale in (False, True):
        operations = (
            f"{helper}(); value=9" if stale
            else f"value=9; {helper}()"
        )
        CASES.append((
            helper + ("-before-use" if stale else "-after-last-use"),
            PREFIX + "func use() { root=Node(); let value=ref root!.count; "
            + operations + " }",
            runner.INVALID if stale else None,
        ))

for stale in (False, True):
    operations = "remove(); value=9" if stale else "value=9; remove()"
    CASES.append((
        "parameter-alias-" + ("stale" if stale else "last-use"),
        PREFIX + "func update(value:ref i32) { " + operations + " }"
        + "\nfunc use() { root=Node(); update(ref root!.count) }",
        runner.INVALID if stale else None,
    ))

# Cleanup is an effectful call boundary: a counted local's final hook can
# destroy an object reached through a different global. Check both local
# cleanup and a helper summary, with valid last-use controls for each.
HOOK_PREFIX = PREFIX + """
value class Releaser {
    func Releaser(self) {}
    final func finish(self) { remove() }
}
func release() { let item=Releaser() }
"""
for name, cleanup in (
    ("local-final-hook", "if true { let item=Releaser() }"),
    ("helper-final-hook", "release()"),
):
    for stale in (False, True):
        operations = (
            cleanup + "\nvalue=9" if stale
            else "value=9\n" + cleanup
        )
        CASES.append((
            name + ("-stale" if stale else "-last-use"),
            HOOK_PREFIX
            + "func use() { root=Node(); let value=ref root!.count; "
            + operations + " }",
            runner.INVALID if stale else None,
        ))

if __name__ == "__main__":
    raise SystemExit(runner.main(CASES, "global object lifetime"))
