#!/usr/bin/env python3
"""Retained bootstrap regression: class storage admits structs without bypassing ownership.

Uses the public tuple harness: exact stdout, empty stderr and exit zero at native
O0/O2; refusals require exit one, no emitted C and the intended diagnostic.
"""
from tuples import main

CASES = [
    ('class-nested-struct', '''
struct Position { offset: u32; line: u32 }
struct Span { start: Position; end: Position }
class Token {
    span: Span
    func Token(self, span: Span) { self.span = copy span }
    func width(self) -> u32 { return self.span.end.offset - self.span.start.offset }
}
func main() {
    var span = Span{start: Position{offset: 2u32, line: 1u32},
                    end: Position{offset: 7u32, line: 1u32}}
    let token = Token(span)
    span.end.offset = 9u32
    println(f"{token.width()}")
    token.destroy()
}
''', b'5\n'),
    ('class-struct-owned-payload', '''
value class Item {
    func Item(self) {}
    final func finish(self) { println("drop") }
}
struct Payload { bytes: [u8]; item: Item }
class Holder {
    payload: Payload
    func Holder(self, payload: Payload) { self.payload = copy payload }
    func first(self) -> u8 { return self.payload.bytes[0u64] }
}
func make() -> Holder {
    var payload = Payload{bytes: [7u8, 8u8], item: Item()}
    let holder = Holder(payload)
    payload.bytes[0u64] = 9u8
    return holder
}
func main() {
    let holder = make()
    println(f"{holder.first()}")
    holder.destroy()
    println("done")
}
''', b'7\ndrop\ndone\n'),

]

NEGATIVE_CASES = [
    # Admission must not bypass definite initialization of contributed fields.
    ('contributed-struct-needs-initialization', '''
struct Point { x: i32 = 0; y: i32 = 0 }
interface Located<T> {
    class T {
        point: Point
        pub func initialize(self, point: Point) { self.point = copy point }
        pub func x(self) -> i32 { return self.point.x }
    }
}
class Node { func Node(self) {} }
relation Located<Node:location>
func main() {
    let node = Node()
    node.location.initialize(Point{x: 12, y: 13})
    println(f"{node.location.x()}")
    node.destroy()
}
''', 'LYC328'),
    ('struct-cannot-hide-unmanaged-object', '''
class Item { func Item(self) {} }
struct Hidden { item: Item }
class Holder {
    hidden: Hidden
    func Holder(self, hidden: Hidden) { self.hidden = copy hidden }
}
func main() {}
''', 'LYC304'),
]

if __name__ == '__main__':
    raise SystemExit(main(CASES, NEGATIVE_CASES, 'class-struct-fields'))
