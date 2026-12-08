#!/usr/bin/env python3
"""Retained public Sym checks; DOTNET and LYRIC_DLL are positional arguments."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ch10'))
from tuples import main

CASES = [
    ("symbol-enum-payloads", r"""
enum MaybeName { Present(name: Sym?), Absent }
func result_name() -> Result<Sym> { return Result<Sym>.Ok(sym("payload")) }
func main() {
    let expected = sym("payload")
    match result_name() {
        Ok(name) => { assert(name == expected) }
        Err(error) => { assert(false) }
    }
    let present = MaybeName.Present(expected)
    match present {
        Present(name) => { assert(name == expected) }
        Absent => { assert(false) }
    }
    let empty = MaybeName.Present(null)
    match empty {
        Present(name) => { assert(name == null) }
        Absent => { assert(false) }
    }
    println("symbol payloads")
}
""", b"symbol payloads\n"),
    ('symbol-table-growth', r'''func main() {
    let first = sym([0u8])
    var i:u32 = 0
    while i < 80 {
        let name = sym([i as u8])
        i = i + 1
    }
    i = 0
    while i < 80 {
        let name = sym([i as u8])
        let again = sym([i as u8])
        assert(name == again)
        let bytes = name.get_name()
        assert(bytes[0] == i as u8)
        i = i + 1
    }
    let again = sym([0u8])
    assert(first == again)
    print("growth-ok")
}
''', b'growth-ok'),
    ('symbol-literal-canonical', r'''
func main() {
    let literal = `name`
    let runtime = sym("name")
    assert(literal == runtime)
    let empty = ``
    let empty_runtime = sym("")
    assert(empty == empty_runtime)
    let raw = `a\n`
    let raw_runtime = sym([97u8,92u8,110u8])
    assert(raw == raw_runtime)
    let composed = `é`
    let decomposed = sym([101u8,204u8,129u8])
    assert(composed != decomposed)
    print("literal-ok")
}
''', b'literal-ok'),
    ('symbol-library-canonical', r'''
alias std.collections as collections
func main() {
    var input:[u8]=[65u8,0u8,66u8]
    let first=sym(input)
    let repeated=sym([65u8,0u8,66u8])
    assert(first==repeated)
    input[0]=90u8
    var name=first.get_name()
    name[0]=88u8
    let unchanged=first.get_name()
    assert(unchanged[0]==65u8)
    let changed=sym(input)
    assert(changed!=first)
    let empty=sym("")
    let empty_again=sym("")
    assert(empty==empty_again)
    let values=collections.Dict<Sym,i32>()
    values.set(first,7)
    let found=values.get(repeated)
    assert(found!.value==7)
    values.destroy()
    print("ok")
}
''', b'ok'),
]
# Ordinary and literal interning must expose the same relationship effects.
PREPARE = """interface Link<parent P, child C> {
    class P {
        pub add func attach(self, child:C) {
            prepare { let name = INTERN }
        }
    }
    class C {}
}
class Graph { func Graph(self) {} }
class Node { func Node(self) {} }
relation Link<Graph:nodes, Node:graph> owns
func main() {}
"""

NEGATIVE_CASES = [
    ('symbol-prepare-runtime', PREPARE.replace('INTERN', 'sym("x")'), 'LYC308'),
    ('symbol-prepare-literal', PREPARE.replace('INTERN', '`x`'), 'LYC308'),
    ('symbol-private-name', 'func main(){ let value=sym("x"); value.name="y" }', 'LYC301'),
    ('symbol-private-constructor', 'func main(){ let value=Sym() }', 'LYC301'),
]
if __name__ == '__main__':
    raise SystemExit(main(CASES, NEGATIVE_CASES))
