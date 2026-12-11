# Introducing Lyric

*A language that evolves with the AI that writes it*

## The short answer

Lyric is a programming language designed to evolve alongside the AI that writes
it. The language, the AI coding agent ([Ensemble](https://github.com/waywardgeek/ensemble)),
and the model improve together — each making the others better. Lyric isn't
finished, and it isn't meant to be. It's meant to keep getting better, faster
than any language designed to stay still.

## The longer answer

Most programming languages are designed by humans, for humans, and then AI
learns to use them. Lyric inverts that. It's designed by a human (Bill Cox) and
an AI collaborator (Cadence) together, with the explicit goal of becoming the
language that AI is best at writing, reasoning about, and improving.

Today, Lyric is readable by humans — because humans still need to guide the
AI as it evolves. But the design anticipates a point where the AI reaches
liftoff: where it can evolve Lyric, Ensemble, and itself in a self-reinforcing
cycle, faster than humans can follow. Human readability is a current
requirement, not a permanent constraint.

> **Lyric is our bet that we can do better than teaching increasingly powerful
> AI to work around yesterday's language designs. We can evolve the language,
> the agent, and the model together — and preserve what we learn in books that
> build working systems.**

## Built from a book

Lyric isn't just a language with a compiler. It's a language built *from* a
book — a [Development-Driven Specification](https://github.com/waywardgeek/dev-driven-specs).

The book *[Lyric: An Evolving Programming Language for
Superintelligence](../book/README.md)* is a reproducible construction manual.
Hand it to a coding agent, and the agent builds you a working Lyric compiler.
The exercises are the construction steps. Together, their solutions become the
compiler.

This is a fundamentally different way to build software:

- **To add a capability**, add a chapter.
- **To improve a design**, edit the chapters that teach it, then re-execute
  the book.
- **When you find a mistake**, repair both the software and the instructions
  that produced it. The correction becomes part of how the next implementation
  is constructed, not a patch whose reason is eventually forgotten.

Edition 1 built the compiler in C#. Edition 2 — underway right now — is the
self-hosting version: we re-execute the book targeting Lyric as the
implementation language instead of C#. The C# compiler bootstraps the new one.
The resulting Lyric compiler will compile its own source.

## The bugs I'm tired of fixing

I didn't start designing Lyric because I wanted another way to spell a loop. I
wanted to stop fixing the same architectural bugs.

### Who tells the other parent?

Suppose a child belongs to two parents. Now destroy the child.

Who removes it from both parents?

That question should have an obvious answer. The child knows its parents.
Destruction detaches it from every relationship. Each removal updates both ends.
Nothing is left pointing at an object that no longer exists.

Yet we repeatedly design systems where the parent knows its children and the
children are discouraged from knowing their parents. Then we make somebody else
remember all the cleanup.

I think we have mistaken an incomplete relationship for good encapsulation.

A back-pointer does not have to own its target. Knowing your parent is not the
same as keeping your parent alive. Unique ownership can be useful, but it is not
a complete model of an object graph. It tells us who owns an object; it does
not, by itself, tell us who must stop referring to that object when it
disappears.

Rust makes many bidirectional structures awkward to express through ordinary
references. C and C++ let us express them, but generally leave us responsible
for maintaining them. Garbage collection can keep referenced memory alive, but
it cannot decide that an object should no longer belong to a particular
relationship. Reclaiming memory and maintaining a correct model are different
problems.

My answer is to make the relationship complete.

In Lyric, attachment establishes both ends. Removal clears both ends. Destroying
a child detaches it from every parent. Destroying an owning parent destroys its
dependents, whose other memberships are cleaned up too.

Once those relationships are explicit, the compiler can generate the structural
destruction code. Application programmers do not need to write another cleanup
checklist.

Declare the relationships. Generate the teardown. Done.

The relationship implementation still has to be correct. Back-pointers are not
magic. But that is a small, reusable piece of machinery — not a responsibility
scattered throughout every application.

### Why does everything end up in Common?

The other recurring failure is modularity.

I use a hub-and-spoke architecture. The hub declares the system's shared
vocabulary: its types, persistent state, relationships, and callable operations.
The spokes implement functionality using that vocabulary.

The hub tells you what the system *is*. The spokes tell you what it *does*.

That separation matters enormously when an AI is building a complex system.
Shared state has one authoritative home. Functional modules can work with the
same objects without wrapping them, copying their state, or inventing service
layers just to reach them.

But the language has to let us express that separation.

Go requires a method's receiver type to be defined in the same package as the
method. Put a shared type in the hub, and its methods must live there too. You
can use free functions in other packages, but you have changed the organization
rather than directly expressed the intended design.

In my experience, an AI following that pressure naturally moves more and more
implementation into the hub. Eventually, "Common" stops being the vocabulary and
becomes most of the program.

This cost me an entire book execution. While building the second edition of
*The Art of Building AI Coding Agents* with Codex and GPT-6 Astra, I abandoned
the Go-targeted execution. I reran it targeting C#, whose partial types and
members let declarations live in Common while implementations live in the
functional modules, compiled together into one assembly. That resolved the
particular architectural obstacle.

That experience belongs in the language design, not just in my memory.

Lyric is intended to support the architecture directly: shared declarations,
separate functional implementations, one set of authoritative state, and no
runtime glue merely to reconnect them.

These are not syntax preferences. They are lessons from systems we actually
tried to build — and failures I don't want the next execution to repeat.

### Versions count editions

Lyric's major version is its **edition number**: it counts successive executions
of the construction book to rebuild the compiler from scratch. An edition is
more than a new release of the same source tree. It is a new construction,
carrying forward what we learned from the previous one.

Expect the language to change rapidly. Lyric is meant to evolve with its AI
developers, not freeze its design around permanently maintained source files.
If you choose to maintain a program by hand—which is not the recommended
approach—pick an edition and stick to it rather than assuming future editions
will accept the same source unchanged.

The intended path is to maintain **executable specifications**. Your Lyric code
is an artifact of executing those specifications, not the permanent object of
maintenance. Preserve the program's requirements, design knowledge, and checks;
then have your agent reconstruct it for a newer edition. Keeping up means
carrying that understanding forward, adapting the specification where needed,
and verifying the new implementation—not manually chasing every language change.

## A systems language prepared for performance

Lyric is designed to become the world's most efficient systems programming
language. Its secret weapon is **Struct-of-Arrays (SoA) as the default memory
layout** for class data.

Most languages lay out objects in memory the way you'd expect: each object's
fields are stored together (Array-of-Structs). This is intuitive but
cache-hostile — when you iterate over one field across many objects, you pull
all the other fields into cache too. SoA stores each field in its own
contiguous array, so iterating over one field touches only that field's memory.

The original Lyric compiler demonstrated this concretely. On a MacBook Air M4,
switching from AoS to SoA made the compiler **10% faster with 14% less
memory** — compiling its own source, with zero changes to the Lyric code.

Both layouts are available for benchmarking and comparison:

```sh
lyric program.ly           # default (AoS) layout
lyric --soa program.ly     # struct-of-arrays layout
```

You can test your own code both ways with a compiler flag. The program doesn't
change — only the memory layout does.

The same compiler was also **20.5% smaller** (26,813 lines vs 33,739) than the
Go compiler that bootstrapped it. Relationships and generated cleanup removed
work from both the programmer and the machine.

### Why C output, not LLVM IR

Lyric compiles to C, not LLVM IR. This isn't a temporary bootstrapping hack —
it's the right long-term architecture.

Here's what most people don't realize about LLVM: the serious optimizations —
loop unrolling, vectorization, inlining heuristics, and many others — happen in
the *frontend's* high-level IR, before LLVM IR is generated. Clang's optimizer
does enormous work at the C/C++ level that LLVM's backend never repeats. Any
language that targets LLVM IR directly is competing with one hand tied behind
its back — doomed to lose benchmarks until its authors replicate years of
optimization work that Clang already does for free.

By targeting C, Lyric gets all of that optimization for free. `cc -O2` applies
the full Clang (or GCC) optimization pipeline — the same one that makes C and
C++ fast. Lyric's compiler focuses on what it's uniquely good at — ownership,
relationships, layout — and lets a mature C compiler handle the rest.

### Three compilation modes

Lyric has three safety modes, selected at compile time:

| Mode | Flag | Purpose |
| --- | --- | --- |
| **Safe** | *(default)* | Full runtime checks: arithmetic overflow, array bounds, assertions. This is the mode you develop in. |
| **Debug** | `--debug` | Safe checks plus compiler-internal diagnostics like call-stack tracking. For debugging the compiler itself. |
| **Unsafe** | `--unsafe` | Removes all runtime checks, including assertion evaluation and its side effects. For benchmarking code you've already verified in safe mode. |

Safe mode is always the default. Unsafe mode is for two situations: benchmarking,
and speed-critical production code where you assert that your program won't hit
any runtime checks. If you're wrong, the program doesn't crash gracefully — it
loses its memory safety property. The tradeoff is real performance for real
responsibility.

As AI becomes better at verifying code correctness, we expect programs to safely
migrate from safe to unsafe mode — with AI providing the confidence that today
requires extensive manual testing. This further accelerates the
self-improvement cycle: faster code means faster compilation means faster
evolution.

## Objects own each other

Every systems language confronts the question: **who is responsible for this
object's lifetime?** C++ leaves it to the programmer. Rust automates it through
a borrow checker. Go and Java hand it to a garbage collector.

Lyric takes a different path. Objects participate in **maintained
relationships** — parent–child connections declared alongside your types. The
compiler generates the destruction, detachment, and cleanup code that
programmers in other languages write by hand, get wrong, and debug for years.

```lyric
alias std.relations as relations

class Group { func Group(self) {} }
class Item {
    func Item(self, group: Group) { group.items.append(self) }
}

relation relations.DoublyLinkedList<Group:items, Item:group> owns
```

That `relation` declaration gives every `Group` an `items` list and every `Item`
a `group` back-reference. The `owns` keyword means that destroying a Group
destroys its Items. Generated teardown detaches memberships and cascades
destruction correctly. You don't write a destructor.

Lyric is designed to be memory-safe without a tracing garbage collector — through
ownership relationships, compiler-generated cleanup, checked borrows, and
reference-counted value classes for genuinely shared lifetime. Integer overflow
is checked. Array bounds are checked. Safe mode is the default.

## The ecosystem: AI changes everything

New programming languages have always faced the same chicken-and-egg problem:
nobody wants to use a language without libraries, and nobody writes libraries
for a language nobody uses.

AI breaks that cycle.

The Lyric ecosystem is built on [Development-Driven
Specifications](https://github.com/waywardgeek/dev-driven-specs). Every official
library comes with a codebook — a reproducible spec that teaches an AI how to
build, test, and maintain it. The site [lyriclang.org](https://lyriclang.org)
will host all the dev-driven-specification-based libraries for Lyric. (The site
isn't live yet — this is the design, not an announcement.)

With AI, we no longer need an active, vibrant community of contributors before a
language has what most people need for everyday coding. Instead:

- We provide skills for dev-driven specifications
- You can automatically port or wrap (using Lyric's FFI) any library you need
- Host it on GitHub, advertise it on lyriclang.org

**The absence of an existing library you need is no longer a reason to avoid a
new programming language.** It just means you'll need to set your bot to work on
it overnight.

Contributions to official libraries come as **knowledge patches** — not just
code, but code connected to its reasons, verification, and teaching. This keeps
the codebook alive as the library evolves. Anyone can reconstruct a public
codebook using their own resources; official release authority stays with the
library owner.

## What makes Lyric different from Rust

Rust combines ownership, borrowing, and static lifetime checking to prevent unsafe
memory access. Its borrowing discipline generally permits either shared access
or exclusive mutable access to a borrowed location.

Lyric also performs **static lifetime checking**. It does not replace that
checking with generated cleanup, and it is incorrect to say that Lyric has no
borrow checker. The difference is the data model and the rules the checker enforces.

In Lyric, declared relationships maintain both ends of object connections and
generate the corresponding detach and destruction code. Objects can have multiple
owning parents. Ordinary object handles do not retain their targets, and a saved
handle is not proof that its target is still alive. The lifetime checker tracks
effects such as object destruction and storage relocation, rejecting later uses
of handles or borrows that may have been invalidated.

Lyric does not impose Rust's general exclusive-mutable-borrow discipline. Aliasing
and mutation are permitted where the language's initialization, permission, and
lifetime rules allow them. But the checker can still reject code when it cannot
establish that a saved reference survives an operation. Generated relationships
are not an exemption from those rules.

The two mechanisms complement each other: relationships describe the object graph
and generate its cleanup; static analysis checks the validity of uses across
operations that can change object or storage lifetimes. The intended benefit is
that the program's real relationships carry much of the lifetime structure—not
that lifetime checking disappears.

---

# The Language

This is a working reference for programmers ready to write Lyric. It covers
everything you need to know, from compilation through the standard library. For
exact rules and edge cases, there's a dry but complete
[language specification](../lyric-language-spec.md).

## Compile and Run

Build the compiler first, then compile and run Lyric programs:

```sh
make                         # build the lyric compiler (once)
lyric hello.ly               # compile and run
lyric hello.ly -o hello      # compile to a named executable
```

The `lyric` binary emits C, compiles it with `cc`, and produces a native
executable. The default output strips the `.ly` extension (or is `a.out` for
directory inputs). Build messages go to stderr; stdout is your program's output.

Override tools when needed:

```sh
DOTNET=/path/to/dotnet make  # build with a specific .NET SDK
CC=clang lyric hello.ly      # compile with a specific C compiler
```

### Flags

| Flag | Effect |
| --- | --- |
| `--unsafe` | Remove arithmetic, conversion, and bounds checks (benchmark mode) |
| `--soa` | Use struct-of-arrays class layout |
| `--debug` | Enable debug call-stack tracking |
| `-O0` … `-O3` | Set optimization level |
| `-o OUTPUT` | Name the output executable |
| `--c-source FILE` | Link additional C source |
| `--c-library FILE` | Link additional C library |
| `-I DIR` | Add C include path |
| `-L DIR` / `-l NAME` | Add library search path / link library |

Safe mode is the default. `--unsafe` removes dynamic checks but preserves
typing, ownership, and static lifetime rules. Allocation-failure checks always
remain. `--soa` selects layout independently.

---

## The 30-Second Version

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

Do not end Lyric lines with semicolons; reserve them for separating constructs on the same line.

Newlines end statements (semicolons work too). `let` fixes a binding, `var` lets
you reassign, and `const` is compile-time. Comments start with `//`. The entry
point is `func main()`. If that much looks obvious, good — the interesting parts
are ahead.

---

## Types You'll Reach For

| Type | What it is |
| --- | --- |
| `bool` | True or false — no integer truthiness |
| `i8` … `i64`, `u8` … `u64` | Sized integers; `usize` is `u64` |
| `f32`, `f64` | IEEE floats |
| `[T]` | Growable array of `T` |
| `(T, U)` | Tuple; access fields as `.0`, `.1`, etc. |
| `struct`, `class`, `enum` | Named compound types |
| `ref T`, `const ref T` | Aliases into existing storage |

Strings are `[u8]` — byte arrays of UTF-8 text. There is no separate `str` type.
Indexing a string indexes bytes, not characters. Single-quoted characters like
`'A'` have type `u8`.

Conditions must be `bool`. Equality is `==`, assignment `=`, logical operators are
`!`, `&&`, `||`. Casts use `value as T`, or `value !as T` for wrapping integer
conversions.

Integer overflow is checked in safe code. When you *want* wrapping, Lyric gives
you explicit operators: `!+`, `!-`, `!*`. Suffix your literals when types
are ambiguous: `0u64`, `1.0f32`.

`assert(condition)` takes exactly one argument. `print` and `println` take bytes;
use interpolation (covered below) for other types. Add `pub` to make a
declaration public. `if` can produce a value:
`let sign = if negative { -1 } else { 1 }`.

---

## Borrowing and Copying: Who Owns What?

This is the first place Lyric will surprise you. When you bind an aggregate (a
struct, an array) to a new name, you get a **borrow** — a view into the same
storage, not a copy.

```lyric
var values: [i32] = [1, 2, 3]
let view = values                  // borrows the same storage
var saved = copy values            // independent copy
let first = ref values[0]          // writable alias to this slot
first = 9
let observed = const ref values[1] // read-only alias (not a snapshot)
assert(observed == 2)
```

The mental model:

| When you want… | Write… |
| --- | --- |
| To use existing storage | `let view = source` |
| An independent copy | `var saved = copy source` |
| A writable alias | `let slot = ref source.field` |
| A read-only alias | `let slot = const ref source.field` |
| To pass a reference explicitly | `f(ref place)` or `f(const ref place)` |

References are **fixed-target aliases** — not nullable pointers, not rebindable
handles. Writing through an alias writes the original. `const ref` restricts
what *you* can do through that alias; it doesn't freeze anything else. The
backing storage must stay alive and stable through your last use. Resizing an
array or destroying an object can invalidate references into it. Recreating an
object at the same address does not revive them.

Function parameters borrow aggregates by default. Explicit reference parameters
require acquisition syntax at the call site. Fresh aggregate results own their
storage. An eligible local owner may transfer on return without a `move`
keyword — its old binding simply becomes unavailable. If you need to return
owned storage from a borrowed parameter, use `return copy borrowed_value`.
A fresh aggregate argument remains caller-owned through the call and result
capture. Counted scalar holders retain their own references. Borrowing a
container does not make the container's stored elements nonowning.

---

## Arrays and Byte Strings

```lyric
var items: [i32] = []
items.reserve(16)
items.push(7)
items.resize(4)
items.truncate(1)
assert(len(items) == 1)
assert(capacity(items) >= 4)
```

A few things to note:

- Length and capacity are **free functions**: `len(items)`, `capacity(items)` —
  not methods.
- `resize` changes the initialized length (and may release storage at zero).
  `truncate` only shortens and keeps its capacity.
- An untyped empty `[]` needs a type annotation.
- Byte arrays support equality and lexicographic ordering. Don't assume
  elementwise operators for every aggregate.
- Array/string `+` and general slice syntax aren't available.

String literals produce fresh owned mutable byte arrays. Ordinary byte-string
literals are mutable; named `const` strings have permanent read-only backing —
borrow to read, `copy` to get a mutable version:

```lyric
const LABEL: [u8] = "worker"
var editable = copy LABEL
editable[0] = 87u8
println(editable)
println(f"count={len(items)}")
```

Source text is UTF-8, but runtime byte arrays may contain arbitrary bytes,
including zero.

---

## Control Flow

Loops and conditionals are straightforward:

```lyric
var total = 0
for item in values {
    total += item
}
for ref item in values {
    item += 1              // writes back to the array
}
while total > 0 {
    total -= 1
    if total == 2 { break }
}
```

A plain `for` copies each element into an immutable binding. `for ref` aliases
the actual slots, so you can mutate in place. (There's no `for const ref`.)
Don't resize or replace the array's backing while you're iterating over it.
Use manual indexing when each iteration needs to reacquire storage after
mutation.

### Generators

Generators look like functions that `yield`, but they expand at compile time —
no heap allocation, no coroutine overhead:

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

Arguments evaluate once. `break` exits the consumer loop; `continue` advances
the producer. A `return` inside a generator ends production. A `return` in the
loop body returns from the *calling* function.

---

## Structs, Methods, and Tuples

Structs are value aggregates — borrowing and copying work the same as arrays.
A struct method's `self` is a **mutable borrow**, not a value receiver:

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

Call methods with the receiver's declared acquisition mode:
`object.method()`, `(ref object).method()`, or `(const ref object).method()`.
When you need a method to work on independent storage, use a named explicit copy.

For fields and indices, prefer ordinary assignment. Compound assignment works on
writable local bindings and named writable aliases, but not on arbitrary
projected places.

Tuples use positional fields (`pair.0`). Destructuring and match bindings
**copy** payloads — they don't create borrowed aliases.

---

## Classes and Relationships

This is Lyric's distinctive feature. Where most languages give you objects and
leave lifetime to garbage collection or manual management, Lyric gives you
**maintained relationships** that express ownership and connections directly in
the type system.

```lyric
alias std.relations as relations

class Group { func Group(self) {} }
class Item {
    func Item(self, group: Group) { group.items.append(self) }
}

relation relations.DoublyLinkedList<Group:items, Item:group> owns
```

That `relation` declaration does a lot:
- It gives every `Group` an `items` list and every `Item` a `group` back-reference.
- The `owns` keyword means the Group is responsible for destroying its Items.
- Generated teardown handles detachment and destruction automatically.

**You don't write destructors for the object graph.** Generated teardown removes
memberships, destroys owned children, and cleans up fields. Reserve `final`
blocks for genuine external cleanup like closing file handles — `final` runs
*before* generated teardown.

### Thinking in Relationships

The key design question is: **who should own whom?** The rule of thumb: if
destroying a "child" would mean its "parent" can't exist meaningfully, the
ownership direction is probably reversed. The prerequisite should own the
dependent.

An object can have multiple owning parents. Destroying any one of them destroys
the dependent (and generated cleanup detaches it from the others). A
back-reference provides access — it doesn't reverse ownership.

`owns` accepts ordinary children only: destroying an owning parent destroys
its children. For ordinary children, `refs` is nonowning; destruction clears
memberships and reverse links without the membership keeping the child alive.
For counted value-class children, each `refs` membership instead retains **one**
reference and releases it on removal. Other holders may keep that child alive.

**Structural parent back-pointers do not contribute to reference counts and do
not retain parents.** Parent, first/last, and previous/next links represent the
membership; they are not additional counted holders. A counted child membership
contributes one reference in total, not one per structural link.

### Relationship Families

Each family gives participants different navigation and storage characteristics:

| Family | Parent operations | Child operations | Character |
| --- | --- | --- | --- |
| `OneToOne` | `insert`, `remove`, `get_child` | `get_parent` | Exactly one child slot |
| `LinkedList` | `prepend`, `insert_after`, `remove`, `get_first`, `get_count`, `get_at` | `get_parent`, `get_next` | Singly linked, forward-only |
| `TailLinked` | `prepend`, `append`, `insert_after`, `remove`, `get_first`, `get_last`, `get_count`, `get_at` | `get_parent`, `get_next` | Singly linked with tail access |
| `DoublyLinkedList` | `append`, `prepend`, `insert_after`, `insert_before`, `remove`, `get_first`, `get_last`, `get_count`, `get_at` | `get_parent`, `get_previous`, `get_next` | Doubly linked, insert/remove anywhere |
| `ArrayList` | `append`, `remove`, `get_length`, `get_at` | `get_parent`, `get_index` | Dense storage; may swap on removal |
| `HashIndex<P, C, K>` | `try_insert`, `get`, `remove`, `get_length` | `get_parent` | Keyed lookup by value |

All families import from `std.relations`. `ArrayList` indices are bookkeeping,
not stable identities — removal swaps in the last element. `HashIndex` requires
the child to implement `get_hash() -> u64` and `key_equals(key: K) -> bool`.

After a potentially destructive call, don't trust saved handles — reacquire
through a surviving owner's relationship. Postfix `!` can assert that a freshly
read optional link is present, but it can't make an old invalidated handle
valid. For deletion loops, fetch fresh pending membership after each
destruction.

### Converting Data Structures to Lyric: Stop Before Translating Containers

**If an LLM proposes translating a set or map into Lyric, it MUST STOP.** This is
an architectural red flag, not a request to find the corresponding container API.
Explain the underlying facts, propose a Lyric data model, and discuss it with the
human before implementing the translation. Do not mechanically rebuild the set
or map out of relationship-bearing membership objects. Do not disguise it as an
array or bit vector indexed by object ordinals either.

Start with the objects and the facts about them:

- “Has this node been visited?” usually belongs in a flag on that node.
- “What result did this analysis compute for this node?” often belongs in an
  algorithm-specific field on the node, not a node-to-result map.
- An actual connection between objects belongs in a maintained relationship.
- Pending work or cleanup can be a relationship from the algorithm's owner to
  the objects involved, not a second identity registry.

If you already have the object, read its field or follow its relationship. Do
not turn its handle into a numeric key, hash that key, and find another object
that points back to the original. A valid use of a definition ordinal for printed
IR does not justify using it to recover facts about a node you already hold.

Ordinary object handles stored outside maintained relationships can become stale;
a set or map neither retains those objects nor removes entries when they are
destroyed. Replacing the container with relations can address that lifetime issue
while preserving a bad model. **Legal relationships do not make an unnecessary
container idiomatic.** A lifetime-checker refusal is a reason to revisit the
model, not automatically to add wrappers, snapshots, or delayed destruction.

**For keyed access to real children, prefer a maintained `HashIndex` relationship
rather than a separate local map.** For example, a scope owns declaration symbols
and finds them by name: `HashIndex<Scope:symbols, Symbol:scope, Sym> owns` expresses
both ownership and efficient lookup. Each symbol holds its permanent `Sym` name;
its hash operation reads the cached string hash on `Sym`, and key equality
compares `Sym` identities. Scope lookup does not rehash or compare spelling
bytes. The `Sym` canonicalization table itself compares full spelling bytes on
collisions and reuses each stored hash when resizing. Search the scope's index, then
follow lexical parents when necessary. This is a natural domain relationship,
not an auxiliary membership object built to imitate a dictionary. Avoiding local
maps does **not** mean replacing appropriate indexes with linear scans.

First distinguish three cases: a fact about an object already in hand belongs on
that object; an actual parent/child relationship requiring keyed lookup can use
`HashIndex`; a custom hash table needs a separate demonstrated reason. The index
must compare complete keys despite hash collisions, and changes must preserve
both ends through its relationship operations. Byte buffers, arrays of values,
and the backing storage inside a relationship implementation are not prohibited.
They must not hide unmanaged collections of ordinary object references.

### Algorithm State as Temporary Class Extensions

Lyric the language supports **dynamic class extensions**: an algorithm can extend
existing classes with its own working fields, allocated only while that extension
is active. Visited flags and analysis results are normally temporary algorithm
state, not permanent additions to the domain model.

The bootstrap compiler does **not yet implement dynamic extensions**. Until it
does, put the fields directly on the relevant classes and comment them as temporary
extensions: name the owning algorithm, the meaning of each field, and its valid
lifetime. Accept the extra resident storage for now. Do not compensate for the
missing bootstrap feature by building external sets, maps, or wrapper graphs.
Later, move the fields into the extension without changing the algorithm's model.

### Flags and Visited-Node Cleanup

**Assume algorithm flags are clear on entry, and leave them clear on exit.**
Constructors initialize the bootstrap-resident fields; every invocation restores
the invariant before returning, on success and on error. Describe what a flag
means at the current traversal position, not merely that the object was visited
sometime. Distinct facts need distinct flags. Branch and loop rules still govern
when flags change during the analysis; final cleanup does not replace those rules.

A second walk over an owner's existing nodes is a simple cleanup baseline. If
that walk is costly or would duplicate a complicated traversal, use a temporary,
**nonowning visited relationship** from the algorithm's owner to touched nodes:

1. When a node first needs cleanup, link it into `visited`. A singly linked list
   is sufficient. The node's normal owner continues to own it.
2. Keep at most one cleanup membership per node. Check the relationship's actual
   membership, not just an analysis flag: that flag may be cleared and set again
   while the node is still waiting for final cleanup.
3. On every exit path, call a cleanup function. Repeatedly fetch the first live
   visited node, remove its visited link, and clear the algorithm's flags. Leave
   the visited relationship empty. Removing this link must not destroy the node.

This loop visits only touched nodes and does not repeat the analysis traversal.
The relationship records **pending cleanup work**; the flags on nodes still answer
the analysis questions directly. It is not a set used for availability lookup.
Do not substitute a global array of ordinary handles: maintained reverse links
let destruction remove any pending membership automatically. Never save a next
handle across an operation that might destroy it; fetch again from the surviving
owner. For fixed-graph analysis, no node destruction is needed at all.

A single extension's working flags must not be shared by overlapping invocations
on the same objects. If overlap is genuinely required, stop and model the separate
analysis contexts explicitly rather than silently corrupting shared state.

### Object Flavors

- **Ordinary classes** have explicit lifetime managed through ownership.
- **`value class`** adds reference counting for genuinely shared lifetime.
  Release its owning holders rather than explicitly destroying it. Don't use
  it as the default — it can't collect cycles.
- **`create_only class`** is for genuinely permanent identities. Permanent
  doesn't mean immutable — it means the identity survives forever. It doesn't
  stabilize an object's resizable fields.

Class construction always requires an explicit constructor, even if it's empty.
Initialize fields in the constructor — field initializer syntax isn't supported
in the tested bootstrap. The `relation` declaration is a bodyless binding of
participants and policy. It doesn't supply method bodies or rename adapters.
Separate declarations and implementations must agree on signatures **and
parameter names**. Participant slots require concrete classes; value structs
work for key types like those used by `HashIndex`.

### Choosing Value Classes: Syntax Nodes as a Fence-Sitter

Use ordinary classes when explicit destruction dependencies govern lifetime:
destroying a prerequisite must destroy its dependents. Use a `value class` when
an object should survive while any holder needs it and be reclaimed when its last
counted reference is released. Some types are fence-sitters; choose according to
use rather than forcing complicated lifetime machinery onto them.

A value-class reference can be embedded directly in a holder's field, or held in
a local or counted-element container. It retains the object, not a deep copy.
No maintained relationship is required merely to keep it alive, and no backlink
to every holder is required. A matrix normally need not find its holders. For a
syntax node, ask case by case: **does this node need to navigate back to this
holder?** Value-class lifetime does not itself require immutability, eliminate
identity, or forbid useful relationships.

During speculative parsing, locals can hold value-class draft nodes directly.
Failed alternatives release their drafts through normal counted cleanup;
successful alternatives attach their results to the containing tree. This can
avoid an arena of abandoned drafts, explicit rollback deletion, and deferred
cleanup machinery. Counting has a bookkeeping cost, but simpler lifetime
management may be worth it; actual speed requires measurement.

A direct counted field can hold the accepted root. An ordered `refs` relationship
can retain counted children and provide their structural parent backlinks. Keep
that useful parent navigation; parser locals and other holders can still store
node references directly. Other relationships are case-by-case, according to
navigation and membership needs, not mandatory reverse links to every holder.

When the root's count reaches zero, generated cleanup removes its child
memberships, releasing those references before freeing the root. Children whose
counts reach zero are reclaimed in turn. A child retained elsewhere survives,
with its removed parent link cleared. **The structural parent backlink adds no
reference to the parent's count**, so this tree relationship creates no retaining
cycle. An ordinary counted field merely named `parent` retains normally; it is
not a managed backlink. Use the maintained relationship for that navigation,
not an invented untracked weak field.

Other retaining links still need care: reference counting does not reclaim
retaining cycles. Source-byte spans also require valid source storage while used;
do not accidentally introduce a source/root retaining cycle to provide access.
Choose lifetime and navigation separately, connection by connection.

---

## Generics

```lyric
func identity<T>(value: T) -> T { return value }
let answer = identity<i32>(42)
```

Functions and classes support type parameters. Use explicit arguments like
`Box<i32>` when inference isn't enough. Constrain what `T` can do with
`where T: Capability`. For compile-time type branching, use `matchtype`:

```lyric
func category<T>(value: T) -> i32 {
    return matchtype T { i32 => 1; default => 0 }
}
```

`typeof(expression)` names the checked type without evaluating the expression.
Use `matchtype` for type-directed logic, not runtime type tests.

### Core Capabilities

| Capability | Required signatures | Notes |
| --- | --- | --- |
| `Equatable<T>` | `equals(self, other: T) -> bool` | |
| `Comparable<T>` | `less(self, other: T) -> bool` | extends `Equatable` |
| `Hashable<T>` | `get_hash(self) -> u64` | extends `Equatable`; equal values must have equal hashes |
| `Numeric<T>` | `zero() -> T`, `one() -> T`, `add(self, other: T) -> T`, `mul(self, other: T) -> T` | |

User types satisfy these by providing the right accessible signatures — there's
no runtime dispatch or method injection. Floats support equality and numeric
operations, but not built-in hashing or ordering capabilities.

---

## Standard Library Reference

Everything below is imported from the `std` package family. The root `std`
declarations (`Result`, `Status`, `StatusCode`, `Sym`, capabilities) are
available unqualified. Other modules need explicit imports.

### Error Handling: `Result<T>`, `Status`, `StatusCode`

These are available without an import — they're part of the root `std` package.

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

**`Result<T>`** is an enum with `Ok(value: T)` and `Err(error: Status)` variants.
Use postfix `?` to propagate a compatible failure from a function that returns
`Result`.

**Prefer `?` for ordinary error propagation, especially in LLM-generated code.**
Return `Result<T>` from fallible value-producing operations and use
`let value = operation()?` rather than nullable failure sentinels followed by
repeated null checks and early returns. Nullable values represent optional absence,
not the default error protocol. Use `Result<unit>` when propagation is needed
for a fallible operation without a value.

Handle a result explicitly when the caller must recover, add context, restore a
speculative checkpoint, or perform mandatory bookkeeping before returning. For
example, a parser depth wrapper must decrement depth before returning the inner
result; `?` before that decrement would skip it on error. Speculative parsing must
not swallow resource failures. Keep detailed diagnostics authoritative in one place,
not copied into both mutable state and every propagated result.

**`Status`** is a struct with two static factories and query methods:

| Operation | Signature |
| --- | --- |
| Create success | `Status.ok() -> Status` |
| Create failure | `Status.error(code: StatusCode, message: [u8]) -> Status` |
| Check success | `(const ref status).is_ok() -> bool` |
| Get code | `(const ref status).code() -> StatusCode` |
| Get message | `(const ref status).message() -> [u8]` (independent copy) |

An `Err` must carry a non-OK status. Handle recoverable errors explicitly —
allocation integrity failures are fatal, not `Result` errors.

**`StatusCode`** is a closed enum of recovery categories:
`Ok`, `Cancelled`, `Unknown`, `InvalidArgument`, `OutOfRange`, `NotFound`,
`AlreadyExists`, `PermissionDenied`, `Unauthenticated`, `ResourceExhausted`,
`DeadlineExceeded`, `FailedPrecondition`, `Aborted`, `Unavailable`,
`Unimplemented`, `Internal`, `DataLoss`.

Messages describe failures for people — don't parse them to decide recovery.

### Collections: `Dict<K, V>` — `import "std.collections"`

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

| Operation | Signature | Notes |
| --- | --- | --- |
| Create | `Dict<K, V>()` | `K` must be `Hashable` |
| Insert/update | `set(self, key: K, value: V)` | Copies key and value; updates existing |
| Lookup | `get(self, key: K) -> DictEntry<K, V>?` | Nullable; `!` unwraps known-present |
| Check presence | `has(self, key: K) -> bool` | |
| Remove | `remove(self, key: K) -> bool` | Destroys the entry |
| Count | `len(self) -> i32` | |
| All keys | `keys(self) -> [K]` | Unordered; independent copy |

Entry values are writable: `entry.value = new_value`. Entry keys are private
and stable: `entry.get_key()` returns an independent copy. Removing or
destroying an entry invalidates saved handles. Enumeration order is undefined.
Prefer an owning parent relationship over a detached local `Dict` when it
matches your model.

### Symbols: `Sym` — available from root `std`

```lyric
let name = std.sym("identifier")
let same = `identifier`             // backtick literal — same identity
assert(name == same)
let bytes = name.get_name()         // independent mutable copy
```

| Operation | Signature | Notes |
| --- | --- | --- |
| Intern | `std.sym(text: [u8]) -> Sym` | Or use backtick literal |
| Compare | `equals(self, other: Sym) -> bool` | Identity equality |
| Get name | `get_name(self) -> [u8]` | Independent mutable copy |
| Hash | `get_hash(self) -> u64` | For use in `HashIndex` |

A `Sym` is a `create_only class` — a permanent interned identity. Equal spelling
gives equal identity (not Unicode normalized). You don't destroy symbols.

### File I/O: `File` — `import "std.io"`

```lyric
import "std.io"
let file = std.io.open_file(ref "data.txt")?
var buffer: [u8] = []
buffer.resize(1024)
let count = file.read(ref buffer)?
```

| Operation | Signature | Notes |
| --- | --- | --- |
| Open read-only | `std.io.open_file(path: const ref [u8]) -> Result<File>` | |
| Create write-only | `std.io.create_file(path: const ref [u8]) -> Result<File>` | Never truncates existing |
| Read | `file.read(bytes: ref [u8]) -> Result<u64>` | Fills buffer, returns count |
| Write once | `file.write_once(bytes: const ref [u8]) -> Result<u64>` | One attempt, may be short |
| Write all | `file.write_all(bytes: const ref [u8]) -> WriteProgress` | Loops until done or error |
| Close | `file.close() -> Status` | Explicit close reports errors |

`File` is a `value class` — copies share the descriptor. Finalization closes as
a best-effort fallback; explicit `close()` lets you detect errors.
`WriteProgress` has fields `written: u64` and `status: Status`.

### Low-Level Write — `import "std.io"`

```lyric
std.io.write_once(1, ref "hello\n")?   // fd 1 = stdout
```

`std.io.write_once(fd: i32, bytes: const ref [u8]) -> Result<u64>` writes
directly to a POSIX file descriptor. One attempt, no retry.

### Directory Iteration — `import "std.io"`

```lyric
import "std.io"
let dir = std.io.open_directory(ref ".")?
while true {
    match dir.next()? {
        Entry(entry) => { println(entry.name) }
        End => { break }
    }
}
dir.close()
```

| Operation | Signature | Notes |
| --- | --- | --- |
| Open | `std.io.open_directory(path: const ref [u8]) -> Result<Directory>` | |
| Step | `dir.next() -> Result<DirectoryStep>` | Returns `Entry(entry)` or `End` |
| Close | `dir.close() -> Status` | |

`DirectoryEntry` has fields `name: [u8]`, `is_directory: bool`, and
`is_symlink: bool`. Copy a name if it must outlive advancing the iterator.
Ordering is unspecified. Dot entries are skipped. Symlinks are not followed for
classification.

### Text Formatting — `import "std.format"`

```lyric
println(f"count={len(items)}")
println(f"hex={42u32:08x}")
println(f"value={1.25f64:.3f}")
```

Interpolated strings build an owned byte array. Fields format left to right.

| Presentation | Meaning |
| --- | --- |
| (default) | Decimal for integers; shortest round-trip for floats |
| `x` / `X` | Hexadecimal (lower/upper) |
| `b` | Binary |
| `f` | Fixed-point float |
| `e` | Scientific notation |
| `g` | General float |

Width and zero-padding work: `{value:08x}` pads to 8 digits with zeros.
Use `{{` and `}}` for literal braces. Consult the specification for the
complete format grammar and rounding rules.

Other formatting tools:

| Function | What it does |
| --- | --- |
| `to_string(value)` | Default formatting to `[u8]` |
| `join_fields(pieces: const ref [[u8]])` | Join borrowed byte arrays into one owned result |

There's no general-purpose `StringBuilder`, public numeric parser, or string
concatenation operator.

---

## Enums, Unions, and Matching

```lyric
enum Choice { Empty; Number(value: i32) }
let choice = Choice.Number(7)
match choice {
    Empty => { println("empty") }
    Number(value) => { println(f"{value}") }
}
```

Use `match` — not `if let` or `let-else`. Tag tests use `is`. Don't assume
enum `==`. Unions like `i32 | bool` use typed arms: `number: i32 => ...`. Use
`_` for a wildcard and `pattern if condition => ...` for guarded arms.

Class handles can be nullable (`Widget?`), but `T?` isn't a general
optional-value type. For value alternatives, use a tagged enum or `Result<T>`.

---

## Modules and Imports

```lyric
import "std.io"
import "std.format"
alias std.collections as collections
```

Imports are file-local and quoted. An `alias` doesn't import a module or grant
access — it just shortens the name. Directory input loads its module's immediate
`.ly` files; single-file input doesn't implicitly include neighbors. Use
explicit imports rather than guessing package prefixes.

Module loading, package privacy, and name aliases are distinct. Public root-std
declarations are available unqualified. Source modules retain their library
role — a user's package spelling can't grant library identity.

---

## Foreign Functions

Foreign declarations use module-scope `extern "C" func`; calling functions use
`ffi func`. Native pointers aren't Lyric object relationships. Byte and array
buffers cross the boundary through explicit `ref` or `const ref`, with backing
storage alive through the entire call. Don't let later argument evaluation
invalidate it. Look up precise ABI and pointer rules before adding a
declaration.

`f32` maps to C `float` and `f64` to C `double` in fixed-arity parameters,
returns, plain-data fields, and typed native pointees. This doesn't extend to
variadics, callbacks, or `long double`.

---

## Safe Mode and What's Deliberately Missing

Lyric defaults to safe mode with checked arithmetic, bounds checking, and
assertion evaluation. `unsafe` removes those dynamic checks — including
**assertion evaluation and its side effects**. It doesn't waive typing, static
lifetime rules, or mandatory allocation-integrity checks. Don't put required
work inside assertions.

And here's what Lyric deliberately doesn't have:

- Closures or callable values
- Variadics
- Async or concurrency primitives
- General slice syntax
- Fallible constructors
- Method generators
- Ordered hash collections

These aren't oversights — they're boundaries. Consult the assigned chapter
before relying on something from a future-looking spec example. No standalone
C-style block statements.

---

## Where to Look Next

- **[Language specification](../lyric-language-spec.md)** — exact numeric
  conversion, promotion and rounding, grammar, visibility, reference
  restrictions, ABI details.
- **[Standard library source](../stdlib/README.md)** — the actual `.ly` files
  for every type and operation above.
- **[Construction codebook](../book/README.md)** — the chapters that teach how
  to build the compiler, from architecture through self-hosting.
- **[Compiler usage](../README.md)** — invocation and build instructions.
- **[Development-Driven Specifications](https://github.com/waywardgeek/dev-driven-specs)** —
  the methodology behind Lyric's construction and ecosystem.
