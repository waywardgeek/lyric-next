# Chapter 25 — Transferring Local Ownership

## Introduction

This chapter checks the integration of local ownership transfer already taught
with aggregate returns and global replacement. Historically, the explicit-copy
repair left a costly boundary: returning a named array required `copy`, even when
the function was finished with it. Edition 2 teaches eligible local-owner transfer
at its construction points; do not recreate that temporary restriction.

Unlike a return, assignment into a whole global variable lets execution continue.
Chapter 18 therefore introduces source availability across branches and loop
backedges alongside global transfer. Audit that analysis together with alias
expiry, ownership selection, and cleanup here.

In Edition 1, the implementation, published focused matrix, and retained checks
passed; the single code and text reviews completed, and Bill accepted the chapter
and walkthrough. No Chapter 25 reconstruction trial was claimed. Those receipts
do not verify an Edition 2 implementation or human walkthrough.

## TL;DR

- At an owning return or whole-global replacement, an exact-type, whole named
  local aggregate owner transfers implicitly. Parentheses do not change this.
- Fresh expressions already supply owned values. `copy value` supplies an
  independent aggregate value and preserves the source.
- Borrowed parameters, local aliases, fields, indexed elements, and globals are
  not eligible sources for implicit consumption. Use explicit copy where legal.
- Transfer consumes the source unconditionally. A later use is an error, never a
  request to silently change the earlier transfer into a copy.
- Whole-local assignment can initialize the consumed name again. Reading,
  borrowing, indexing, or modifying an element cannot do so. Every reaching path
  must initialize it before use, including paths through loop backedges.
- Old aliases do not retarget to the destination or revive after reinitialization.
- Existing cleanup and contained-reference safety rules still apply.

There is no new runtime owner type, shared aggregate backing, reference count for
array identity, or `move` keyword. Audit which existing storage
operation the checked source selects.

## Owners, aliases, and owning boundaries

A fresh array, struct, or tuple local owns its aggregate storage. A default binding
to existing aggregate storage is instead a fixed-target alias, as the earlier
aggregate construction teaches and Chapter 24 audits. Scalar and object-handle value behavior is unchanged.

```lyric
var global_path: [u8]

func publish() {
    let path = [47u8, 116u8, 109u8, 112u8]
    global_path = path
    // path is consumed here. Reading or borrowing it is an error.
}
```

The global receives ownership; the local's later cleanup must not free the same
backing storage. Replacing an already populated global releases its old value in
the normal way. Globals still have no implicit shutdown sweep.

Use `global_path = copy path` when both values must remain available. That is an
explicit cost decision, not a fallback chosen from later control flow.

The eligibility rule is deliberately small. Strip grouping from the source and
require a whole name resolving to a non-reference local, with the exact boundary
type. A field inside an owning struct is not a whole local. Neither is an array
element. A local alias remains borrowed even when its spelling looks like an
ordinary variable. A global is not a consumable local owner.

Preserve normal type admission before selecting transfer. A conversion that wraps
an array into another value is not permission to treat the array's storage as the
wrapper's storage. Preserve the stronger prohibition on borrowed-reference
results before reporting an explicit-copy requirement.

## Carry one checked decision into later phases

`SemanticFact.TransfersOwnership` is value-like checked metadata on the outer
boundary operand. It is not an owner registry or another symbol relationship.
The operand already identifies its canonical symbol. Marking the outer fact keeps
the decision visible for grouped operands such as `return (path)`.

In the checker, both return admission and whole-global assignment distinguish:

1. Fresh or explicitly copied values, which follow the existing owned-value path.
2. Existing storage that is a whole eligible local owner, which receives the flag.
3. Other existing aggregate storage, which retains the explicit-copy diagnostic.

Qualification does not change a global's identity. `state.saved` must resolve to
the same canonical global symbol used by the ordinary assignment logic. Do not
invent a second qualified-global transfer path.

## Continued execution needs an availability analysis

Returning ends the function. Global replacement does not. Clearing a descriptor
at runtime is therefore not enough: a subsequent `len(path)` must be rejected
before execution, including when it occurs on a later iteration of a loop.

Keep three facts separate:

- A cleanup holder says which value a cleanup operation owns.
- Storage expiry says which previously acquired aliases are invalid.
- Consumption says whether a source local may presently be used.

The lifetime graph already merges predecessor states and revisits backedges.
Extend that graph with a checker-local set of possibly consumed local symbols.
At a join, union the sets: if any incoming path consumed a name without resetting
it, a use is invalid. Do not use the source checker's earlier monotonic
initialization assumptions as a substitute for this fixed point.

Use graph events to check a name, consume an owner, and reset a whole local. The
Edition 1 implementation associated operations 22 (check), 23 (consume), and 24
(reset) with those actions through a checker-local symbol map. Those numeric tags
are historical representation choices; the analysis events emit no runtime instructions.

A use check is needed in both ordinary name evaluation and named storage
selection. Borrowed arguments and explicit references can select storage without
performing the ordinary value-read path. Cover `len`, indexing, calls, explicit
`ref` and `const ref`, and attempting to transfer the owner a second time.

Whole-name assignment is the exception for its destination only. It may select
the destination slot without reading the consumed old value. Evaluate and check
the right-hand side normally, perform replacement, and only then reset the local.
Thus `path = copy path` cannot repair a consumed `path`; its right-hand side is
already an invalid read. A new declaration inside a loop resets availability when
that declaration executes on each iteration.

A loop which consumes an outer owner and repeats without initialization is
invalid. A loop which initializes it on every path before the next use is valid.
A conditional transfer requires reinitialization on all relevant paths before
subsequent use. This is a conservative analysis, not a general last-use optimizer.

## Expire aliases without destroying the transferred value

For a checked transfer, `MoveAggregate` disarms the source's cleanup holder through
the existing move event. It also ends the source storage lifetime for existing
aliases, using the existing storage-expiry event, and records consumption.

Do not substitute ordinary replacement invalidation: that can affect descendants
without invalidating an alias to the descriptor itself. Transfer must invalidate
all aliases rooted in the old source lifetime. Do not run the transferred value's
finalizers as part of disarming its former local holder.

After `path = [9u8]`, a newly acquired alias may refer to the new value. An alias
captured before transfer stays invalid. Reusing the same variable name or storage
address does not restore the old relationship. Moving a wrapper also does not
extend the lifetime of references contained within it.

## Select the owner before emitting the existing transfer

The old lowering path read a named aggregate as an owned value, recursively
copying it, and then moved that copy into the return result. Seeing an IR move was
therefore not evidence of copy elimination.

In lowering, a flagged return with owned contents selects the original
storage and passes it to the existing `End` operation. A flagged global assignment
selects the original holder and passes it to the existing `Store` callback.
Unflagged expressions, including explicit copies, retain ordinary expression
lowering. Inline aggregates with no owned contents retain the ordinary value read;
there is no recursive backing allocation to eliminate in that case.

The existing transfer empties the source before later cleanup can release it
again. `Store` transfers the incoming value before releasing the destination's
old contents. Preserve that ordering and preserve old-value finalizer effects.
Do not add a parallel move emitter or bypass ordinary typed cleanup.

## Keep unrelated storage contracts intact

Native indexed aggregate reads remain detached values, not managed borrowing
sources. Package qualification is not a runtime receiver. In particular,
`ObserveArray` must establish an actual receiver fact before following the inline
struct or tuple projection branch. A package-qualified global has no such receiver;
let it reach canonical-symbol selection instead. The qualified-global regression
exposed a null assumption here; fixing the guard preserved the language contract
rather than changing the fixture's expected value.

## Verification and exercises

Audit admission, graph consumption/reset checks, alias expiry, and lowering
as separate checked steps. Preserve the purpose of the original negative baseline:
an obsolete explicit-copy refusal must not mask a missing use-after-transfer
check. Test successful reinitialization as well as refusals so an implementation
which rejects every loop cannot pass.

Use the public commands and comparison contracts in
[`graders/ch25/README.md`](../graders/ch25/README.md). These checks are retained:
return and global behavior, source restrictions, consumption through branches and
loops, finalizer hazards, and differential allocation. The allocation checks
instrument real generated-C allocator calls at both optimization levels. They are
not timing, process-memory, or universal leak-freedom measurements.

Cleanup hazards are compile-only. Require the intended located lifetime diagnostic;
a parser failure, crash, unrelated rejection, or arbitrary nonzero exit is not a
pass. Successful counted-leaf tests separately verify that transferring the source
does not finalize its leaves early, while replacing the destination does release
its former leaves.

Run retained earlier checks as well. Historically, Chapter 25 replaced exactly
two Chapter 24 ownership-boundary expectations: returning a local owner and
assigning a local owner into a global became successful cases. Edition 2 teaches
those rules earlier; reconcile the copied fixtures at their chapter entry, retaining
their purposes. Borrowed and projected source refusals remain. Do not broadly
weaken the old grader to accommodate the migration.

## Take it for a Spin

The command block below is the historical Edition 1 C# invocation recipe. At
chapter entry, supply the actual Lyric candidate invocation without changing the
program or comparison contract; this prose pass has not run it.

Use an already-built Chapter 25 compiler, its adjacent standard library, Bash,
and the local C compiler. Substitute the two absolute paths below. Compilation
creates only a temporary executable; execution writes one line to stdout, performs
assertions, and clears its global. It needs no credentials or network access.

```bash
set -euo pipefail
CANDIDATE=/absolute/path/to/candidate
DOTNET=/absolute/path/to/dotnet
compiler="$CANDIDATE/compiler/bin/Release/net10.0/Lyric.dll"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cat > "$work/main.ly" <<'LYRIC'
var saved: [u8]

func make_path() -> [u8] {
    let path = [47u8, 116u8, 109u8, 112u8]
    return path
}

func main() {
    let path = make_path()
    let snapshot = copy path
    saved = path
    // path is consumed. Only whole-local initialization may restore its use.
    path = [9u8]
    let current = path
    current[0] = 8u8
    assert(path[0] == 8u8)
    assert(saved[0] == 47u8)
    assert(snapshot[0] == 47u8)
    saved[0] = 33u8
    assert(snapshot[0] == 47u8)
    saved = []
    println("transfer, copy, and reinitialization passed")
}
LYRIC
"$DOTNET" "$compiler" "$work/main.ly" -o "$work/demo"
"$work/demo" > "$work/actual.txt"
printf 'transfer, copy, and reinitialization passed\n' > "$work/expected.txt"
cmp "$work/expected.txt" "$work/actual.txt"
cat "$work/actual.txt"
```

The exact one-line comparison and assertions must succeed. This walkthrough is
separate from the graders and from human acceptance. It demonstrates behavior,
not allocation counts or speed.
