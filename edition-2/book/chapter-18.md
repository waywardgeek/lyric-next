# Chapter 18: Globals, Default Values, and Explicit Program Lifetime

## The existing model, with program-lived storage

This chapter extends existing vocabulary rather than adding a new ownership graph.
A package scope still owns each canonical `SemanticSymbol`. A global declaration
introduces a `Global` symbol with a resolved type and ordinary source visibility.
There is one binding regardless of how many functions or file-local aliases refer
to it. Packages do not become runtime objects.

An `IrKind.Global` node is a function-owned reference to that storage, not the
storage's owner. It carries the canonical semantic symbol through the existing
reciprocal symbol/IR relationship and produces an address. Returning from the
function destroys neither the global nor its current value. Ordinary reads,
copies, replacements, and explicit destruction continue to use the existing
ownership operations.

## Introduction

A public nullable logger is a reasonable shared binding. Requiring every function
to accept another parameter would not eliminate the shared state; it would merely
make its route longer. We want globals when the application genuinely has
program-lived state, without adding an invisible startup language.

That last boundary matters. A literal table often grows into validated data,
interned names, or linked objects. An ordinary initialization function can evolve
with those requirements. A declaration-time expression would instead require us
to define import execution order, initialization dependencies, and startup failure
handling. Here, the entry function makes those choices through ordinary calls.

## TL;DR

- Declare mutable global storage with `var name: Type`, optionally `pub`.
  There is no global `let`, inferred type, or initializer expression.
- Every global type must have a valid inert default. Initial state is valid storage,
  not a promise that the application is ready to use it.
- Scalars start at zero or false, nullable handles at null, and arrays empty.
  Tuples and structs default recursively. A named enum defaults to ordinal-zero
  variant only when that variant's payload is recursively defaultable.
- Nonnullable handles, storage borrows, and anonymous unions have no default.
  An empty array does not require its element type to have a default.
- Struct field-initializer expressions run during explicit construction, never
  during inert default initialization or array growth.
- Imports load declarations; ordinary calls initialize meaningful application
  state. Public globals obey the same module availability and package privacy
  rules as other declarations.
- There is no exit-time global release sweep. In-program replacement, local
  cleanup, explicit destruction, and ownership cascades still happen normally.

## Declare storage, not startup work

Extend both the PEG and the handwritten parser. Keep local declarations unchanged.
At top level, accept `var`, one name, a colon, and a type; reject an equals clause.
The resulting `Global` syntax has a name and annotation, plus visibility when
present, but no initializer child. Update tree fixtures as well as recognition
fixtures: accepting text does not prove the tree has the required shape.

Earlier parser fixtures sometimes wrapped expressions in top-level initialized
bindings. Move those expressions into function bodies. Do the same for negative
expression fixtures, or the new global restriction could reject the wrapper and
hide a broken expression parser.

During declaration collection, attach a global symbol through the existing package
scope operations and ordinary collision checks. Keep any collection worklist local;
do not create a second persistent global-name registry. Once aggregate declarations
are collected, resolve the annotation in its declaration scope and check the
resolved type's defaultability. That scope preserves the defining file's imports
and aliases. Enable nominal aggregate types at the type-reader boundary: primitive
success alone would otherwise conceal missing struct and enum admission.

## One predicate for inert defaults

Use `SemanticTypes.HasDefaultValue` for both global admission and array default
growth. There must not be a special globals-only definition of a valid value.

Walk inline stored components with a visited set. Scalars and nullable handles
terminate successfully. Arrays also terminate successfully: their default is an
empty descriptor, so no element is being constructed. Tuples recurse through their
components. Structs recurse through stored fields and reject storage-borrow fields.
For a named enum, inspect only the ordinal-zero variant's fields. A nondefaultable
inactive variant does not prevent that enum's default. Anonymous unions have no
selected default alternative; source ordering must not secretly choose one.

The visited set bounds traversal of the type graph; it does not replace finite
layout validation. Likewise, defaultability does not broaden array element-storage
admission. A test can use an already admitted tuple-wrapped enum without claiming
that direct enum arrays have become supported.

A struct field with an explicit construction initializer of seven still becomes
zero in an inert default. Explicit construction omitting that field still evaluates
its initializer afresh. Test this distinction with an initializer that prints a
marker: explicit construction prints once, while growth and regrowth print nothing.

## Cleanup-empty is not a source default

Keep `_empty()` and `_default()` distinct in generated C. A moved-from enum holder
can have an invalid tag that makes dropping it harmless. That holder is not a valid
observable default enum. Reusing it as one would expose invalid language state.

Emit `_default()` prototypes for defaultable aggregates. `DefaultExpression`
selects the proper scalar, nullable, empty-array, or aggregate expression.
`AggregateDefault` starts from cleanup-safe storage, initializes recursive
components, and publishes an enum's ordinal-zero tag after its payload is ready.
These helpers execute no user field-initializer expressions.

Runtime-debug deliberately retains its existing never-reused identity scheme and
nonzero null sentinel. The language default is null; its debug bytes need not be
zero. Do not redesign debug handles to simplify initialization. Production pointer
null and SoA zero handles already have their established representations.

Array growth uses the same default expression before publishing the new length.
Only newly live elements need initialization. Reserve creates capacity, not values;
regrowth must reset dirty removed slots. Nondefaultable elements may still be
pushed explicitly or removed by shrinking; default growth retains `LYR011`.

## Select a global address, then reuse value operations

Add `Global` to the shared symbol and IR vocabulary. A global-address node has no
operands, has an address result, and names a live global symbol of exactly its type
in the same analysis. Existing relationship methods reject foreign-analysis links;
operation validation rejects missing, nonglobal, or type-mismatched symbols.

In storage selection, recognize a resolved global before local storage lookup
or member-field selection. Create an address node linked through the symbol's
relationship operation. Do not register that address as a local owning temporary.
Ordinary aggregate reads borrow the selected storage; an explicit `copy` creates
independent storage. Counted scalar value holders retain their ordinary ownership
rules. Assignment selects its destination before evaluating the right-hand side
and uses ordinary replacement cleanup. The global remains the owner of its stored
aggregate; borrowing it does not create another owner or prolong its backing storage.

### Transfer into global storage without reviving old aliases

Use the whole-local owner-transfer rule introduced with aggregate ownership: an
eligible exact-type whole-local owner may supply a consuming assignment into a
global without a deep copy. The global destination is not itself a consumable
local. A borrowed or projected source still requires an explicit copy when an
independent owned value is needed. Capture the selected value and empty the source
holder before later cleanup can release it; empty cleanup storage is not an
initialized source value.

Unlike a return, this assignment can continue executing in the same function.
Track source availability through branches and loops. A transfer consumes the
whole local, assignment can restore its availability, and a join admits a later
read only when the local is available on every incoming path. Compute loop
availability to a fixed point before reporting diagnostics, including backedge,
`continue`, and `break` paths. Reinitializing the local does not revive references
into its old storage. A transfer preserves existing interior references to the
moved payload, but their validity now depends on the destination owner's lifetime;
replacing that global can invalidate them. Revalidate those aliases using the
existing lifetime rules.

This relocates the continuing-flow part of Chapter 25's accepted transfer lesson.
At chapter entry, relocate its applicable existing global-transfer and availability
checks with the teaching; do not add a separate test campaign or leave the later
chapter's old introduction as a contradictory construction prerequisite.

Package qualification is syntax, not a runtime receiver. Resolve `package.name`
through Chapter 17's access resolver before ordinary field checking. A recognized
but inaccessible package member must report denial, not fall back to object access.
Apply that distinction consistently in checking, provisional type hints, lowering,
and lifetime storage selection. Bare-name support alone misses qualified writes
and nullable comparisons whose expected type comes from a global field.

Collect canonical global declarations during the emitter's existing source walk,
including unused globals. Include their types in aggregate layout/helper discovery.
Emit one private C storage variable per binding and initialize it with
`DefaultExpression` before invoking the Lyric entry function. This is inert setup,
not an ordering contract for user initialization expressions.

The emitter distinguishes a raw pointer name from its dereferenced storage
expression. Assign the global address to the pointer name; loads and stores then
use the existing address-result convention. Assigning through the dereferenced
expression at this point would write a pointer into the value instead.

## Calls must preserve global lifetime effects

A stable global binding does not make the storage reachable through its value
stable. A helper can replace a global array or destroy an object held by a global,
invalidating a caller's outstanding element or field borrow.

Reuse canonical symbol roots in lifetime analysis. Export global mutations into
function summaries alongside existing formal and field effects. Call substitution
keeps an unmapped global root unchanged; it must not reconstruct it from a name or
map it to an unrelated argument. The existing fixed-point process propagates these
effects through forwarded and recursive calls.

Mutation summaries alone are insufficient. A helper may accept a reference parameter,
replace a global, and then use the parameter. Within that helper, the two roots may
or may not alias. Preserve a deferred alias obligation for formal/global pairs at
both obligation creation and summary export. At the caller, substitute the actual
argument and check the existing target/depth rules. Passing a reference into that
global must reject a stale use; passing unrelated local storage must remain valid.

For example, this helper replaces the global before using its reference parameter:

```lyric
var values:[i32]
func inspect(element:ref i32) {
    values = [9i32]
    assert(element == 4i32)
}
```

A caller with `var local = 4i32` can call `inspect(ref local)`: replacing `values`
does not invalidate `local`. But after `values = [4i32]`, a call to
`inspect(ref values[0u64])` must be rejected. The reference selects the old array's
actual element before the call; replacing the global drops that backing storage.
The helper's later read cannot be repaired by finding a new element at the same
index. Its deferred obligation becomes a concrete conflict when the argument is
substituted. The public graders retain both the unrelated-storage control and the
aliasing rejection, so a blanket prohibition cannot pass as the solution.

Do not turn these rules into a ban on mutation while any reference exists. Last
possible use remains the boundary. A borrow consumed before replacement or destruction
can be valid. Negative safety graders compile only and require the intended located
`LYC326`; a crash, parser error, or unrelated rejection proves nothing about lifetime.

## Program lifetime is explicit

Ordinary calls establish useful application state in entry-controlled order. A
nullable global may remain null until initialization succeeds. Cross-package callers
need both declaration availability and public access; an alias grants neither.

Replacing a counted global releases its previous value normally. If that was its
last owner, its final hook runs during the replacement. A second object left in the
global at return is not released by a generated exit sweep. Test those two events
separately with exact output: observing replacement cleanup must not be mistaken for
proof of shutdown cleanup, and deliberately absent shutdown cleanup is not a leak
freedom claim.

Applications may explicitly destroy roots when they need those effects. They are
not required to run a compiler-invented shutdown phase. Operating-system reclamation
at process exit does not promise application-level buffered-output flushing.

## Exercises and verification boundary

The Chapter 18 grader inventory is `graders/ch18/README.md`; it records commands,
mode options, comparison contracts, and retained cases. The implementation must pass
those checks and the applicable retained checks from earlier chapters. In the
original Edition 1 recipe, `make test` covered through Chapter 15; the Chapter 16
and 17 commands were separate.

Chapter 10's four historical blanket struct-default rejections are chapter-only.
Its `array_defaults.py --chapter-only` command preserves that earlier milestone;
the default runner retains the eight permanent checks. Do not require those four
historical restrictions of a Chapter 18 implementation. Chapter 18 instead retains
positive plain, empty, nested, and construction-initializer struct cases.

Implement the parser, canonical declaration/type admission, recursive defaults,
global address lowering/emission, and lifetime propagation described above. Keep
the same canonical symbol through unqualified and qualified access. Include the
validator contract, not just a working C example.

The following is the historical Edition 1 command recipe, not an executable
Lyric-candidate setup instruction. At chapter entry, align invocation and the
real-component IR adapter with the accepted Lyric predecessor while preserving the
existing cases and comparison contracts. The original recipe used an installed
.NET 10 SDK, already-restored offline assets, `cc`, Node, and local Peggy dependencies;
`--no-restore` did not supply missing assets. Do not download dependencies silently.

```sh
set -eu
DOTNET=/path/to/dotnet
for configuration in Debug Release; do
    "$DOTNET" build compiler/Lyric.csproj -c \
        "$configuration" --no-restore --nologo --tl:off
done
for config in Debug Release; do
    assembly="compiler/bin/$config/net10.0/Lyric.dll"
    python3 graders/ch03/recognition.py --fixtures \
        graders/ch18/syntax.json -- "$DOTNET" "$assembly" || \
        exit 1
    python3 graders/ch03/trees.py "$DOTNET" "$assembly" || \
        exit 1
    python3 graders/ch03/recognition.py -- "$DOTNET" \
        "$assembly" || exit 1
    python3 graders/ch18/global_declarations.py "$DOTNET" \
        "$assembly" || exit 1
    python3 graders/ch18/global_modules.py "$DOTNET" \
        "$assembly" || exit 1
    python3 graders/ch18/global_safety.py "$DOTNET" \
        "$assembly" || exit 1
    for grader in defaults globals; do
        python3 "graders/ch18/$grader.py" "$DOTNET" \
            "$assembly" || exit 1
        python3 "graders/ch18/$grader.py" --soa "$DOTNET" \
            "$assembly" || exit 1
        python3 "graders/ch18/$grader.py" --debug "$DOTNET" \
            "$assembly" || exit 1
        python3 "graders/ch18/$grader.py" --soa --debug \
            "$DOTNET" "$assembly" || exit 1
    done
done
python3 graders/ch18/global_ir.py --candidate-root . \
    --dotnet "$DOTNET"
DOTNET="$DOTNET" node tools/peg/test.mjs \
    graders/ch18/syntax.json
DOTNET="$DOTNET" node tools/peg/test.mjs \
    graders/ch03/cases.json
DOTNET="$DOTNET" node tools/peg/test.mjs
```

Each command must exit zero and report all its cases passing. Successful emitted-C
cases require the published exact stdout, empty stderr, and exit zero at both C
optimization levels. Runtime-negative default cases require the specified `LYR011`
and exit one; compile-only borrow negatives require the specified located `LYC326`
and empty stdout. The grader command itself succeeds only when those intended
rejections occur. Crashes, unrelated errors, and arbitrary nonzero exits do not count.

The original cumulative command was `make DOTNET="$DOTNET" PYTHON=python3 test`,
followed by the retained Chapter 16 and 17 commands in their grader inventories.
Their model/lifecycle and native CLI checks remain required when invocation is
migrated; timing experiments are not substitutes. The applicable syntax and
behavioral checks here are retained, not a temporary Chapter 18-only milestone.

These historical commands describe the focused Chapter 18 checks, not a
replacement for the retained prerequisite suite. Passing either group alone is
insufficient. The original review, clarification-assisted reconstruction, and
Bill's walkthrough acceptance are Edition 1 evidence; this revised Lyric teaching
has not been executed or accepted.

## Take it for a Spin

This is the historical Edition 1 walkthrough. At chapter entry, align its
candidate executable path with the Lyric build; the program and observations remain
the same. The original Release apphost required the .NET 10 runtime and `cc`.
`SDK_DIR` named the installed .NET directory. It used the candidate apphost, not an
installed `lyric` command, and wrote only to a new disposable directory.

```sh
SDK_DIR=/path/to/your/dotnet-directory
candidate="$PWD/compiler/bin/Release/net10.0/lyric"
work=$(mktemp -d)
cat > "$work/state.ly" <<'LYRIC'
var total:i32
func initialize() { total = 3i32 }
func add(amount:i32) { total = total + amount }
func main() {
    assert(total == 0i32)
    print("inert zero\n")
    initialize()
    add(4i32)
    assert(total == 7i32)
    print("initialized seven\n")
}
LYRIC
DOTNET_ROOT="$SDK_DIR" "$candidate" "$work/state.ly" -o "$work/state"
```

Compilation should exit successfully without output. It has not run the program.
Now execute it separately:

```sh
"$work/state"
```

Expect exactly these lines and exit zero:

```text
inert zero
initialized seven
```

The first assertion runs before application initialization. The second proves
that two ordinary functions update the same global binding. Neither import order
nor a declaration initializer determines the application's meaningful state.

Clean up only the directory created above:

```sh
rm -rf "$work"
```

This walkthrough was exercised against the original Edition 1 Release apphost
with exact stdout, empty stderr, and successful exit checks. That demonstration
and the subsequently recorded human acceptance do not establish execution or
acceptance of this revised Lyric chapter.