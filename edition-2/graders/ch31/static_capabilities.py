#!/usr/bin/env python3
"""Retained static-capability behavior; uses the independent public native harness."""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ch10"))
from tuples import main

CONTRACT = """interface HasCode<Self> {
    class Self {
        func code(self) -> u64;
    }
}
func read_code<T>(value:T) -> u64 where T: HasCode {
    return value.code()
}
"""

CASES = [
    ("structural-method-constraint", CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self) -> u64 { return 7u64 }
}
func main() {
    let key = Key()
    println(f"{read_code<Key>(key)}")
}
""", b"7\n"),
]

# LYC303 is the generic-admission diagnostic. A crash or unrelated parser
# rejection does not satisfy these cases.
REFERENCE_CONTRACT = """pub interface HasCode<Self> {
    class Self { pub func code(self, value: ref u64) -> u64; }
}
func read_code<T>(value: T, number: ref u64) -> u64 where T: HasCode {
    return value.code(ref number)
}
"""

CASES.append(("structural-reference-mode", REFERENCE_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, value: ref u64) -> u64 { value = value + 1u64; return value }
}
func main() { var number:u64 = 6u64; println(f"{read_code<Key>(Key(), ref number)}"); println(f"{number}") }
""", b"7\n7\n"))

NEGATIVE_CASES = [
    ("missing-required-method", CONTRACT + """
value class Key { func Key(self) {} }
func main() { let key = Key(); let code = read_code<Key>(key) }
""", "LYC303"),
    ("wrong-required-result", CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self) -> i32 { return 7 }
}
func main() { let key = Key(); let code = read_code<Key>(key) }
""", "LYC303"),
    ("unknown-required-contract", """
func identity<T>(value:T) -> T where T: MissingContract { return value }
func main() { let value = identity<i32>(7) }
""", "LYC303"),
]

NEGATIVE_CASES.append(("structural-reference-mode-mismatch", REFERENCE_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, value: u64) -> u64 { return value }
}
func main() { var number:u64 = 6u64; println(f"{read_code<Key>(Key(), ref number)}") }
""", "LYC303"))

# Borrow modes are part of the contract, not merely equal underlying types.
CONST_CONTRACT = REFERENCE_CONTRACT.replace("ref u64", "const ref u64")
CASES.append(("structural-const-reference", CONST_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, value: const ref u64) -> u64 { return value }
}
func main() {
    var number:u64 = 6u64
    println(f"{read_code<Key>(Key(), ref number)}")
}
""", b"6\n"))

AGGREGATE_CONTRACT = """interface HasCode<Self> {
    class Self { func code(self, values: [u64]) -> u64; }
}
func read_code<T>(value:T, numbers:[u64]) -> u64 where T: HasCode {
    return value.code(numbers)
}
"""
CASES.append(("structural-default-aggregate-borrow", AGGREGATE_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, values:[u64]) -> u64 {
        values[0] = values[0] + 1u64
        return values[0]
    }
}
func main() {
    var numbers = [6u64]
    println(f"{read_code<Key>(Key(), numbers)}")
    println(f"{numbers[0]}")
}
""", b"7\n7\n"))

NEGATIVE_CASES.extend([
    ("structural-const-requires-const", CONST_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, value: ref u64) -> u64 { return value }
}
func main() { var number:u64 = 6u64; let result = read_code<Key>(Key(), ref number) }
""", "LYC303"),
    ("structural-aggregate-mode-mismatch", AGGREGATE_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self, values:const ref [u64]) -> u64 { return values[0] }
}
func main() { var numbers = [6u64]; let result = read_code<Key>(Key(), numbers) }
""", "LYC303"),
])

CASES.extend([
    ("struct-default-receiver-borrows", """struct Point {
    x: i32
    func translate(self, dx: i32) { self.x = self.x + dx }
}
func main() {
    var point = Point { x: 1 }
    point.translate(3)
    var independent = copy point
    independent.translate(5)
    println(f"{point.x};{independent.x}")
}
""", b"4;9\n"),
    ("struct-receiver-observes-later-update", """struct Box {
    value: i32
    func read(self, ignored: i32) -> i32 { return self.value }
}
func change(value: Box) -> i32 { value.value = 9; return 0 }
func main() {
    var box = Box { value: 4 }
    println(f"{box.read(change(box))};{box.value}")
}
""", b"9;9\n"),
    ("struct-fresh-receiver", """struct Box {
    values: [i32]
    func update(self) -> i32 { self.values[0] = self.values[0] + 1; return self.values[0] }
}
func make() -> Box { return Box { values: [6] } }
func main() { println(f"{make().update()}") }
""", b"7\n"),
    ("struct-constrained-receiver", CONTRACT + """struct Key {
    value: u64
    func code(self) -> u64 { self.value = self.value + 1; return self.value }
}
func main() {
    var key = Key { value: 6 }
    println(f"{read_code<Key>(key)};{key.value}")
}
""", b"7;7\n"),
])

NEGATIVE_CASES.extend([
    ("struct-default-receiver-read-only", """struct P {
    x: i32
    func get(self) -> i32 { return self.x }
}
func main() { let owner = P { x: 1 }; let view = const ref owner; view.get() }
""", "LYC308"),
    ("struct-default-receiver-invalidated", """struct P {
    x: i32
    func get(self, ignored: i32) -> i32 { return self.x }
}
func grow(values: [P]) -> i32 { values.resize(8); return 0 }
func main() { var values = [P { x: 1 }]; values[0].get(grow(values)) }
""", "LYC326"),
])

# Static struct functions use the same concrete selection as instance methods,
# but the two receiver contracts are not interchangeable.
CASES.append(("static-struct-capability", """interface HasCode<Self> {
    class Self { func code(value: u64) -> u64; }
}
struct Key {
    func code(value: u64) -> u64 { return value }
}
func read_code<T>(value: T) -> u64 where T: HasCode { return T.code(7) }
func main() { var key = Key {}; println(f"{read_code<Key>(key)}") }
""", b"7\n"))

NEGATIVE_CASES.extend([
    ("instance-requirement-static-implementation", """interface HasCode<Self> {
    class Self { func code(self) -> u64; }
}
struct Key { func code(value: Key) -> u64 { return 7 } }
func require_code<T>(value: T) where T: HasCode {}
func main() { var key = Key {}; require_code<Key>(key) }
""", "LYC303"),
    ("static-requirement-instance-implementation", """interface HasCode<Self> {
    class Self { func code(value: Self) -> u64; }
}
struct Key { func code(self) -> u64 { return 7 } }
func require_code<T>(value: T) where T: HasCode {}
func main() { var key = Key {}; require_code<Key>(key) }
""", "LYC303"),
])

# Qualified requirements are the specification's direct declaration spelling.
QUALIFIED_CONTRACT = """interface HasCode<Self> {
    pub func Self.code(self) -> u64;
}
func read_code<T>(value:T) -> u64 where T: HasCode { return value.code() }
"""
CASES.append(("qualified-method-requirement", QUALIFIED_CONTRACT + """
struct Key {
    value: u64
    func code(self) -> u64 { return self.value }
}
func main() { var key = Key { value: 7 }; println(f"{read_code<Key>(key)}") }
""", b"7\n"))
NEGATIVE_CASES.append(("qualified-requirement-wrong-owner",
    QUALIFIED_CONTRACT.replace("Self.code", "Other.code") + """
struct Key { func code(self) -> u64 { return 7 } }
func main() { var key = Key {}; let result = read_code<Key>(key) }
""", "LYC303"))

# Requirements promise existing operations; they do not supply implementations.
NEGATIVE_CASES.extend([
    ("qualified-requirement-body", """
interface HasCode<Self> { func Self.code(self) -> u64 { return 7 } }
func main() {}
""", "LYC303"),
    ("qualified-requirement-duplicate", """
interface HasCode<Self> {
    func Self.code(self) -> u64;
    class Self { func code(self) -> u64; }
}
func main() {}
""", "LYC302"),
])

# Inheritance checks existing operations; no implementation is contributed.
INHERITED_CONTRACT = """interface HasCode<T> { func T.code(self) -> u64; }
interface HasMore<T> extends HasCode<T> { func T.more(self) -> u64; }
func read_more<T>(value:T) -> u64 where T: HasMore {
    return value.code() + value.more()
}
"""
CASES.append(("inherited-capability", INHERITED_CONTRACT + """
struct Key {
    func code(self) -> u64 { return 7u64 }
    func more(self) -> u64 { return 2u64 }
}
func main() { var key = Key {}; println(f"{read_more<Key>(key)}") }
""", b"9\n"))
NEGATIVE_CASES.extend([
    ("inherited-method-missing", INHERITED_CONTRACT + """
struct Key { func more(self) -> u64 { return 2u64 } }
func main() { var key = Key {}; let result = read_more<Key>(key) }
""", "LYC303"),
    ("capability-inheritance-cycle", """
interface First<T> extends Second<T> { func T.code(self) -> u64; }
interface Second<T> extends First<T> { func T.code(self) -> u64; }
struct Key { func code(self) -> u64 { return 7u64 } }
func read_code<T>(value:T) -> u64 where T: First { return value.code() }
func main() { var key = Key {}; let result = read_code<Key>(key) }
""", "LYC303"),
])

CASES.append(("inherited-capability-chain", INHERITED_CONTRACT + """
interface Complete<U> extends HasMore<U> {}
struct Key {
    func code(self) -> u64 { return 7u64 }
    func more(self) -> u64 { return 2u64 }
}
func read_complete<T>(value:T) -> u64 where T: Complete {
    return value.code() + value.more()
}
func main() { var key = Key {}; println(f"{read_complete<Key>(key)}") }
""", b"9\n"))
NEGATIVE_CASES.extend([
    ("unknown-base-capability", """
interface Derived<T> extends Missing<T> {}
struct Key {}
func check<T>(value:T) where T: Derived {}
func main() { var key = Key {}; check<Key>(key) }
""", "LYC303"),
    ("base-capability-argument-count", """
interface Base<T> {}
interface Derived<T> extends Base<T,T> {}
struct Key {}
func check<T>(value:T) where T: Derived {}
func main() { var key = Key {}; check<Key>(key) }
""", "LYC303"),
])

# Annotated function parameters are the same structural requirement as where.
ANNOTATED_CONTRACT = CONTRACT.replace(
    "read_code<T>(value:T) -> u64 where T: HasCode",
    "read_code<T: HasCode>(value:T) -> u64")
for name, call in [("explicit", "read_code<Key>(key)"), ("inferred", "read_code(key)")]:
    CASES.append(("annotated-constraint-" + name, ANNOTATED_CONTRACT + """
value class Key {
    func Key(self) {}
    func code(self) -> u64 { return 7u64 }
}
func main() {
    let key = Key()
    println(f"{CALL}")
}
""".replace("CALL", call), b"7\n"))
NEGATIVE_CASES.extend([
    ("annotated-missing-method", ANNOTATED_CONTRACT + """
value class Key { func Key(self) {} }
func main() { let key = Key(); let result = read_code<Key>(key) }
""", "LYC303"),
    ("annotated-unknown-contract", """
func observe<T: MissingContract>(value:T) {}
func main() { observe<i32>(7) }
""", "LYC303"),
])


# Multiple constraints are conjunctive, including annotation plus where.
COMBINED_CONTRACT = """
interface HasCode<Self> { class Self { func code(self) -> u64; } }
interface HasMore<Self> { class Self { func more(self) -> u64; } }
func combined<T>(value:T) -> u64 where T:HasCode, T:HasMore {
    return value.code() + value.more()
}
"""
ANNOTATED_COMBINED_CONTRACT = COMBINED_CONTRACT.replace(
    "combined<T>(value:T) -> u64 where T:HasCode, T:HasMore",
    "combined<T:HasCode>(value:T) -> u64 where T:HasMore",
)
COMBINED_IMPLEMENTATION = """
value class Key {
    func Key(self) {}
    func code(self) -> u64 { return 7 }
    func more(self) -> u64 { return 2 }
}
func main() { let key = Key(); println(f"{combined(key)}") }
"""
for spelling, contract in (
    ("where", COMBINED_CONTRACT),
    ("annotation-where", ANNOTATED_COMBINED_CONTRACT),
):
    CASES.append((
        f"capability-combined-{spelling}",
        contract + COMBINED_IMPLEMENTATION,
        b"9\n",
    ))
    for missing in ("code", "more"):
        method = (
            "    func code(self) -> u64 { return 7 }\n"
            if missing == "code"
            else "    func more(self) -> u64 { return 2 }\n"
        )
        assert method in COMBINED_IMPLEMENTATION
        NEGATIVE_CASES.append((
            f"capability-combined-{spelling}-missing-{missing}",
            contract + COMBINED_IMPLEMENTATION.replace(method, ""),
            "LYC303",
        ))

# Primitive satisfaction is structural, not keyed to a standard contract name.
PRIMITIVE_EQUALITY = """
interface SameValue<T> { pub func T.equals(self, other:T) -> bool; }
func same<T:SameValue>(left:T, right:T) -> bool {
    return left.equals(right)
}
"""
for name, values in (("integer", "7u32, 7u32, 8u32"), ("boolean", "true, true, false")):
    left, equal, different = values.split(", ")
    CASES.append((
        f"capability-primitive-equality-{name}",
        PRIMITIVE_EQUALITY + f"""
func main() {{
    if same({left}, {equal}) {{ println("equal") }}
    if same({left}, {different}) {{ println("wrong") }} else {{ println("different") }}
}}
""",
        b"equal\ndifferent\n",
    ))
NEGATIVE_CASES.append((
    "capability-primitive-equality-wrong-result",
    PRIMITIVE_EQUALITY.replace("-> bool;", "-> u64;")
    + "func main() { let result = same(7u32, 7u32) }",
    "LYC303",
))

# Direct calls must use the same selected operation as constrained calls.
CASES.append(("primitive-equality-order", r"""
func left() -> u32 { println("left"); return 7; }
func right() -> u32 { println("right"); return 7; }
func main() {
    if left().equals(right()) { println("equal"); }
    if true.equals(false) { println("wrong"); }
    else { println("different"); }
}
""", b"left\nright\nequal\ndifferent\n"))

for width in ("f32", "f64"):
    CASES.append((f"primitive-equality-ieee-{width}", PRIMITIVE_EQUALITY + f"""
func divide(a: {width}, b: {width}) -> {width} {{ return a / b; }}
func main() {{
    let zero: {width} = 0.0 as {width};
    let negative: {width} = -zero;
    let nan = divide(zero, zero);
    if same<{width}>(zero, negative) {{ println("zero equal"); }}
    else {{ println("wrong"); }}
    if nan.equals(nan) {{ println("wrong"); }}
    else {{ println("nan unequal"); }}
    if same<{width}>(nan, nan) {{ println("wrong"); }}
    else {{ println("generic nan unequal"); }}
}}
""", b"zero equal\nnan unequal\ngeneric nan unequal\n"))

ORDERED = """
interface Ordered<T> { pub func T.less(self, other:T) -> bool; }
func before<T:Ordered>(left:T, right:T) -> bool { return left.less(right); }
"""
CASES.append(("primitive-integer-less", ORDERED + r"""
func main() {
    let low = -9223372036854775808i64;
    let high = 9223372036854775807i64;
    println(f"{before(low, high)};{high.less(low)};{before(low, low)}");
    let maximum = 18446744073709551615u64;
    println(f"{before(0u64, maximum)};{maximum.less(0u64)}");
    println(f"{before(false, true)};{true.less(false)};{true.less(true)}");
}
""", b"true;false;false\ntrue;false\ntrue;false;false\n"))
NEGATIVE_CASES.append(("primitive-float-not-ordered", ORDERED
    + "func main() { let result = before(1.0, 2.0); }", "LYC303"))

# Numeric instance operations use ordinary scalar arithmetic, not contract names.
PRIMITIVE_ARITHMETIC = """interface ArithmeticPair<T> {
    class T {
        func add(self, other: T) -> T;
        func mul(self, other: T) -> T;
    }
}
func combined<T>(a: T, b: T) -> T where T: ArithmeticPair {
    let sum = a.add(b)
    return sum.mul(b)
}
"""
CASES.extend([
    ("capability-primitive-arithmetic-integer", PRIMITIVE_ARITHMETIC + """
func main() {
    let a: i32 = -3
    let b: i32 = 5
    println(f"{combined(a, b)}")
    let x: u64 = 7
    let sum = x.add(2)
    println(f"{sum.mul(3)}")
}
""", b"10\n27\n"),
    ("capability-primitive-arithmetic-float", PRIMITIVE_ARITHMETIC + """
func main() {
    let a: f64 = 1.5
    let b: f64 = 2.0
    let result = combined(a, b)
    println(f"{result.equals(7.0)}")
    let c: f32 = 1.5 as f32
    let d: f32 = 2.0 as f32
    let single_result = combined(c, d)
    println(f"{single_result.equals(7.0 as f32)}")
}
""", b"true\ntrue\n"),
])
NEGATIVE_CASES.append(("capability-primitive-arithmetic-bool", PRIMITIVE_ARITHMETIC + """
func main() { let result = combined(true, false) }
""", "LYC303"))

# Receiverless identities resolve through canonical type bindings, not instances.
PRIMITIVE_IDENTITIES = """interface Identities<T> {
    func T.zero() -> T;
    func T.one() -> T;
}
func identity_sum<T>() -> T where T: Identities {
    let zero = T.zero()
    let one = T.one()
    return zero.add(one)
}
"""
CASES.extend([
    ("primitive-identities-integer", PRIMITIVE_IDENTITIES + """
func main() {
    println(f"{identity_sum<i32>()} {identity_sum<u64>()} {i32.zero()} {u64.one()}")
}
""", b"1 1 0 1\n"),
    ("primitive-identities-float", PRIMITIVE_IDENTITIES + """
func main() {
    let small = identity_sum<f32>()
    let large = identity_sum<f64>()
    let zero = f32.zero()
    let one = f64.one()
    println(f"{small == (1.0 as f32)} {large == 1.0} {zero == (0.0 as f32)} {one == 1.0}")
}
""", b"true true true true\n"),
])
NEGATIVE_CASES.extend([
    ("primitive-identities-bool-refused", PRIMITIVE_IDENTITIES + """
func main() { let result = identity_sum<bool>() }
""", "LYC303"),
    ("primitive-identities-instance-through-type-refused", """
func main() { let result = i32.add(1, 2) }
""", "LYC304"),
])

# Hash laws do not require distinct inputs to have distinct hashes.
PRIMITIVE_HASH = """interface HasHash<T> {
    func T.get_hash(self) -> u64;
}
func hash_of<T:HasHash>(value:T) -> u64 { return value.get_hash(); }
"""
for width in ("i8", "i16", "i32", "i64", "u8", "u16", "u32", "u64"):
    CASES.append(("primitive-hash-" + width, PRIMITIVE_HASH + f"""
func main() {{
    let value: {width} = 7;
    println(f"{{hash_of(value) == value.get_hash()}} {{hash_of(value) == hash_of(value)}}");
}}
""", b"true true\n"))
CASES.append(("primitive-hash-bool", PRIMITIVE_HASH + """
func main() {
    println(f"{hash_of(true) == true.get_hash()} {hash_of(false) == false.get_hash()}");
}
""", b"true true\n"))
NEGATIVE_CASES.append(("primitive-hash-float-refused", PRIMITIVE_HASH + """
func main() { let result = hash_of(1.0); }
""", "LYC303"))

# Byte equality borrows both buffers and compares contents, including zero bytes.
CASES.extend([
    ("byte-equality-structural", """interface ByteEquality<T> {
    class T { func equals(self, other:T) -> bool; }
}
func same<T>(left:T, right:T) -> bool where T: ByteEquality {
    return left.equals(right)
}
func main() {
    var left:[u8] = [65u8, 0u8, 66u8]
    var right:[u8] = [65u8, 0u8, 66u8]
    println(f"{same<[u8]>(left, right)}")
    right[2] = 67u8
    println(f"{same<[u8]>(left, right)}")
}
""", b"true\nfalse\n"),
    ("byte-equality-direct", """func main() {
    var empty:[u8] = []
    var other:[u8] = []
    var text:[u8] = [65u8]
    println(f"{empty.equals(other)}")
    println(f"{empty.equals(text)}")
    println(f"{text.equals(text)}")
}
""", b"true\nfalse\ntrue\n"),
])

# Returned buffers must remain alive through the borrowed comparison call.
CASES.append(("byte-equality-temporary-arguments", """interface TemporaryEquality<T> {
    func T.equals(self, other:T) -> bool;
}
func same_temporary<T:TemporaryEquality>(left:T, right:T) -> bool {
    return left.equals(right)
}
func make_left() -> [u8] {
    println("left")
    return [65u8, 0u8, 66u8]
}
func make_right() -> [u8] {
    println("right")
    return [65u8, 0u8, 66u8]
}
func main() {
    println(f"{same_temporary<[u8]>(make_left(), make_right())}")
}
""", b"left\nright\ntrue\n"))

CASES.extend([
    ("byte-ordering-structural", """interface ByteOrder<T> {
    func T.less(self, other:T) -> bool;
}
func precedes<T:ByteOrder>(left:T, right:T) -> bool {
    return left.less(right)
}
func main() {
    var left = [65u8, 0u8, 66u8]
    var right = [65u8, 0u8, 67u8]
    println(f"{precedes<[u8]>(left, right)} {precedes<[u8]>(right, left)}")
}
""", b"true false\n"),
    ("byte-ordering-edges", """func main() {
    var empty:[u8] = []
    var prefix = [65u8]
    var longer = [65u8, 0u8]
    var low = [127u8]
    var high = [128u8]
    println(f"{empty.less(empty)} {empty.less(prefix)} {prefix.less(empty)}")
    println(f"{prefix.less(longer)} {longer.less(prefix)} {longer.less(longer)}")
    println(f"{low.less(high)} {high.less(low)}")
}
""", b"false true false\ntrue false false\ntrue false\n"),
])

CASES.append(("byte-hash-structural", """interface ByteHash<T> {
    func T.get_hash(self) -> u64;
}
func hash_bytes<T:ByteHash>(value:T) -> u64 {
    return value.get_hash()
}
func main() {
    var first = [65u8, 0u8, 255u8]
    var second = [65u8, 0u8, 255u8]
    var empty:[u8] = []
    var other_empty:[u8] = []
    println(f"{hash_bytes<[u8]>(first) == second.get_hash()}")
    println(f"{empty.get_hash() == hash_bytes<[u8]>(other_empty)}")
    second[0] = 66u8
    first[0] = 66u8
    println(f"{first.get_hash() == second.get_hash()}")
}
""", b"true\ntrue\ntrue\n"))

# These are ordinary shipped declarations, not compiler-recognized names.
CASES.extend([
    ("standard-capabilities-integer", r"""
func calculate<T: std.Numeric>(value:T) -> T {
    let one = T.one()
    let zero = T.zero()
    let sum = value.add(one)
    let product = sum.mul(one)
    return product.add(zero)
}
func ordered<T: std.Comparable>(left:T, right:T) -> bool {
    return left.less(right) && !left.equals(right)
}
func consistent<T: std.Hashable>(left:T, right:T) -> bool {
    return left.equals(right) && left.get_hash() == right.get_hash()
}
func main() {
    let result = calculate(6)
    println(f"{result} {ordered(6, result)} {consistent(result, 7)}")
}
""", b"7 true true\n"),
    ("standard-capabilities-bytes", r"""
func ordered<T: std.Comparable>(left:T, right:T) -> bool {
    return left.less(right) && !left.equals(right)
}
func consistent<T: std.Hashable>(left:T, right:T) -> bool {
    return left.equals(right) && left.get_hash() == right.get_hash()
}
func main() {
    var first = "a\0"
    var same = "a\0"
    var later = "b"
    println(f"{ordered(first, later)} {consistent(first, same)}")
}
""", b"true true\n"),
    ("standard-capabilities-float", r"""
func calculate<T: std.Numeric>(value:T) -> T {
    let one = T.one()
    let zero = T.zero()
    let sum = value.add(one)
    let product = sum.mul(one)
    return product.add(zero)
}
func equal<T: std.Equatable>(left:T, right:T) -> bool {
    return left.equals(right)
}
func main() {
    let result = calculate(6.0)
    println(f"{equal(result, 7.0)}")
}
""", b"true\n"),
])
NEGATIVE_CASES.extend([
    ("standard-hashable-requires-equality", r"""
class Key {
    func Key(self) {}
    func get_hash(self) -> u64 { return 7 }
}
func hash_value<T: std.Hashable>(value:T) -> u64 { return value.get_hash() }
func main() { let key = Key(); let result = hash_value(key) }
""", "LYC303"),
    ("standard-float-not-hashable", r"""
func hash_value<T: std.Hashable>(value:T) -> u64 { return value.get_hash() }
func main() { let result = hash_value(1.0) }
""", "LYC303"),
    ("standard-float-not-comparable", r"""
func less<T: std.Comparable>(left:T, right:T) -> bool { return left.less(right) }
func main() { let result = less(1.0, 2.0) }
""", "LYC303"),
])

# Receiver acquisition syntax is part of structural satisfaction, even when
# plain struct self and explicit ref self have identical canonical modes.
def receiver_contract_source(required, supplied, call):
    return f"""interface HasCode<T> {{ class T {{ func code({required}) -> u64; }} }}
struct Key {{ value:u64
func code({supplied}) -> u64 {{ return self.value }}
}}
func read<T>(value:T)->u64 where T:HasCode {{ return {call} }}
func main() {{ var key=Key {{ value:7 }}; println(f"{{read<Key>(key)}}") }}
"""

CASES.append(("capability-explicit-receiver-match",
    receiver_contract_source("self: ref T", "self: ref Key", "(ref value).code()"), b"7\n"))
NEGATIVE_CASES.extend([
    ("capability-implicit-requires-explicit-refusal",
     receiver_contract_source("self", "self: ref Key", "value.code()"), "LYC303"),
    ("capability-explicit-requires-implicit-refusal",
     receiver_contract_source("self: ref T", "self", "(ref value).code()"), "LYC303"),
])

if __name__ == "__main__":
    raise SystemExit(main(CASES, NEGATIVE_CASES, "Chapter 31 static capabilities"))
