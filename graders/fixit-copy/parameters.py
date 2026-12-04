#!/usr/bin/env python3
"""Retained ordinary aggregate parameter checks; supply DOTNET COMPILER_DLL.

Uses the public Chapter 5 harness at C -O0/-O2: exit zero and exact stdout.
Optional --soa/--debug select layouts. Borrow rejection and allocator checks
are separate obligations; successful outputs alone do not establish them.
"""
import sys
from local_borrow import runner

CASES = [
    ("fresh-argument-cleanup-boundary", """
var drops:i32
value class Token {
    func Token(self) {}
    final func finish(self) { drops += 1 }
}
struct Wrapper { token:Token; bytes:[i32] }
func inspect(value:Wrapper)->i32 { return value.bytes[0] }
func inspect_bytes(bytes:[i32])->i32 { return bytes[0] }
func named_owner() {
    let value=Wrapper { token:Token(),bytes:[7] }
    assert(inspect(value)==7)
    assert(drops==2)
}
func main() {
    assert(inspect(Wrapper { token:Token(),bytes:[3] })==3)
    assert(drops==1)
    assert(inspect_bytes(Wrapper { token:Token(),bytes:[5] }.bytes)==5)
    assert(drops==2)
    named_owner()
    assert(drops==3)
    print("ok")
}
""", b"ok"),
    ('temporary-contained-reference', """
struct View { cell:ref u32 }
func change(view:View) { view.cell = 9 }
func main() {
    var number = 1u32
    change(View{cell:ref number})
    assert(number == 9)
    print("R")
}
""", b'R'),

    ('generic-default-aggregate', '''
func replace<T>(target:T, replacement:T) { target = copy replacement }
func main() {
    let bytes:[u8] = [1]
    let replacement:[u8] = [9]
    replace(bytes, replacement)
    assert(bytes[0] == 9)
    assert(replacement[0] == 9)
    print("G")
}
''', b'G'),
    ('split-default-aggregate', '''
func change(bytes:[u8])
func change(bytes:[u8]) { bytes[0] = 9 }
func main() {
    let bytes:[u8] = [1]
    change(bytes)
    assert(bytes[0] == 9)
    print("S")
}
''', b'S'),
    ('method-default-aggregate', '''
class Editor {
    func Editor(self) {}
    func change(self, bytes:[u8]) { bytes[0] = 9 }
}
func main() {
    let editor = Editor()
    let bytes:[u8] = [1]
    editor.change(bytes)
    assert(bytes[0] == 9)
    editor.destroy()
    print("M")
}
''', b'M'),
    ('explicit-reference-to-named-fresh-owner', '''
var calls:u32
func make()->[u8] {
    calls += 1
    return [1]
}
func update(bytes:ref [u8]) {
    bytes[0] = 9
}
func main() {
    let bytes = make()
    update(ref bytes)
    assert(calls == 1)
    assert(bytes[0] == 9)
    println("named temporary")
}
''', b'named temporary\n'),
    ('array-parameter-writes-through', '''
func update(bytes:[u8]) {
    bytes[0] = 9
}
func main() {
    let bytes:[u8] = [1]
    update(bytes)
    assert(bytes[0] == 9)
    println("array")
}
''', b'array\n'),
    ('aggregate-parameter-replacement-writes-through', '''
func replace(bytes:[u8]) {
    bytes = [7, 8]
}
func main() {
    let bytes:[u8] = [1]
    replace(bytes)
    assert(len(bytes) == 2)
    assert(bytes[0] == 7)
    println("replacement")
}
''', b'replacement\n'),
    ('record-and-tuple-parameters-write-through', '''
struct Box { number:i32 }
func update(box:Box, pair:(i32, i32)) {
    box.number = 8
    pair.0 = 6
}
func main() {
    let box = Box { number:1 }
    let pair = (1, 2)
    update(box, pair)
    assert(box.number == 8)
    assert(pair.0 == 6)
    println("aggregates")
}
''', b'aggregates\n'),
    ('explicit-copy-argument-is-independent', '''
func update(bytes:[u8]) {
    bytes[0] = 9
    assert(bytes[0] == 9)
}
func main() {
    let bytes:[u8] = [1]
    update(copy bytes)
    assert(bytes[0] == 1)
    println("copy")
}
''', b'copy\n'),
    ('fresh-argument-evaluated-once', '''
var calls:u32
func make()->[u8] {
    calls += 1
    return [1]
}
func update(bytes:[u8]) {
    bytes[0] = 9
    assert(bytes[0] == 9)
}
func main() {
    update(make())
    assert(calls == 1)
    println("temporary")
}
''', b'temporary\n'),
    ('later-argument-mutation-visible-through-borrow', '''
func change(bytes:ref [u8])->u8 {
    bytes[0] = 7
    return 3
}
func inspect(bytes:[u8], marker:u8) {
    assert(bytes[0] == 7)
    assert(marker == 3)
}
func main() {
    let bytes:[u8] = [1]
    inspect(bytes, change(ref bytes))
    assert(bytes[0] == 7)
    println("later argument")
}
''', b'later argument\n'),
    ('fresh-arguments-left-to-right', '''
var order:u32
func first()->[u8] {
    assert(order == 0)
    order = 1
    return [2]
}
func second()->[u8] {
    assert(order == 1)
    order = 2
    return [3]
}
func combine(left:[u8], right:[u8])->u8 {
    assert(order == 2)
    left[0] = left[0] + right[0]
    return left[0]
}
func main() {
    assert(combine(first(), second()) == 5)
    assert(order == 2)
    println("ordered temporaries")
}
''', b'ordered temporaries\n'),
    ('constructor-fresh-owner-call-boundary', '''
var drops:i32
value class Token {
    func Token(self) {}
    final func finish(self) { drops += 1 }
}
struct Wrapper { token:Token; bytes:[i32] }
class Sink {
    func Sink(self, value:Wrapper) { assert(value.bytes[0] == 7) }
}
func main() {
    let sink = Sink(Wrapper { token:Token(), bytes:[7] })
    assert(drops == 1)
    sink.destroy()
    print("C")
}
''', b'C'),
    ('scalar-parameter-remains-value', '''
func inspect(number:i32)->i32 {
    return number + 1
}
func main() {
    var number = 1
    assert(inspect(number) == 2)
    assert(number == 1)
    println("scalar")
}
''', b'scalar\n'),
]

if __name__ == '__main__':
    emission_options = []
    for option in ('--soa', '--debug'):
        if option in sys.argv:
            sys.argv.remove(option)
            emission_options.append(option)
    raise SystemExit(runner.main(
        cases=CASES, overflows=[], rejections=[],
        emission_options=emission_options))
