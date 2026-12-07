# Lyric coding sheet for LLM collaborators

Read this when starting or resuming substantial Lyric implementation. This is a coding aid, not a replacement specification and not evidence that every planned language feature exists. Prefer explicit, readable operations over clever expressions; preserve evaluation order and ownership deliberately.

> Chapter 27 contract update: safe `assert(condition)` evaluates once and fails on
> false; unsafe assertions return unit without evaluating the condition. Both
> modes still statically check the expression. Do not put required effects in an
> assertion condition. This supersedes the assertion policy of this Chapter 23
> baseline; other newer language contracts are taught in their later chapters.

## Baseline and authority

Sources read in full for this edition: [PEG grammar](../lyric-grammar.peg), all 246 lines; [language specification](../lyric-language-spec.md), all 3,067 lines. Concrete APIs were checked against the current driver and `stdlib/*.ly`. This sheet targets the Chapter 23 **reference** compiler atop accepted Chapter 22, not a completed language. Chapter 23 has since completed setup-assisted independent reconstruction and human acceptance; the frozen verification baseline below is unchanged.

Frozen experimental Release `Lyric.dll` SHA-256:
`34531f759baa93a4118138ba5c8c7619f19b48045057a036b55de50a81eb3095`.

Chapter 23 adds static constants and float-bit extraction. Its reference checks and reviews passed; independent reconstruction and human acceptance were pending during the original sheet verification and are now complete. That frozen compiler did not support float formatting. Chapter 28 subsequently implemented it; use the current formatting section below. Frozen checks do not certify newer compiler changes.

When sources disagree: use the PEG for parsing choices, the specification for intended semantics, and implementation evidence for what this baseline can execute. Report discrepancies; do not silently redefine the language to match a bug. Some spec examples are historical or future-facing. Recognizing syntax does not establish semantic or runtime support.

## 1. Mandatory code-generation rules

1. Use `.ly`, `func`, `let` / `var`, braces, explicit non-unit `return`, and ordinary newline or semicolon statement separators. No `let mut`, `void`, `nil`, `new`, or C-style `for`.
2. Types: `bool`, `u8/u16/u32/u64`, `i8/i16/i32/i64`, `f32/f64`, `unit`, arrays `[T]`, tuples, nominal structs/enums/classes. `string` means `[u8]`. There is no builtin `float`, `int`, `size_t`, `u128`, or `any`.
3. No name shadowing, including parameters, pattern bindings, and visible builtin/library names. Use distinct names for transformed values and match payloads.
4. Ordinary arrays and structs are values. Array copies are recursively independent; class handles inside them still reference the same objects. Ordinary parameters are immutable values, not implicit borrows.
5. Use `const ref T` for read-only access without a boundary copy; `ref T` for writable access. Acquire explicitly at calls. Local aliases are fixed `let` bindings, never rebindable `var` references.
6. For repeated table access use `let cell = const ref table[index]`, then read `cell`. An ordinary indexed value expression can snapshot/copy an array receiver before evaluating its index. Do not assume C-like zero-copy indexing.
7. References require stable storage through their last possible use, including helpers, aliases, loop backedges, and cleanup. Growth/replacement/destruction can invalidate interior storage. Reacquiring the same index does not revive an old borrow.
8. Arithmetic is checked by default. Use `!+`, `!-`, `!*`, `!-x`, and `!as` only where modular mathematics is intended. Never rely on C overflow or implicit mixed signedness conversions.
9. `print` / `println` take ONE byte string and return unit. Use `println(f"count={count}")`, not `println(count)`. `assert(condition)` takes ONE bool; use it instead of an imagined `assert_eq` or message overload.
10. Handle `Status` / `Result<T>` by use, return, match, `?`, or explicit `let _ = ...`. `?` requires an enclosing `Status` / `Result<U>` function. `main` returns unit, so handle its result explicitly.
11. Constants have explicit types and literal-only recursive initializers. No calls, arithmetic, indexing, or implicit struct defaults in a constant initializer.
12. Do not generate slices, closures or concurrency APIs merely because the specification describes them. Generic classes/structs, HashIndex, Dict and Sym now have implemented APIs described below. See the support boundary below.

## 2. Files, packages, visibility, and declarations

```lyric
package numerical.helpers
import "common"

pub func twice(input: u64) -> u64 {
    return input * 2
}
```

- A module is a directory; a package is the file-wide logical name/privacy identity. Omitted package means `main`. Dotted packages do not grant nested-package privileges.
- Directory input loads immediate `.ly` files, not recursively discovered subdirectories. A file input loads that file plus explicit imports, not adjacent scratch files.
- Quoted imports are relative to the selected program root, NOT to the importing file or process working directory. For file input, its parent is the import root.
- Imports are file-local and nontransitive for access. A declaration must be in the file's own module or a direct import. Cross-package access also requires `pub` and qualification.
- `alias numerical.helpers as numbers` is a file-local spelling alias, not an import or access grant. No re-exports.
- Public canonical `std` exports such as `Status` and `Result` are automatically visible. `std.io` operations remain qualified. Application code cannot impersonate the `std` package family.
- Declaration order is not call order: forward declarations/references are supported where the contract permits them. Loading a module does not execute initialization code.
- Shared declarations and separately supplied function bodies use the SAME identity. Every ordinary bodyless callable needs exactly one matching body, even if unused. Parameter names/order/types/ref modes and receiver role must match. A bodyless declaration is not an FFI escape.

```lyric
// Shared declaration, same package as its implementation:
func calculate(input: u64) -> u64;

// In a separate, loaded implementation file:
func calculate(input: u64) -> u64 {
    return input + 1
}
```

Do not put both these snippets alongside a second direct definition. A trailing `;` means declaration, while `{}` means an implemented empty body. Callers need the declaration module; some import/input path must load the implementation too.

For architecture: Common owns shared vocabulary/state/contracts; functional modules import Common, not each other's internals; the application composes them. Directories alone do not mechanically enforce that convention.

## 3. Lexical and parsing facts

- UTF-8 source, Unicode 16 XID identifiers, already NFC, exact case-sensitive matching. Standalone `_` discards or matches anything; it is not a usable variable.
- Only `//` comments. Do not emit `/* ... */`, even though a few prose examples use it schematically.
- Newline terminates a statement except inside parentheses/square brackets/interpolation expression context. Nearest unmatched delimiter wins: nested `{ ... }` restores statement newlines. An operator at end of line does not continue an expression. Parenthesize long expressions. No backslash continuation in Lyric.
- Keep the opening function/body brace on the declaration/header logical line. `else` may follow a newline, not a separating semicolon.
- Ordinary lists accept trailing commas; generic angle lists do not. Separate a closing generic `>` from `=`; `>=` is not split. Nested `>>` can close two type arguments; elsewhere it is a shift.
- Ordered PEG alternatives are final after syntactic success. `a<b>(c)` parses as generic application; a later type error does not retry as comparisons. Parenthesize intended comparisons.
- Direct record/dictionary literals are excluded in unparenthesized control headers. Use `match (Pair { left: 1, right: 2 }) { ... }`.
- Decimal integers only, optional single underscores BETWEEN digits and fixed-width suffixes: `1_000u64`, `255u8`, `-128i8`. No `0x`, `0b`, exponent notation, adjacent suffix separators, or C suffixes.
- Floats: `1.5`, `1.5f32`, `123f64`; not `1.`, `.5`, or `1e6`. Unsuffixed float defaults to f64. Signs are operators, not part of the numeric token.
- Bytes: `'a'`, `'\n'`, `'\xFF'` have type u8; not general Unicode characters.
- Escapes: `\n \r \t \\ \' \" \0 \xHH`; ordinary strings/f-string text also accept `\u{HEX}` for a Unicode scalar. Escaped bytes may form invalid UTF-8, which is valid byte-string data.
- Triple strings are raw, not interpolated; trim leading/trailing ASCII whitespace, not internal indentation. Backticks intern raw bytes through the same `std.sym` operation as `sym(text)`. They do not normalize names or look up variables.
- Literal invisible/bidi control characters and BOM are rejected even in comments/raw strings. LF and CRLF allowed; lone CR rejected. Use visible escapes for such string data.

Precedence, lowest first:

```
||
&&
== !=
< <= > >=
|
^
&
<< >>
+ - !+ !-
* / % !*
prefix - !- ! ref const ref
postfix call/member/index/as/!as/is/!/ ?
```

Use parentheses when intent is not obvious. Comparisons do not chain like Python. `a & 1 == 0` means `(a & 1) == 0`. No unary bitwise `~` in this baseline; XOR with an explicitly typed all-ones mask when needed.

Cast parsing traps: `x as u32 | y` is `(x as u32) | y`; union target needs grouping. `(x as T).member` separates a cast from a qualified type name. `x as T?` names an optional target, not propagation; `(x as T)?` applies propagation if the resulting type supports it.

## 4. Bindings, values, aggregates

```lyric
let fixed: u64 = 7
var changing = 2
changing += 1
let pending: i32
pending = 9
let nothing: unit = ()
let (first, second) = (1, 2)
let (_, retained) = (3, 4)
```

Uninitialized locals require definite assignment before use. `let` can be initialized once, not repeatedly assigned. It freezes array/value storage, not separately referenced class objects. Parameters behave like `let`.

`work()` passes no arguments; `work(())` passes one unit argument. A one-element tuple is `(value,)` with type `(T,)`; `(value)` is grouping. Tuple fields are `.0`, `.1`, not brackets. Out-of-range selectors fail at compile time. Destructuring introduces NEW bindings; it is not destructuring assignment.

Structs are nominal, inline values with named fields:

```lyric
struct DecimalParts {
    significand: u64
    exponent: i32
}

func make_parts() -> DecimalParts {
    return DecimalParts { significand: 125, exponent: -2 }
}
```

- Distinct declarations are distinct types even with identical fields. `type Bytes = [u8]` is a transparent alias, not a nominal wrapper.
- Supply every field unless it declares a default. No positional `Struct(...)` or `Struct { 1, 2 }`.
- Evaluate supplied field expressions in written order, then omitted defaults in declaration order. Defaults run once per construction and only if omitted; they cannot read `self` or sibling fields.
- Ordinary reads copy structs recursively, including owned arrays. Class-handle fields copy handles.
- Inline recursive containment is rejected; array indirection permits finite recursive types such as `struct Tree { children: [Tree] }`.
- Local structs containing writable reference fields are a limited nonescaping facility. They cannot be returned or stored in arrays/globals/object fields. Wrapping one does not hide the escape. `const ref` fields remain unsupported.

### Struct methods

```lyric
struct Counter {
    amount: u64
    func read(self) -> u64 { return self.amount }
    func increment(self) { self.amount = self.amount + 1 }
    func zero() -> Counter { return Counter { amount: 0 } }
}
```

Plain `self` borrows mutable struct storage: `counter.increment()` changes the caller. Use an explicit copied local for independence. Explicit `self: ref Counter` and `self: const ref Counter` retain explicit `(ref counter)` and `(const ref counter)` call syntax. Static methods omit `self` and use `Counter.zero()`, without a `static` keyword. Separate bodies must match the declared receiver form.

## 5. Arrays, strings, and efficient reads

```lyric
var values: [u64] = []
values.reserve(32)
values.push(7)
values.resize(4)
values.truncate(1)
let count: u64 = len(values)
let reserved: u64 = capacity(values)
values.resize(0)
```

Current canonical operations: free `len(array)`, `capacity(array)`; writable receiver methods `reserve`, `push`, `resize`, `truncate`. No implicit receiver borrow expression is needed for these compiler-recognized array methods. Do not infer `pop`, `sort`, `reverse`, `append`, `slice`, `array.len()`, or a `length` property from the future API inventory.

- Length and capacity are u64; index must be an integer and is bounds-checked against initialized LENGTH, not capacity. Signed negative indices fail; no Python indexing convention.
- `reserve(n)` preserves length, ensures at least n capacity, never shrinks.
- `push(value)` appends a supplied value. `resize(n)` exposes typed defaults or releases removed elements. `truncate(n)` only shrinks and retains capacity, including at zero.
- `resize(0)` also releases reserved backing and leaves both length/capacity zero. It differs from `truncate(0)`.
- New live elements receive inert defaults, not stale former bytes. Scalars zero/false, floats positive zero, arrays empty, nullable class handles null; structs/tuples recursive; enum ordinal-zero variant if its payload is defaultable. No field-default expressions execute during inert growth.
- Nonnullable class handles, borrows, and anonymous unions have no default. Reserving space or pushing valid elements remains possible without default growth.
- Value copies preserve elements/length, not spare capacity: copied array capacity initially equals length, recursively.
- `string` is `[u8]`: mutable copies can change bytes; NUL and non-UTF-8 data are ordinary contents. Length is bytes, not characters. No implicit null terminator.

### Byte equality in this baseline

General array/string `==` is not implemented. For a known literal, match bytes directly:

```lyric
match text {
    "expected" => {}
    _ => { assert(false) }
}
```

For two dynamic byte arrays, compare lengths and borrowed scalar elements. This includes NUL and non-UTF-8 bytes without a C-string convention:

```lyric
func bytes_equal(left_bytes: const ref [u8], right_bytes: const ref [u8]) -> bool {
    if len(left_bytes) != len(right_bytes) {
        return false
    }
    var offset: u64 = 0
    while offset < len(left_bytes) {
        let left_byte = const ref left_bytes[offset]
        let right_byte = const ref right_bytes[offset]
        if left_byte != right_byte {
            return false
        }
        offset += 1
    }
    return true
}
```

Call with `bytes_equal(ref left, ref right)`. Materialize computed values in locals before borrowing them. This helper is ordinary application code, not an installed standard function.

### Borrow instead of accidentally copying a table

```lyric
func lookup(words: const ref [u64], index: u64) -> u64 {
    let cell = const ref words[index]
    return cell
}
```

The returned u64 is a value. The element alias neither allocates nor escapes. For nested tables, borrow rows/elements explicitly as needed:

```lyric
let row = const ref matrix[row_index]
let cell = const ref row[column_index]
let scalar = cell
```

Do not globally replace value reads with borrowing: a receiver snapshot before an effectful index can be observable. `let copy = words` copies the array even when `words` is a reference. `len(words)` and `capacity(words)` observe the selected descriptor without a whole-array copy. Use generated C or allocation instrumentation when making performance claims.

Indexed assignments select the real destination before evaluating the RHS. For an indexed read-modify-write, use an explicit element alias rather than relying on unsupported compound indexed assignment:

```lyric
let slot = ref values[index]
slot += 1
```

### Array loops

```lyric
for element in values {
    // element is an immutable copied value
}
for ref element in values {
    element += 1
}
```

Select the iterable once over its INITIAL length, without whole-array copying. Later in-place changes affect later visited slots. Computed iterables stay owned through the loop. Writable loops require writable storage. The current increment uses a single-name binding; indexed/destructuring loop forms are not a reliable current recipe. `for const ref` is not syntax. To inspect immutable array-valued elements without copying them, use an index loop with `const ref` element aliases.

Growth/replacement/shrink/destruction that invalidates subsequent traversal is rejected, including across backedges. Mutation followed by immediate exit may be valid when no use remains. No implicit live-length or deletion-tolerant iteration.

## 6. Reference recipes and lifetime rules

```lyric
func inspect(input: const ref [u8]) { assert(len(input) > 0) }
func change(input: ref [u8]) { input[0] = 'X' }

// Inside a function:
let text = "abc"
inspect(ref text)
let view = const ref text
inspect(ref view)
var writable = text
change(ref writable)
```

At a call, explicit `ref storage` takes the permission required by the formal: `const ref T` permits immutable or mutable initialized storage; `ref T` needs writable storage. Explicit `const ref storage` is also accepted for a read-only formal. No ordinary value argument is implicitly borrowed.

For local aliases, `let alias = ref storage` asks for WRITE permission. Use `let alias = const ref storage` for read-only access, or a read-only annotation. An alias does not retain an owner or extend lifetime. Reference element type is exact: no `ref u8` to `ref u64` widening.

Reading an alias copies its referent's value. Assignment to a writable alias writes through; it never retargets. `ref alias` aliases the same storage, not a reference-to-reference. No rebindable reference variables or escaping reference returns.

A read-only alias is not exclusivity, a snapshot, or deep immutability. Other legal aliases may mutate stable contents; separate objects reached through handles are not frozen. It cannot write, resize, replace, acquire writable access, or forward to a writable formal.

Distinguish descriptor and backing: `ref array` can survive a backing resize if descriptor storage remains valid and no still-needed interior alias exists. `ref array[i]` cannot follow relocation. Nested aliases depend on every enclosing array/value/owner. Even spare capacity does not grant permission across a potentially invalidating operation unless the checker proves it.

Last use includes aliases, calls, captures if supported, generated temporaries, cleanup, joins, and loop backedges—not just the last textual occurrence in one branch. Multiple aliases are allowed; this is not Rust's exclusive-borrow rule. Returning an ordinary copied scalar/array is different from returning a borrow.

## 7. Globals and static constant tables

Mutable globals:

```lyric
var calls: u64
```

No `= initializer`, no module `let`. Globals start in inert defaults. Explicit application code chooses initialization order; imports do not execute it. Ordinary replacements clean up former values, but process exit performs no automatic global release/finalizer sweep.

Static constants (Chapter 23 reference):

```lyric
const sign_mask: u32 = 2_147_483_648u32
const powers: [u64] = [1u64, 10u64, 100u64]
const rows: [[u64]] = [[1u64, 2u64], [3u64, 4u64]]
const negative_zero: f64 = -0.0f64
```

- Mandatory type and initializer; optional `pub`. Ordinary module/package visibility applies, including qualified imports.
- Eligible: bool, fixed-width integers, f32/f64, bytes, recursive arrays/tuples/plain structs. No class handles, native pointers, embedded references, enums/other unsupported kinds.
- Initializers: literals, direct unary minus on a numeric literal, grouping, recursive aggregate literals, other declared constants. Forward references allowed; dependency cycles rejected.
- NOT a compile-time interpreter: no arithmetic such as `1u64 << 63`, no casts, calls, indexing, constructors, or loops. Write the exact typed literal/table value or refer to another constant. A negative literal is allowed; negating a constant name is not the literal-only rule.
- All struct fields explicit, even when defaults exist. Finite recursive types through arrays are allowed; recursive type eligibility and cyclic initializer dependencies are different questions.
- Backing is static and recursively immutable, with no runtime initialization/allocation/refcount/shutdown work. `const ref` access borrows it. Value reads make ordinary independent owned copies and their cleanup must not free static backing.
- Static array descriptors are NOT C inline arrays or an expanded foreign ABI guarantee.

## 8. Exact integer programming

### Choose widths before operations

Unsuffixed integer literals default to i32 unless an expected type or typed neighbor supplies a representable context. A suffix fixes the type. Context does not widen an already typed operation retroactively.

Implicit integer conversion requires destination range to contain the source TYPE'S entire range: u8 to u64 and u32 to i64 work; i32 to u32 does not. Binary arithmetic/bitwise operations use one existing operand type if it contains the other's range; otherwise reject. No invented third type. `i32 + u32` needs explicit conversion even when both would fit i64.

```lyric
let wide_product = (left as u64) * (right as u64)
let low_word = wide_product !as u32
let checked_word = wide_product as u32
```

Ordinary `as` checks representability in safe mode; `!as` computes modulo destination width in every mode. Widening a negative value with `!as` uses mathematical modulo, not zero-extension of its old bit pattern. Neither makes a native pointer or performs float reinterpretation.

### Arithmetic

- Ordinary `+ - *` and unary `-`: checked signed/unsigned overflow; known invalid constants diagnosed at compile time, dynamic failure is fatal.
- Modular `!+ !- !*`, prefix `!-`, compound `!+= !-= !*=`: exactly modulo `2^N` in every mode.
- Ordinary compound assignments: `+= -= *= /=`. No `%=` or bitwise/shift compounds in the PEG. Use explicit assignment or a fixed alias. Direct field/index compound assignment is not supported by this baseline; use `self.amount = self.amount + 1` or a named storage alias.
- Divide truncates toward zero; remainder has dividend sign. `-7 / 3 == -2`; `-7 % 3 == -1`.
- Zero divisor fails. Signed minimum / -1 overflows; signed minimum % -1 is zero.
- Do not negate signed minimum to obtain its magnitude. For negative i64, `(-(value + 1)) as u64 + 1` computes magnitude without signed overflow.

### Bits and comparisons

- `& | ^` use arithmetic's whole-range type selection, then operate on fixed-width bits.
- `<<` discards high bits; it is NOT checked multiplication. Signed or unsigned result keeps the left operand's width.
- Unsigned `>>` fills zero; signed `>>` sign-extends. Thus `-7 >> 1 == -4`, unlike division by two.
- Shift count can be another integer width, but safe mode requires `0 <= count < left_width`. A shift by the full width is invalid; zero-count special paths must not accidentally construct one.
- Integer comparisons across ALL widths/signedness compare mathematical values. Negative signed values are less than every unsigned value. No C promotion surprise and no cast needed merely for comparison.
- No implicit element-wise array conversion or writable-reference conversion follows from scalar widening.

Porting rule: write down each helper's bounds, intermediate widths, and exact mathematical result before translating C. Use Python integers as an independent oracle. Use wrapping only where the source algorithm deliberately uses low bits; checked arithmetic is useful for exposing unproved assumptions.

## 9. Floating-point programming

f32/binary32 and f64/binary64 arithmetic support NaN, infinities, signed zero, and subnormals. Floating overflow is IEEE infinity, not integer overflow failure. NaN equals nothing, including itself; ordered comparisons with NaN are false. `-0.0 == 0.0`.

- Unsuffixed float literal defaults f64; suffix f32 requests direct original-width parsing, not an f64 intermediate narrowed later. Decimal literal overflow is rejected; use runtime arithmetic if testing infinity/NaN behavior.
- f32 implicitly widens to f64. Mixed f32/f64 operations use f64.
- No implicit integer/float conversion for arithmetic OR comparison. Use `as` explicitly.
- Integer-to-float and f64-to-f32 conversions round and may lose precision; f64 narrowing may overflow to infinity.
- Safe float-to-integer truncates FIRST, then checks finite/representable result. `(-0.75f64) as u8` is zero. NaN, infinity, and out-of-range truncated values fail.
- No floating `!as`, wrapping arithmetic, remainder, shifts, or bitwise operators.

Chapter 23 representation extraction:

```lyric
let binary32: u32 = f32_bits(1.0f32)
let binary64: u64 = f64_bits(-0.0f64)
```

These evaluate once and return the selected parameter width's IEEE encoding, not numeric conversion. `f64_bits(some_f32)` first widens to f64; use f32_bits for original binary32 bits. No reverse bit constructor/general reinterpret API. NaN payload survival across earlier operations is not guaranteed.

Do not assume cross-target bit-identical floating evaluation: ordinary C contraction is initially permitted. No implicit fast-math/finite-only configuration is allowed to discard the language's IEEE values. There is no current fma API or exponent source-literal syntax. Float formatting remains rejected; use bit extraction for diagnostic comparisons, not `to_string(float)`.

Chapter 27 full-width unsigned multiplication:

```lyric
let (low, high) = mul_wide_u64(18446744073709551615u64, 2u64)
// low = 18446744073709551614, high = 1
```

Both inputs are `u64`; tuple order is low then high. The exact product is
`low + high * 2^64`. All inputs are valid, with no overflow failure or allocation.
Arguments evaluate once, left to right. Safe/unsafe and optimization settings do
not change the result. Ordinary multiplication is unchanged; no `u128` type is
introduced.

## 10. Functions, generics, and flow

```lyric
func identity<T>(input: T) -> T {
    return input
}

func choose(enabled: bool) -> i32 {
    let selected = if enabled { 1 } else { 2 }
    return selected
}
```

Top-level generic functions and generic enums are supported. Inference matches canonical type structure, not arbitrary conversions; repeated T occurrences must agree. Explicit `<...>` arguments are authoritative. Uninferred variables fail, not default to i32. Generic classes/structs and separately defined generic methods are not current port prerequisites; do not assume them supported.

Conditions require bool. No integer truthiness, C ternary, `if let`, `let-else`, `switch`, or implicit final expression return from an ordinary non-unit function. `if`/`match` value blocks use their final expression; a trailing newline preserves it, an explicit semicolon discards it. Branches transferring control need not produce a value.

`while condition { ... }`, `break`, `continue`, and explicit `return` are ordinary structured flow. Assignment is a statement, not a value expression. Long headers needing a record literal must parenthesize it.

### Enums and matching

```lyric
enum Choice {
    Number(value: i32)
    Missing
}

func extract(choice: Choice) -> i32 {
    return match choice {
        Number(number) => { number }
        Missing => { 0 }
    }
}
```

Payload-free variants accept `Choice.Missing` or `Choice.Missing()`. Payload variants require arguments. Unqualified value construction first uses lexical lookup, then a known expected enum, otherwise a unique accessible variant declaration; no retry by payload types after choosing a name. Prefer qualification when ambiguous.

Patterns use the subject's enum type: a bare matching variant name selects that variant, otherwise a fresh immutable whole-value binding. Existing variables are not implicit constant-comparison patterns; use guards. Typed union patterns are `number: i32 => { ... }`, not declarations that implicitly unwrap unions.

Matches are exhaustive even as statements. A guarded arm alone does not cover an alternative. `_ => {}` explicitly ignores the rest. Payloads are copied, not borrowed or consumed; the original subject survives. Alternatives sharing one arm must bind exactly the same names and canonical types. `value is Choice.Number` tests only the tag. General enum `==` is not implemented: for a payload-free status code use `(const ref problem).code() is StatusCode.InvalidArgument`. Compare payloads explicitly after matching when needed.

Current optional support is nullable class handles. Do not infer `i32?` or optional structs from the general design. Test `x == null`, then explicitly unwrap `x!`; comparison does not automatically narrow it. Class-handle equality compares same-nominal-class identity, not fields.

### Type queries and selection

`typeof(expression)` supplies a checked type without executing the operand; it can inspect uninitialized storage without initializing it. No destination hint is supplied to infer its operand type. Cyclic signature dependencies fail.

`matchtype<U> expression { i32 => { ... }; [U] => { ... }; _ => { ... } }` chooses by static type; the subject is unevaluated. Patterns are validated, bodies parse, but only the chosen body is semantically checked/lowered for a specialization. Pattern variables must be declared and do not escape arms. Unknown names are not implicit type variables.

### Generators

```lyric
func ascending(start: u64, limit: u64) -> gen u64 {
    var cursor = start
    while cursor < limit {
        yield cursor
        cursor += 1
    }
}
```

Consume directly with `for item in ascending(0, 4)`. Exactly ONE syntactic yield per generator, potentially executed many times. Arguments evaluated once. The compiler expands the loop: no resumable iterator object/frame/callback. Consumer `continue` resumes after yield; `break` ends generation; consumer `return` returns from its enclosing function. Cleanup follows each exit. Recursive generator expansion is rejected. No `safe` modifier or permission to delete traversal objects.

## 11. Status, Result, and failures

Actual installed API:

```lyric
Status.ok()
Status.error(StatusCode.InvalidArgument, "bad input")
(const ref problem).is_ok()
(const ref problem).code()
(const ref problem).message()
```

These names, not historical free `invalid_argument`/`status_error` helpers, are the baseline. Status is an ordinary struct containing private counted immutable error details; success has none. Message reads return independent bytes. Result<T> has `Ok(value: T)` and `Err(error: Status)`.

```lyric
func require_nonzero(input: u64) -> Result<u64> {
    if input == 0 {
        return Status.error(StatusCode.InvalidArgument, "zero")
    }
    return input
}

func perform() -> Status {
    let accepted = require_nonzero(7)?
    assert(accepted == 7)
}

func main() {
    let outcome = perform()
    assert((const ref outcome).is_ok())
}
```

Expected-type unique-variant wrapping makes the two returns select Err/Ok. Explicit `Result<u64>.Ok(...)` and `.Err(...)` are available. `Result<Status>` needs explicit alternatives when wrapping is ambiguous.

`?` evaluates once: Status success yields unit; Result success yields T; failure propagates the SAME non-OK status with normal cleanup. The enclosing function must return Status or Result<U>; U need not equal T. Status and Result<unit> allow bare return/success fallthrough. Other non-unit returns do not.

`Err(Status.ok())` is invalid: statically rejected when known, otherwise fatal checked failure. Explicit `Ok(Status.ok())` is legal successful data. Silently discarded fallible values and never-used fallible locals are rejected; `let _ = operation()` acknowledges intentional discard, not success.

Closed StatusCode set: Ok, Cancelled, Unknown, InvalidArgument, OutOfRange, NotFound, AlreadyExists, PermissionDenied, Unauthenticated, ResourceExhausted, DeadlineExceeded, FailedPrecondition, Aborted, Unavailable, Unimplemented, Internal, DataLoss. Recover by code and operation contract, never parse diagnostic messages. Codes do not prove no side effects or safe retry.

Fatal assertion/bounds/overflow/invalid-payload failures terminate nonzero with a located diagnostic and best-effort trace. No exception handling/unwind/finalizer guarantee. Allocation failure is fatal, not a hidden Result. Test fatal paths in separate processes; don't accept an unrelated crash as intended rejection.

## 12. Formatting and output: current subset

```lyric
let text = f"name={name:<12} count={count:06d} hex={bits:08X}"
println(text)
let braces = f"{{{count}}}"
```

Supports bytes, bool, all fixed-width integers. `to_string(value)` uses the same defaults and returns owned bytes. No automatic user-type method dispatch; use `f"{describe(object)}"` where describe returns bytes, optionally `describe(object)?` in a fallible function.

Fields evaluate once left-to-right and ALL are captured before outer conversion/assembly. Byte fields capture independent values before later effects. Earlier `?` failure skips later fields and normal cleanup runs. No automatic output or transaction; writing is a separate action.

Option order: `[<|>][+|space][0][width][.precision][presentation]`. At least one component after colon; no whitespace trimming. Width fits u32, >=1, no leading zeros; zero-padding is its own preceding flag and requires width.

- Bytes: alignment/width and optional `s`; no truncation/precision/sign/zero fill.
- Bool: alignment/width only, lowercase true/false.
- Integers: `d x X o b`, alignment/width/sign/zero fill; no precision. No radix prefix. Negatives render minus + magnitude, including minima.
- Default text/bool left-align; numbers right-align. Width counts BYTES including sign. Zero fill goes after sign. Explicit alignment plus zero fill is rejected.
- No dynamic width, custom fill, centering, `!r`, locale, grouping, runtime format-pattern API, variadics, or float conversion yet.
- `:06d` is valid; `:>06d`, `:`, integer `:.2f`, bool `:d` are invalid.

`print` writes exact bytes; `println` adds LF. Both return unit and fatal-error on failed output. No implicit conversion of integers. The wider stderr/writer convenience inventory must be checked before use; prefer the concrete std.io API for recoverable I/O.

## 13. Classes and relationships: do not confuse lifetimes

`class C` has identity and explicit/cascading destruction. `value class C` has counted shared identity, can be mutable, and is NOT a deep-copy value like a struct. Dropping the last counted owner permits cleanup; ordinary code cannot force `destroy()` on a counted object. Cycles can leak; there is no collector.

`create_only class C` has permanent uncounted identity until process exit. No explicit/cascade destruction, finalizers, generated teardown or shutdown sweep. Stored handles to permanent targets are allowed, but fields inside them still obey ordinary safety rules and counted fields still count. Arrays and SoA backing can relocate: interior borrows retain existing invalidation rules. Policy is mutually exclusive with `value`; this is not immutability, concurrency support or resource cleanup.

```lyric
value class Box {
    payload: u64
    func Box(self, input: u64) { self.payload = input }
}
```

Construct with `Box(7)`, not `new Box`. A separate constructor body is `func Box.Box(self, input: u64) ...`. Constructors initialize required state before success; no partially initialized object may escape. Fallible constructor syntax in the design is not implemented in this baseline; use a fallible factory that constructs only after prerequisites succeed.

Ordinary persistent object links need maintained relations, not unchecked fields hidden inside counted wrappers/arrays. Declaring classes in multiple same-package modules contributes to one identity/layout; headers must agree on ordinary, counted or create-only policy, and duplicate/conflicting fields fail. No class inheritance or `partial class` syntax.

A final hook is `final func cleanup(self) { ... }`, unit-only, one per class, invoked only by generated destruction. No direct call or `?` propagation. Fallible timely resource cleanup belongs in an ordinary explicit close method. A C final hook cannot call code that may transitively destroy ANY C instance, including through counted release.

Destruction order: final if construction completed; detach all parents; clean children; release remaining fields; reclaim storage. Parent teardown must not predetach a child before its final. Reacquire current memberships after cascades rather than retaining a potentially stale successor.

`owns` cascades only to ordinary destructible children, rejecting counted and create-only children. `refs` detaches ordinary or create-only children without counting; for counted children each membership owns one count. Both directions of each relationship must be maintained. Labels are compile-time scopes, not allocated adapters or first-class values.

Current custom relationship interfaces use participant blocks, `parent`/`child` roles, `add func` / `remove func` with leading `prepare { ... }`, and `partial owns destroy(self)` / `partial refs destroy(self)`. Current `impl` bindings are BODYLESS, e.g. `impl Link<Owner:children, Child:owner> owns`. No `{}` or mapping body. These trusted algorithms require the detailed Chapter 13 contract; do not improvise them from a short example. Standard ArrayList/DoublyLinked/HashedList library implementations are not supplied merely by naming them.

Class-wide destruction effects conservatively invalidate held references to that class, not just the instance you think was removed. Includes helpers, cascades, final hooks, and generated releases. After invalidation reacquire through surviving maintained state. Allocation may invalidate field borrows even in AoS, preserving one source acceptance rule across layouts.

## 14. Concrete file/directory I/O

Installed in `std.io`, no application copy of the adapters required for ordinary native compilation:

```
write_once(fd: i32, bytes: const ref [u8]) -> Result<u64>
open_file(path: const ref [u8]) -> Result<File>
create_file(path: const ref [u8]) -> Result<File>
File.read(self, bytes: ref [u8]) -> Result<u64>
File.write_once(self, bytes: const ref [u8]) -> Result<u64>
File.write_all(self, bytes: const ref [u8]) -> WriteProgress
File.close(self) -> Status
open_directory(path: const ref [u8]) -> Result<Directory>
Directory.next(self) -> Result<DirectoryStep>
Directory.close(self) -> Status
```

Use qualification: `std.io.create_file(ref path)`. File/Directory are counted shared owners; copying their handles does not duplicate the native resource. Explicit close handles operational errors and invalidates the owned native handle before closing; final cleanup is best effort and does not retry blind EINTR close.

`WriteProgress` exposes `written: u64` and `status: Status`. It is an ordinary struct: mandatory Status handling does not automatically apply to the wrapper. Always inspect status and preserve written count. `write_all` stops on error/zero progress; retrying the whole buffer can duplicate a prefix. No atomicity, durability, public resume offset, or implemented slice API is implied.

`read` writes into already-live buffer elements, returns actual count; zero on a nonempty request indicates EOF. An empty request is not EOF evidence. `create_file` is exclusive creation, not truncation/overwrite; POSIX mode 0600 subject to umask. Paths reject embedded NUL.

DirectoryStep distinguishes Entry from End. Entry has copied `name` bytes plus `is_directory` and `is_symlink`; name remains valid after the next read. Errors are distinct from EOF, dot entries skipped, classification does not follow the symlink. Traversal is unordered and not a filesystem snapshot/security sandbox. No hidden chdir. Recursive policy/depth limits belong to the caller.

## 15. Native C boundary, only when required

```lyric
extern "C" opaque NativeThing
extern "C" func native_count(input: u32) -> u64;
ffi func call_native(input: u32) -> u64 {
    return native_count(input)
}
```

`extern "C"` declares foreign code with no Lyric body; `ffi` marks the ACTUAL trusted implementation body. Neither package names nor a separately marked declaration confer permission on another body. Ordinary callers may call a checked wrapper; native calls/access require ffi.

Initial ABI: fixed-width integers, recursively eligible nonempty pointer-free plain integer structs, typed native pointers, synchronous byte buffers. Do not assume float ABI support merely because float execution works. Native names must be portable ASCII C identifiers, not C keywords, `_...`, `ly_...`, or `main`.

`ptr<T>` is nonowning. Opaque types have no values/layout/indexing. Supported integer/plain-struct pointees can be indexed only in ffi, with all native bounds/alignment/lifetime/null obligations trusted. No pointer arithmetic/general casts/retention/callbacks/threads/variadics. `ref p[i]` cannot manufacture a safe Lyric borrow. Copying/dropping a pointer does not own/free its resource.

Foreign `[u8]` lends read-only bytes for the call (a special foreign rule); `const ref [u8]` explicitly borrows read-only; `ref [u8]` writable. Each expands to pointer + u64 length in place, not a Lyric descriptor. The callee cannot retain/resize/free/reenter to invalidate storage. Empty buffers cannot be dereferenced. Ordinary Lyric array parameters STILL copy.

Adapters include generated `lyric_native.h`; do not independently duplicate layouts. Native build links compiler-adjacent stdlib adapters automatically, then explicitly supplied C sources/libraries. `--emit-c` is standalone output and does not link adapters for you.

## 16. Commands that actually exist

Set paths for your environment. Here `COMPILER` is an absolute DLL with its matching adjacent `stdlib` directory; `DOTNET` is an absolute compatible .NET runtime executable. Never copy the DLL alone and silently use a different library.

```sh
DOTNET=/absolute/path/to/dotnet
COMPILER=/absolute/path/to/compiler/Lyric.dll

# Check executable program or library without requiring main in the latter.
"$DOTNET" "$COMPILER" --check program.ly
"$DOTNET" "$COMPILER" --check-library module-directory

# Native compilation does NOT run the program. Input comes first here.
"$DOTNET" "$COMPILER" program.ly -o program
./program

# Emission modes put flags after the mode and before the source.
"$DOTNET" "$COMPILER" --emit-c --soa --debug program.ly > program.c
"$DOTNET" "$COMPILER" --emit-c-header program.ly > lyric_native.h
"$DOTNET" "$COMPILER" --inspect-ir program.ly > program.ir.json
"$DOTNET" "$COMPILER" --inspect-syntax program.ly > program.syntax.json
"$DOTNET" "$COMPILER" --inspect-tokens program.ly > program.tokens.json
"$DOTNET" "$COMPILER" --inspect-semantics program.ly > program.semantics.json
```

Native flags include `--soa`, `--debug`, `--unsafe`, `--c-source FILE`, `--c-library FILE`, `-I DIR`, `-L DIR`, `-l NAME`, `-o FILE`. Preserve supplied library ordering. `--emit-c-header` does not accept runtime-layout flags. Normal file default output removes the final suffix; directory input defaults to a.out. Do not guess historical `lyric compile`, `lyric test`, `lyric fmt`, `--syntax`, or `--lir-dump` as current commands.

Executable entry is nongeneric `func main()` with zero parameters and unit result. For recoverable work call a Status/Result-returning helper, then handle its result in main. There is no supported argv-bearing main signature.

Safe is default. `--unsafe` omits dynamic precondition guards, including numeric, bounds, nullable, reference-count overflow, and nondefaultable array-growth preconditions. Allocation-size overflow and nonzero allocation failure remain fatal checked stops even under unsafe execution. It also erases assertions and their condition evaluation. It preserves static typing, initialization and lifetime checks, ownership operations, and required program effects. Invalid nondefaultable growth remains invalid; unsafe merely trusts its precondition. Invalid unchecked inputs can invoke C undefined behavior. `--debug` adds runtime invariant diagnostics and can change handle representation; it is not an alternative to static safety. .NET Debug/Release build configuration is a separate axis from generated-runtime `--debug`.

## 17. Design-only and unsupported inventory

Do not emit these without a newly verified compiler/library contract:

- Slicing/range borrowing, fixed-window assignment, array concatenation, broad array utility methods. General array/string/enum equality operators and direct field/index compound assignment are also not implemented.
- Scalar/struct optionals; use explicit enums/Result where appropriate.
- Closures/function values, escaping callbacks, generator objects, multiple yield sites, recursive generator expansion, `safe` generators.
- General capability adapters/mapping machinery and nominal type-parameter constraints. Chapter 29 generic nominal types and the bounded Chapter 31 function-constraint slice are implemented; do not infer unrestricted interface mapping support.
- StringBuilder, parse_int/parse_float, general string utility inventory, automatic display hooks, variadics/default arguments. Dict and Sym are implemented; see their APIs below.
- Reverse float-bit construction, fma, exponent/base-prefixed literals, integer widths above 64. Chapter 28 floating-point formatting is implemented.
- Fallible constructors/mandatory parent lifetime facilities described in the design; no silent use of future contracts.
- Thread/spawn/channel/lock-region syntax, concurrency safety, field-heap compaction, compact selectable handle/count widths.
- General foreign imports, native function pointers/callbacks, native borrowing into checked Lyric refs.

Observed discrepancies in the source documents: historical generator integer println; historical assert_eq/message assertion examples; old free error factories; historical CLI forms; old empty/mapping impl examples; stale references to Chapter 23 doing float-formatting integration. This sheet does not silently amend those documents. Follow the explicit current rules and verified interfaces above, and raise a contract question where it matters.

## 18. Working checklist

Before writing a helper: identify parameter passing modes, result ownership, mutation/effects, numeric widths, and failure policy. For a numerical port write its mathematical contract and intermediate bounds first.

Before claiming a check: inspect exit code, diagnostic/output bytes, case names, and intended failure category. Compilation is not execution; a crash is not a valid rejection. Inspect generated C/IR or allocations for copy/performance claims. Keep benchmarks safe unless explicitly labeled otherwise.

When a guessed feature fails: check this sheet, the actual PEG/spec section, and the current API declarations. Do not weaken compiler semantics or tests to make a convenient C/Python/Rust idiom fit. Add a small working example and update the support boundary if behavior is newly established.

The companion [smoke program](examples/lyric-cheat-sheet-smoke.ly) is the executable subset used to check central recipes. Other snippets are explicitly contextual examples, not a claim that each was executed independently. Verification results are recorded in [the evidence note](lyric-cheat-sheet-evidence.md).

## Chapter 28 floating-point formatting

`to_string` and `f"{value}"` support f32/f64 without widening f32 first.
Omitted presentation and precision select shortest; precision alone selects `g`.
Explicit `f`, `e`, or `g` defaults to precision six; `g` precision zero is rejected.
Rounding is ties-to-even on the original binary value. Negative zero is preserved;
NaN is canonical `nan` (its stored sign is ignored), but explicit `+`/space options
still apply. Nonfinite values use space padding even when zero padding is requested.
The installed numerical API is `std.ryu`; use `alias std.ryu as ryu`, not a
directory import. The compiler automatically loads its standard-library dependency.

## Chapter 31 static capabilities

Function constraints support `func f<T: std.Equatable>(value:T)` and
`where T: std.Equatable`; annotations and comma-separated obligations accumulate.
Requirements inspect existing accessible signatures at specialization: they do
not inject members or introduce runtime dispatch. Single-participant contracts
may inherit requirements. Nominal type-parameter annotations, adapters,
relationship-role constraints, and independently generic requirements remain
outside this slice.

`std.Equatable` requires `equals`; `std.Comparable` adds `less`;
`std.Hashable` adds `get_hash` and inherits equality. `std.Numeric` requires
static `zero`/`one` and instance `add`/`mul`. Integers supply all four; Boolean
supplies equality/ordering/hashing; floats supply equality/numeric operations
with IEEE equality and no implicit ordering/hashing. Byte arrays supply exact
byte equality, unsigned lexicographic ordering, and hashing through borrowed
buffers. Hash collisions are legal. See [Chapter 31](../book/chapter-31.md) for
the construction and focused verification limits.


## Chapter 32 relationship construction updates

A relationship may mix role-bearing participants with ordinary type arguments,
for example `interface KeyedSlot<parent P, child C, K>`. Only the two role-bearing
class participants acquire endpoints and relationship-private access; ordinary
arguments still participate in canonical instantiation identity.

Generic `impl<T>` declarations are specialized when concrete nominal endpoints
are discovered. Every template variable must be inferable from either endpoint
independently. An endpoint pair requiring combination-search inference is rejected.
`impl<K: Hashable, V>` checks the inferred concrete capability before admitting
contributions. Trailing `where` on `impl` is not currently parsed.

For actual owning/reference relationships, contributed arrays start empty.
Ordinary value arrays retain ordinary copying, borrowing and destruction rules;
this does not grant managed participant-buffer permissions. Nullable object links
start detached/null; non-nullable ordinary class fields are not thereby initialized.
Ordinary class array fields still require constructor initialization. General
class/relationship declaration initializers have not been added.

Keep required effects outside assertions: call `try_insert` into a local result,
then assert that result. Unsafe compilation omits assertion-condition evaluation.
Unordered `std.relations.HashIndex` and `std.collections.Dict<K,V>` are implemented in Chapter 32. Ordered hashing/composition remains deferred. Dict owns entries, updates preserve entry identity, and removal destroys the entry; `get_key()` and `keys()` return independent key copies.


## Chapter 33: canonical symbols

`Sym` is a public create-only class in `std`; `sym(text)` interns exact bytes.
Backticks use the same operation: a name literal and `sym("name")` yield equal
handles. Use a named literal local when formatting the comparison result. Use `get_name()`
for an independent byte-array copy and `get_hash()` for its cached hash. `equals`
compares canonical identity and supports Hashable/Dict use. Empty is a real symbol,
not null; no normalization or UTF-8 restriction applies to runtime input. Raw
backtick backslashes are literal bytes. Constructor and stored bytes are private.
The lazy private table uses HashIndex refs membership; neither endpoint is counted
or destroyed at exit. Unused names remain allocated. Both literal and runtime
interning have managed-link effects and are forbidden inside relationship prepare.

Chapter 33 focused policy, symbol, PEG and representation evidence is recorded in
`book/notes/ch33-development.md`; this is not a new whole-sheet smoke-test receipt.
