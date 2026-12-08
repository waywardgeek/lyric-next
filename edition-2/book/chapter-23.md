# Chapter 23 — Immutable Static Data and Floating-Point Bits

This chapter adds roles to the existing model, not new model relationships.
`SyntaxKind.Constant` describes a module declaration. `SymbolKind.Constant`
identifies its canonical, read-only binding. Existing semantic facts describe
its typed initializer and uses. `IrKind.StaticConstant` selects its address,
using the existing reciprocal symbol-use relationship. It is distinct from
`IrKind.Constant`, which already denotes an immediate literal.

## Introduction

A numerical library needs tables before it needs a formatter. Precomputed tables
should not require a runtime constructor, a lazy initialization protocol, or a
heap allocation just to look up one word. Ordinary aggregate reads borrow their
permanent read-only storage; an explicit
`copy` creates independent mutable storage when the caller needs it.

We also need to inspect a floating-point value's representation without
converting its numeric value. These are language prerequisites for a later
numerical-library experiment. This chapter does not implement Ryu, shortest
conversion, precision formatting, or floating-point interpolation. The existing
float-formatting refusals remain applicable until the later integration chapter.

## TL;DR

- Add module-level `const name: Type = initializer`, optionally `pub`.
- Admit typed scalar literals, byte strings, arrays, tuples, explicit struct
  literals, grouping, direct negative numeric literals, and references to other
  constants. Do not execute arbitrary expressions at compile time.
- Resolve declarations independently of source order. Reject initializer cycles.
- Recursively exclude class handles, reference fields, and native pointers.
  A recursive type is not necessarily a cyclic value.
- Emit immutable static objects and nested backing. Do not initialize or destroy
  that backing at runtime.
- Ordinary aggregate reads and `const ref` acquisitions borrow read-only static
  storage. Explicit `copy` creates an independent owner. Writable acquisition
  and assignment to constant storage are rejected.
- Add canonical `f32_bits(f32) -> u32` and `f64_bits(f64) -> u64` builtins.
  Use representation copying, not numeric conversion or pointer type-punning.

## Declarations are not startup code

Keep Chapter 18's mutable declaration unchanged:

```lyric
var counter: i32
const limit: i32 = 42i32
pub const words: [u64] = [10u64, 42u64, 99u64]
```

A mutable global still has an inert default and cannot have an initializer.
A constant requires an explicit type and initializer. Neither declaration
introduces an arbitrary module initialization program. Keep `const` contextual:
local identifiers named `const` and the existing `const ref` pair still work.
The parser gives a constant three children: name, type, and initializer. The type
child is the type syntax itself, not an extra wrapper node.

Register every constant as a canonical symbol in its ordinary package scope
before checking any initializer. Reuse public/private visibility and direct
import availability. Do not create a parallel map that can bypass those rules.
The symbol is immutable and has its declared type, not a special runtime wrapper.

## Check static data without building an interpreter

After aggregate declarations have their fields, resolve constant types. Then
check dependencies using temporary visiting and completed sets. A completed
constant needs no repeated checking; encountering a currently visiting constant
is an initializer cycle. Forward references are valid. These sets are checking
state, not another persistent representation of constant values.

The static-expression walk accepts literals, grouping, arrays and tuples,
explicit record field values, and references to canonical constants. A direct
minus on a numeric literal is allowed. Calls, arbitrary arithmetic, loops, and
function-body execution are not. Even a call that appears pure is outside this
contract. Precomputed tables do not require the compiler to regenerate them.

Use ordinary expression checking for literal ranges, contextual element types,
record field resolution, and compatibility with the declared type. Retain its
checked integer and floating facts. Do not parse numbers a second time in the
backend or invent a second arithmetic evaluator.

Every stored struct field must be explicitly supplied, including nested records.
Ordinary record construction may run an omitted field's initializer; static
construction must not. After ordinary record checking, inspect its canonical
field facts and require complete explicit coverage. Supplying an explicit value
must not execute a field's default initializer.

### Type recursion and value cycles are different

Eligibility recursively admits integers, booleans, `f32`, `f64`, arrays, tuples,
and structs whose stored fields are eligible. Reject class handles, native
pointers, and reference fields, including when nested inside aggregates.

Track the current type path to terminate the eligibility walk. Revisiting a type
adds no new field obligations; the original visit must still inspect every field.
This permits a finite tree with an empty children array at its leaves. It must
not skip another field containing an ineligible handle. Existing layout checks
still reject impossible infinite inline layouts.

The separate constant dependency walk rejects `a` initialized from `b` when `b`
depends on `a`. Accepting recursive types does not relax that rule.

## Select canonical storage, not a package expression

Name checking admits constants as initialized read-only roots. Assignment must
reject them directly; do not apply an immutable local's first-assignment rule to
an already initialized declaration. Borrow checking retains the existing
`Mutable` permission gate.

Apply the same resolution to qualified constants. `tables.words` names a
module declaration when `tables` is a package qualifier; it is not a field read
whose receiver must be evaluated. Checking, lifetime selection, and lowering
must all agree on this canonical identity. Updating only expression checking
leaves borrowing or lowering capable of treating the qualifier as an object.

Add `StaticConstant` as a zero-operand, address-producing IR operation. Register
its symbol through the existing relationship operation, preserving reciprocal
uses and destruction behavior. Validation requires a live constant symbol from
the same analysis, the exact symbol type, and an address result. Keep the mutable
`Global` operation's separate contract intact.

Top-level lowering skips the declaration as executable code. At a use site,
select its static address. Ordinary aggregate reads borrow that storage with
read-only permission; explicit `copy` uses the existing recursive copy path.
Scalar reads remain scalar values. Do not add constants
to mutable-global effect tracking or startup default initialization.

## Emit backing that is never an owner

Emit file-scope `static const` objects. Integer spelling must reuse the existing
safe literal routine, including the signed minimum. Floating literals use their
already checked and width-rounded value and the backend's invariant round-trip
spelling; preserve negative zero.

C `const` objects are not generally C integer constant expressions. When one
constant initializes another, follow the checked declaration to its initializer
and emit the required literal data. Do not generate a startup assignment or rely
on C to implement Lyric's type and overflow rules.

Emit nested array backing before its parent descriptor. An array descriptor has
the ordinary data/length/capacity shape; static backing requires no second array
representation. Empty arrays use a null pointer and zero lengths, not a
nonstandard zero-length C array. Byte strings come from the lexer's decoded byte
payload, including NUL and non-UTF-8 bytes. Do not decode source text again.

Tuples follow component order. Struct initializers may name fields in any order;
emit them in actual layout order by matching checked field symbols. The recursive
initializer emits literal data and backing declarations, never calls, ownership
transfers, or runtime allocations.

Internal C reference parameters currently use unqualified pointers even for
Lyric read-only borrows. The static address boundary erases that C qualifier
while Lyric's semantic permission still prohibits writes. This is not permission
for trusted foreign code to mutate static objects. The backing itself remains
`static const`.

The ownership distinction is essential:

```lyric
const words: [u64] = [10u64, 42u64]
func example() {
    let cell = const ref words[1]
    assert(cell == 42u64)
    var copied = copy words
    copied[1] = 99u64
    assert(cell == 42u64)
}
```

The first acquisition adds no heap owner. The explicit copy recursively allocates
an independent ordinary array, whose normal cleanup can free it. Static
descriptors must never be transferred directly into that owner. Ordinary
aggregate reads and indexing do not implicitly copy the container; read-only
permission follows projected static storage. This is named constant backing,
not the fresh owned mutable storage of ordinary byte-string literals.

## Extract bits through ordinary typed calls

Register `F32Bits` and `F64Bits` as canonical builtin identities with ordinary
function scopes and one typed parameter each. Use existing argument-count/type
checking and call lowering. The argument is evaluated once; no new formatting or
conversion IR operation is needed.

The backend helper receives exactly `float` or `double`, copies its bytes with
`memcpy` into `uint32_t` or `uint64_t`, and returns them. Pointer type-punning can
violate C aliasing rules; a numeric cast computes a different value. Neither is
an acceptable implementation.

Existing target assertions establish numeric floating shape, not integer/float
byte ordering. The demonstrated helpers check the known representation of
`-2.5` before exposing bits and fail clearly on incompatible encoding. This is a
bounded compatibility check, not exhaustive proof of every target layout.

Normal call widening still applies: passing f32 to `f64_bits` extracts the
representation of the widened binary64 value. Use `f32_bits` for binary32 bits.
There is no reverse bit construction or general reinterpret cast here, and no
new guarantee that earlier computation or an ABI preserves a NaN payload.

## Exercises and completion

Start from accepted Chapter 22. Implement this chapter in the candidate compiler;
keep the public graders outside the solution and read-only during reconstruction.

1. Add syntax, canonical declaration collection, dependency checking, recursive
   eligibility, explicit-field checking, and ordinary visibility/permission rules.
2. Add static address lowering and validation. Audit unqualified and qualified
   reads and borrows, not just declaration admission.
3. Emit recursive static backing while retaining independent explicit copies and
   ordinary owner cleanup. Borrowed static storage receives no owner cleanup.
4. Add the two typed bit-extraction builtins and target compatibility checks.
5. The historical Edition 1 recipe is the complete command block in
   `graders/ch23/README.md`, run from the repository
   root with an absolute `DOTNET` executable and absolute `CANDIDATE_ROOT`. It
   builds Debug and Release and runs syntax, semantic refusals, module checks,
   all four execution layouts, and the allocation observation. Run the separately
   documented PEG command against the candidate, never a reference fallback.
6. Run Chapter 22's cumulative obligations through Chapter 21 and its focused
   Chapter 22 exercises. Their retained behavior remains required. Float
   formatting is still rejected; this chapter does not replace that milestone.

At chapter entry, adapt the existing public invocation recipe to the accepted
Lyric predecessor. Migrate its independent-copy controls to explicit `copy`;
preserve the zero-allocation borrow and allocating/freeing owner observations.
The .NET build details below are historical, not a required Lyric packaging model.

Every Chapter 23 check is retained. Required passes mean the documented exact
outputs and intended diagnostics, not arbitrary nonzero exits. The static-storage
grader redirects generated allocation calls to working counting wrappers: a
borrow-only case must make zero calls, while an owned-copy control must allocate
and free. It does not measure all process allocations or prove general leak
freedom. Source review must separately establish that static backing never enters
startup initialization or ownership cleanup.

In Edition 1, the public focused command block was run verbatim against the reference
implementation. The walkthrough's program, output assertions, and cleanup also
ran successfully; a later change only shortened its missing-environment message
and was shell-syntax checked, not re-executed. These agent-run checks do not
replace independent reconstruction, the human walkthrough, or human acceptance.

## Take it for a Spin

From the repository root, use an already built candidate. This creates and runs
one disposable local executable; it makes no network requests or installations.
Set the two paths explicitly. The trap removes only this temporary directory.

The following is the historical Edition 1 command recipe, with the Lyric
example updated to explicit copying. Its executable invocation remains to be
adapted at chapter entry; it has not been run for Edition 2.

```sh
set -eu
: "${DOTNET:?Set DOTNET to the absolute dotnet executable}"
: "${CANDIDATE_ROOT:?Set an absolute candidate root}"
COMPILER="$CANDIDATE_ROOT/compiler/bin/Release/net10.0/Lyric.dll"
WORK=$(mktemp -d "$PWD/ch23-spin.XXXXXX")
trap 'rm -rf "$WORK"' EXIT
cat > "$WORK/main.ly" <<'LYRIC'
struct Row { words:[u64], tag:i32 }
const table:Row = Row { tag:7i32, words:[10u64,42u64] }
const negative_zero:f64 = -0.0f64
func main() {
    let cell = const ref table.words[1]
    var copied = copy table
    copied.words[1] = 99u64
    assert(cell == 42u64)
    assert(copied.words[1] == 99u64)
    assert(f64_bits(negative_zero) == 9223372036854775808u64)
    println(to_string(cell))
    println(to_string(copied.words[1]))
}
LYRIC
"$DOTNET" "$COMPILER" "$WORK/main.ly" -o "$WORK/demo"
"$WORK/demo" > "$WORK/actual"
printf '42\n99\n' > "$WORK/expected"
cmp "$WORK/expected" "$WORK/actual"
cat "$WORK/actual"
```

Compilation does not run the program. Explicit execution prints `42`, then `99`:
the borrowed constant remains unchanged while its owned copy changes. The silent
assertion also checks the sign bit of binary64 negative zero. Cleanup occurs when
the shell exits. This walkthrough does not attempt to demonstrate float formatting.

## Historical Edition 1 verified boundary

The reference focused checks and retained Chapters 1–22 campaign passed. One code
review and one text review were completed, with required prose corrections applied.
A fresh confined student reconstructed the chapter from the accepted Chapter 22
prerequisite. This was setup-assisted reconstruction: a path-only Makefile adapter
and parent-run PEG checks supported the candidate without supplying target code.
The final focused, retained, and walkthrough receipts passed; failed earlier setup
attempts remain recorded. The passing student was stopped and its saved evidence
was audited without a new candidate run. Bill approved Chapter 23 and its human
walkthrough. Float-formatting integration remains separate future work.
