#!/usr/bin/env python3
"""Retained Chapter 29 nominal-generic behavior checks.

Invoke from the repository root with COMPILER [ARG ...]. The shared runner
compiles each successful source to C and executes it at O0 and O2, requiring
exact stdout, empty stderr and exit zero. Observations do not rely on assert.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ch10'))
from tuples import main

# These are the first construction slice, not the complete chapter inventory.
CASES = [
    ("generic-class-forward-field-discovery", """class Holder {
    item:Box<i32>?
    func Holder(self) { self.item=null }
}
value class Box<T> {
    value:T
    func Box(self,value:T) { self.value=value }
}
func main() { let holder=Holder(); print("ok") }
""", b"ok"),
    ("generic-struct-storage-contract", """struct Box<T> { value:T }
func make()->Box<[i32]> {
    let owner=Box<[i32]>{value:[1,2]}
    let alias=owner
    let independent=copy owner
    alias.value[0]=8
    print(f"{owner.value[0]};{independent.value[0]};")
    return independent
}
func main() {
    let result=make()
    print(f"{result.value[0]};{result.value[1]}")
}
""", b"8;1;1;2"),
    ("generic-class-reversed-contributions", """class Box<T> {
    func Box(self,value:T) { self.value=value }
    func get(self)->T { return self.value }
}
class Box<T> { value:T }
func main() { let box=Box<i32>(13); print(f"{box.get()}") }
""", b"13"),
    ("generic-class-reused-identity", """class Box<T> {
    value:T
    func Box(self,value:T) { self.value=value }
}
func read(box:Box<i32>)->i32 { return box.value }
func main() {
    let first=Box<i32>(3)
    let second=Box<i32>(9)
    print(f"{read(first)};{read(second)}")
}
""", b"3;9"),
    ("generic-class-unused-declarations", """class Unused {
    value:i32
    func Unused(self) { self.value=5 }
}
class Template<T> {
    value:T
    func Template(self,value:T) { self.value=value }
}
func main() { print("ok") }
""", b"ok"),
    ("generic-class-recursive-counted", """value class Link<T> {
    value:T
    next:Link<T>?
    func Link(self,value:T) { self.value=value; self.next=null }
    final func finish(self) { print("drop") }
}
func main() { let link=Link<i32>(7); print(f"{link.value};") }
""", b"7;drop"),
    ("generic-class-counted-cleanup", """value class Node {
    func Node(self) {}
    final func finish(self) { print("drop") }
}
class Holder<T> {
    item:T
    func Holder(self,item:T) { self.item=item }
}
func main() {
    let node=Node()
    let holder=Holder<Node>(node)
    holder.destroy()
    print("alive;")
}
""", b"alive;drop"),
    ("generic-class-explicit", """class Box<T> {
    value:T
    func Box(self,value:T) { self.value=value }
    func get(self)->T { return self.value }
}
func main() { let box=Box<i32>(9); print(f"{box.get()}") }
""", b"9"),
    ("generic-class-contributions", """class Box<T> { value:T }
class Box<T> {
    func Box(self,value:T) { self.value=value }
    func get(self)->T { return self.value }
}
func main() { let box=Box<i32>(11); print(f"{box.get()}") }
""", b"11"),
    ("generic-struct-body-default", """struct Box<T> { value:T; count:i32=7 }
func main() { let box=Box<i32> { value:4 }; print(f"{box.count}") }
""", b"7"),
    ("generic-struct-body-method", """struct Box<T> { value:T; func get(self)->T { return self.value } }
func main() { let box=Box<i32> { value:9 }; print(f"{box.get()}") }
""", b"9"),

    ('generic-struct-array-recursion', """struct Tree<T> { value:T; children:[Tree<T>] }
func main() {
    let tree=Tree<i32>{value:7,children:[]}
    if tree.value==7 { print("ok") }
}
""", b'ok'),
    ('generic-struct-explicit', '''struct Box<T> { value:T }
func main() {
    let value=Box<i32> { value:7 }
    if value.value != 7 { print("wrong") }
    print("ok")
}
''', b'ok'),
    ('generic-struct-distinct', '''struct Box<T> { value:T }
func main() {
    let number=Box<i32> { value:7 }
    let flag=Box<bool> { value:true }
    if number.value != 7 { print("wrong number") }
    if !flag.value { print("wrong flag") }
    print("ok")
}
''', b'ok'),
    ('generic-struct-reused-identity', '''struct Box<T> { value:T }
func read(value:const ref Box<i32>)->i32 { return value.value }
func main() {
    let first=Box<i32> { value:3 }
    let second=Box<i32> { value:9 }
    if read(first) != 3 { print("wrong first") }
    if read(second) != 9 { print("wrong second") }
    print("ok")
}
''', b'ok'),
    ('generic-struct-nested', '''struct Box<T> { value:T }
func main() {
    let value=Box<Box<i32>> { value:Box<i32> { value:11 } }
    if value.value.value != 11 { print("wrong") }
    print("ok")
}
''', b'ok'),
]

# Each refusal requires a located semantic diagnostic, not a crash or timeout.
NEGATIVE_CASES = [
    ("generic-struct-borrowed-return", """struct Box<T> { value:T }
func invalid(box:Box<[i32]>)->Box<[i32]> { return box }
func main() { }
""", "LYC306"),
    ("generic-class-missing-arguments", """class Box<T> {
    value:T
    func Box(self,value:T) { self.value=value }
}
func main() { let box=Box(1) }
""", "LYC303"),
    ("generic-class-excess-arguments", """class Box<T> {
    value:T
    func Box(self,value:T) { self.value=value }
}
func main() { let box=Box<i32,i32>(1) }
""", "LYC303"),
    ("generic-class-mixed-header", """class Box<T> {}
class Box {}
func main() {}
""", "LYC302"),
    ("generic-class-mixed-header-reversed", """class Box {}
class Box<T> {}
func main() {}
""", "LYC302"),
    ('generic-class-late-ordinary-storage', '''class Node { func Node(self) {} }
class Holder<T> {
    item:T
    func Holder(self,item:T) { self.item=item }
}
func main() { let node=Node(); let holder=Holder<Node>(node) }
''', 'LYC304'),
    ('generic-class-renamed-header', """class Box<T> { value:T }
class Box<U> { }
func main() { }
""", 'LYC302'),
    ('generic-class-reordered-header', """class Pair<A,B> { first:A; second:B }
class Pair<B,A> { }
func main() { }
""", 'LYC302'),
    ('generic-struct-method-missing-body', """struct Box<T> { value:T; func get(self)->T; }
func main() { let box=Box<i32>{value:7} }
""", 'LYC342'),
    ('generic-struct-method-invalid-receiver', """struct Box<T> { value:T; func get(self:i32)->i32 { return self } }
func main() { let box=Box<i32>{value:7} }
""", 'LYC304'),
    ('generic-struct-invalid-behind-array', """struct Loop<T> { next:Loop<T> }
struct Holder<T> { items:[Loop<T>] }
func main() { let holder=Holder<i32>{items:[]} }
""", 'LYC341'),
    ('generic-struct-missing-arguments', '''struct Box<T> { value:T }
func main() { let value=Box { value:7 } }
''', 'LYC303'),
    ('generic-struct-excess-arguments', '''struct Box<T> { value:T }
func main() { let value=Box<i32,bool> { value:7 } }
''', 'LYC303'),
    ('generic-struct-inline-cycle', '''struct Loop<T> { next:Loop<T> }
func inspect(value:const ref Loop<i32>) { }
func main() { }
''', 'LYC341'),
    ('generic-struct-body-inline-cycle', '''struct Loop<T> { next:Loop<T> }
func main() { var value:Loop<i32> }
''', 'LYC341'),
]

if __name__ == '__main__':
    sys.exit(main(CASES, NEGATIVE_CASES, 'nominal-generics'))
