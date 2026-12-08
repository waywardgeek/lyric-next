# Chapter 24: Explicit Copies and Default Borrowing

This chapter audits explicit copying and default aggregate borrowing already
constructed in the earlier chapters. It brings local aliases, call lifetimes,
ownership boundaries, and allocation observations together. Eligible whole-local
owner transfer is already part of that construction; there is no `move` keyword.

In Edition 1, reference regression campaigns and the single code and text reviews
were complete at their recorded scope. The final native-argument correction had
targeted Debug and Release verification; the full cumulative run predated that
narrow repair.
The isolated student trial was stopped at Bill's direction after an authorization
failure. It is incomplete, not a reconstruction pass. The practical walkthrough
passed against the Edition 1 reference compiler. Bill reviewed and accepted Chapter 24
and its walkthrough and authorized the scoped local chapter commit.

Edition 2 teaches these rules at their original construction points rather than
asking the builder to implement implicit copies and repair them here. The original
receipts do not certify this Lyric implementation. The
[development record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/explicit-copy-fixit-plan.md) preserves the checks,
corrections, and verification limits.

## Introduction

The numerical-library reconstruction exposed a costly default. A student could
borrow a record containing digit bytes, then read one byte through an ordinary
field-and-index expression, and nevertheless copy aggregate storage along that
path. Repeated length queries could also allocate and release copies. The code
looked like observation, but the selected value operations did more work.

This was not simply a missing optimization. The previous language semantics made
ordinary aggregate reads independent values. Eliminating a copy indiscriminately
could change what an expression observes when a later operand mutates its source.
We needed an explicit contract, not an optimizer that sometimes guesses intent.

The correction reuses the existing machinery: owned aggregate storage, fixed
nonowning references, recursive copies, typed cleanup, and stable-storage lifetime
analysis. It does not introduce shared array backing, copy-on-write, garbage
collection, or escaping references. Numerical algorithm efficiency remains a
separate concern; eliminating accidental copies does not establish C performance
parity.

## TL;DR

- Ordinary local bindings of existing writable arrays, structs, and tuples select
  bounded, fixed-target aliases. They do not create independent aggregate copies.
- Fresh aggregate results and explicit `copy` results create owned local storage.
  Such aggregate `let` owners are writable. Scalar `let` permissions do not change.
- Assignment through an aggregate alias replaces or modifies the original storage;
  it does not redirect the alias to another owner.
- Ordinary declared aggregate parameters borrow for non-foreign functions. Scalar
  and object-handle parameters retain their value behavior. Explicit `ref` and
  `const ref` remain available, including explicit scalar-reference acquisition.
- `copy expression` requests the existing recursive independent aggregate copy.
  Class-reference leaves and reference-valued fields still refer to their original
  objects or storage; copying a wrapper does not prolong its referents' lifetimes.
- Eligible whole-local aggregate owners transfer their holder on return or whole-
  global replacement. Borrowed or projected storage requires explicit `copy` to
  supply an independent owner. Fresh owned results need no extra keyword.
- `len` and scalar observations select storage without copying whole containers.
  Operand order and invalidation checks remain part of the language contract.
- Transfer consumes the eligible local owner; continuing execution must respect
  its availability. There is no implicit “move if possible, otherwise copy” fallback.

## Storage first, ownership second

An aggregate owner is responsible for releasing its aggregate contents. A borrow
identifies storage but does not become another cleanup owner. Keep those two facts
separate when extending the compiler: a lifetime-analysis storage identity is not
a reason to allocate a runtime owner.

Consider an owner initialized with an array and a second local initialized from
that owner. The first local owns fresh storage. The second local aliases the
first's descriptor. Writing an element through either path affects the same
array. Assigning a new array through the alias replaces the original descriptor.
The alias still denotes that same storage location afterward.

This is deliberately not Python-style rebinding. The target of the alias is fixed.
To obtain independent mutable storage, initialize the second local with an
explicit copy instead. The copy recursively duplicates nested array, tuple, and
struct storage according to the existing value-copy rules.

A readonly path cannot silently become a mutable alias. Use `const ref` when the
operation should observe protected storage, or explicitly copy it when independent
writable storage is required. Readonly permission is not a snapshot, exclusivity,
or a lifetime extension: another permitted path may still mutate the referent.

## Choose the operation in semantic analysis

Determine local and parameter modes from canonical semantic facts, not separately
from spelling at each call site. For locals, distinguish existing storage from
fresh owned expressions. Names and stored field/index projections can denote
existing storage; calls, constructions, and `copy` produce owned results. A field
selected from a freshly returned record must retain the actual enclosing owner,
not pretend that it is a field of a caller-owned local.

Ordinary aggregate parameters use reference mode centrally. Apply that same fact
to separate declarations and implementations, generic specializations, method
calls, lifetime analysis, and lowering. Keep foreign declarations separate: C
struct-by-value transport and explicit writable byte-buffer acquisition do not
change merely because ordinary Lyric parameters now borrow.

Admit an existing argument only with the required permissions and exact type.
Fresh aggregate arguments need bounded temporary storage. Do not require users to
invent a local merely to give a temporary an analysis identity, and do not omit
its dependencies because it has no named symbol.

## Observe without copying—and without healing invalidation

Selecting storage and reading a value are distinct operations. A length query can
observe the selected array descriptor. A scalar index or inline-field read can
select its container and load the scalar without recursively copying unrelated
contents. Explicit `copy` still follows the owned-value path exactly once.

Evaluation order matters. Select a container before evaluating an effectful index.
A stable named array descriptor may remain valid while that index changes or grows
its backing; the subsequent read observes the current original storage. But an
inner descriptor stored inside an outer array may itself become invalid when the
outer array grows. That program must be rejected if the selected descriptor is
used afterward. Recomputing its address would incorrectly hide invalidation.

Reference-valued fields add another distinction: observing the wrapper is not
sufficient when the scalar read dereferences a stored reference. The analysis must
observe the selected referent as well. Recursive copies of such wrappers must
preserve these dependencies, not discard them while duplicating the wrapper's
value storage.

## Bound temporary arguments to the operation

Capture argument addresses left-to-right. After all arguments have been evaluated,
read the contained-reference slots used to map callee effects. A later argument
may legally update a slot in place; it may not invalidate an earlier selected
address and then have that invalidation forgotten.

A fresh argument has a checker-local storage root keyed by its expression. Its
optional cleanup holder remains a separate fact: even an integer array with no
counted contents needs a storage identity. Reuse existing contained-reference
slots and mutation/use propagation rather than creating a second lifetime model.
Temporary-only roots must not be published as symbolic caller parameters or
globals. When a dependency would escape through a summary, preserve its expired
state rather than silently dropping it.

For an ordinary or method call, retain the fresh owner through argument evaluation,
callee effects, and result capture. Release it before subsequent caller use.
Borrowing a projected field of a fresh record requires releasing the enclosing
record owner, not guessing ownership from the final field address. Named caller
storage is not released at call end. Expanded generators differ: their fresh
argument owners survive across yields until the expansion exits.

Lowering and analysis must agree about this boundary. Eventual cleanup at the
surrounding scope is not enough: delaying a finalizer can conceal an invalidation
that should occur at call completion. Use the existing typed release-and-empty
operation so later scope cleanup cannot finalize the temporary twice.

## Make ownership crossings explicit

At a return or whole-global replacement, distinguish an eligible whole-local
owner from a borrow or projection. The local owner transfers its holder and is
consumed; borrowed parameters, projected fields, and global sources require
explicit `copy` when an independent owner is needed. Resolve qualified globals
to their canonical symbols. Fresh constructions, call results, and explicit
copies already supply owners. Ordinary aggregate fields remain owned storage;
they do not become implicit reference fields. For continued execution after a
transfer, use the availability analysis taught with globals in Chapter 18: safe
cleanup of an emptied holder does not make a subsequent read legal, and
reinitialization does not revive an old alias.

Keep existing diagnostics meaningful. A value containing forbidden escaping
borrows must still receive its established lifetime/escape rejection. A nominal
type mismatch remains a type mismatch. Ownership-boundary diagnostics must not disguise
those errors. The standard library follows the same transfer and explicit-copy
rules as application code; it has no exemption for byte arrays.

## Build the change through the existing compiler

Start with recognition, but do not mistake recognition for ownership semantics.
Reserve `copy` in the lexer and admit it through the ordinary and header-expression
prefix rules in both parsers. Reuse the unary syntax node. In semantic scheduling,
propagate the expected type into its operand so typed empty aggregates continue to
work. Its checked result has the operand's type. Lower it through the existing
owned-expression path: that path already performs recursive aggregate copying.
Adding another `Copy` afterward would duplicate the work.

Next decide whether an initializer denotes existing storage. `ExistingStorage`
follows checked names and stored field/index projections, not source spelling.
A field of an existing record is storage; a field of a freshly returned record has
a temporary owner. Pair that classification with `AggregateStorage`, which covers
arrays, tuples, and nominal structs rather than ordinary class handles. After
ordinary type admission, require the initializer's type to equal the local's
resolved type before selecting a default borrow. An admitted payload conversion,
such as placing an array into an enum variant, constructs a new owned value; the
array's address does not contain that enum. Omitting this exact-type check caused
an IR `Borrow` type-preservation failure even though the conversion itself was
valid. Retain a test that mutates the source array after wrapping and observes the
independent payload. Native indexed reads are another boundary: they produce
detached values under the native contract, including inline field projections.
Exclude those paths with `NativeStorageIndex`; unchecked native addresses cannot
become managed aliases through the default rule. Carry that distinction into
lowering as well: when selecting a native indexed value for a borrowing call,
evaluate its pointer and index once, read the value into typed temporary storage,
and borrow that temporary. Continue nested inline projections from the detached
temporary, not from the native address. Register it with the same computed-owner
collection used for other fresh arguments. Native assignment still selects the
native address; detachment applies to value selection, not assignment targets.
Retain whole-struct and nested-struct call tests whose callees mutate their
parameters and whose native backing remains unchanged.

Use these facts when creating the canonical local symbol. An alias is a reference symbol
with fixed-target permission; a fresh or copied aggregate local is an owning,
writable symbol. Lower the former by selecting storage and binding its address,
not by evaluating an owned copy and borrowing that copy.

Make ordinary parameter defaults canonical during signature construction too.
Call admission, generic specialization, separate declarations and implementations,
method capture, and generator expansion must consume that mode. Do not infer it
only at call sites. Preserve foreign signatures and foreign explicit-acquisition
rules: C struct-by-value and byte-buffer contracts are separate from ordinary
Lyric parameter defaults. Preserve exact aggregate types and readonly permissions.
An ordinary type mismatch must not become an explicit-reference diagnostic merely
because the parameter now borrows.

Before admitting computed arguments, extend the existing lifetime paths to identify
either a real symbol or a temporary expression. `AcquireTemporary` creates that
analysis path and attaches the expression's contained-reference slots. It does not
create a runtime owner. Existing cleanup holders remain authoritative where a
value actually needs cleanup; a temporary integer array still needs storage
identity even if that cleanup-holder mechanism does not track its contents.
Copying a wrapper must snapshot its contained-reference dependencies as well as
copying its runtime fields. Projecting a reference-valued field observes the
referent, not merely the wrapper containing its address.

In lowering, `SelectStorage` supplies the selected location. Its optional owner
collector records a computed enclosing owner while traversing projections.
`BorrowArgument` makes the selected storage addressable where necessary and passes
the fixed address. Ordinary calls, methods, and constructors collect these owners
separately from the argument addresses. Capture the result, then release computed
owners in reverse order with the existing typed release-and-empty operation.
Participant-specific cleanup remains separate; a constructor's exclusion from
that cleanup must not exclude its temporary argument owners. Verify with a
finalizer counter immediately after construction, not merely at scope exit.
Analysis must apply the corresponding finalizer effects after registering the
result too. Generator expansion retains its fresh argument
owners until expansion exit instead; applying ordinary call cleanup at a yield
would destroy live storage.

Finally make cheap observations select storage rather than evaluate an owned
container value. `len`, scalar array indexing, and scalar inline-field reads use
the selected descriptor or field. A dotted package-qualified global is not a
runtime field receiver. Require checked value facts for both the selected member
and its receiver before entering the inline-field observation path. Member syntax
also occurs in public class construction, where the callable/type name need not
have an ordinary value fact. Leave those forms to the existing general traversal
and canonical declaration lookup; dereferencing a missing fact here caused a
compiler crash in the retained package-construction observer.
Their lifetime traversal must match evaluation
order: observe the container location, evaluate index effects, then validate and
read that location. Growing the backing of a stable named descriptor differs from
growing an outer array that contains the selected inner descriptor. The former
can leave the descriptor usable; the latter can invalidate its address. Do not
repair invalidation by reacquiring a new address after the effect.

Audit ownership boundaries after ordinary type and escape checks. Preserve
eligible whole-local transfer, clearing the source holder before cleanup, and
require explicit `copy` for borrowed or projected sources that must become owners.
Resolve qualified globals to their actual symbols. Preserve fresh-result transfer,
owned fields, and continuing-flow availability. Never silently fall back to copying
when a source is ineligible for transfer. Chapter 25 integrates the existing
transfer checks rather than introducing a second ownership policy.

## Verification and integration exercises

The public focused graders and their comparison contracts are documented in
[`graders/fixit-copy/README.md`](../graders/fixit-copy/README.md). They cover syntax,
explicit copies, fixed local aliases, parameters and generators, intended lifetime
rejections, owned-return/global boundaries, and generated allocation/release
observations. Their fixture identifiers are retained regression identifiers.

The allocation checks compare real generated-C allocator calls at both C
optimization levels and all four runtime layouts. They distinguish borrowing from
an explicit-copy control and check cleanup balance. They do not measure whole
process memory, prove universal leak freedom, or establish a speed ratio.

### Construction exercises

1. Audit the existing reserved unary `copy` prefix in both recognizers, its
   expected-type propagation, and owned-result lowering. Preserve nested
   independence and once-only operand evaluation.
2. Check that existing writable aggregate locals are fixed-target aliases. Keep
   fresh and explicitly copied results as writable owners. Preserve readonly paths and
   scalar value behavior. Test replacement through an alias, not only element
   mutation: replacement must change the original storage.
3. Check lifetime paths for checker-local temporary identities and preserve
   contained-reference slots through construction, copying, and projection.
   A temporary without a counted-content holder must still have a storage identity.
   Reject the published invalidation cases with their intended diagnostics; never
   execute a known unsafe negative fixture to see whether it happens to crash.
4. Audit canonical aggregate parameter modes in ordinary, split, generic, and
   method calls. Preserve foreign admission and scalar-reference rules. Capture
   arguments once in source order. Release fresh ordinary-call owners after result
   registration, but retain generator argument owners through expansion exit.
5. Select storage for length and scalar observations. Run the differential
   allocator controls: removing visible copies without checking their generated
   allocation effects is insufficient. Preserve the explicit-copy positive control.
6. Audit returns and whole-global replacement, including qualified globals.
   Preserve eligible whole-local transfer and require explicit copying for borrowed
   or projected sources needing ownership. Preserve escape diagnostics, fresh-result
   transfer, owned fields, and continuing-flow availability. There is no `move` keyword.

The following is the historical Edition 1 execution recipe. At chapter entry,
align the existing graders and invocation with the accepted Lyric predecessor;
replace the superseded all-named-returns-require-copy expectations with the already
accepted local-transfer contract. Preserve diagnostic and allocation-control
purposes; do not add gates or treat the old commands as a ready Lyric launcher.

Historically, run from the repository root with Python 3, the existing .NET runtime, a working
C compiler, and the candidate's standard library adjacent to its compiler. Set
`DOTNET` and `COMPILER` to absolute paths as described in the public grader README.
After chapter-entry reconciliation, run its complete public **Commands and pass
conditions** block. The
existing Node/Peggy installation is required for the final grammar command; missing
prerequisites are blocked checks, not passes. Every command must exit zero and
complete every case. The block includes all retained focused checks introduced by
this fix-it; none is chapter-only.

When migrating earlier fixtures, preserve their behavioral purpose and expected
results. An independence fixture gains explicit `copy`; an actual readonly test
uses readonly storage; a formerly legal identifier named `copy` is renamed. A
lifetime rejection must still reach the intended lifetime check rather than pass
because parsing now fails. Investigate structural observer assumptions separately:
a fresh call argument's cleanup boundary legitimately differs from the enclosing
condition's cleanup boundary.

Before this chapter is complete, run the four named suites in
`graders/fixit-copy/README.md` under “Retained regression entry point” against the
independently supplied candidate, plus the existing `make test` Chapters 1–15
suite. The visible `regressions.json` inventory gives the exact later behavior,
supplemental layout, source-model and syntax commands. Preserve each exit/log
receipt; every required check must pass. Record independent review and
reconstruction evidence separately. The copy/paste practical
walkthrough below was executed successfully against the Edition 1 reference. A passing focused grader is not a substitute for
those unfinished steps. Historical failures, corrections, and
verification scope remain in the
[development record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/explicit-copy-fixit-plan.md).

## Take it for a Spin

This is the historical Edition 1 walkthrough recipe, not an Edition 2 execution
receipt. Its original fix-it compiler requirement is superseded by the borrowing
behavior already constructed in the revised predecessor.
It writes and executes only a disposable local program; it needs no credentials,
network access, or installation. From the repository root, set the two absolute
paths for your candidate and existing .NET runtime. The candidate's standard
library must be adjacent to its DLL, and native compilation requires a C compiler.

**Execution status: verified against the current Release build.** The block ran
with only its two tool paths substituted, using a disposable copy of the built
compiler and adjacent library. Its exact output comparison passed, and temporary
files were cleaned up. This is agent-executed evidence, not human acceptance.

```sh
set -eu
DOTNET=/absolute/path/to/dotnet
COMPILER=/absolute/path/to/candidate/compiler/bin/Release/net10.0/Lyric.dll
WORK=$(mktemp -d "${TMPDIR:-/tmp}/lyric-copy-spin.XXXXXX")
trap 'rm -rf "$WORK"' EXIT
cat > "$WORK/main.ly" <<'LYRIC'
func change_first(values: [i32]) {
    values[0] = 9
}

func main() {
    let original: [i32] = [1, 2]
    let alias = original
    let snapshot = copy original
    change_first(alias)
    println(f"original={original[0]} snapshot={snapshot[0]}")
    alias = [7, 8, 9]
    println(f"original-length={len(original)} snapshot-length={len(snapshot)}")
}
LYRIC
"$DOTNET" "$COMPILER" "$WORK/main.ly" -o "$WORK/demo"
"$WORK/demo" > "$WORK/actual.txt"
printf 'original=9 snapshot=1\noriginal-length=3 snapshot-length=2\n' > "$WORK/expected.txt"
cmp "$WORK/expected.txt" "$WORK/actual.txt"
cat "$WORK/actual.txt"
```

The first line demonstrates mutation of the caller's storage through an ordinary
aggregate parameter. The second demonstrates fixed-target alias assignment: the
alias is not redirected to a different array. The explicit snapshot retains its
original independent storage in both cases. This output does not measure allocation
cost; run the separate allocator grader for that evidence. The trap removes only
the temporary directory created by this block. Human acceptance remains separate
from automated execution.
