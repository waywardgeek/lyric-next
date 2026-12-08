#!/usr/bin/env python3
"""Retained Chapter 33 permanent interning foundation checks.

Usage: python3 graders/ch33/interning.py DOTNET LYRIC_DLL
Uses the public Chapter 10 exact-output O0/O2 execution harness.
This exercises the real HashIndex, not a duplicate table implementation.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ch10'))
from tuples import main

CONTRACT = r'''
alias std.relations as relations
create_only class SymbolTable {
    func SymbolTable(self) {}
    func intern(self, text:[u8]) -> Symbol {
        let found=self.names.get(text)
        if found!=null { return found! }
        return Symbol(self,text)
    }
}
create_only class Symbol {
    bytes:[u8]
    hash:u64
    func Symbol(self, table:SymbolTable, text:[u8]) {
        self.bytes=copy text
        self.hash=text.get_hash()
        let inserted=table.names.try_insert(self,text)
        assert(inserted)
    }
    pub func get_hash(self) -> u64 { return self.hash }
    pub func key_equals(self, text:[u8]) -> bool { return self.bytes.equals(text) }
    func get_name(self) -> [u8] { return copy self.bytes }
}
relation relations.HashIndex<SymbolTable:names,Symbol:table,[u8]> refs
'''

CASES = [
    ('permanent-intern-lazy-global', CONTRACT + r'''
var symbols:SymbolTable?
func intern_name(text:[u8]) -> Symbol {
    if symbols==null { symbols=SymbolTable() }
    let table=symbols!
    return table.intern(text)
}
func main() {
    let first=intern_name("same")
    let second=intern_name("same")
    assert(first==second)
    print("shared")
}
''', b'shared'),
    ('permanent-intern-exact-bytes', CONTRACT + r'''
func main() {
    let table=SymbolTable()
    var input:[u8]=[65u8,0u8,66u8]
    let first=table.intern(input)
    let again=table.intern([65u8,0u8,66u8])
    assert(first==again)
    input[0]=90u8
    var spelling=first.get_name()
    spelling[0]=88u8
    let unchanged=first.get_name()
    assert(unchanged[0]==65u8)
    let different=table.intern(input)
    assert(different!=first)
    let empty=table.intern("")
    let empty_again=table.intern("")
    assert(empty==empty_again)
    var index:u32=0
    while index<40 {
        let item=table.intern([index as u8])
        let repeated=table.intern([index as u8])
        assert(item==repeated)
        index=index+1
    }
    let after_growth=table.intern([65u8,0u8,66u8])
    assert(after_growth==first)
    print("ok")
}
''', b'ok'),
]

if __name__ == '__main__':
    raise SystemExit(main(CASES, []))
