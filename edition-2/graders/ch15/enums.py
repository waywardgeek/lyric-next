#!/usr/bin/env python3
"""Chapter 15 nominal enum construction and exhaustive-match execution contracts.

Run from the project root with a candidate compiler command. The shared harness
requires exact output at C O0/O2 and intended compile-time diagnostics; no install.
These first cases establish a vertical slice, not complete Chapter 15 coverage.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ch10'))
from tuples import main

CASES = [
    ('union-array-active-tag-transition', """func main() {
    var value:[u8]|[i32]|bool="abc"
    let saved=value
    let numbers:[i32]=[7,8]
    value=numbers
    match value {
        bytes:[u8] => { print("wrong") };
        items:[i32] => { if items[0]==7 && items[1]==8 { print("N") } };
        flag:bool => { print("wrong") }
    }
    value=true
    match saved { bytes:[u8] => { print(bytes) }; items:[i32] => { print("wrong") }; flag:bool => { print("wrong") } }
}
""", b'Nabc'),
    ('union-array-guard-tuple', """func main() {
    let value:[u8]|bool="abc"
    match (value,true) {
        (bytes:[u8],true) if false => { print("wrong") };
        (bytes:[u8],true) | (bytes:[u8],false) => { print(bytes) };
        (flag:bool,_) => { print("wrong") }
    }
    match value { bytes:[u8] => { print(bytes) }; flag:bool => { print("wrong") } }
}
""", b'abcabc'),
    ('union-array-widen-transfer', """func widen(value:[u8]|bool)->i32|bool|[u8] { return value }
func show(value:i32|bool|[u8]) {
    match value { bytes:[u8] => { print(bytes) }; flag:bool => { print("B") }; number:i32 => { print("N") } }
}
func main() {
    var source:[u8]|bool="saved"
    let destination:i32|bool|[u8]=widen(source)
    source=false
    show(destination)
    show(source)
    show("arg")
}
""", b'savedBarg'),
    ('union-array-copy-replacement', """func make()->[u8]|bool { return "abc" }
func main() {
    var original=make()
    let saved=original
    original=true
    match saved {
        bytes:[u8] => {
            var changed=copy bytes
            changed[0]=120u8
            print(changed)
            print(bytes)
        };
        flag:bool => { print("wrong") }
    }
    match original { bytes:[u8] => { print("wrong") }; flag:bool => { if flag { print("T") } } }
    match saved { bytes:[u8] => { print(bytes) }; flag:bool => { print("wrong") } }
}
""", b'xbcabcTabc'),
    ('union-widen-three-source-tags', """func show(item:u8|i64|bool|i32) {
    match item { byte:u8 => { print("U") }; wide:i64 => { print("W") }; flag:bool => { print("B") }; number:i32 => { print("N") } }
}
func send(item:i32|bool|i64) { show(item) }
func main() { send(42); send(true); send(8i64) }
""", b'NBW'),
    ('union-widen-boundaries', """func show(item:i64|bool|i32) {
    match item { wide:i64 => { print("W") }; flag:bool => { print("B") }; number:i32 => { print("N") } }
}
func widen(item:i32|bool) -> bool|i32|i64 { return item }
func test(item:i32|bool) {
    let saved:i64|i32|bool = item
    var changed:i64|bool|i32 = 9i64
    show(changed)
    changed = item
    show(saved); show(changed); show(item); show(widen(item))
}
func main() { test(42); test(true) }
""", b'WNNNNWBBBB'),
    ('union-widen-source-once', """func source(flag:bool) -> i32|bool { print("S"); if flag { return true }; return 42 }
func show(item:bool|i64|i32) {
    match item { flag:bool => { print("B") }; wide:i64 => {}; number:i32 => { print("N") } }
}
func main() { show(source(true)); show(source(false)) }
""", b'SBSN'),
    ('union-tuple-correlated', """func show(item:i32|bool, side:bool) {
    match (item, side) {
        (number:i32, true) => { print("A") };
        (number:i32, false) => { print("B") };
        (flag:bool, true) => { print("C") };
        (flag:bool, false) => { print("D") }
    }
}
func main() { show(1,true); show(2,false); show(true,true); show(false,false) }
""", b'ABCD'),
    ('union-tuple-guard-alternatives', """func guard() -> bool { print("G"); return false }
func show(item:i32|bool, side:bool) {
    match ((item, side), true) {
        ((number:i32, true), _) | ((number:i32, false), _) if guard() => { print("bad") };
        ((number:i32, _), _) => { if number == 42 { print("N") } };
        ((flag:bool, _), _) => { if flag { print("T") } else { print("F") } }
    }
}
func main() { show(42,true); show(42,false); show(true,false); show(false,true) }
""", b'GNGNTF'),
    ('union-scalar-tuple-array-shrink', """func main() {
    let item:i32|bool = 42
    var values = [(item,7)]
    let (saved, number) = values[0]
    values.resize(0)
    match saved { payload:i32 => { if payload==42 && number==7 { print("S") } }; flag:bool => {} }
}
""", b'S'),
    ('union-scalar-once-guards-and-replacement', """func source() -> i32 | bool { print("S"); return 42 }
func reject() -> bool { print("G"); return false }
func main() {
    var item: i32 | bool = source()
    match item {
        number:i32 if reject() => { print("wrong") };
        number:i32 => { if number==42 { print("N") } };
        flag:bool => { print("wrong") }
    }
    item = true
    match item { number:i32 => { print("wrong") }; flag:bool => { if flag { print("T") } } }
}
""", b'SGNT'),
    ('union-scalar-value-match-and-wildcard', """func choose(item:i32|bool) -> i32 {
    return match item { number:i32 => { number }; flag:bool => { if flag { 42 } else { 0 } } }
}
func main() {
    if choose(true)==42 { print("V") }
    let item:i32|bool = false
    match item { number:i32 => { print("wrong") }; _ => { print("W") } }
}
""", b'VW'),
    ('union-scalar-tag-and-identity', """func show(item:i32 | bool) {
    match item {
        number:i32 => { if number == 42 { print("N") } }
        flag:bool => { if flag { print("T") } else { print("F") } }
    }
}
func identity(item:bool | i32) -> i32 | (bool | i32) { return item }
func main() { show(identity(42)); show(identity(true)); show(identity(false)) }
""", b'NTF'),
    ('union-singleton-scalar', """func identity(value:i32 | (i32 | i32)) -> i32 | i32 { return value }
func main() { let number:i32=identity(42); if number == 42 { print("S") } }
""", b'S'),
    ('union-singleton-array', """func main() {
    var original:[u8] | ([u8] | [u8]) = "old";
    let saved:[u8]=copy original;
    original[0]=110u8;
    print(saved); print(original)
}
""", b'oldnld'),
    ('union-singleton-counted', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
func use() { let item:Box | (Box | Box)=Box(); print("held") }
func main() { use(); print("done") }
""", b'heldBdone'),
    ('implicit-wrap-evaluation-order', """enum Value { Number(value:i32); Empty }
func source() -> i32 { print("S"); return 42 }
func consume(first:Value, second:Value) {
    match first { Number(value) => { print("A") }; Empty => {} }
    match second { Number(value) => { print("B") }; Empty => {} }
}
func main() { consume(source(), source()) }
""", b'SSAB'),
    ('implicit-wrap-exact-choice', """enum Value { Narrow(value:i32); Wide(value:i64) }
func main() {
    let item:Value = 42;
    match item { Narrow(value) => { print("N") }; Wide(value) => { print("W") } }
}
""", b'N'),
    ('implicit-wrap-scalar-boundaries', """enum Value { Number(value:i32); Flag(value:bool); Empty }
func wrapped() -> Value { return 42 }
func show(input:Value) {
    match input {
        Number(value) => { if value == 42 { print("N") } }
        Flag(value) => { if value { print("T") } }
        Empty => { print("E") }
    }
}
func main() {
    var item:Value = 42;
    show(item);
    item = true;
    show(item);
    show(42);
    show(wrapped());
    show(Value.Empty)
}
""", b'NTNNE'),
    ('generic-nested-inference-constructor', """enum Box<T> { Item(value:T) }
enum Wrapper<T> { Wrap(value:Box<T>) }
func main() { let result = Wrap(Box<i32>.Item(42)); match result { Wrap(Item(payload)) => { if payload == 42 { print("nested") } } } }
""", b'nested'),
    ('generic-nested-inference-function', """enum Box<T> { Item(value:T) }
func unwrap<T>(box:Box<T>) -> T { match box { Item(payload) => { return payload } } }
func main() { let result = unwrap(Box<i32>.Item(42)); if result == 42 { print("function") } }
""", b'function'),
    ('generic-qualified-patterns', """enum Box<T> { Item(value:T); Empty }
enum Outer { Wrapped(value:Box<i32>); Missing }
func main() {
    let value = Box<i32>.Item(42)
    match value { Box.Item(number) => { if number == 42 { print("template") } }; Box.Empty => {} }
    match value { Box<i32>.Item(number) => { if number == 42 { print("explicit") } }; Box<i32>.Empty => {} }
    let outer = Wrapped(value)
    match outer { Wrapped(Box<i32>.Item(number)) => { if number == 42 { print("nested") } }; Wrapped(Box.Empty) => {}; Missing => {} }
}
""", b'templateexplicitnested'),
    ('generic-qualified-values', """enum Box<T> { Item(value:T); Empty }
func main() {
    let first = Box<i32>.Item(42)
    let second = Box<bool>.Empty
    let third = Box<bool>.Empty()
    match first { Item(value) => { if value == 42 { print("item") } }; Empty => {} }
    match second { Empty => { print("empty") }; Item(_) => {} }
    match third { Empty => { print("called") }; Item(_) => {} }
}
""", b'itememptycalled'),
    ('generic-enum-inferred-qualified-context', """enum Box<T> { Item(value:T); Empty }
func main() { let value:Box<i64> = Box.Item(42); match value { Item(payload) => { if payload == 42 { print("wide") } }; Empty => {} } }
""", b'wide'),
    ('generic-enum-inferred-counted', """value class Object {
    func Object(self) {}
    final func finish(self) { print("D") }
}
enum Box<T> { Item(value:T); Empty }
func test() { let value = Item(Object()); let saved = value; print("held") }
func main() { test(); print("done") }
""", b'heldDdone'),
    ('generic-enum-inferred-scalar', """enum Box<T> { Item(value:T); Empty }
func take(value:Box<i32>) { match value { Item(payload) => { if payload == 42 { print("yes") } }; Empty => {} } }
func main() { let value = Item(42); take(value); let flag = Box.Item(true); match flag { Item(true) => { print("true") }; Item(false) => {}; Empty => {} } }
""", b'yestrue'),
    ('generic-enum-inferred-array', """enum Box<T> { Items(value:[T]); Empty }
func main() { let value = Items("bytes"); match value { Items(payload) => { print(payload) }; Empty => {} } }
""", b'bytes'),
    ('generic-enum-inferred-order', """enum Duo<T> { Pair(first:T, second:T) }
func left() -> i32 { print("L"); return 1 }
func right() -> i32 { print("R"); return 2 }
func main() { let value = Pair(left(), right()); match value { Pair(a,b) => { if a == 1 && b == 2 { print("ok") } } } }
""", b'LRok'),
    ('generic-enum-array-owner', """enum Box<T> { Item(value:T); Empty }
func show(value:Box<[u8]>) {
    match value { Item(bytes) => { print(bytes) }; Empty => {} }
}
func main() {
    var value:Box<[u8]> = Item("old");
    let saved = value;
    value = Item("new");
    show(saved); show(value)
}
""", b'oldnew'),
    # Repeated type arguments must reuse one nominal specialization, while a
    # different argument gives a distinct enum with its own typed payload.
    ('generic-enum-explicit-specializations', """enum Box<T> { Item(value:T); Empty }
func number(value:Box<i32>)->Box<i32> { return value }
func show(value:Box<i32>) {
    match value {
        Item(payload) => { if payload == 42 { print("N") } };
        Empty => { print("E") }
    }
}
func flag(value:Box<bool>) {
    match value {
        Item(true) => { print("T") };
        Item(false) => { print("F") };
        Empty => {}
    }
}
func main() {
    let value:Box<i32> = Item(42);
    show(number(value));
    let empty:Box<i32> = Empty;
    show(empty);
    let truth:Box<bool> = Item(true);
    flag(truth)
}
""", b'NET'),
    ('nested-pattern-counted-guard-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Inner { Held(value:Box); Empty }
enum Outer { Wrapped(value:Inner); Missing }
func choose()->Box {
    match Outer.Wrapped(Inner.Held(Box())) {
        Wrapped(Held(value)) if false => { return value };
        Wrapped(Held(value)) if true => { return value };
        _ => { return Box() }
    }
}
func run() { let saved=choose(); print("held") }
func main() { run(); print("done") }
""", b'heldBdone'),
    ('nested-pattern-array-alternatives', """enum Inner { Left(bytes:[u8]); Right(bytes:[u8]); Empty }
enum Outer { Wrapped(value:Inner); Missing }
func show(value:Outer) {
    match value {
        Wrapped(Left(bytes)) | Wrapped(Right(bytes)) if false => { print("wrong") };
        Wrapped(Left(bytes)) | Wrapped(Right(bytes)) => { print(bytes) };
        Wrapped(Empty) | Missing => {}
    }
}
func main() { show(Outer.Wrapped(Inner.Left("L"))); show(Outer.Wrapped(Inner.Right("R"))) }
""", b'LR'),
    ('nested-pattern-tuple-and-qualified', """enum Inner { Number(value:i32); Empty }
func show(value:Inner, flag:bool) {
    match (value,flag) {
        (Inner.Number(7),true) => { print("A") };
        (Number(number),_) => { if number == 7 { print("B") } };
        (Inner.Empty(),_) => { print("E") }
    }
}
func main() { show(Inner.Number(7),true); show(Inner.Number(7),false); show(Inner.Empty,false) }
""", b'ABE'),
    ('nested-pattern-correlated-coverage', """enum Inner { Flag(value:bool); Empty }
enum Outer { Wrapped(value:Inner); Missing }
func show(value:Outer) {
    match value {
        Wrapped(Flag(true)) => { print("T") };
        Wrapped(Flag(false)) => { print("F") };
        Wrapped(Empty) => { print("E") };
        Missing => { print("M") }
    }
}
func main() { show(Outer.Wrapped(Inner.Flag(true))); show(Outer.Wrapped(Inner.Flag(false))); show(Outer.Wrapped(Inner.Empty)); show(Outer.Missing) }
""", b'TFEM'),
    # Nested tags must match before payload reads; Missing has no active inner value.
    ('nested-pattern-tags-and-binding', """enum Inner { Number(value:i32); Empty }
enum Outer { Wrapped(value:Inner); Missing }
func show(value:Outer) {
    match value {
        Wrapped(Number(number)) => { if number == 42 { print("N") } };
        Wrapped(Empty) => { print("E") };
        Missing => { print("M") }
    }
}
func main() {
    show(Outer.Wrapped(Inner.Number(42)));
    show(Outer.Wrapped(Inner.Empty));
    show(Outer.Missing)
}
""", b'NEM'),
    ('bare-variant-unique', """enum State { Ready; Busy }
func main() { let value = Ready; match value { Ready => { print("R") }; Busy => {} } }
""", b'R'),
    ('bare-variant-context-qualified', """enum Inner { Empty; Number(value:i32) }
enum Other { Empty }
func make() -> Inner { return Empty }
func show(value:Inner) { match value { Empty => { print("E") }; Number(_) => {} } }
func main() {
    let a:Inner = Empty; let b = Inner.Empty; let c = Inner.Empty();
    show(a); show(b); show(c); show(Empty); show(make())
}
""", b'EEEEE'),
    ('bare-variant-lexical-value', """enum State { Ready }
func main() { let Ready = 7; let x = Ready; let value = State.Ready; if x == 7 { print("L") }; match value { State.Ready => {} } }
""", b'L'),
    ('bare-variant-owning-empty', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum State { Held(value:Box); Empty }
func main() { var state = State.Held(Box()); state = Empty; print("done") }
""", b'Bdone'),
    ('nested-enum-counted-copy-drop', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Inner { Held(box:Box); Empty }
enum Outer { Wrapped(value:Inner); Empty }
func test() {
    var original = Outer.Wrapped(Inner.Held(Box()));
    let saved = original;
    original = Outer.Empty();
    print("held")
}
func main() { test(); print("done") }
""", b'heldBdone'),
    ('nested-enum-array-copy-drop', """enum Inner { Data(bytes:[u8]); Empty }
enum Outer { Wrapped(value:Inner); Empty }
func show(value:Outer) {
    match value {
        Wrapped(inner) => {
            match inner { Data(bytes) => { print(bytes) }; Empty => { print("empty") } }
        };
        Empty => { print("outer") }
    }
}
func main() {
    var original = Outer.Wrapped(Inner.Data("old"));
    let saved = original;
    original = Outer.Wrapped(Inner.Data("new"));
    show(saved); show(original)
}
""", b'oldnew'),
    ('nested-enum-forward-storage', """enum Outer { Wrapped(value:Inner); Empty }
enum Inner { Number(value:i32); Empty }
func show(value:Outer) {
    match value {
        Wrapped(inner) => {
            match inner { Number(number) => { if number == 42 { print("N") } }; Empty => { print("I") } }
        };
        Empty => { print("O") }
    }
}
func main() {
    let original = Outer.Wrapped(Inner.Number(42));
    let duplicate = original;
    show(duplicate); show(original); show(Outer.Wrapped(Inner.Empty())); show(Outer.Empty())
}
""", b'NNIO'),
    ('integer-pattern-tuple-correlations', """func show(pair:(i8,bool)) {
    match pair {
        (-128,true) => { print("A") };
        (-128,false) => { print("B") };
        (_,_) => { print("C") }
    }
}
func main() { show((-128,true)); show((-128,false)); show((5,true)) }
""", b'ABC'),
    ('integer-pattern-owning-alternatives', """enum Packet { Data(code:i32, bytes:[u8]) }
func show(packet:Packet) {
    match packet {
        Data(-1,bytes) | Data(2,bytes) if true => { print(bytes) };
        Data(_,bytes) => { print("other"); print(bytes) }
    }
}
func main() { show(Packet.Data(2,"two")); show(Packet.Data(3,"three")) }
""", b'twootherthree'),
    ('integer-pattern-boundaries', """enum Number { Item(value:i8); Empty }
func show(number:Number) {
    match number {
        Item(-128) => { print("L") };
        Item(127) => { print("H") };
        Item(_) => { print("M") };
        Empty => { print("E") }
    }
}
func main() { show(Number.Item(-128)); show(Number.Item(127)); show(Number.Item(0)); show(Number.Empty()) }
""", b'LHME'),
    ('boolean-pattern-owning-alternatives', """enum Packet { Data(flag:bool, bytes:[u8]) }
func show(packet:Packet) {
    match packet { Data(true, bytes) | Data(false, bytes) => { print(bytes) } }
}
func main() { show(Packet.Data(false,"F")); show(Packet.Data(true,"T")) }
""", b'FT'),
    ('boolean-pattern-counted-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Packet { Data(flag:bool, box:Box); Empty }
func take(packet:Packet) -> Box {
    match packet {
        Data(true, box) => { return box };
        Data(false, box) => { return box };
        Empty => { return Box() }
    }
}
func run() { let box = take(Packet.Data(false,Box())); print("held") }
func main() { run(); print("done") }
""", b'heldBdone'),
    ('boolean-pattern-nested-tuple', """func show(pair:(bool,(bool,[u8]))) {
    match pair {
        (true,(_,bytes)) => { print("T"); print(bytes) };
        (false,(true,bytes)) => { print("F"); print(bytes) };
        (false,(false,bytes)) => { print("N"); print(bytes) }
    }
}
func main() { show((true,(false,"a"))); show((false,(true,"b"))); show((false,(false,"c"))) }
""", b'TaFbNc'),
    ('boolean-pattern-guard-fallthrough', """enum Flag { Bit(value:bool) }
func reject() -> bool { print("G"); return false }
func main() {
    match Flag.Bit(false) {
        Bit(true) if reject() => { print("wrong") };
        Bit(false) if reject() => { print("wrong") };
        Bit(true) | Bit(false) => { print("done") }
    }
}
""", b'Gdone'),
    ('enum-boolean-payload-patterns', """enum Flag { Bit(value:bool); Empty }
func show(flag:Flag) {
    match flag {
        Bit(true) => { print("T") };
        Bit(false) => { print("F") };
        Empty => { print("E") }
    }
}
func main() { show(Flag.Bit(true)); show(Flag.Bit(false)); show(Flag.Empty()) }
""", b'TFE'),
    ('tuple-boolean-pattern-product', """func show(pair:(bool,bool)) {
    match pair {
        (true,true) => { print("A") };
        (true,false) => { print("B") };
        (false,true) => { print("C") };
        (false,false) => { print("D") }
    }
}
func main() { show((true,true)); show((true,false)); show((false,true)); show((false,false)) }
""", b'ABCD'),
    ('tuple-match-alias-helper-before-replace', """struct Borrowed { target:ref i32 }
func use(holder:Borrowed,values:ref [i32]) { assert(holder.target==1); values=[2] }
func main() { var values=[1]; match (Borrowed { target:ref values[0] },true) { (holder,_) => { use(copy holder,ref values) } }; print("ok") }
""", b'ok'),
    ('tuple-match-borrow-before-replace', """struct Borrowed { target:ref i32 }
func main() {
    var values=[1]
    match (Borrowed { target:ref values[0] },true) {
        (holder,_) => { assert(holder.target==1); values=[2] }
    }
    print("ok")
}""", b'ok'),
    ('tuple-match-discard-reference-offset', """struct Borrowed { target:ref i32 }
func main() {
    var first=[1]
    var second=[2]
    match (Borrowed { target:ref first[0] },(Borrowed { target:ref second[0] },true)) {
        (_,(holder,_)) => { first=[3]; assert(holder.target==2) }
    }
    print("ok")
}""", b'ok'),
    ('tuple-match-guard-fallthrough', """func reject(bytes:[u8])->bool { print(bytes); return false }
func main() {
    match ("copy",true) {
        (bytes,flag) if reject(copy bytes) => { print("wrong") };
        (bytes,_) => { print(bytes) }
    }
}""", b'copycopy'),
    ('tuple-match-counted-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
func pick(pair:(Box,bool))->Box { return match pair { (box,_) => { box } } }
func run() { let box=pick((Box(),true)); print("held") }
func main() { run(); print("done") }
""", b'heldBdone'),
    ('tuple-match-singleton', 'func main() { match (7,) { (number,) => { assert(number==7); print("ok") } } }', b'ok'),
    ('tuple-match-bindings', """func main() {
    match (7,true) { (number,flag) => { assert(number==7); assert(flag); print("ok") } }
}""", b'ok'),
    ('tuple-match-nested-once', """func make(calls:ref i32)->(i32,(bool,i32)) {
    calls+=1
    return (7,(true,9))
}
func main() {
    var calls=0
    match make(ref calls) { (a,(flag,b)) => { assert(a==7); assert(flag); assert(b==9) } }
    assert(calls==1)
    print("ok")
}""", b'ok'),
    ('tuple-match-array-result', """func get(pair:([u8],bool))->[u8] {
    return match pair { (bytes,_) => { bytes } }
}
func main() { let original=("saved",true); print(get(original)); print(original.0) }
""", b'savedsaved'),
    ('enum-alternatives-value-result', """enum Item { Left(value:[u8]); Right(value:[u8]); Empty }
func get(item:Item)->[u8] {
    return match item {
        Empty => { "empty" };
        Left(value) | Right(value) => { value }
    }
}
func main() { print(get(Item.Right("right"))); print(get(Item.Empty())) }
""", b'rightempty'),
    ('enum-alternatives-guard-once', """enum Item { Held(value:[u8]); Empty }
func reject()->bool { print("g"); return false }
func main() {
    match Item.Held("payload") {
        Held(value) | Held(value) if reject() => { print("wrong") };
        Empty => { print("wrong") };
        Held(value) => { print(value) }
    }
}
""", b'gpayload'),
    ('enum-alternatives-array', """enum Item { Left(value:[u8]); Right(value:[u8]); Empty }
func show(item:Item) {
    match item {
        Left(value) | Right(value) if true => { print(value) };
        _ => {}
    }
}
func main() { show(Item.Left("L")); show(Item.Right("R")); show(Item.Empty()) }
""", b'LR'),
    ('enum-alternatives-counted-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Item { Left(value:Box); Right(value:Box) }
func get(item:Item)->Box {
    match item { Left(value) | Right(value) => { return value } }
}
func run() { let box = get(Item.Right(Box())); print("held") }
func main() { run(); print("done") }
""", b'heldBdone'),
    ('enum-alternatives-empty', """enum Mode { One; Two; Three }
func show(mode:Mode) {
    match mode { One | Two | Three => { print("ok") } }
}
func main() { show(Mode.One()); show(Mode.Two()); show(Mode.Three()) }
""", b'okokok'),
    ('enum-alternatives-bindings', """enum Item { Left(x:i32,y:i64); Right(y:i64,x:i32) }
func show(item:Item, expectedX:i32, expectedY:i64) {
    match item { Left(x,y) | Right(y,x) => {
        if x == expectedX && y == expectedY { print("ok") }
    } }
}
func main() { show(Item.Left(1,2),1,2); show(Item.Right(3,4),4,3) }
""", b'okok'),
    ('enum-guard-owning-tag-mismatch', """value class Box {
    func Box(self) {}
    final func finish(self) { print("wrong") }
}
enum Item { Held(value:Box); Empty }
enum Text { Bytes(value:[u8]); Empty }
func main() {
    match Item.Empty() {
        Held(value) if true => { print("wrong") };
        _ => { print("box") }
    }
    match Text.Empty() {
        Bytes(value) if true => { print("wrong") };
        _ => { print("array") }
    }
}""", b'boxarray'),
    ('enum-guard-array-copy', """enum Text { Bytes(value:[u8]); Empty }
func inspect(bytes:[u8], accept:bool)->bool { return accept }
func main() {
    match Text.Bytes("original") {
        Bytes(bytes) if inspect(copy bytes,false) => { print("wrong") };
        Bytes(bytes) if inspect(copy bytes,true) => { print(bytes) };
        _ => { print("wrong") }
    }
    match Text.Bytes("original") {
        Bytes(bytes) if inspect(copy bytes,false) => { print("wrong") };
        Bytes(bytes) => { print(bytes) };
        _ => {}
    }
}""", b'originaloriginal'),
    ('enum-guard-counted-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Item { Held(value:Box); Empty }
func choose()->Box {
    match Item.Held(Box()) {
        Held(value) if false => { return value };
        Held(value) if true => { return value };
        _ => { return Box() }
    }
}
func run() { let saved=choose(); print("held") }
func main() { run(); print("done") }
""", b'heldBdone'),
    ('enum-guard-scalar-binding', """enum Event { Item(number:i32); Empty }
func main() {
    let item=Event.Item(7)
    match item {
        Item(number) if number<5 => { print("wrong") };
        Item(number) if number==7 => { print("selected") };
        _ => { print("fallback") }
    }
}""", b'selected'),
    ('enum-guard-order-and-tag', """enum Event { Item(number:i32); Empty }
func probe(mark:[u8], answer:bool)->bool { print(mark); return answer }
func main() {
    match Event.Item(7) {
        Empty if probe("wrong",true) => { print("wrong") };
        Item(number) if probe("first",false) => { print("wrong") };
        Item(number) if probe("second",true) => { print("body") };
        _ => { print("fallback") }
    }
}""", b'firstsecondbody'),
    ('enum-guard-value-result', """enum Event { Item(number:i32); Empty }
func main() {
    let result=match Event.Item(7) {
        Item(number) if number<5 => { 10 };
        Item(number) if number==7 => { number+1 };
        _ => { 20 }
    }
    assert(result==8)
    print("ok")
}""", b'ok'),
    ("enum-nullable-counted-null", r"""
value class Box {
    func Box(self) {}
    final func finish(self) { print("B"); }
}
enum Event { Empty; Held(value:Box?) }
func main() {
    if true {
        var event = Event.Held(null);
        let saved = event;
        event = Event.Empty();
        match saved { Held(value) => { if value == null { print("null"); } }; Empty => {} }
    }
    print("done");
}
""", b"nulldone"),
    ("enum-nullable-counted-present", r"""
value class Box {
    func Box(self) {}
    final func finish(self) { print("B"); }
}
enum Event { Empty; Held(value:Box?) }
func main() {
    if true {
        var event = Event.Held(Box());
        let saved = event;
        event = Event.Empty();
        match saved { Held(value) => { if value != null { print("held"); } }; Empty => {} }
    }
    print("done");
}
""", b"heldBdone"),
    ("two_counted_fields_saved_copy", r"""
value class Box {
    func Box(self) {}
    final func finish(self) { print("B"); }
}
enum Event { Empty; Pair(first:Box, second:Box); Number(value:i32) }
func main() {
    if true {
        var event = Event.Pair(Box(), Box());
        let saved = event;
        event = Event.Empty();
        print("held");
    }
    print("done");
}
""", b"heldBBdone"),
    ("two_counted_fields_replace_with_scalar", r"""
value class Box {
    func Box(self) {}
    final func finish(self) { print("B"); }
}
enum Event { Empty; Pair(first:Box, second:Box); Number(value:i32) }
func main() {
    if true {
        var event = Event.Pair(Box(), Box());
        event = Event.Number(7);
        print("replaced");
    }
    print("done");
}
""", b"BBreplaceddone"),
    # Replacing the source must not consume the binding or scrutinee snapshot.
    # The snapshot is a temporary owned by the enclosing lexical block.
    ('enum-counted-pattern-copy', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Item { Empty; Held(value:Box) }
func test() {
    var item=Item.Held(Box())
    match item {
        Empty => {};
        Held(value) => {
            item=Item.Empty()
            print("held")
        }
    }
    print("after")
}
func main() { test(); print("done") }
""", b'heldafterBdone'),
    # An explicit block closes the snapshot lifetime before later statements.
    ('enum-counted-snapshot-block-cleanup', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Item { Empty; Held(value:Box) }
func main() {
    if true {
        var item=Item.Held(Box())
        match item {
            Empty => {};
            Held(value) => { item=Item.Empty(); print("held") }
        }
    }
    print("after")
}
""", b'heldBafter'),
    # Returning the binding transfers an owner out before arm cleanup.
    ('enum-counted-pattern-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Item { Held(value:Box) }
func extract()->Box {
    let item=Item.Held(Box())
    return match item { Held(value) => { value } }
}
func test() { let saved=extract(); print("held") }
func main() { test(); print("done") }
""", b'heldBdone'),
    ('enum-array-in-tuple', """enum Text { Empty; Bytes(value:[u8]) }
func main() {
    var pair=(Text.Bytes("old"),7i32)
    let copied=copy pair
    pair=(Text.Empty(),8i32)
    let (saved,number)=copied
    match saved { Empty => {}; Bytes(value) => { print(value) } }
}
""", b'old'),
    ('enum-array-replacement', """enum Text { Empty; Bytes(value:[u8]) }
func main() {
    var text=Text.Bytes("old")
    let saved=text
    text=Text.Empty()
    text=Text.Bytes("new")
    match saved { Empty => {}; Bytes(value) => { print(value) } }
    match text { Empty => {}; Bytes(value) => { print(value) } }
}
""", b'oldnew'),
    ('enum-array-borrow-before-replacement', """enum Text { Bytes(value:[u8]) }
func update(element:ref u8, bytes:ref [u8]) {
    element=120u8
    bytes="new"
}
func main() {
    match Text.Bytes("old") {
        Bytes(value) => {
            var bytes=copy value
            update(ref bytes[0],ref bytes)
            print(bytes)
            print(value)
        }
    }
}
""", b'newold'),
    ('enum-array-payload-copy', """enum Text { Empty; Bytes(value:[u8]) }
func make()->Text { return Bytes("abc") }
func main() {
    let original=make()
    let copied=original
    match copied {
        Empty => { print("wrong") }
        Bytes(value) => {
            var changed=copy value
            changed[0]=120u8
            print(changed)
            print(value)
        }
    }
    match original {
        Empty => { print("wrong") }
        Bytes(value) => { print(value) }
    }
}
""", b'xbcabcabc'),
    ('enum-payload-widening', """enum Value { Item(number:i64) }
func main() {
    let small:i8=7
    let value:Value=Item(small)
    match value { Item(number) => { if number == 7 { print("wide") } } }
}
""", b'wide'),
    ('enum-payload-evaluation-order', """enum Pair { Values(left:i32, right:i32) }
func left()->i32 { print("L"); return 3 }
func right()->i32 { print("R"); return 4 }
func main() {
    match Pair.Values(left(), right()) {
        Values(first, second) => {
            if first == 3 && second == 4 { print("ok") }
        }
    }
}
""", b'LRok'),
    ('enum-payload-bindings', """enum Shape { Empty; Rect(width:i32, height:i32) }
func main() {
    let shape:Shape=Rect(3, 4)
    match shape {
        Empty => { print("empty") }
        Rect(width, height) => {
            if width == 3 && height == 4 { print("rect") } else { print("wrong") }
        }
    }
}
""", b'rect'),
    ('enum-single-payload-discard', """enum Pair { Values(left:i32, right:i32) }
func main() {
    let result=match Pair.Values(3, 4) {
        Values(_, right) => { right }
    }
    if result == 4 { print("right") } else { print("wrong") }
}
""", b'right'),
    ('enum-payload-construction', """enum Shape { Empty; Rect(width:i32, height:i32) }
func make()->Shape { return Rect(3, 4) }
func main() { let shape=make(); let duplicate=shape; print("constructed") }
""", b'constructed'),
    ('enum-single-arm-effects', """enum Signal { Stop; Go }
func choose()->Signal { print("once"); return Go() }
func main() {
    let name=match choose() { _ => { "result" } }
    print(name)
}
""", b'onceresult'),
    ('enum-single-variant-return', """enum Only { Item }
func label()->[u8] { match Only.Item() { Item => { return "only" } } }
func main() { print(label()) }
""", b'only'),
    ('enum-value-counted', """enum Signal { Stop; Go }
value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
func test() {
    let box=match Signal.Go() {
        Stop => { Box() }
        Go => { Box() }
    }
    print("held")
}
func main() { test(); print("done") }
""", b'heldBdone'),
    ('enum-value-array', """enum Signal { Stop; Go }
func main() {
    let name=match Signal.Go() {
        Stop => { "stop" }
        Go => { "go" }
    }
    print(name)
}
""", b'go'),
    ('enum-value-with-return', """enum Signal { Stop; Go }
func label(signal:Signal)->[u8] {
    let name=match signal {
        Stop => { return "stop" }
        Go => { "go" }
    }
    return copy name
}
func main() { print(label(Signal.Stop())); print(label(Signal.Go())) }
""", b'stopgo'),
    ('enum-three-arms', """enum Signal { Stop; Go; Wait }
func show(signal:Signal) {
    match signal {
        Stop => { print("S") }
        Go => { print("G") }
        Wait => { print("W") }
    }
}
func main() { show(Signal.Stop()); show(Signal.Go()); show(Signal.Wait()) }
""", b'SGW'),
    ('enum-all-return', """enum Signal { Stop; Go }
func label(signal:Signal)->[u8] {
    match signal {
        Stop => { return "stop" }
        Go => { return "go" }
    }
}
func main() { print(label(Signal.Go())) }
""", b'go'),
    ('enum-assignment-join', """enum Signal { Stop; Go }
func main() {
    var name:[u8]
    match Signal.Stop() {
        Stop => { name="stop" }
        Go => { name="go" }
    }
    print(name)
}
""", b'stop'),
    ('enum-construction', """enum Signal { Stop; Go }
func choose()->Signal { return Go() }
func main() {
    let signal:Signal=Signal.Stop()
    let other=choose()
    print("constructed")
}""", b'constructed'),
    ('enum-qualified', '''enum Signal { Stop; Go }
func main() {
    let signal = Signal.Go()
    match signal {
        Signal.Stop => { print("stop") }
        Signal.Go => { print("go") }
    }
}''', b'go'),
    ('enum-expected-return', '''enum Signal { Stop; Go }
func choose(enabled:bool)->Signal {
    if enabled { return Go() }
    return Stop()
}
func main() {
    match choose(false) {
        Stop => { print("stop") }
        Go => { print("go") }
    }
}''', b'stop'),
    ('enum-wildcard', '''enum Signal { Stop; Go; Wait }
func main() {
    let signal:Signal=Wait()
    match signal {
        Stop => { print("stop") }
        _ => { print("other") }
    }
}''', b'other'),
]
NEGATIVE_CASES = [
    ('union-widen-loses-alternative', 'func bad(item:i32|bool|i64) -> i32|bool { return item }\nfunc main() {}', 'LYC304'),
    ('union-widen-numeric-not-membership', 'func bad(item:i32|bool) -> i64|bool { return item }\nfunc main() {}', 'LYC304'),
    ('union-tuple-correlation-hole', 'func main() { let item:i32|bool = 1; match (item,true) { (number:i32,true) => {}; (flag:bool,false) => {} } }', 'LYC304'),
    ('union-tuple-wrong-alternative', 'func main() { let item:i32|bool = 1; match (item,true) { (number:i64,_) => {}; _ => {} } }', 'LYC304'),
    ('union-missing-alternative', 'func main() { let item:i32|bool = 1; match item { number:i32 => {} } }', 'LYC304'),
    ('union-guard-does-not-cover', 'func main() { let item:i32|bool = 1; match item { number:i32 if true => {}; flag:bool => {} } }', 'LYC304'),
    ('union-wrong-pattern-type', 'func main() { let item:i32|bool = 1; match item { number:i64 => {}; _ => {} } }', 'LYC304'),
    ('union-no-numeric-selection', 'func main() { let item:i64|bool = 1 }', 'LYC304'),
    ('union-binding-immutable', 'func main() { let item:i32|bool = 1; match item { number:i32 => { number = 2 }; _ => {} } }', 'LYC308'),
    ('union-alternatives-binding-type-conflict', 'func main() { let item:i32|bool = 1; match item { value:i32 | value:bool => {} } }', 'LYC304'),
    ('union-reference-no-temporary', 'func use(item:ref (i32|bool)) {}; func main() { var number:i32 = 1; use(ref number) }', 'LYC325'),
    ('implicit-wrap-no-numeric-search', """enum Wide { Number(value:i64) }
func main() { let source:i32 = 42; let item:Wide = source }
""", 'LYC304'),
    ('implicit-wrap-no-invented-context', """enum Value { Number(value:i32); Empty }
func main() { let item = 42; match item { Number(value) => {}; Empty => {} } }
""", 'LYC306'),
    ('implicit-wrap-ambiguous', """enum Measurement { Width(value:i32); Height(value:i32) }
func main() { let value:Measurement = 42 }
""", 'LYC304'),
    ('implicit-wrap-no-payload-match', """enum Flag { Yes(value:bool); No }
func main() { let value:Flag = 42 }
""", 'LYC304'),
    ('generic-nested-inference-wrong-template', """enum Box<T> { Item(value:T) }
enum Other<T> { Item(value:T) }
enum Wrapper<T> { Wrap(value:Box<T>) }
func main() { let result = Wrap(Other<i32>.Item(42)) }
""", 'LYC304'),
    ('generic-nested-inference-conflict', """enum Box<T> { Item(value:T) }
enum Wrapper<T> { Wrap(first:Box<T>, second:Box<T>) }
func main() { let result = Wrap(Box<i32>.Item(42), Box<bool>.Item(true)) }
""", 'LYC304'),
    # Header errors must reject even when no specialization is requested.
    ('generic-unused-duplicate-variant', """enum Box<T> { Empty; Empty }
func main() {}
""", 'LYC302'),
    ('generic-unused-duplicate-field', """enum Box<T> { Item(value:T, value:T) }
func main() {}
""", 'LYC302'),
    ('generic-unused-parameter-variant', """enum Box<T> { T }
func main() {}
""", 'LYC302'),
    ('generic-unused-empty', """enum Box<T> {}
func main() {}
""", 'LYC304'),
    ('generic-qualified-pattern-unknown-owner', """enum Plain { Empty }
func main() { let value = Plain.Empty; match value { Unknown.Empty => {} } }
""", 'LYC304'),
    ('generic-qualified-pattern-wrong-instance', """enum Box<T> { Item(value:T); Empty }
func main() { let value = Box<i32>.Item(42); match value { Box<bool>.Item(_) => {}; _ => {} } }
""", 'LYC304'),
    ('generic-qualified-pattern-wrong-template', """enum Box<T> { Item(value:T); Empty }
enum Other<T> { Item(value:T) }
func main() { let value = Box<i32>.Item(42); match value { Other.Item(_) => {}; _ => {} } }
""", 'LYC304'),
    ('generic-qualified-nongeneric', """enum Plain { Empty }
func main() { let value = Plain<i32>.Empty }
""", 'LYC303'),
    ('generic-qualified-arity', """enum Box<T> { Empty }
func main() { let value = Box<i32,bool>.Empty }
""", 'LYC303'),
    ('generic-qualified-context-conflict', """enum Box<T> { Item(value:T) }
func main() { let value:Box<bool> = Box<i32>.Item(42) }
""", 'LYC304'),
    ('generic-enum-duplicate-parameter', """enum Box<T,T> { Item(value:T) }
func main() {}
""", 'LYC302'),
    ('generic-enum-shadow-parameter', """class Element {}
enum Box<Element> { Item(value:Element) }
func main() {}
""", 'LYC302'),
    ('generic-enum-inferred-conflict', """enum Duo<T> { Pair(first:T, second:T) }
func main() { let value = Pair(1, true) }
""", 'LYC304'),
    ('generic-enum-inferred-underconstrained', """enum Box<T> { Item(value:T); Empty }
func main() { let value = Empty }
""", 'LYC304'),
    ('generic-enum-inferred-ambiguous', """enum Box<T> { Item(value:T) }
enum Other { Item(value:i32) }
func main() { let value = Item(1) }
""", 'LYC304'),
    ('generic-enum-missing-arguments', """enum Box<T> { Item(value:T); Empty }
func main() { let x:Box = Empty }
""", 'LYC303'),
    ('generic-enum-wrong-argument-count', """enum Box<T> { Item(value:T); Empty }
func main() { let x:Box<i32,bool> = Empty }
""", 'LYC303'),
    ('generic-enum-nongeneric-arguments', """enum Box { Empty }
func main() { let x:Box<i32> = Empty }
""", 'LYC303'),
    ('generic-enum-distinct-types', """enum Box<T> { Item(value:T); Empty }
func take(value:Box<bool>) {}
func main() { let x:Box<i32> = Empty; take(x) }
""", 'LYC304'),
    ('generic-enum-inline-cycle-body', """enum Loop<T> { Next(value:Loop<T>); End }
func main() { let x:Loop<i32> = End }
""", 'LYC341'),
    ('generic-enum-mutual-inline-cycle', """enum First<T> { Next(value:Second<T>); End }
enum Second<T> { Next(value:First<T>); End }
func main() { let x:First<i32> = End }
""", 'LYC341'),
    ('nested-pattern-incomplete', """enum Inner { Flag(value:bool); Empty }
enum Outer { Wrapped(value:Inner); Missing }
func main() { match Outer.Wrapped(Inner.Empty) { Wrapped(Flag(true)) => {}; Wrapped(Empty) => {}; Missing => {} } }
""", 'LYC304'),
    ('nested-pattern-wrong-enum', """enum Inner { Empty }
enum Other { Empty }
enum Outer { Wrapped(value:Inner) }
func main() { match Outer.Wrapped(Inner.Empty) { Wrapped(Other.Empty) => {} } }
""", 'LYC304'),
    ('nested-pattern-missing-payload', """enum Inner { Number(value:i32) }
enum Outer { Wrapped(value:Inner) }
func main() { match Outer.Wrapped(Inner.Number(1)) { Wrapped(Number) => {} } }
""", 'LYC304'),
    ('nested-pattern-alternative-types', """enum Inner { Small(value:i8); Large(value:i64) }
enum Outer { Wrapped(value:Inner) }
func main() { match Outer.Wrapped(Inner.Small(1)) { Wrapped(Small(value)) | Wrapped(Large(value)) => {} } }
""", 'LYC304'),
    ('bare-variant-called-expected-no-fallback', """enum First { A }
enum Second { B }
func main() { let x:First = B() }
""", 'LYC304'),
    ('bare-variant-no-arity-disambiguation', """enum First { Empty }
enum Second { Empty(value:i32) }
func main() { let x = Empty }
""", 'LYC304'),
    ('bare-variant-ambiguous', """enum First { Empty }
enum Second { Empty }
func main() { let x = Empty }
""", 'LYC304'),
    ('bare-variant-payload-required', """enum State { Number(value:i32) }
func main() { let x = Number }
""", 'LYC304'),
    ('bare-variant-qualified-payload-required', """enum State { Number(value:i32) }
func main() { let x = State.Number }
""", 'LYC304'),
    ('bare-variant-expected-no-fallback', """enum First { A }
enum Second { B }
func main() { let x:First = B }
""", 'LYC304'),
    ('bare-variant-lexical-no-fallback', """enum State { Ready }
func main() { let Ready = 7; let x:State = Ready }
""", 'LYC304'),
    ('nested-enum-direct-inline-cycle', """enum Loop { Next(value:Loop); End }
func main() {}
""", 'LYC341'),
    ('nested-enum-mutual-inline-cycle', """enum First { Next(value:Second); End }
enum Second { Next(value:First); End }
func main() {}
""", 'LYC341'),
    ('integer-pattern-correlated-hole', """func show(pair:(i8,bool)) {
    match pair { (0,true) => {}; (_,false) => {} }
}
func main() {}
""", 'LYC304'),
    ('integer-pattern-explicit-type-mismatch', """enum Number { Item(value:i8) }
func main() { match Number.Item(0) { Item(0i64) => {}; Item(_) => {} } }
""", 'LYC304'),
    ('integer-pattern-negative-overflow', """enum Number { Item(value:i8) }
func main() { match Number.Item(0) { Item(-129) => {}; Item(_) => {} } }
""", 'LYC310'),
    ('integer-pattern-incomplete', """enum Number { Item(value:i8) }
func main() { match Number.Item(0) { Item(0) => {} } }
""", 'LYC304'),
    ('integer-pattern-overflow', """enum Number { Item(value:i8) }
func main() { match Number.Item(0) { Item(128) => {}; Item(_) => {} } }
""", 'LYC310'),
    ('boolean-pattern-wrong-payload-type', """enum Number { Item(value:i32) }
func main() { match Number.Item(1) { Item(true) => {}; Item(_) => {} } }
""", 'LYC304'),
    ('boolean-pattern-guard-not-coverage', """enum Flag { Bit(value:bool) }
func main() { match Flag.Bit(false) { Bit(true) => {}; Bit(false) if true => {} } }
""", 'LYC304'),
    ('boolean-pattern-payload-product-incomplete', """enum Flags { Pair(a:bool,b:bool) }
func main() { match Flags.Pair(true,false) { Pair(true,true) => {}; Pair(false,false) => {} } }
""", 'LYC304'),
    ('tuple-boolean-diagonal-incomplete', """func main() {
    match (true,false) {
        (true,true) => {};
        (false,false) => {}
    }
}""", 'LYC304'),
    ('enum-boolean-payload-incomplete', """enum Flag { Bit(value:bool); Empty }
func main() { match Flag.Bit(false) { Bit(true) => {}; Empty => {} } }
""", 'LYC304'),
    ('tuple-pattern-on-scalar-payload', 'enum E { Item(number:i32) }; func main() { match E.Item(1) { Item((x,y)) => {} } }', 'LYC304'),
    ('tuple-match-alias-helper-after-replace', """struct Borrowed { target:ref i32 }
func use(holder:Borrowed,values:ref [i32]) { values=[2]; assert(holder.target==1) }
func main() { var values=[1]; match (Borrowed { target:ref values[0] },true) { (holder,_) => { use(copy holder,ref values) } } }
""", 'LYC326'),
    ('tuple-match-alias-failed-guard', """struct Borrowed { target:ref i32 }
func reject(values:ref [i32])->bool { values=[2]; return false }
func main() {
    var values=[1]
    match (Borrowed { target:ref values[0] },true) {
        (_,_) if reject(ref values) => {};
        (holder,_) => { assert(holder.target==1) }
    }
}""", 'LYC326'),
    ('tuple-match-borrow-after-replace', """struct Borrowed { target:ref i32 }
func main() {
    var values=[1]
    match (Borrowed { target:ref values[0] },true) {
        (holder,_) => { values=[2]; assert(holder.target==1) }
    }
}""", 'LYC326'),
    ('tuple-match-nested-borrow-after-replace', """struct Borrowed { target:ref i32 }
func main() {
    var first=[1]
    var second=[2]
    match (Borrowed { target:ref first[0] },(Borrowed { target:ref second[0] },true)) {
        (_,(holder,_)) => { second=[3]; assert(holder.target==2) }
    }
}""", 'LYC326'),
    ('tuple-match-duplicate', 'func main() { match (1,2) { (x,x) => {} } }', 'LYC304'),
    ('tuple-match-guard-only', 'func main() { match (1,true) { (x,flag) if flag => {} } }', 'LYC304'),
    ('tuple-match-binding-scope', 'func main() { match (1,true) { (x,_) => {} }; assert(x==1) }', 'LYC301'),
    ('tuple-match-nested-shape', 'func main() { match (1,true) { ((x,y),_) => {} } }', 'LYC304'),
    ('tuple-match-wrong-arity', 'func main() { match (1,true) { (only,) => {} } }', 'LYC304'),
    ('enum-alternatives-missing-binding', """enum Item { Held(value:i32); Empty }
func main() { match Item.Empty() { Held(value) | Empty => {} } }
""", 'LYC304'),
    ('enum-alternatives-extra-binding', """enum Item { Held(value:i32); Empty }
func main() { match Item.Empty() { Empty | Held(value) => {} } }
""", 'LYC304'),
    ('enum-alternatives-duplicate-binding', """enum Item { Pair(x:i32,y:i32) }
func main() { match Item.Pair(1,2) { Pair(x,x) | Pair(x,x) => {} } }
""", 'LYC304'),
    ('enum-alternatives-type-mismatch', """enum Item { Left(x:i32); Right(x:i64) }
func main() {
    match Item.Left(1) { Left(value) | Right(value) => { print(value) } }
}
""", 'LYC304'),
    ('enum-alternatives-name-mismatch', """enum Item { Left(x:i32); Right(x:i32) }
func main() {
    match Item.Left(1) { Left(x) | Right(y) => {} }
}
""", 'LYC304'),
    ('enum-guard-binding-immutable', """enum Text { Bytes(value:[u8]); Empty }
func change(bytes:ref [u8])->bool { bytes="changed"; return false }
func main() { match Text.Bytes("original") {
    Bytes(bytes) if change(ref bytes) => {}; _ => {}
} }
""", 'LYC308'),
    ('enum-guard-requires-bool', """enum Event { Empty }
func main() { match Event.Empty() { Empty if 7 => {}; _ => {} } }
""", 'LYC304'),
    ("enum-nullable-ordinary-handle-not-admitted", r"""
class Box { func Box(self) {} }
enum Event { Held(value:Box?) }
func main() {}
""", "LYC306"),
    ('enum-ordinary-handle-payload-not-admitted', """class Box { func Box(self) {} }
enum Item { Held(value:Box) }
func main() {}
""", 'LYC306'),
    ('enum-array-borrow-after-replacement', """enum Text { Bytes(value:[u8]) }
func update(element:ref u8, bytes:ref [u8]) {
    bytes="new"
    element=120u8
}
func main() {
    match Text.Bytes("old") {
        Bytes(value) => {
            var bytes=copy value
            update(ref bytes[0],ref bytes)
        }
    }
}
""", 'LYC326'),
    ('enum-binding-scope', """enum Value { Item(number:i32) }
func main() {
    match Value.Item(3) { Item(number) => {} }
    let escaped=number
}
""", 'LYC301'),
    ('enum-pattern-arity', """enum Value { Item(number:i32) }
func main() { match Value.Item(3) { Item => {} } }
""", 'LYC304'),
    ('enum-payload-type', """enum Shape { Empty; Rect(width:i32, height:i32) }
func main() { let wrong:Shape=Rect(true, 4) }
""", 'LYC304'),
    ('enum-value-type-mismatch', """enum Signal { Stop; Go }
func main() {
    let wrong=match Signal.Go() {
        Stop => { true }
        Go => { 17 }
    }
}
""", 'LYC304'),
    ('enum-incomplete-assignment', """enum Signal { Stop; Go }
func main() {
    var name:[u8]
    match Signal.Stop() {
        Stop => { name="stop" }
        Go => {}
    }
    print(name)
}
""", 'LYC307'),
    ('enum-wrong-pattern-owner', """enum Left { Item; Other }
enum Right { Item; Other }
func main() {
    match Left.Item() {
        Right.Item => {}
        _ => {}
    }
}
""", 'LYC304'),
    ('enum-nominal-mismatch', '''enum Left { Item }
enum Right { Item }
func main() { let wrong:Left=Right.Item() }''', 'LYC304'),
    ('enum-statement-nonexhaustive', '''enum Signal { Stop; Go }
func main() {
    match Signal.Go() { Stop => {} }
}''', 'LYC304'),
    ('enum-guard-not-exhaustive', '''enum Signal { Stop; Go }
func main() {
    match Signal.Go() {
        Stop => {}
        Go if false => {}
    }
}''', 'LYC304'),
]

# Enum cleanup must participate in helper lifetime summaries, including
# finalizer effects on other classes. Both helper bodies are checked, but the
# empty main executes neither diagnostic fixture; invalid programs never emit.
for cleanup_first in (False, True):
    cleanup = "if true { let item=Event.Held(Trigger()) }"
    operations = cleanup + "; value=7" if cleanup_first else "value=7; " + cleanup
    source = """class Node {
    count:i32
    func Node(self) { self.count=0 }
}
value class Trigger {
    func Trigger(self) {}
    final func finish(self) { let other=Node(); other.destroy() }
}
enum Event { Held(value:Trigger) }
func update(value:ref i32) { OPERATIONS }
func use() { let node=Node(); update(ref node.count) }
func main() {}
""".replace("OPERATIONS", operations)
    if cleanup_first:
        NEGATIVE_CASES.append(('enum-cleanup-before-borrow-use', source, 'LYC326'))
    else:
        CASES.append(('enum-cleanup-after-last-borrow-use', source, b''))




CASES.append(('union-counted-widen-guard-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
func make()->Box|bool { return Box() }
func widen(value:Box|bool)->i32|bool|Box { return value }
func use() {
    var source=make()
    let saved=widen(source)
    source=false
    match (saved,true) {
        (object:Box,true) if false => { print("wrong") };
        (object:Box,true) | (object:Box,false) => { print("held") };
        (flag:bool,_) => { print("wrong") };
        (number:i32,_) => { print("wrong") }
    }
    print("after")
}
func main() { use(); print("done") }
""", b'heldafterBdone'))
NEGATIVE_CASES.append(('union-counted-reject-ordinary-handle', """class Node {
    func Node(self) {}
}
func main() { let item:Node|bool=Node() }
""", 'LYC306'))

# Counted unions preserve active owners and all possible finalizer effects.
CASES.append(('union-counted-copy-replace', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
func use() {
    var original:Box | bool=Box()
    let saved=original
    original=false
    match saved {
        object:Box => { print("held") }
        flag:bool => {}
    }
    print("after")
}
func main() { use(); print("done") }
""", b'heldafterBdone'))
for enum_name, union_name, collection in (
    ('enum-cleanup-before-borrow-use', 'union-counted-cleanup-before-borrow-use', NEGATIVE_CASES),
    ('enum-cleanup-after-last-borrow-use', 'union-counted-cleanup-after-last-borrow-use', CASES),
):
    original = next(case for case in collection if case[0] == enum_name)
    source = original[1].replace('let item=Event.Held(Trigger())',
                                 'let item:Trigger | bool=Trigger()')
    collection.append((union_name, source, original[2]))


NEGATIVE_CASES.append(('union-nullable-ordinary-handle',
    'class Plain {}\nfunc use(value:Plain? | bool) {}\nfunc main() {}', 'LYC306'))

# Exact nullable sources isolate payload storage from conversion selection.
for original_name in ('union-counted-copy-replace',
                      'union-counted-widen-guard-return',
                      'union-counted-cleanup-after-last-borrow-use',
                      'union-counted-cleanup-before-borrow-use'):
    collection = NEGATIVE_CASES if 'before-borrow' in original_name else CASES
    original = next(case for case in collection if case[0] == original_name)
    source = original[1]
    if 'Trigger' in source:
        source = source.replace('let item:Trigger | bool=Trigger()',
                                'let nullable:Trigger?=Trigger(); let item:Trigger? | bool=nullable')
    else:
        source = source.replace('Box |', 'Box? |').replace('Box|', 'Box?|').replace('|Box', '|Box?')
        source = source.replace('object:Box', 'object:Box?')
        if 'func make()' in source:
            source = source.replace('return Box()', 'let nullable:Box?=Box(); return nullable')
        else:
            source = source.replace('=Box()', '=nullable')
            source = source.replace('func use() {', 'func use() { var nullable:Box?=Box();')
            source = source.replace('=nullable\n', '=nullable\n    nullable=null\n')
        source = source.replace('print("held")', 'if object != null { print("held") }')
    collection.append((original_name.replace('union-counted-', 'union-nullable-'), source, original[2]))
CASES.append(('union-nullable-null-copy', """value class Box {
    func Box(self) {}
    final func finish(self) { print("bad") }
}
func make() -> Box? | bool { let empty:Box?=null; return empty }
func main() {
    var item=make()
    let saved=item
    item=false
    match saved {
        object:Box? => { if object == null { print("null") } }
        flag:bool => { print("bad") }
    }
}
""", b'null'))

# Nullable payloads retain the same possible finalizer effects even though null
# itself owns nothing. Both fixtures remain compile-time body-analysis controls.
for cases in (CASES, NEGATIVE_CASES):
    originals = list(cases)
    for name, source, expected in originals:
        if name in ('enum-cleanup-after-last-borrow-use', 'enum-cleanup-before-borrow-use'):
            assert source.count('Held(value:Trigger)') == 1
            nullable_source = source.replace('Held(value:Trigger)', 'Held(value:Trigger?)')
            cases.append((name + '-nullable', nullable_source, expected))


# False-guard cleanup must reach a later arm's lifetime analysis.
for cleanup_first in (False, True):
    later = "value=7" if cleanup_first else ""
    earlier = "" if cleanup_first else "value=7;"
    source = """class Node {
    count:i32
    func Node(self) { self.count=0 }
}
value class Trigger {
    func Trigger(self) {}
    final func finish(self) { let other=Node(); other.destroy() }
}
enum Event { Held(value:Trigger) }
func update(value:ref i32) {
    EARLIER
    match Event.Held(Trigger()) {
        Held(trigger) if false => {};
        _ => { LATER }
    }
}
func use() { let node=Node(); update(ref node.count) }
func main() {}
""".replace("EARLIER", earlier).replace("LATER", later)
    if cleanup_first:
        NEGATIVE_CASES.append(('enum-guard-cleanup-before-later-arm', source, 'LYC326'))
    else:
        CASES.append(('enum-guard-cleanup-after-last-use', source, b''))

# Enumerate the smallest integer domain only in this contract. The compiler
# proves coverage from distinct-value cardinality, not a generated value list.
def integer_domain_source(count):
    arms = ';\n'.join(f'({value},) => {{ print("X") }}' for value in range(count))
    return f'func show(item:(u8,)) {{ match item {{ {arms} }} }}\nfunc main() {{ show((255u8,)) }}\n'

CASES.append(('integer-pattern-complete-u8', integer_domain_source(256), b'X'))
NEGATIVE_CASES.append(('integer-pattern-missing-u8', integer_domain_source(255), 'LYC304'))

# A nested inline enum must carry the same possible finalizer effects as
# its counted leaf. These helpers are checked but never called by main.
for collection, original_name in (
    (CASES, 'enum-cleanup-after-last-borrow-use'),
    (NEGATIVE_CASES, 'enum-cleanup-before-borrow-use'),
):
    original = next(case for case in collection if case[0] == original_name)
    source = original[1].replace(
        'enum Event { Held(value:Trigger) }',
        'enum Inner { Held(value:Trigger) }\nenum Event { Held(value:Inner) }',
    ).replace('Event.Held(Trigger())', 'Event.Held(Inner.Held(Trigger()))')
    collection.append(('nested-enum-' + original_name, source, original[2]))

CASES.extend([
    ('implicit-wrap-owned-nested', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Inner { Held(value:Box); Empty }
enum Outer { Wrapped(value:Inner); Missing }
func test() {
    var inner:Inner=Box()
    let outer:Outer=inner
    inner=Inner.Empty
    match outer { Wrapped(Held(value))=>{ print("held") }; Wrapped(Empty)=>{}; Missing=>{} }
}
func main() { test(); print("done") }
""", b'heldBdone'),
    ('implicit-wrap-owned-nullable', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Item { Held(value:Box?); Empty }
func test() {
    let absent:Box?=null
    let empty:Item=absent
    let present:Box?=Box()
    let held:Item=present
    print("held")
}
func main() { test(); print("done") }
""", b'heldBdone'),
])
NEGATIVE_CASES.append(('implicit-wrap-owned-ambiguous', """enum Text { First(value:[u8]); Second(value:[u8]) }
func main() { let text:Text="ambiguous" }
""", 'LYC304'))

# Implicit injection uses the same owned payload contracts as constructors.
CASES.extend([
    ('implicit-wrap-owned-counted', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Item { Held(value:Box); Empty }
func make()->Item { return Box() }
func consume(item:Item) { print("use") }
func test() {
    var item:Item=Box()
    let saved=item
    item=Item.Empty
    consume(Box())
    let returned=make()
    print("held")
}
func main() { test(); print("done") }
""", b'useBheldBBdone'),
    ('implicit-wrap-owned-array', """enum Text { Bytes(value:[u8]); Empty }
func make()->Text { return "return" }
func show(text:Text) { match text { Bytes(value)=>{ print(value) }; Empty=>{} } }
func main() {
    var bytes="old"
    var text:Text=bytes
    bytes[0]=110u8
    show(text)
    text="new"
    show(text)
    show("arg")
    show(make())
}
""", b'oldnewargreturn'),
])
for collection, original_name in (
    (CASES, 'enum-cleanup-after-last-borrow-use'),
    (NEGATIVE_CASES, 'enum-cleanup-before-borrow-use'),
):
    original = next(case for case in collection if case[0] == original_name)
    assert original[1].count('let item=Event.Held(Trigger())') == 1
    source = original[1].replace('let item=Event.Held(Trigger())', 'let item:Event=Trigger()')
    collection.append(('implicit-wrap-owned-' + original_name, source, original[2]))

# Direct nullable compatibility must preserve ownership and count toward ambiguity.
for collection, original_name in (
    (CASES, 'implicit-wrap-owned-counted'),
    (CASES, 'implicit-wrap-owned-enum-cleanup-after-last-borrow-use'),
    (NEGATIVE_CASES, 'implicit-wrap-owned-enum-cleanup-before-borrow-use'),
):
    original = next(case for case in collection if case[0] == original_name)
    source = original[1]
    payload = 'value:Box' if original_name.endswith('counted') else 'value:Trigger'
    assert source.count(payload) == 1
    source = source.replace(payload, payload + '?')
    collection.append(('implicit-wrap-compatible-' + original_name, source, original[2]))

NEGATIVE_CASES.append(('implicit-wrap-compatible-ambiguous', """value class Box {
    func Box(self) {}
}
enum Item { Exact(value:Box); Optional(value:Box?) }
func main() { let item:Item=Box() }
""", 'LYC304'))

# Compatible injection is distinct from exact pattern and subset membership.
CASES.append(('union-injection-nullable-boundaries', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
func make()->Box?|bool { return Box() }
func inspect(item:Box?|bool) {
    match item {
        object:Box? => { if object!=null { print("held") } }
        flag:bool => {}
    }
}
func use() {
    var item:Box?|bool=Box()
    item=false
    inspect(Box())
    let saved=make()
    inspect(saved)
    print("after")
}
func main() { use(); print("done") }
""", b'BheldBheldafterBdone'))
CASES.append(('union-injection-exact-subset', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
func make()->Box|bool { print("once"); return Box() }
func widen(item:Box|bool)->Box?|bool|Box { return item }
func use() {
    let item=widen(make())
    match item {
        object:Box => { print("exact") }
        optional:Box? => { print("wrong") }
        flag:bool => { print("wrong") }
    }
}
func main() { use(); print("done") }
""", b'onceexactBdone'))
NEGATIVE_CASES.append(('union-injection-nullable-ambiguity', """value class Box {
    func Box(self) {}
}
func main() { let item:Box|Box?|bool=Box() }
""", 'LYC304'))

# Implicit nullable conversion must preserve conservative cleanup effects.
for original_name, collection in (
    ('union-nullable-cleanup-after-last-borrow-use', CASES),
    ('union-nullable-cleanup-before-borrow-use', NEGATIVE_CASES),
):
    original = next(case for case in collection if case[0] == original_name)
    old = 'let nullable:Trigger?=Trigger(); let item:Trigger? | bool=nullable'
    assert original[1].count(old) == 1
    source = original[1].replace(old, 'let item:Trigger?|bool=Trigger()')
    collection.append((original_name.replace('union-nullable-', 'union-injection-'),
        source, original[2]))


CASES += [
    ('root-binding-enum-copy', """enum Item { Empty; Bytes(value:[u8]) }
func main() {
    var original=Item.Bytes("abc")
    match original {
        Empty => { print("wrong") };
        whole => {
            original=Item.Empty
            match whole { Empty => { print("wrong") }; Bytes(bytes) => { print(bytes) } }
        }
    }
}
""", b'abc'),
    ('root-binding-tuple-copy', """func main() {
    let original=("abc",true)
    match original {
        whole => {
            match whole { (bytes,true) => { print(bytes) }; (_,false) => { print("wrong") } }
        }
    }
}
""", b'abc'),
    ('root-binding-union-copy', """func main() {
    var original:[u8]|bool="abc"
    match original {
        whole => {
            original=false
            match whole { bytes:[u8] => { print(bytes) }; flag:bool => { print("wrong") } }
        }
    }
}
""", b'abc'),
]

CASES += [
    ('root-binding-guard-once-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Item { Held(value:Box); Empty }
func make()->Item { print("once"); return Item.Held(Box()) }
func reject(item:Item)->bool { print("guard"); return false }
func pick()->Item {
    return match make() {
        whole if reject(whole) => { whole };
        whole => { whole }
    }
}
func run() { let saved=pick(); print("held") }
func main() { run(); print("done") }
""", b'onceguardheldBdone'),
    ('root-binding-borrow-before-replace', """struct Borrowed { target:ref i32 }
func main() {
    var values=[1]
    match (Borrowed { target:ref values[0] },true) {
        whole => { assert(whole.0.target==1); values=[2] }
    }
    print("ok")
}
""", b'ok'),
]
NEGATIVE_CASES += [
    ('root-binding-borrow-after-replace', """struct Borrowed { target:ref i32 }
func main() {
    var values=[1]
    match (Borrowed { target:ref values[0] },true) {
        whole => { values=[2]; assert(whole.0.target==1) }
    }
}
""", 'LYC326'),
    ('root-binding-immutable', 'func main() { match (1,true) { whole => { whole=(2,false) } } }', 'LYC308'),
    ('root-binding-shadowing', 'func main() { let whole=1; match (1,true) { whole => {} } }', 'LYC302'),
    ('root-binding-guard-not-exhaustive', 'func main() { match (1,true) { whole if false => {} } }', 'LYC304'),
]

# Root scalar patterns reuse the nested literal and correlated-coverage contracts.
CASES += [
    ('root-scalar-bool', """func show(value:bool) {
    match value { true => { print("T") }; false => { print("F") } }
}
func main() { show(true); show(false) }
""", b'TF'),
    ('root-scalar-integer', """func show(value:i8) {
    match value {
        -128 => { print("L") };
        0 | 127 => { print("H") };
        _ => { print("M") }
    }
}
func main() { show(-128); show(0); show(127); show(3) }
""", b'LHHM'),
    ('root-scalar-binding-guard-value', """func make()->i32 { print("once"); return 7 }
func reject(value:i32)->bool { assert(value==7); print("guard"); return false }
func main() {
    let selected=match make() {
        whole if reject(whole) => { 0 };
        7 if false => { 1 };
        whole => { whole }
    }
    assert(selected==7)
    print("ok")
}
""", b'onceguardok'),
]
NEGATIVE_CASES += [
    ('root-scalar-bool-incomplete', 'func main() { match true { true => {} } }', 'LYC304'),
    ('root-scalar-integer-incomplete', 'func main() { match 1 { 1 => {} } }', 'LYC304'),
    ('root-scalar-guard-incomplete', 'func main() { match true { true if false => {}; false => {} } }', 'LYC304'),
    ('root-scalar-suffix', 'func main() { let item:i8=0; match item { 0i64 => {}; _ => {} } }', 'LYC304'),
    ('root-scalar-overflow', 'func main() { let item:i8=0; match item { 128 => {}; _ => {} } }', 'LYC310'),
    ('root-scalar-wrong-literal', 'func main() { match true { 1 => {}; _ => {} } }', 'LYC304'),
]

# A tag test observes the saved enum value without extracting payloads.
CASES += [
    ('variant-test-tags', """enum Choice { Empty; Number(value:i32) }
func make()->Choice { print("once"); return Choice.Number(7) }
func main() {
    assert(make() is Number)
    let empty:Choice=Empty
    assert(empty is Choice.Empty)
    assert(!(empty is Number))
    print("ok")
}
""", b'onceok'),
    ('variant-test-generic', """enum Box<T> { Empty; Item(value:T) }
func main() {
    let value:Box<i32> = Item(7)
    assert(value is Box.Item)
    assert(!(value is Empty))
    print("ok")
}
""", b'ok'),
]
NEGATIVE_CASES += [
    ('variant-test-scalar', 'func main() { let result=1 is Missing }', 'LYC304'),
    ('variant-test-missing', 'enum Choice { Empty }\nfunc main() { let value:Choice=Empty; let result=value is Missing }', 'LYC304'),
    ('variant-test-wrong-owner', 'enum Choice { Empty }\nenum Other { Empty }\nfunc main() { let value:Choice=Choice.Empty; let result=value is Other.Empty }', 'LYC304'),
]

CASES += [
    ('variant-test-counted', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Choice { Empty; Item(value:Box) }
func use() {
    let value:Choice=Item(Box())
    assert(value is Item)
    assert(!(value is Empty))
    print("held")
}
func main() { use(); print("done") }
""", b'heldBdone'),
    ('variant-test-local-name', """enum Choice { Empty; Item(value:i32) }
func main() {
    let Item=7
    let value:Choice=Choice.Item(3)
    assert(value is Item)
    assert(Item==7)
    print("ok")
}
""", b'ok'),
]

# Conditional pattern bindings are visible only in the successful branch.
CASES += [
    ('match-conditional-payload', """enum Choice { Empty; Item(value:i32) }
func make()->Choice { print("once"); return Item(7) }
func main() {
    match make() { Item(number) => { assert(number==7); print("yes") }; _ => { print("wrong") } }
    let empty:Choice=Empty
    match empty { Item(number) => { print("wrong") }; _ => { print("no") } }
}
""", b'onceyesno'),
    ('match-conditional-no-else', """enum Choice { Empty; Item(value:i32) }
func main() {
    let empty:Choice=Empty
    match empty { Item(number) => { print("wrong") }; _ => {} }
    print("done")
}
""", b'done'),
]
NEGATIVE_CASES += [
    ('match-conditional-binding-scope', """enum Choice { Empty; Item(value:i32) }
func main() { let value:Choice=Item(1); match value { Item(number) => {}; _ => { let invalid=number } } }""", 'LYC301'),
]

CASES += [
    ('match-conditional-value-chain', """enum Choice { Empty; Item(value:i32) }
func choose(value:Choice)->i32 {
    return match value { Item(number) => { number }; _ => { if false { 10 } else { match value { Empty => { 20 }; _ => { 30 } } } } }
}
func main() {
    assert(choose(Item(7))==7)
    assert(choose(Empty)==20)
    let value:Choice=Item(9)
    let result=if false { 0 } else { match value { Item(number) => { number }; _ => { 1 } } }
    assert(result==9)
    print("ok")
}
""", b'ok'),
    ('match-conditional-array-copy', """enum Choice { Empty; Bytes(value:[u8]) }
func main() {
    var original:Choice=Bytes("abc")
    match original { Bytes(bytes) => {
        original=Empty
        var changed=copy bytes
        changed[0]=120u8
        print(changed)
        print(bytes)
    }; _ => {} }
}
""", b'xbcabc'),
    ('match-conditional-counted-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Choice { Empty; Item(value:Box) }
func choose()->Box {
    var original:Choice=Item(Box())
    match original { Item(saved) => { original=Empty; return saved }; _ => { return Box() } }
}
func use() { let saved=choose(); print("held") }
func main() { use(); print("done") }
""", b'heldBdone'),
    ('match-conditional-borrow-before-replace', """struct Borrowed { target:ref i32 }
func main() {
    var values=[1]
    match (Borrowed { target:ref values[0] },true) { (whole,true) => {
        assert(whole.target==1)
        values=[2]
    }; _ => {} }
    print("ok")
}
""", b'ok'),
    ('match-conditional-return-and-fallthrough', """enum Choice { Empty; Item(value:i32) }
func choose(value:Choice)->i32 {
    match value { Item(number) => { return number }; _ => {} }
    return 8
}
func main() { assert(choose(Item(7))==7); assert(choose(Empty)==8); print("ok") }
""", b'ok'),
]
NEGATIVE_CASES += [
    ('match-conditional-borrow-after-replace', """struct Borrowed { target:ref i32 }
func main() { var values=[1]; match (Borrowed { target:ref values[0] },true) { (whole,true) => { values=[2]; assert(whole.target==1) }; _ => {} } }""", 'LYC326'),
    ('match-conditional-immutable', """enum Choice { Empty; Item(value:i32) }
func main() { let value:Choice=Item(1); match value { Item(number) => { number=2 }; _ => {} } }""", 'LYC308'),
    ('match-conditional-shadowing', """enum Choice { Empty; Item(value:i32) }
func main() { let number=1; let value:Choice=Item(1); match value { Item(number) => {}; _ => {} } }""", 'LYC302'),

]

CASES += [
    ('match-conditional-owning-value-chain', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Choice { Empty; Item(value:Box) }
func choose(value:Choice)->Box {
    return match value { Item(saved) => { saved }; _ => { if false { Box() } else { match value { Empty => { Box() }; _ => { Box() } } } } }
}
func use() {
    let first=choose(Item(Box()))
    let second=choose(Empty)
    print("held")
}
func main() { use(); print("done") }
""", b'heldBBdone'),
]

# Conditional bindings use match-pattern syntax without changing declaration annotations.
CASES += [
    ("match-conditional-typed-union", """func choose(value: i32 | bool) {
    match value { number: i32 => { if number == 7 { print("7"); } }; _ => { print("B"); } }
}
func main() { choose(7); choose(true); }""", b"7B"),
    ("match-conditional-typed-array-copy", """func main() {
    var source: [u8] | bool = "old";
    match source { saved: [u8] => {
        source = false;
        print(saved);
    }; _ => {} }
    match source { flag: bool => { if flag { print("bad"); } else { print("F"); } }; _ => {} }
}""", b"oldF"),
]
NEGATIVE_CASES += [
    ("match-conditional-typed-wrong-alternative", """func main() {
    let source: i32 | bool = 1;
    match source { value: i64 => { print_i64(value); }; _ => {} }
}""", "LYC304"),
]

# Let-else publishes successful copies into the enclosing scope only.
CASES += [
    ('match-extraction-payload', """enum Choice { Empty; Item(value:i32) }
func make()->Choice { print("once"); return Item(7) }
func main() {
    let number = match make() { Item(numberSelected) => { numberSelected }; _ => { return } }
    assert(number==7)
    print("yes")
}
""", b'onceyes'),
    ('match-extraction-failure-return', """enum Choice { Empty; Item(value:i32) }
func choose(value:Choice)->i32 {
    let number = match value { Item(numberSelected) => { numberSelected }; _ => { return 9 } }
    return number
}
func main() { assert(choose(Item(7))==7); assert(choose(Empty)==9); print("ok") }
""", b'ok'),
]
NEGATIVE_CASES += [

    ('match-extraction-failure-scope', """enum Choice { Empty; Item(value:i32) }
func main() { let value:Choice=Empty; let number = match value { Item(numberSelected) => { numberSelected }; _ => { let invalid=number; return } } }""", 'LYC301'),
]

CASES += [
    ('match-extraction-array-copy', """enum Choice { Empty; Bytes(value:[u8]) }
func main() {
    var original:Choice=Bytes("abc")
    let saved = match original { Bytes(savedSelected) => { savedSelected }; _ => { return } }
    original=Empty
    var changed=copy saved
    changed[0]=120u8
    print(changed); print(saved)
}
""", b'xbcabc'),
    ('match-extraction-counted-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Choice { Empty; Item(value:Box) }
func make()->Box {
    var original:Choice=Item(Box())
    let saved = match original { Item(savedSelected) => { savedSelected }; _ => { return Box() } }
    original=Empty
    return saved
}
func use() { let held=make(); print("held") }
func main() { use(); print("done") }
""", b'heldBdone'),
    ('match-extraction-borrow-before-replace', """struct Borrowed { target:ref i32 }
func main() {
    var values=[1]
    let whole = match (Borrowed { target:ref values[0] },true) { (wholeSelected,true) => { wholeSelected }; _ => { return } }
    assert(whole.target==1)
    values=[2]
    print("ok")
}
""", b'ok'),
    ('match-extraction-nested-scalar', """enum Inner { Empty; Number(value:i32) }
enum Outer { Missing; Wrapped(value:Inner) }
func choose(value:Outer)->i32 {
    let number = match value { Wrapped(Number(numberSelected)) => { numberSelected }; _ => { return 9 } }
    return number
}
func main() { assert(choose(Wrapped(Number(7)))==7); assert(choose(Wrapped(Empty))==9); assert(choose(Missing)==9); print("ok") }
""", b'ok'),
]
NEGATIVE_CASES += [
    ('match-extraction-borrow-after-replace', """struct Borrowed { target:ref i32 }
func main() { var values=[1]; let whole = match (Borrowed { target:ref values[0] },true) { (wholeSelected,true) => { wholeSelected }; _ => { return } }; values=[2]; assert(whole.target==1) }""", 'LYC326'),
    ('match-extraction-immutable', """enum Choice { Empty; Item(value:i32) }
func main() { let value:Choice=Item(1); let number = match value { Item(numberSelected) => { numberSelected }; _ => { return } }; number=2 }""", 'LYC308'),
    ('match-extraction-shadowing', """enum Choice { Empty; Item(value:i32) }
func main() { let number=1; let value:Choice=Item(1); let number = match value { Item(numberSelected) => { numberSelected }; _ => { return } } }""", 'LYC302'),
]

CASES += [
    ('match-extraction-owning-failure', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Choice { Item(value:Box); Other(value:Box) }
func use() {
    let saved = match Other(Box()) { Item(savedSelected) => { savedSelected }; _ => { print("no"); return } }
    print("wrong")
}
func main() { use(); print("done") }
""", b'noBdone'),
]
NEGATIVE_CASES += [

]

# Loop exits must clean both failed snapshots and successful enclosing locals.
CASES += [
    ('match-extraction-loop-failure-exits', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Choice { Item(value:Box); Other(value:Box) }
func main() {
    var i=0
    while i<2 {
        i=i+1
        print("start")
        let saved = match Other(Box()) { Item(savedSelected) => { savedSelected }; _ => { print("skip"); continue } }
        print("wrong")
    }
    while true {
        let saved = match Other(Box()) { Item(savedSelected) => { savedSelected }; _ => { print("stop"); break } }
        print("wrong")
    }
    print("done")
}
""", b'startskipBstartskipBstopBdone'),
    ('match-extraction-loop-success-cleanup', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Choice { Empty; Item(value:Box) }
func main() {
    var i=0
    while i<2 {
        i=i+1
        var original:Choice=Item(Box())
        let saved = match original { Item(savedSelected) => { savedSelected }; _ => { break } }
        original=Empty
        print("held")
        continue
    }
    print("done")
}
""", b'heldBheldBdone'),
]

# An explicit else makes the root annotation a typed payload pattern.
CASES += [
    ('match-extraction-typed-scalar', """func show(value:i32|bool) {
    let number = match value { numberSelected:i32 => { numberSelected }; _ => { print("other"); return } }
    if number==42 { print("number") }
}
func main() { show(42); show(true) }
""", b'numberother'),
    ('match-extraction-typed-array-copy', """func main() {
    var source:[u8]|bool="abc"
    let bytes = match source { bytesSelected:[u8] => { bytesSelected }; _ => { return } }
    source=true
    var changed=copy bytes
    changed[0]=120u8
    print(changed)
    print(bytes)
}
""", b'xbcabc'),
]
NEGATIVE_CASES += [
    ('match-extraction-typed-wrong-alternative', """func main() { let value:i32|bool=1; let number = match value { numberSelected:i64 => { numberSelected }; _ => { return } } }""", 'LYC304'),
    ('match-extraction-typed-failure-scope', """func main() { let value:i32|bool=true; let number = match value { numberSelected:i32 => { numberSelected }; _ => { let duplicate=number; return } } }""", 'LYC301'),
    ('match-extraction-typed-ordinary-annotation', 'func main() { let value:i32|bool=1; let number:i32=value }', 'LYC304'),
]

CASES += [
    ('match-extraction-typed-counted-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
func make()->Box {
    var original:Box|bool=Box()
    let saved = match original { savedSelected:Box => { savedSelected }; _ => { return Box() } }
    original=true
    return saved
}
func use() { let held=make(); print("held") }
func main() { use(); print("done") }
""", b'heldBdone'),
    ('match-extraction-typed-owning-failure', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
func use() {
    let original:Box|bool=Box()
    let flag = match original { flagSelected:bool => { flagSelected }; _ => { print("no"); return } }
    print("wrong")
}
func main() { use(); print("done") }
""", b'noBdone'),
    ('match-extraction-typed-null-payload', """value class Box {
    func Box(self) {}
}
func main() {
    let empty:Box?=null
    let original:Box?|bool=empty
    let saved = match original { savedSelected:Box? => { savedSelected }; _ => { print("wrong"); return } }
    if saved==null { print("selected") }
}
""", b'selected'),
]
NEGATIVE_CASES += [
    ('match-extraction-typed-immutable', """func main() { let value:i32|bool=1; let number = match value { numberSelected:i32 => { numberSelected }; _ => { return } }; number=2 }""", 'LYC308'),
    ('match-extraction-typed-must-diverge', """func main() { let value:i32|bool=1; let number = match value { numberSelected:i32 => { numberSelected }; _ => { print("no") } } }""", 'LYC304'),
    ('match-extraction-typed-not-union', """func main() { let number = match 1 { numberSelected:i32 => { numberSelected }; _ => { return } } }""", 'LYC304'),
]

CASES += [
    ('null-pattern-enum', r"""
value class Box {
    func Box(self) {}
    final func finish(self) { print("B"); }
}
enum Event { Empty; Held(value:Box?) }
func show(value:Event) {
    match value { Held(null) => { print("N") }; Held(box) => { print("P") }; Empty => { print("E") } }
}
func main() { show(Event.Held(null)); show(Event.Held(Box())); show(Event.Empty) }
""", b'NPBE'),
    ('null-pattern-tuple-guard', r"""
value class Box { func Box(self) {} }
func main() {
    let absent:Box?=null
    let present:Box?=Box()
    match (absent,true) {
        (null,true) | (null,false) if false => { print("wrong") };
        (null,flag) => { print("N") };
        (_,_) => { print("wrong") }
    }
    match (present,false) { (null,_) => { print("wrong") }; (_,_) => { print("P") } }
}
""", b'NP'),
    ('null-pattern-conditionals', """
value class Box { func Box(self) {} }
enum Event { Held(value:Box?); Empty }
func inspect(value:Event) {
    match value { Held(null) => { print("N") }; _ => { print("P") } }
    match value { Held(null) => {}; _ => { print("F"); return } }
    print("S")
}
func main() { inspect(Event.Held(null)); inspect(Event.Held(Box())) }
""", b'NSPF'),
]
NEGATIVE_CASES += [
    ('null-pattern-nonnullable', 'enum Event { Item(value:i32) }; func main() { match Event.Item(1) { Item(null) => {}; _ => {} } }', 'LYC304'),
    ('null-pattern-incomplete', 'value class Box { func Box(self) {} }; enum Event { Item(value:Box?) }; func main() { match Event.Item(null) { Item(null) => {} } }', 'LYC304'),
    ('null-pattern-correlated-hole', 'value class Box { func Box(self) {} }; func main() { let value:Box?=null; match (value,true) { (null,_) => {}; (_,true) => {} } }', 'LYC304'),
]

CASES += [
    ('null-root-selection', """
value class Box { func Box(self) {} }
func inspect(value:Box?) {
    match value { null => { print("N") }; box => { print("P") } }
    match value { null => { print("A") }; _ => { print("B") } }
    match value { null => {}; _ => { print("F"); return } }
    print("S")
}
func main() { inspect(null); inspect(Box()) }
""", b'NASPBF'),
    ('null-root-owning-copy', r"""
value class Box {
    func Box(self) {}
    final func finish(self) { print("B"); }
}
func inspect() {
    var original:Box?=Box()
    match original {
        null => { print("wrong") };
        saved => {
            original=null
            if saved!=null { print("held") }
        }
    }
    print("after")
}
func main() { inspect(); print("done") }
""", b'heldafterBdone'),
]
NEGATIVE_CASES += [
    ('null-root-incomplete', 'value class Box { func Box(self) {} }; func main() { let value:Box?=null; match value { null => {} } }', 'LYC304'),
    ('null-root-wrong-literal', 'value class Box { func Box(self) {} }; func main() { let value:Box?=null; match value { true => {}; _ => {} } }', 'LYC304'),
]

# Nullable root selection must evaluate its subject once, before trying arms.
CASES.append(("null-root-evaluate-once", r"""
value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
func subject() -> Box? { print("once"); return Box() }
func main() {
    match subject() { null => { print("bad") }; saved => { print("held") } }
    print("after")
}
""", b"onceheldafterB"))

# Keep the invalid lifetime case compile-only. A copied nullable root retains
# the same possible finalizer effects as other owned nullable locals.
for _source_cases, _source_name, _target_name in (
    (CASES, "union-nullable-cleanup-after-last-borrow-use", "null-root-after-last-borrow-use"),
    (NEGATIVE_CASES, "union-nullable-cleanup-before-borrow-use", "null-root-before-borrow-use"),
):
    _case = next(case for case in _source_cases if case[0] == _source_name)
    _old = "let item:Trigger? | bool=nullable"
    assert _case[1].count(_old) == 1
    _source_cases.append((_target_name, _case[1].replace(
        _old, "match nullable { null => {}; saved => {} }"), _case[2]))

# String leaves compare decoded bytes, never array descriptor identity.
CASES += [
    ('string-pattern-lengths', r"""
enum Text { Item(value:[u8]); Empty }
func inspect(value:Text) {
    match value {
        Item("") => { print("E") };
        Item("ab") => { print("M") };
        Item(other) => { print("X") };
        Empty => { print("N") }
    }
}
func main() {
    inspect(Item("")); inspect(Item("a")); inspect(Item("ab")); inspect(Item("abc")); inspect(Empty)
    inspect(Item("ac"))
    var separate="ax"
    separate[1]=98u8
    inspect(Item(separate))
}
""", b'EXMXNXM'),
    ('string-pattern-decoded-tuple', r"""
func inspect(value:([u8],bool)) {
    match value {
        ("a\0b",true) => { print("Z") };
        ("é",false) => { print("U") };
        ("line\n",true) => { print("L") };
        _ => { print("X") }
    }
}
func main() { inspect(("a\0b",true)); inspect(("é",false)); inspect(("line\n",true)); inspect(("a",true)) }
""", b'ZULX'),
    ('string-pattern-conditional-guard', """
enum Text { Item(value:[u8]); Empty }
func inspect(value:Text) {
    match value { Item("ab") if false => { print("bad") }; Item("ab") | Item("cd") => { print("M") }; _ => {} }
    match value { Item("ab") => { print("I") }; _ => {} }
    match value { Item("ab") => {}; _ => { print("F"); return } }
    print("S")
}
func main() { inspect(Item("ab")); inspect(Item("cd")) }
""", b'MISMF'),
]
NEGATIVE_CASES += [
    ('string-pattern-wrong-element', 'enum Values { Item(value:[i32]) }; func main() { match Item([1]) { Item("x") => {}; _ => {} } }', 'LYC304'),
    ('string-pattern-wrong-scalar', 'enum Values { Item(value:i32) }; func main() { match Item(1) { Item("x") => {}; _ => {} } }', 'LYC304'),
    ('string-pattern-incomplete', 'enum Text { Item(value:[u8]) }; func main() { match Item("x") { Item("x") => {} } }', 'LYC304'),
]

# Byte-array root matching preserves independent copied bindings.
CASES += [
    ('string-root-selection', """
func subject() -> [u8] { print("once"); return "ab" }
func main() {
    match subject() { "" => { print("bad") }; "ab" => { print("M") }; _ => { print("bad") } }
    match "ab" { "ab" => { print("I") }; _ => {} }
    match "ab" { "ab" => {}; _ => { print("bad"); return } }
    print("S")
}
""", b'onceMIS'),
    ('string-root-copy', r"""
func main() {
    var original="ab"
    match original {
        "" => { print("bad") };
        saved => {
            original[0]=120u8
            print(saved)
        }
    }
    print(original)
}
""", b'abxb'),
]
NEGATIVE_CASES += [
    ('string-root-incomplete', 'func main() { match "x" { "x" => {} } }', 'LYC304'),
    ('string-root-wrong-literal', 'func main() { match "x" { null => {}; _ => {} } }', 'LYC304'),
]

CASES += [
    ('union-enum-scalar-widen', """enum Item { Number(value:i32); Empty }
func widen(value:Item|bool)->i32|bool|Item { return value }
func show(value:i32|bool|Item) {
    match value {
        item:Item => { match item { Number(number) => { if number==7 { print("N") } }; Empty => { print("E") } } };
        flag:bool => { print("B") };
        number:i32 => { print("I") }
    }
}
func main() {
    let value:Item|bool=Item.Number(7)
    show(widen(value))
    show(Item.Empty)
    show(false)
    show(3)
}
""", b'NEBI'),
    ('union-enum-array-copy', """enum Item { Bytes(value:[u8]); Empty }
func main() {
    var original:Item|bool=Item.Bytes("abc")
    let saved=original
    original=true
    match saved {
        item:Item if false => { print("bad") };
        item:Item => {
            match item {
                Bytes(bytes) => { var changed=copy bytes; changed[0]=120u8; print(changed); print(bytes) };
                Empty => { print("bad") }
            }
        };
        flag:bool => { print("bad") }
    }
}
""", b'xbcabc'),
]

CASES += [
    ('union-enum-counted-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Item { Held(value:Box); Empty }
func make()->Item|bool { return Item.Held(Box()) }
func take(value:Item|bool)->Box {
    let item = match value { itemSelected:Item => { itemSelected }; _ => { return Box() } }
    let object = match item { Held(objectSelected) => { objectSelected }; _ => { return Box() } }
    return object
}
func use() {
    var source=make()
    let saved=take(source)
    source=false
    print("held")
}
func main() { use(); print("done") }
""", b'heldBdone'),
    ('union-enum-distinct-nominals', """enum First { Value(number:i32) }
enum Second { Value(number:i32) }
func show(value:First|Second) {
    match value {
        first:First => { match first { First.Value(number) => { print("F") } } };
        second:Second => { match second { Second.Value(number) => { print("S") } } }
    }
}
func main() { show(First.Value(1)); show(Second.Value(1)) }
""", b'FS'),
]
NEGATIVE_CASES += [
    ('union-enum-wrong-nominal', 'enum First { Empty }\nenum Second { Empty }\nfunc main() { let value:First|bool=First.Empty; match value { item:Second => {}; _ => {} } }', 'LYC304'),
]
# Static effects follow both layers, even though runtime drop selects one tag
# at each layer. Invalid lifetime use is checked but never executed.
for original_name, new_name, collection in (
    ('enum-cleanup-before-borrow-use', 'union-enum-cleanup-before-borrow-use', NEGATIVE_CASES),
    ('enum-cleanup-after-last-borrow-use', 'union-enum-cleanup-after-last-borrow-use', CASES),
):
    original = next(case for case in collection if case[0] == original_name)
    old = 'let item=Event.Held(Trigger())'
    assert old in original[1]
    source = original[1].replace(old, 'let item:Event|bool=Event.Held(Trigger())')
    collection.append((new_name, source, original[2]))

# Inline union payloads must be finite across every alternative.
CASES += [
    ('enum-union-field-scalar', """
enum Envelope { Item(value:i32|bool); Empty }
func show(value:Envelope) {
    match value {
        Item(payload) => { match payload { number:i32 => { print("I") }; flag:bool => { print("B") } } };
        Empty => { print("E") }
    }
}
func main() { show(Item(42)); show(Item(true)); show(Empty) }
""", b'IBE'),
]
NEGATIVE_CASES += [
    ('enum-union-field-direct-cycle', 'enum Loop { Next(value:Loop|bool); Empty }\nfunc main() {}', 'LYC341'),
    ('enum-union-field-mutual-cycle', 'enum First { Next(value:Second|bool); Empty }\nenum Second { Next(value:First|i32); Empty }\nfunc main() {}', 'LYC341'),
    ('enum-union-field-generic-cycle', 'enum Loop<T> { Next(value:Loop<T>|bool); Empty }\nfunc main() { let item:Loop<i32> =Loop<i32>.Empty }', 'LYC341'),
]

CASES += [
    ('enum-union-field-array-copy', """enum Item { Held(value:[u8]|bool); Empty }
func main() {
    var source=Item.Held("abc")
    let saved=source
    source=Item.Empty
    match saved {
        Held(payload) => { match payload {
            bytes:[u8] if false => { print("bad") };
            bytes:[u8] => { var changed=copy bytes; changed[0]=120u8; print(changed); print(bytes) };
            flag:bool => { print("bad") }
        } };
        Empty => { print("bad") }
    }
}
""", b'xbcabc'),
    ('enum-union-field-counted-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Item { Held(value:Box|bool); Empty }
func make()->Item { return Item.Held(Box()) }
func take(value:Item)->Box {
    let payload = match value { Held(payloadSelected) => { payloadSelected }; _ => { return Box() } }
    let object = match payload { objectSelected:Box => { objectSelected }; _ => { return Box() } }
    return object
}
func use() {
    var source=make()
    let saved=take(source)
    source=Item.Empty
    print("held")
}
func main() { use(); print("done") }
""", b'heldBdone'),
]
for original_name, new_name, collection in (
    ('enum-cleanup-before-borrow-use', 'enum-union-field-cleanup-before-borrow-use', NEGATIVE_CASES),
    ('enum-cleanup-after-last-borrow-use', 'enum-union-field-cleanup-after-last-borrow-use', CASES),
):
    original = next(case for case in collection if case[0] == original_name)
    old = 'Held(value:Trigger)'
    assert original[1].count(old) == 1
    source = original[1].replace(old, 'Held(value:Trigger|bool)')
    collection.append((new_name, source, original[2]))

# Tuple payload admission must recurse through leaves, never bless arbitrary handles.
CASES += [
    ('enum-tuple-payload-generic', """enum PayloadBox<T> { Ok(value:T); Error }
func make()->PayloadBox<(i32,bool)> { return PayloadBox<(i32,bool)>.Ok((7,true)) }
func main() {
    match make() { Ok((7,true)) => { print("yes") }; Ok(_) => { print("wrong") }; Error => { print("wrong") } }
}
""", b'yes'),
    ('enum-tuple-payload-array-copy', """enum Item { Held(value:([u8],bool)); Empty }
func main() {
    var source=Item.Held(("abc",true))
    let saved=source
    source=Item.Empty
    match saved {
        Held((bytes,true)) if false => { print("wrong") };
        Held((bytes,_)) => { var changed=copy bytes; changed[0]=120u8; print(changed); print(bytes) };
        Empty => { print("wrong") }
    }
}
""", b'xbcabc'),
    ('enum-tuple-payload-counted-return', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
enum Item { Held(value:(Box,bool)); Empty }
func take(value:Item)->Box {
    return match value { Held((box,_)) => { box }; Empty => { Box() } }
}
func use() {
    var source=Item.Held((Box(),true))
    let saved=take(source)
    source=Item.Empty
    print("held")
}
func main() { use(); print("done") }
""", b'heldBdone'),
]
NEGATIVE_CASES += [
    ('enum-tuple-payload-inline-cycle', """enum Loop { Next(value:(bool,Loop)); Empty }
func main() {}
""", 'LYC341'),
    ('enum-tuple-payload-reject-ordinary-handle', """class Node { value:i32 }
enum Item { Held(value:(bool,(Node,i32))); Empty }
func main() {}
""", 'LYC306'),
]

CASES.append(('enum-tuple-payload-nested-selection', """enum Inner { Pair(value:(i32,bool)); Empty }
enum Outer { Wrapped(value:Inner); Missing }
func show(value:Outer) {
    match value {
        Wrapped(Pair((7,true))) => { print("A") };
        Wrapped(Pair((_,false))) => { print("B") };
        Wrapped(Pair(_)) => { print("C") };
        Wrapped(Empty) => { print("E") };
        Missing => { print("M") }
    }
}
func main() {
    show(Outer.Wrapped(Inner.Pair((7,true))))
    show(Outer.Wrapped(Inner.Pair((7,false))))
    show(Outer.Wrapped(Inner.Pair((8,true))))
    show(Outer.Wrapped(Inner.Empty))
    show(Outer.Missing)
}
""", b'ABCEM'))
for original_name, new_name, collection in (
    ('enum-cleanup-before-borrow-use', 'enum-tuple-payload-cleanup-before-borrow-use', NEGATIVE_CASES),
    ('enum-cleanup-after-last-borrow-use', 'enum-tuple-payload-cleanup-after-last-borrow-use', CASES),
):
    original = next(case for case in collection if case[0] == original_name)
    assert original[1].count('Held(value:Trigger)') == 1
    assert original[1].count('Event.Held(Trigger())') == 1
    source = original[1].replace('Held(value:Trigger)', 'Held(value:(Trigger,bool))')
    source = source.replace('Event.Held(Trigger())', 'Event.Held((Trigger(),true))')
    collection.append((new_name, source, original[2]))

# Completed forward fields, not provisional empty declarations, determine safety.
CASES.append(('enum-struct-payload-forward-generic', """
enum PayloadBox<T> { Value(value:T); Empty }
struct Pair { number:i32; flag:bool }
func main() {
    let result:PayloadBox<Pair> = PayloadBox.Value(Pair { number:7, flag:true })
    match result { Value(pair)=>{ assert(pair.number==7); assert(pair.flag); print("ok") }; Empty=>{} }
}
""", b'ok'))
NEGATIVE_CASES += [
    ('enum-struct-payload-forward-borrow', """
enum Event { Held(value:Holder); Empty }
struct Holder { target:ref i32 }
func main() {}
""", 'LYC306'),
    ('enum-struct-payload-forward-handle', """
enum Event { Held(value:Holder); Empty }
struct Holder { target:Node }
class Node {}
func main() {}
""", 'LYC306'),
]

CASES += [
    ('enum-struct-payload-array-copy', """
struct Packet { bytes:[u8]; flag:bool }
enum Event { Held(value:Packet); Empty }
func main() {
    var source=Event.Held(Packet { bytes:"abc", flag:true })
    var saved=match source { Held(packet)=>{ packet }; Empty=>{ Packet { bytes:"", flag:false } } }
    let other=copy saved
    source=Event.Empty
    saved.bytes[0]=120u8
    assert(saved.flag)
    print(saved.bytes)
    print(other.bytes)
}
""", b'xbcabc'),
    ('enum-struct-payload-counted-return', """
value class Box { func Box(self) {}
final func finish(self) { print("B") } }
struct Packet { box:Box; flag:bool }
enum Event { Held(value:Packet); Empty }
func take(source:Event)->Packet {
    return match source { Held(packet)=>{ packet }; Empty=>{ Packet { box:Box(), flag:false } } }
}
func use() {
    var source=Event.Held(Packet { box:Box(), flag:true })
    let saved=take(source)
    source=Event.Empty
    assert(saved.flag)
    print("held")
}
func main() { use(); print("done") }
""", b'heldBdone'),
]
NEGATIVE_CASES += [
    ('enum-struct-payload-inline-cycle', """
enum Event { Held(value:Packet); Empty }
struct Packet { event:Event }
func main() {}
""", 'LYC341'),
    ('enum-struct-payload-generic-borrow', """
enum PayloadBox<T> { Value(value:T); Empty }
struct Packet { target:ref i32 }
func main() { let value:PayloadBox<Packet> = PayloadBox.Empty }
""", 'LYC306'),
]
for original_name, new_name, collection in (
    ('enum-cleanup-before-borrow-use', 'enum-struct-payload-cleanup-before-borrow-use', NEGATIVE_CASES),
    ('enum-cleanup-after-last-borrow-use', 'enum-struct-payload-cleanup-after-last-borrow-use', CASES),
):
    original = next(case for case in collection if case[0] == original_name)
    assert original[1].count('Held(value:Trigger)') == 1
    assert original[1].count('Event.Held(Trigger())') == 1
    source = 'struct Packet { trigger:Trigger }\n' + original[1].replace('Held(value:Trigger)', 'Held(value:Packet)')
    source = source.replace('Event.Held(Trigger())', 'Event.Held(Packet { trigger:Trigger() })')
    collection.append((new_name, source, original[2]))

CASES.append(('enum-struct-payload-preserves-union-policy', """
enum Event { Held(value:unit | bool); Empty }
func main() {
    let payloadUnit:unit | bool = ()
    let value=Event.Held(payloadUnit)
    match value { Held(payload)=>{ print("ok") }; Empty=>{} }
}
""", b'ok'))

# Tuple alternatives retain the same supported-leaf boundary as scalar alternatives.
CASES += [
    ('union-tuple-payload-scalar', """func main() {
    let value:(i32,bool)|bool=(7,true)
    match value {
        pair:(i32,bool) => { let (number,flag)=pair; if number==7 && flag { print("yes") } };
        flag:bool => { print("wrong") }
    }
}
""", b'yes'),
]
NEGATIVE_CASES += [
    ('union-tuple-payload-ordinary-handle', """class Node { value:i32 }
func inspect(value:(bool,(Node,i32))|bool) {}
func main() {}
""", 'LYC306'),
]

CASES += [
    ('union-tuple-payload-array-copy', """func main() {
    var source:([u8],bool)|bool=("abc",true)
    let saved=source
    source=false
    match saved {
        pair:([u8],bool) if false => { print("wrong") };
        pair:([u8],bool) => {
            let (bytes,flag)=pair
            var changed=copy bytes
            changed[0]=120u8
            print(changed)
            print(bytes)
        };
        flag:bool => { print("wrong") }
    }
}
""", b'xbcabc'),
    ('union-tuple-payload-counted-widen', """value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
func widen(value:(Box,bool)|bool)->i32|bool|(Box,bool) { return value }
func take(value:i32|bool|(Box,bool))->Box {
    return match value {
        pair:(Box,bool) => { let (box,flag)=pair; box };
        number:i32 => { Box() };
        flag:bool => { Box() }
    }
}
func use() {
    var source:(Box,bool)|bool=(Box(),true)
    let saved=take(widen(source))
    source=false
    print("held")
}
func main() { use(); print("done") }
""", b'heldBdone'),
]
NEGATIVE_CASES += [
    ('union-tuple-payload-inline-cycle', """enum Loop { Next(value:(Loop,bool)|bool); Empty }
func main() {}
""", 'LYC341'),
    ('union-tuple-payload-struct-gate', """struct Pair { number:i32 }
func inspect(value:(Pair,bool)|bool) {}
func main() {}
""", 'LYC306'),
]

# Struct alternatives must be inspected again after forward fields resolve.
CASES += [
    ("union-struct-payload-forward", r"""
func show(value: Pair | bool) {
    match value { pair: Pair => { if pair.number == 42 { print("pair") } }; flag: bool => { print("bool") }; }
}
struct Pair { number:i32 }
func main() { show(Pair { number:42 }); show(false) }
""", b"pairbool"),
]
NEGATIVE_CASES += [
    ("union-struct-payload-forward-reference", r"""
enum Envelope { Item(value: Hidden | bool) }
struct Hidden { value:ref i32 }
func main() {}
""", "LYC306"),
    ("union-struct-payload-signature-handle", r"""
func inspect(value: Hidden | bool) {}
struct Hidden { value: Node }
class Node {}
func main() {}
""", "LYC306"),
    ("union-struct-payload-generic-reference", r"""
enum PayloadBox<T> { Value(value:T); Empty }
struct Hidden { value:ref i32 }
func main() { let value:PayloadBox<Hidden | bool> = Empty }
""", "LYC306"),
]
# The previous tuple-contained struct gate is deliberately superseded.
NEGATIVE_CASES[:] = [case for case in NEGATIVE_CASES
    if case[0] != "union-tuple-payload-struct-gate"]
CASES += [("union-struct-payload-inside-tuple", r"""
struct Pair { number:i32 }
func main() {
    let value:(Pair, bool)|i32 = (Pair { number:42 }, true)
    match value { pair:(Pair,bool) => { let (item,flag)=pair; if item.number == 42 && flag { print("tuple") } }; other:i32 => {}; }
}
""", b"tuple")]

CASES += [
    ('union-struct-payload-array-copy', """
struct Packet { bytes:[u8] }
func main() {
    var source:Packet|bool=Packet { bytes:"abc" }
    var saved=match source { packet:Packet => { packet }; flag:bool => { Packet { bytes:"bad" } }; }
    let second=copy saved
    source=false
    saved.bytes[0]=120u8
    print(saved.bytes); print(second.bytes)
}
""", b'xbcabc'),
    ('union-struct-payload-counted-return', """
value class Box {
    func Box(self) {}
    final func finish(self) { print("B") }
}
struct Packet { box:Box }
func widen(value:Packet|bool)->i32|bool|Packet { return value }
func take(value:i32|bool|Packet)->Box {
    return match value { packet:Packet => { packet.box }; number:i32 => { Box() }; flag:bool => { Box() }; }
}
func use() {
    var source:Packet|bool=Packet { box:Box() }
    let saved=take(widen(source))
    source=false
    print("held")
}
func main() { use(); print("done") }
""", b'heldBdone'),
]
NEGATIVE_CASES += [
    ('union-struct-payload-inline-cycle', """
struct Loop { next:Loop|bool }
func main() {}
""", 'LYC341'),
]

for suffix, collection in (
    ('cleanup-before-borrow-use', NEGATIVE_CASES),
    ('cleanup-after-last-borrow-use', CASES),
):
    original = next(case for case in collection if case[0] == 'enum-struct-payload-' + suffix)
    declaration = 'enum Event { Held(value:Packet) }\n'
    construction = 'let item=Event.Held(Packet { trigger:Trigger() })'
    assert original[1].count(declaration) == 1
    assert original[1].count(construction) == 1
    source = original[1].replace(declaration, '').replace(
        construction, 'let item:Packet|bool=Packet { trigger:Trigger() }')
    collection.append(('union-struct-payload-' + suffix, source, original[2]))

# Deferred forms are absent from both grammars. Require a parse diagnostic,
# not semantic rejection or an arbitrary compiler failure.
NEGATIVE_CASES += [
    ('deferred-if-let', """enum E { A; B }
func main() { if let A=E.A { print("bad") } }
""", 'LYC201'),
    ('deferred-let-else', """enum E { A(value:i32); B }
func main() { let A(value)=E.A(1) else { return }; print_i32(value) }
""", 'LYC201'),
    ('deferred-typed-let-else', """func main() {
    let subject:i32|bool=1
    let value:i32=subject else { return }
}
""", 'LYC201'),
]

if __name__ == '__main__':
    # These are emission modes, not part of the candidate executable command.
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ('--soa', '--runtime-debug'):
        flag = sys.argv.pop(1)
        options.append('--debug' if flag == '--runtime-debug' else flag)
    raise SystemExit(main(CASES, NEGATIVE_CASES, label='enum', emission_options=options))
