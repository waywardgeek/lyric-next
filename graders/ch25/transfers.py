#!/usr/bin/env python3
"""Retained Chapter 25 ownership-transfer execution checks.

Supply DOTNET COMPILER_DLL; optional --soa/--debug select generated layouts.
The public Chapter 5 harness requires exit zero and exact stdout at C -O0/-O2.
These checks establish behavior, not allocation counts or lifetime soundness.
"""
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("execution", ROOT / "graders/ch05/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

CASES = [
    ("transferred-leaf-cleanup", '''
var drops:i32
value class Token {
    func Token(self) {}
    final func finish(self) { drops += 1 }
}
var saved:[Token]
func make()->[Token] {
    let items = [Token()]
    return items
}
func publish() {
    let items = [Token()]
    saved = items
    assert(drops == 1)
}
func main() {
    let returned = make()
    assert(drops == 0)
    returned = []
    assert(drops == 1)
    publish()
    assert(drops == 1)
    saved = [Token()]
    assert(drops == 2)
    saved = []
    assert(drops == 3)
    println("cleanup")
}
''', b"cleanup\n"),
    ("global-struct-owner", '''
struct Path { bytes:[u8] }
var saved:Path
func main() {
    saved = Path{bytes:[9u8]}
    let path = Path{bytes:[1u8, 2u8]}
    saved = path
    assert(saved.bytes[1] == 2)
    path = Path{bytes:[3u8]}
    assert(path.bytes[0] == 3)
    assert(saved.bytes[0] == 1)
    saved = Path{bytes:[]}
    println("struct global")
}
''', b"struct global\n"),
    ("global-tuple-owner", '''
var saved:([u8], [u8])
func main() {
    let pair = ([1u8], [2u8])
    saved = pair
    assert(saved.0[0] == 1)
    assert(saved.1[0] == 2)
    pair = ([3u8], [4u8])
    assert(pair.0[0] == 3)
    saved = ([], [])
    println("tuple global")
}
''', b"tuple global\n"),
    ("qualified-global-owner", '''
package state
var saved:[u8]
func main() {
    let path = [6u8]
    state.saved = path
    assert(state.saved[0] == 6)
    path = [7u8]
    assert(path[0] == 7)
    state.saved = []
    println("qualified global")
}
''', b"qualified global\n"),
    ("return-local-owner", '''
func make_path()->[u8] {
    let path = [47u8, 116u8, 109u8, 112u8]
    return path
}
func main() {
    let path = make_path()
    assert(len(path) == 4)
    assert(path[0] == 47)
    assert(path[3] == 112)
    println("returned")
}
''', b"returned\n"),
    ("global-owner-replacement", '''
var global_path:[u8]
func make_path() {
    let path = [47u8, 116u8, 109u8, 112u8]
    global_path = path
}
func main() {
    global_path = [9u8]
    make_path()
    assert(len(global_path) == 4)
    assert(global_path[1] == 116)
    global_path = []
    println("global")
}
''', b"global\n"),
    ("explicit-copy-preserves-owner", '''
var global_path:[u8]
func main() {
    let path = [1u8, 2u8]
    global_path = copy path
    path[0] = 3
    assert(global_path[0] == 1)
    assert(path[0] == 3)
    global_path = []
    println("copy")
}
''', b"copy\n"),
    ("whole-local-reinitialization", '''
var global_path:[u8]
func main() {
    let path = [1u8]
    global_path = path
    path = [2u8]
    assert(path[0] == 2)
    assert(global_path[0] == 1)
    global_path = []
    println("reinitialized")
}
''', b"reinitialized\n"),
    ("both-branches-reinitialize", '''
var global_path:[u8]
func exercise(select:bool) {
    let path = [1u8]
    if select {
        global_path = path
        path = [2u8]
    } else {
        global_path = path
        path = [3u8]
    }
    assert(path[0] != 1)
}
func main() {
    exercise(true)
    exercise(false)
    global_path = []
    println("branches")
}
''', b"branches\n"),
    ("loop-reinitializes-owner", '''
var saved:[u8]
func main() {
    let path = [1u8]
    var count:u32 = 0
    while count < 3 {
        saved = path
        path = [2u8]
        count += 1
    }
    let alias = path
    alias[0] = 4
    assert(path[0] == 4)
    assert(saved[0] == 2)
    saved = []
    println("loop reset")
}
''', b"loop reset\n"),
    ("loop-local-owner", '''
var saved:[u8]
func main() {
    var count:u32 = 0
    while count < 3 {
        let path = [7u8]
        saved = path
        count += 1
    }
    assert(saved[0] == 7)
    saved = []
    println("loop local")
}
''', b"loop local\n"),
    ("reinitialize-after-loop-exit", '''
var saved:[u8]
func main() {
    let path = [1u8]
    while true { saved = path; break }
    path = [5u8]
    assert(path[0] == 5)
    saved = []
    println("exit reset")
}
''', b"exit reset\n"),

]

if __name__ == "__main__":
    emission_options = []
    for option in ("--soa", "--debug"):
        if option in sys.argv:
            sys.argv.remove(option)
            emission_options.append(option)
    raise SystemExit(runner.main(
        cases=CASES, overflows=[], rejections=[],
        emission_options=emission_options))
