# Lyric Cheat Sheet

A working reference for programmers fluent in other languages. Read it once before
coding; return for syntax and idioms. This is not a condensed language specification.
For uncommon cases, consult the [specification](../lyric-language-spec.md) and the
assigned chapter. This sheet covers the maintained bootstrap compiler, not every
form recognized by the PEG grammar or proposed in the specification. The one planned
exception is floating-point FFI, explicitly labeled below. During book execution,
implemented bootstrap features still arrive in the candidate at their assigned chapters.

## Write idiomatic Lyric

- **Build relationships, not cleanup code.** Express owning parents and nonowning
  connections with maintained relationships. Construct children with their owners;
  use the relationship operations to attach and detach both ends consistently.
- **Don't write a destructor for the object graph.** Generated teardown removes
  memberships and destroys owned children and fields. Do not repeat that work in
  `final`. Reserve `final` for genuine final actions such as closing an external
  resource; it runs before generated teardown.
- **Prefer ordinary objects and explicit ownership.** Use `value class` reference
  counting when shared lifetime is actually needed, not as the default. Ordinary
  ownership avoids unnecessary counting; counting also does not collect cycles.
- **Reach collaborators through real relationships.** Don't replace them with
  reconstructed IDs, global searches, or copied service references. Keep each
  mutable fact authoritative in one place.
- **Borrow by default; copy for independence.** Ordinary aggregate bindings and
  parameters borrow storage. `copy` requests independent recursive aggregate storage.
  A copied class handle still denotes the same object.
- **Never inspect a destroyed object.** A saved handle is not a liveness check.
  After cascading deletion, reread a surviving owner's live collection rather than
  following a saved successor. Prefer iteration that does not destroy its traversal
  state; use the chapter's deletion-safe worklist when mutation requires it.
- **Write direct, readable code.** Use the shared Common vocabulary and functional
  modules, not wrapper/service layers to reconnect duplicated state. Explain lifetime
  decisions where they are not obvious.

## Syntax at a glance

```lyric
package demo

struct Point {
    x: i32 = 0
    y: i32 = 0
}

func squared_length(p: Point) -> i32 {
    return p.x * p.x + p.y * p.y
}

func main() {
    var point = Point{x: 0, y: 0}
    point.x = 3
    point.y = 4
    assert(squared_length(point) == 25)
    println("ready")
}
```

- Newlines terminate statements; semicolons may separate them. Comments use `//`.
- Bindings: `let` fixes the binding; `var` permits reassignment. `const` declares a
  compile-time constant. A fixed binding does not make borrowed contents immutable.
- Types: `bool`, `u8/u16/u32/u64`, `i8/i16/i32/i64`, `usize`, `f32/f64`,
  `[T]`, tuples `(T, U)`, named structs/classes/enums, and `ref T` / `const ref T`.
- Use `[u8]` for strings/bytes; the tested bootstrap does not recognize `str`.
  `usize` is `u64`. Entry point: `func main()` returning unit.
- Conditions are `bool`; there is no integer truthiness. Function results use `->`.
- Add `pub` for public declarations.
- `if` can produce a value: `let sign = if negative { -1 } else { 1 }`.
- Prefer explicit types at ambiguous literal or API boundaries: `0u64`, `1.0f32`.
- Equality is `==`, assignment `=`, logical operators `!`, `&&`, `||`.
  Casts are `value as T` and wrapping integer casts `value !as T`.
- Integer overflow is checked in safe code; use `!+`, `!-`, `!*` for intentional
  wrapping arithmetic. `!as` is not a floating-point bit reinterpretation.
- `assert(condition)` takes one argument. `print` / `println` take bytes; use
  interpolation for other types. No standalone C-style block statements.

## Storage, borrowing, and copying

```lyric
var values: [i32] = [1, 2, 3]
let view = values                  // borrows the same aggregate storage
var saved = copy values            // independent aggregate storage
let first = ref values[0]          // writable alias to this slot
first = 9
let observed = const ref values[1] // read-only alias, not a snapshot
assert(observed == 2)
```

| Intent | Write |
| --- | --- |
| Use existing aggregate storage | `let view = source` |
| Make an independent aggregate | `var saved = copy source` |
| Alias a writable place | `let slot = ref source.field` |
| Observe through a read-only alias | `let slot = const ref source.field` |
| Pass an explicitly acquired reference | `f(ref place)` or `f(const ref place)` |

References are fixed-target aliases, not nullable pointers or rebindable handles.
Writing an alias writes its target. `const ref` restricts access through that alias;
it neither freezes other aliases nor saves a snapshot. Keep the selected storage
alive and stable through its last use. Resizing/replacing a backing array or destroying
its owner can invalidate interior references. Recreating an object at the same
address does not revive them.

Ordinary aggregate parameters borrow; they do not acquire cleanup ownership.
Explicit reference parameters require acquisition syntax at the call site. A fresh
aggregate argument remains caller-owned through the call and result capture.
Counted scalar holders retain their own references. Borrowing a container does not
make the container's stored elements nonowning.

Fresh aggregate results own storage. An eligible exact-type whole-local owner may
transfer on return or global replacement without a `move` keyword. Its old binding
becomes unavailable. Return `copy borrowed_value` when independent owning storage
is required from a borrowed parameter or projected field/element.

## Arrays and bytes

```lyric
var items: [i32] = []
items.reserve(16)
items.push(7)
items.resize(4)
items.truncate(1)
assert(len(items) == 1)
assert(capacity(items) >= 4)
```

- Use `len(items)` and `capacity(items)`, not `items.len()`.
- `resize` changes initialized length; `truncate` only shortens it.
  `resize(0)` releases storage; `truncate(0)` keeps capacity.
- An untyped empty array needs context. Use `[u8]` for byte buffers.
- Ordinary byte-string literals produce fresh owned mutable arrays.
  Named static constants have permanent read-only backing; borrow to read them,
  use `copy` to obtain mutable independent storage.
- Array/string `+` and general slice/window syntax are not available.
- Byte arrays have equality and lexicographic ordering. Do not infer general
  elementwise operators for every aggregate type.

```lyric
const LABEL: [u8] = "worker"
var editable = copy LABEL
editable[0] = 87u8
println(editable)
println(f"count={len(items)}")
```

Source text is UTF-8; runtime byte arrays may contain arbitrary bytes, including
zero. Indexing a string indexes bytes, not Unicode characters. Single-quoted
characters have `u8` type and must fit that range.

## Control flow and iteration

```lyric
var total = 0
for item in values {
    total += item
}
for ref item in values {
    item += 1
}
while total > 0 {
    total -= 1
    if total == 2 { break }
}
```

A plain array `for` copies each element into an immutable binding; `for ref` aliases
actual writable slots. There is no `for const ref`. Do not invalidate the iterable's
backing storage while traversal still needs it. Use manual indexing when each
iteration needs to reacquire storage after mutation.

Generators expand at compile time; they are not heap-allocated iterators:

```lyric
func up_to(limit: i32) -> gen i32 {
    var i = 0
    while i < limit {
        yield i
        i += 1
    }
}

for number in up_to(3) {
    println(f"{number}")
}
```

Generator arguments evaluate once, left to right. `break` exits the consumer loop;
`continue` advances the producer. A generator `return` ends the producer, whereas
`return` in the loop body returns from the caller.

## Structs, methods, and tuples

Structs are aggregates. Ordinary reads borrow them; `copy` makes independent storage.
A plain struct `self` is a mutable borrow, not a value receiver.

```lyric
struct Counter {
    amount: i32 = 0
    func increment(self) { self.amount = self.amount + 1 }
    func read(self: const ref Counter) -> i32 { return self.amount }
}

var counter = Counter{amount: 0}
counter.increment()
println(f"{(const ref counter).read()}")
```

Use the receiver's declared acquisition mode: `object.method()`,
`(ref object).method()`, or `(const ref object).method()`. Use a named explicit copy
when a method should act on an independent aggregate. For field/index updates,
prefer ordinary assignment; compound assignment is supported on writable local
bindings and named writable aliases, not arbitrary projected places.

Tuples use positional fields such as `pair.0`. Destructuring is deliberately copying,
not a shortcut for creating borrowed aliases. Match bindings likewise copy payloads.

## Classes and relationships

An ordinary class has explicit lifetime. An owning relationship gives its parent
responsibility for destroying children; `refs` maintains a nonowning connection.
A child may participate in several relationships without becoming several objects.

```lyric
alias std.relations as relations

class Group { func Group(self) {} }
class Item {
    func Item(self, group: Group) { group.items.append(self) }
}

relation relations.DoublyLinkedList<Group:items, Item:group> owns
```

Class construction requires an explicit constructor, even if empty. Initialize
class fields in that constructor; field initializer syntax is rejected by the tested
bootstrap. Construct with `Item(group)`. The constructor establishes membership; generated
teardown handles it. There is no handwritten destructor for `Group` or `Item`.
Choose `refs` instead when the list must only detach, not own, its items.

Available relationship families include `OneToOne`, `LinkedList`, `TailLinked`,
`DoublyLinkedList`, `ArrayList`, and `HashIndex`. See the
[library map](../stdlib/README.md) for imports and operations. `ArrayList` is dense
and may swap on removal; don't assume stable order or slot indices.

`relation` is a bodyless binding of participants and policy. It does not supply
method bodies or rename adapters. Separate method declarations and implementations
must agree on signatures **and parameter names**.

Use `value class` for counted shared lifetime only when needed; release its owning
holders rather than explicitly destroying it. Use `create_only class` for genuinely
permanent identities, not as a substitute for ordinary cleanup. Permanent does not
mean immutable, nor does it stabilize an object's resizable fields.

## Generics and core capabilities

```lyric
func identity<T>(value: T) -> T { return value }
let answer = identity<i32>(42)
```

Functions and classes support type parameters. Use explicit arguments such as
`Box<i32>` when inference is insufficient. `where T: Capability` selects supported
operations; `matchtype` selects a compile-time branch. Prefer a constraint to assuming
an arbitrary operator exists for every `T`.

`typeof(expression)` names its checked type without evaluating the expression.
For type-directed generic code, use `matchtype`, not a runtime type test:

```lyric
func category<T>(value: T) -> i32 {
    return matchtype T { i32 => 1; default => 0 }
}
```

Core capabilities are `Equatable.equals`, `Comparable.less`, `Hashable.get_hash`, and
`Numeric.zero/one/add/mul`. User types satisfy their required accessible signatures;
there is no runtime dispatch or method injection. Floats support equality and
numeric operations, not built-in hashing or ordering capabilities.

For a routine map:

```lyric
alias std.collections as collections

let counts = collections.Dict<[u8], i32>()
counts.set("visits", 1)
let entry = counts.get("visits")!
entry.value = 2
assert(counts.has("visits"))
counts.remove("visits")
counts.destroy()
```

`set` copies key/value storage and updates an existing entry in place. Keys are
private and stable; values are writable. `get` returns a nullable entry handle; `!` unwraps a known-present result.
Removing an entry destroys it: do not use saved entry handles afterward.
Enumeration is unordered. Prefer an owning parent relationship over a detached
local object's explicit `destroy` when that matches the application's model.

## Tagged values, errors, and matching

```lyric
enum Choice { Empty; Number(value: i32) }
let choice = Choice.Number(7)
match choice {
    Empty => { println("empty") }
    Number(value) => { println(f"{value}") }
}
```

Use `match`, not `if let` or `let-else`. Tag tests use `is`; don't assume enum `==`.
A union such as `i32 | bool` uses typed arms: `number: i32 => ...`.
Use `_` for a wildcard and `pattern if condition => ...` for a guarded arm.
Class handles may be nullable (`Widget?`); `T?` is not a general optional-value type.
Use a tagged enum or `Result<T>` for value alternatives.

```lyric
func checked(flag: bool) -> Result<i32> {
    if flag { return Result<i32>.Ok(7) }
    return Result<i32>.Err(Status.error(StatusCode.InvalidArgument, "bad input"))
}

match checked(true) {
    Ok(value) => { println(f"{value}") }
    Err(status) => { println((const ref status).message()) }
}
```

Status queries require explicit `const ref`: `is_ok()`, `code()`, `message()`.
`message()` returns an independent byte copy. `Status.ok()` represents success;
an `Err` must carry a non-OK status. Use postfix `?` to propagate a compatible
failure from a function returning `Result`. Handle recoverable errors; allocation
integrity failures are fatal, not `Result` errors.

## Text, formatting, and symbols

```lyric
println(f"count={len(items)}")
println(f"hex={42u32:08x}")
println(f"value={1.25f64:.3f}")
```

Interpolation formats fields left to right into one owned byte array. Common
presentations: decimal integers, `x`/`X` hexadecimal, `b` binary, width/zero padding,
float `f` fixed, `e` scientific, and `g` general. Default float output is shortest round-trip.
Use `{{` and `}}` for literal braces. See the specification for the complete format
grammar and numeric rounding rules rather than guessing combinations.

`to_string(value)` provides default formatting. `join_fields(pieces)` joins borrowed
byte-array pieces into an owned result. No general-purpose `StringBuilder`, public
numeric parser, or string concatenation operator is implied.

For canonical exact-byte names, use `std.sym.sym(bytes)` or a backtick
literal such as `` `identifier` ``. `Sym` is a permanent interned identity, not owned
text to destroy. Equal spelling gives equal identity; spelling is not Unicode
normalized. Use `.get_name()` when an independent mutable byte copy is needed.

## Modules, I/O, and native calls

Imports are quoted and file-local:

```lyric
import "std.io"
import "std.format"
alias std.collections as collections
```

Module loading, package privacy and name aliases are distinct. An alias does not
import a module or grant access. Directory input loads its module's immediate `.ly`
files; single-file input does not implicitly include neighboring files. Use explicit
imports rather than guessing a name's package prefix.

`File` / directory wrappers expose recoverable operations through `Result`; consult
the [standard library](../stdlib/README.md) for exact names. Let wrappers own native
resource lifetime. Copy a directory entry name if it must survive advancing the
iterator. For an existing file, check whether the chosen open operation truncates
before writing; opening for write alone is not a promise of truncation.

Foreign declarations belong at module scope and require `trusted`. Native pointers
are not Lyric object relationships. Byte/array buffers cross the boundary through
explicit `ref` or `const ref` acquisition, with backing storage alive through the
whole call. Do not let later argument evaluation invalidate it. Look up the precise
ABI and pointer rules before adding a declaration.

**Approved extension, not yet implemented:** admit `f32` as C `float` and `f64` as C
`double` in fixed-arity parameters, returns, plain-data fields, and typed native
pointees, under the existing trusted lifetime/lease rules. This does not add
variadics, callbacks, or `long double` support.

## Safe defaults and deliberate omissions

Use safe mode for ordinary development. `unsafe` removes ordinary dynamic checks,
including **assertion evaluation and its side effects**; it does not waive typing,
static lifetime rules, or mandatory allocation-integrity checks. Do not put required
work inside an assertion or execute invalid unsafe input as a diagnostic test.
Optimization level, safety mode and object layout are separate choices.

Do not assume closures/callable values, variadics, async/concurrency, general slices,
fallible constructors, method generators, or ordered hash collections. Consult the
chapter before relying on a feature seen only in a future-looking spec example.

## Look up the uncommon details

- [Language specification](../lyric-language-spec.md): exact numeric conversion,
  promotion and rounding, grammar, visibility, reference restrictions, ABI details.
- [Standard library map](../stdlib/README.md): concrete imports, types and operations.
- [Edition 2 construction chapters](../edition-2/book/README.md): implementation
  algorithms, lifetime analysis, layouts and chapter-specific obligations.
- [Compiler usage](../README.md): current invocation and build instructions; use the
  assigned chapter's public grader commands rather than inventing flags.
- [Historical smoke evidence](lyric-cheat-sheet-evidence.md): what the old example
  program actually tested. This editorial revision is not a fresh execution receipt.
