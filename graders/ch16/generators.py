#!/usr/bin/env python3
"""Retained Chapter 16 generator behavior, graded independently in Python.

Uses the existing external compiler/C execution harness. Each case requires an
exit-zero check/build and exact stdout at C O0 and O2. This initial slice is not
complete chapter acceptance; negatives, ownership and expansion checks follow.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ch10'))
from tuples import main

CASES = [
    ('generator-generic-explicit', '''func once<T>(value: T) -> gen T {
    yield value
    print("P")
}
func argument() -> u32 {
    print("A")
    return 7u32
}
func main() {
    for number in once<u32>(argument()) {
        if number == 7u32 { print("N") }
    }
    for flag in once(true) {
        if flag { print("B") }
    }
}
''', b'ANPBP'),
    ('generator-generic-inferred', '''func once<T>(value: T) -> gen T {
    yield value
    print("P")
}
func argument() -> u32 {
    print("A")
    return 7u32
}
func main() {
    for number in once(argument()) {
        if number == 7u32 { print("N") }
    }
    for flag in once(true) {
        if flag { print("B") }
    }
}
''', b'ANPBP'),
    ('generator-normal', '''func numbers() -> gen u32 {
    var index = 0u32
    while index < 3u32 {
        yield index
        print("P")
        index += 1u32
    }
}
func main() {
    for number in numbers() {
        if number == 0u32 { print("0") }
        if number == 1u32 { print("1") }
        if number == 2u32 { print("2") }
    }
    print("E")
}
''', b'0P1P2PE'),
    # Continue must not skip the producer's post-yield increment or hang.
    ('generator-consumer-continue', '''func numbers() -> gen u32 {
    var index = 0u32
    while index < 3u32 {
        yield index
        print("P")
        index += 1u32
    }
}
func main() {
    for number in numbers() {
        if number == 1u32 { continue }
        print("C")
    }
    print("E")
}
''', b'CPPCPE'),
    # Break leaves the entire expansion, not just the substituted consumer block.
    ('generator-consumer-break', '''func numbers() -> gen u32 {
    var index = 0u32
    while index < 3u32 {
        yield index
        print("P")
        index += 1u32
    }
}
func main() {
    for number in numbers() {
        if number == 1u32 { break }
        print("C")
    }
    print("E")
}
''', b'CPE'),
    # A consumer return is not a producer return or a synthetic callback return.
    ('generator-consumer-return', '''func numbers() -> gen u32 {
    var index = 0u32
    while index < 3u32 {
        yield index
        print("P")
        index += 1u32
    }
}
func choose() -> u32 {
    for number in numbers() {
        if number == 1u32 { return 7u32 }
        print("C")
    }
    print("wrong")
    return 0u32
}
func main() {
    if choose() == 7u32 { print("R") }
}
''', b'CPR'),
    # Both arguments are evaluated once, left to right, before producer execution.
    ('generator-arguments-once', '''func argument(label: string, value: u32) -> u32 {
    print(label)
    return value
}
func numbers(start: u32, stop: u32) -> gen u32 {
    var index = start
    while index < stop {
        yield index
        index += 1u32
    }
}
func main() {
    for number in numbers(argument("A", 0u32), argument("B", 2u32)) {
        if number == 0u32 { print("0") }
        if number == 1u32 { print("1") }
    }
    print("E")
}
''', b'AB01E'),
    # These identically spelled locals belong to different lexical functions.
    # Expansion must preserve identities rather than splice names into caller scope.
    ('generator-lexical-isolation', '''func numbers() -> gen u32 {
    var index = 0u32
    while index < 2u32 {
        yield index
        index += 1u32
    }
}
func main() {
    let index = 9u32
    for number in numbers() {
        if index == 9u32 { print("C") }
        if number == 0u32 { print("0") }
        if number == 1u32 { print("1") }
    }
}
''', b'C0C1'),
    # A producer return ends generation, not the enclosing caller function.
    ('generator-producer-return', '''func numbers(stop: bool) -> gen u32 {
    if stop { return }
    yield 7u32
    print("P")
}
func main() {
    for skipped in numbers(true) { print("wrong") }
    print("E")
    for number in numbers(false) {
        if number == 7u32 { print("7") }
    }
    print("D")
}
''', b'E7PD'),
]


# These cases exercise nested lexical targets rather than assuming every
# break/continue belongs to the producer's loop.
CASES.extend([
    ('generator-nested-expansion', '''func inner() -> gen u32 {
    var index = 0u32
    while index < 2u32 { yield index; index += 1u32 }
}
func outer() -> gen u32 {
    for item in inner() { yield item; print("O") }
    print("D")
}
func main() {
    for number in outer() {
        if number == 0u32 { continue }
        print("C")
    }
}
''', b'OCOD'),
    ('generator-consumer-nested-loop', '''func values() -> gen u32 { yield 1u32; print("P") }
func main() {
    for number in values() {
        var index = 0u32
        while index < 3u32 {
            index += 1u32
            if index == 1u32 { continue }
            print("C")
            break
        }
        print("B")
    }
    print("E")
}
''', b'CBPE'),
])

TOKENS = '''value class ProducerToken {
    func ProducerToken(self) {}
    final func finish(self) { print("P") }
}
value class ConsumerToken {
    func ConsumerToken(self) {}
    final func finish(self) { print("C") }
}
func values() -> gen u32 {
    let producer = ProducerToken()
    yield 1u32
    print("B")
}
'''
for exit_kind, statement, expected in (
    ('exhaustion', '', b'CBPE'),
    ('continue', 'continue', b'CBPE'),
    ('break', 'break', b'CPE'),
    ('return', 'return', b'CP'),
):
    CASES.append((
        'generator-cleanup-' + exit_kind,
        TOKENS + 'func main() { for number in values() { '
        'let consumer = ConsumerToken(); ' + statement + ' }; print("E") }',
        expected,
    ))

# These invalid programs are compiled only, never emitted and executed.
# Syntax-only rules apply even when a generic producer is never specialized.
NEGATIVE_CASES = [
    ('generator-unused-generic-no-yield', 'func values<T>(value:T) -> gen T {}\nfunc main() {}', 'LYC306'),
    ('generator-unused-generic-two-yields', 'func values<T>(value:T) -> gen T { yield value; yield value }\nfunc main() {}', 'LYC306'),
    ('generator-copied-binding-immutable', 'func values() -> gen u32 { yield 1u32 }\nfunc main() { for item in values() { item=2u32 } }', 'LYC308'),
    ('generator-reference-consumption', 'func values() -> gen u32 { yield 1u32 }\nfunc main() { for ref item in values() {} }', 'LYC306'),
    ('generator-enclosing-loop-immutable-write', 'func values() -> gen u32 { yield 1u32 }\nfunc main() { let result:u32; var index=0u32; while index<2u32 { for item in values() { result=item; break }; index+=1u32 } }', 'LYC314'),
    ('generator-no-yield', 'func values() -> gen u32 {}\nfunc main() {}', 'LYC306'),
    ('generator-two-yields', 'func values() -> gen u32 { yield 1u32; yield 2u32 }\nfunc main() {}', 'LYC306'),
    ('generator-recursive', 'func values() -> gen u32 { for item in values() { yield item } }\nfunc main() { for item in values() {} }', 'LYC306'),
    ('generator-mutual-recursion', 'func first() -> gen u32 { for item in second() { yield item } }\nfunc second() -> gen u32 { for item in first() { yield item } }\nfunc main() { for item in first() {} }', 'LYC306'),
    ('generator-valued-return', 'func values() -> gen u32 { if true { return 1u32 }; yield 2u32 }\nfunc main() { for item in values() {} }', 'LYC304'),
    ('generator-yield-type', 'func values() -> gen u32 { yield true }\nfunc main() { for item in values() {} }', 'LYC304'),
    ('generator-uninitialized-after-zero-yields', 'func values() -> gen u32 { if true { return }; yield 1u32 }\nfunc main() { let result:u32; for item in values() { result=item; break }; if result == 1u32 {} }', 'LYC307'),
    ('generator-repeated-immutable-write', 'func values() -> gen u32 { var index=0u32; while index<2u32 { yield index; index+=1u32 } }\nfunc main() { let result:u32; for item in values() { result=item } }', 'LYC314'),
]

# Class destruction effects are deliberately conservative. Checked-but-uncalled
# helpers test rejection without executing a potentially invalid lifetime case.
OBJECT = 'class Node { count:i32; func Node(self) { self.count=0 } }\n'
for before in (True, False):
    use = 'borrowed=7'
    operations = ('yield 1u32; ' + use + '; node.destroy()' if before
                  else use + '; node.destroy(); yield 1u32')
    source = OBJECT + '''func values() -> gen u32 {
    let node=Node()
    let borrowed=ref node.count
    OPERATIONS
}
func remove(node:Node) { node.destroy() }
func check() { for item in values() { let other=Node(); remove(other) } }
func main() {}
'''.replace('OPERATIONS', operations)
    if before:
        NEGATIVE_CASES.append(('generator-consumer-invalidates-producer-borrow', source, 'LYC326'))
    else:
        CASES.append(('generator-consumer-after-last-producer-borrow', source, b''))

# No independent setup owner may hide missing parameter/yield retention.
COUNTED_VALUE = """value class Token {
    func Token(self) {}
    final func finish(self) { print("F") }
}
func values(value:Token) -> gen Token {
    yield value
    print("P")
}
"""
for name, consumer, tail, expected in (
    ('exhaustion', 'print("C")', 'print("E")', b'CPFE'),
    ('break', 'print("C"); break', 'print("E")', b'CFE'),
    ('return', 'print("C"); return', 'print("E")', b'CF'),
):
    source = COUNTED_VALUE + 'func main() { for item in values(Token()) { ' + consumer + ' }; ' + tail + ' }\n'
    CASES.append(('generator-counted-' + name, source, expected))

# A copied ordinary handle never acquires ownership. Consumer effects must
# invalidate the producer's later parameter use across the yield boundary.
for after_yield in (False, True):
    operations = ('yield node; node.count=7' if after_yield
                  else 'node.count=7; yield node')
    source = OBJECT + 'func nodes(node:Node) -> gen Node { ' + operations + ' }\n' + """func check() {
    let node=Node()
    for item in nodes(node) { item.destroy() }
}
func main() {}
"""
    if after_yield:
        NEGATIVE_CASES.append(('generator-parameter-invalidated-after-yield', source, 'LYC330'))
    else:
        CASES.append(('generator-parameter-last-use-before-yield', source, b''))

CASES.append(('generator-counted-continue', """value class Token {
    func Token(self) {}
    final func finish(self) { print("F") }
}
func values(value:Token) -> gen Token {
    var index=0u32
    while index<2u32 {
        yield value
        print("P")
        index+=1u32
    }
}
func main() {
    for item in values(Token()) { print("C"); continue }
    print("E")
}
""", b'CPCPFE'))

# Reuse Chapter 13's maintained relationship contract, not a test-only list.
MAINTAINED_LIST = """interface DoublyLinkedList<parent P, child C> {
    class P {
        first: C?
        last: C?

        pub add func append(self, child: C) {
            prepare {
                assert(child.parent == null)
            }
            child.parent = self
            child.previous = self.last
            child.next = null
            if self.last != null {
                self.last!.next = child
            } else {
                self.first = child
            }
            self.last = child
        }

        pub remove func remove(self, child: C) {
            prepare {
                assert(child.parent == self)
            }
            if child.previous != null {
                child.previous!.next = child.next
            } else {
                self.first = child.next
            }
            if child.next != null {
                child.next!.previous = child.previous
            } else {
                self.last = child.previous
            }
            child.parent = null
            child.previous = null
            child.next = null
        }

        partial owns destroy(self) {
            while self.first != null {
                self.first!.destroy()
            }
        }

        partial refs destroy(self) {
            while self.first != null {
                self.remove(self.first!)
            }
        }
    }
    class C {
        parent: P?
        previous: C?
        next: C?

        partial owns destroy(self) {
            if self.parent != null {
                self.parent!.remove(self)
            }
        }

        partial refs destroy(self) {
            if self.parent != null {
                self.parent!.remove(self)
            }
        }
    }
}

class Parent { func Parent(self) {} }
class Child {
    number:u32
    func Child(self, number:u32) { self.number=number }
}
relation DoublyLinkedList<Parent,Child> owns
func children(parent:Parent) -> gen Child {
    var current=parent.first
    while current!=null {
        yield current!
        current=current!.next
    }
}
"""
CASES.append(('generator-maintained-list', MAINTAINED_LIST + """func main() {
    let parent=Parent()
    parent.append(Child(1u32))
    parent.append(Child(2u32))
    parent.append(Child(3u32))
    var total=0u32
    for child in children(parent) { total+=child.number }
    if total==6u32 { print("OK") }
    parent.destroy()
}
""", b'OK'))
# Checked but uncalled: a mistaken lifetime admission must not execute stale use.
NEGATIVE_CASES.append(('generator-list-delete-current', MAINTAINED_LIST + """func check(parent:Parent) {
    for child in children(parent) { child.destroy() }
}
func main() {}
""", 'LYC330'))


# Concrete generic selection does not replace per-consumption local identities.
CASES.append(('generator-generic-nested', """func inner<T>(value:T) -> gen T {
    yield value
    print("I")
}
func outer<T>(value:T) -> gen T {
    for nested in inner(value) { yield nested }
    print("O")
}
func main() {
    for number in outer(7u32) { if number==7u32 { print("N") } }
    for flag in outer(true) { if flag { print("B") } }
}
""", b'NIOBIO'))
CASES.append(('generator-generic-counted-break', """value class Token {
    func Token(self) {}
    final func finish(self) { print("F") }
}
func once<T>(value:T) -> gen T {
    yield value
    print("P")
}
func main() {
    for item in once(Token()) { print("C"); break }
    print("E")
}
""", b'CFE'))
NEGATIVE_CASES.extend([
    ('generator-generic-recursive', """func values<T>(value:T) -> gen T {
        for item in values(value) { yield item }
    }
    func main() { for item in values(1u32) {} }
    """, 'LYC306'),
    ('generator-generic-mutual-recursion', """func first<T>(value:T) -> gen T {
        for item in second(value) { yield item }
    }
    func second<T>(value:T) -> gen T {
        for item in first(value) { yield item }
    }
    func main() { for item in first(true) {} }
    """, 'LYC306'),
])

# Nullable copied values retain only present counted handles. No setup owner
# may conceal premature finalization or a leaked producer parameter.
NULLABLE_VALUE = """value class Token {
    func Token(self) {}
    final func finish(self) { print("F") }
}
func maybe(value:Token?) -> gen Token? {
    yield value
    print("P")
}
"""
for name, argument, consumer, expected in (
    ('null', 'null', 'if item==null { print("N") }', b'NPE'),
    ('present', 'Token()', 'if item!=null { print("C") }', b'CPFE'),
    ('break', 'Token()', 'if item!=null { print("C") }; break', b'CFE'),
    ('return', 'Token()', 'if item!=null { print("C") }; return', b'CF'),
):
    source = NULLABLE_VALUE + 'func main() { for item in maybe(' + argument + ') { ' + consumer + ' }; print("E") }\n'
    CASES.append(('generator-nullable-' + name, source, expected))

CASES.append(('generator-nullable-generic', """value class Token {
    func Token(self) {}
    final func finish(self) { print("F") }
}
func once<T>(value:T) -> gen T { yield value }
func main() {
    let absent:Token?=null
    for item in once(absent) { if item==null { print("N") } }
}
""", b'N'))
CASES.append(('generator-nullable-continue', NULLABLE_VALUE.replace(
    '    yield value\n    print("P")',
    '    var index:u32=0\n    while index<2 { yield value; print("P"); index=index+1 }'
) + 'func main() { for item in maybe(Token()) { if item!=null { print("C") }; continue }; print("E") }\n', b'CPCPFE'))
CASES.append(('generator-nullable-ordinary', OBJECT + """
func nodes(node:Node?) -> gen Node? { yield node }
func main() {
    let node=Node()
    for item in nodes(node) { item!.count=7 }
    if node.count==7 { print("OK") }
    node.destroy()
}
""", b'OK'))

NEGATIVE_CASES.append(('generator-nullable-invalidated', OBJECT + """
func nodes(node:Node?) -> gen Node? {
    yield node
    node!.count=7
}
func check() {
    let node=Node()
    for item in nodes(node) { item!.destroy() }
}
func main() {}
""", 'LYC330'))

# Array values cross both expansion boundaries as independent copies.
CASES.append(('generator-array-copy-independence', r'''func arrays(input: [i32]) -> gen [i32] {
    var working = copy input
    yield working
    if working[0] == 1 { print("P") }
    working[0] = 2
}
func main() {
    var source = [1]
    var saved = [0]
    for items in arrays(source) {
        saved = items
        var changed = copy items
        changed[0] = 9
        if items[0] == 1 { print("C") }
    }
    if saved[0] == 1 { print("S") }
    if source[0] == 1 { print("A") }
}
''', b'CPSA'))

CASES.extend([
    ('generator-array-generic', r'''func once<T>(items: [T]) -> gen [T] {
    yield items
    print("P")
}
func main() {
    for items in once([4]) {
        if items[0] == 4 { print("C") }
    }
}
''', b'CP'),
    ('generator-array-break', r'''func once(items: [i32]) -> gen [i32] {
    yield items
    print("X")
}
func main() {
    var saved = [0]
    for items in once([4]) {
        saved = items
        break
    }
    if saved[0] == 4 { print("S") }
}
''', b'S'),
    ('generator-array-return', r'''func once(items: [i32]) -> gen [i32] {
    yield items
    print("X")
}
func consume() {
    for items in once([4]) {
        if items[0] == 4 { print("C") }
        return
    }
    print("X")
}
func main() {
    consume()
    print("R")
}
''', b'CR'),
])

# Temporary-only counted arrays expose missing element retention and cleanup.
COUNTED_ARRAY = """value class Token {
    func Token(self) {}
    final func finish(self) { print("F") }
}
func arrays(items:[Token]) -> gen [Token] {
    yield items
    print("P")
}
"""
for name, consumer, expected in (
    ('exhaustion', 'print("C")', b'CPFE'),
    ('break', 'print("C"); break', b'CFE'),
    ('return', 'print("C"); return', b'CF'),
):
    source = COUNTED_ARRAY + 'func main() { for items in arrays([Token()]) { ' + consumer + ' }; print("E") }\n'
    CASES.append(('generator-counted-array-' + name, source, expected))

CASES.append(('generator-counted-array-continue', COUNTED_ARRAY.replace(
    '    yield items\n    print("P")',
    '    var index:u32=0\n    while index<2 { yield items; print("P"); index=index+1 }'
) + 'func main() { for items in arrays([Token()]) { print("C"); continue }; print("E") }\n', b'CPCPFE'))

CASES.append(('generator-generic-counted-array', COUNTED_ARRAY.replace(
    'func arrays(items:[Token]) -> gen [Token]',
    'func arrays<T>(items:[T]) -> gen [T]'
) + 'func main() { for items in arrays([Token()]) { print("C") }; print("E") }\n', b'CPFE'))

# Both helpers are checked but never called; stale ordinary handles must not run.
for after_yield in (False, True):
    operations = ('yield items; node.count=7' if after_yield
                  else 'node.count=7; yield items')
    source = OBJECT + COUNTED_ARRAY.split('func arrays(')[0] + (
        'func arrays(items:[Token], node:Node) -> gen [Token] { ' + operations + ' }\n'
        'func check() { let node=Node(); for items in arrays([Token()],node) { node.destroy() } }\n'
        'func main() {}\n'
    )
    if after_yield:
        NEGATIVE_CASES.append(('generator-counted-array-invalidation', source, 'LYC330'))
    else:
        CASES.append(('generator-counted-array-last-use', source, b''))

# Tuples retain the ordinary copied-value contract at the generator boundary.
CASES.extend([
    ('generator-tuple-scalars', """func pairs(value:(i32,bool)) -> gen (i32,bool) {
    yield value
    print("P")
}
func main() {
    for pair in pairs((7,true)) {
        if pair.0 == 7 && pair.1 { print("C") }
    }
    print("E")
}
""", b'CPE'),
    ('generator-tuple-array-copy', """func pairs(value:([i32],bool)) -> gen ([i32],bool) {
    yield value
    if value.0[0] == 7 { print("P") }
}
func main() {
    for pair in pairs(([7],true)) {
        var snapshot=copy pair
        snapshot.0[0]=9
        if pair.0[0] == 7 && snapshot.0[0] == 9 { print("C") }
    }
    print("E")
}
""", b'CPE'),
    ('generator-tuple-counted-break', COUNTED_VALUE + """func pairs(value:(Token,bool)) -> gen (Token,bool) {
    yield value
    print("P")
}
func main() {
    for pair in pairs((Token(),true)) { print("C"); break }
    print("E")
}
""", b'CFE'),
])

# A copied iteration binding is immutable; an explicit local copy can be mutable.
CASES.append(('generator-explicit-mutable-copy', '''func values() -> gen u32 { yield 1u32 }
func main() {
    for item in values() {
        var working=item
        working+=1u32
        if working==2u32 { print("OK") }
    }
}
''', b'OK'))

if __name__ == '__main__':
    options = []
    while len(sys.argv) > 1 and sys.argv[1] in ('--soa', '--runtime-debug'):
        flag = sys.argv.pop(1)
        options.append('--debug' if flag == '--runtime-debug' else flag)
    raise SystemExit(main(CASES, NEGATIVE_CASES, label='generator', emission_options=options))
