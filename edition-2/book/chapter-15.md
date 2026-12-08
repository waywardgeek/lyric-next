# Chapter 15 — Tagged values and patterns

The model builds on the [nominal-type relationship](figures/ch08-relationships.md),
[canonical component figures](figures/ch10-relationships.md)
and [specialization figures](figures/ch11-relationships.md). Their relationships
are not drawn again here. The [Chapter 15 relationship companion](figures/ch15-relationships.md)
identifies the changed roles and current field names.

**SemanticSymbol** now represents nominal enum declarations and their variants,
in addition to the earlier declaration kinds. An enum owns a member scope; that
scope owns its variant symbols. Each variant owns a member scope containing its
payload fields. These are the existing reciprocal symbol/scope relationships,
not a separate variant registry.

**SemanticType** supplies canonical nominal enum identities and structural union
identities. A union owns component occurrences, not the shared component types.
The existing component links maintain reverse dependencies so retiring an
alternative invalidates the union that depends on it.

**GenericSpecialization** now owns a concrete declaration, which may be an enum
or a function. Its ordered type bindings and cloned syntax retain their existing
ownership. A concrete enum is not a callable and must not enter function lowering.

**SemanticFact** records the actual resolved variant, payload field, local binding,
or canonical type on the original syntax. **IrNode** uses those existing symbol
and type links to represent construction, tag tests, and payload copies.

## Introduction

A result sometimes contains a useful value and sometimes describes why there is
no value. A tag makes that distinction part of the type instead of a convention
between an integer flag and some unrelated fields. Patterns let the caller inspect
the tag without reading inactive storage.

This chapter constructs named enums, generic enums, anonymous unions, and copied
pattern bindings. The interesting work is not emitting a C `union`. It is keeping
canonical identity, exhaustive selection, ownership, and lifetime effects in
agreement as tagged values contain other values.

Explicit borrowed-payload patterns are deferred. A binding in this chapter copies
its selected value: an array gets independent value storage, and a counted handle
acquires an owner. Do not implement an undocumented reference pattern as an
ordinary copy or relax the existing rules for interior borrows.

## TL;DR

- Named enums distinguish alternatives by their actual declaration symbols.
  Anonymous unions distinguish alternatives by canonical payload types.
- Anonymous union identity is an unordered, flattened set with duplicates removed.
  A singleton is its sole type. Internal tag order is not a source-language promise.
- Evaluate the subject once. Test every enclosing tag before reading its payload.
  Install copied bindings only after the whole structural pattern succeeds.
- All matches are exhaustive, including statement matches. Guarded rows do not
  prove coverage. Use an explicit wildcard arm for intentional inaction.
- Alternatives share one body and must bind the same names with exactly the same
  canonical types. The first structural alternative selects the shared guard once;
  a false guard continues to the next arm, not the next alternative.
- Static ownership and effect queries inspect every possible payload. Runtime
  copy/drop helpers inspect only the active payload.
- Follow inline enum, union, tuple, and struct edges when checking finite layout.
  A nullable or empty alternative does not make an infinitely sized union finite.
- Forward declarations are provisional. Validate completed storage after fields
  resolve, and revisit types created by generic specialization before effects.

## Build named alternatives from existing declarations

Start with declarations such as:

```lyric
enum Inner { Empty; Number(value: i32) }
enum Outer { Missing; Wrapped(value: Inner) }
```

Register enum shells before resolving fields, so `Outer` can refer to `Inner`
regardless of their order. Create variants in the enum's member scope and payload
fields in each variant's member scope. Reuse normal duplicate-name checks and
reciprocal scope membership. Derive a variant's ordinal from its live declaration
order; do not store an additional authoritative tag number or search generated C
names to recover its identity.

Resolve constructors to actual variant symbols. Ordinary lexical names win in
expressions. Otherwise a direct expected enum supplies the variant; without that
context, exactly one accessible enum or enum template must supply the name.
Ambiguity requires qualification. A missing variant in an expected enum must not
fall back to an unrelated enum. Payload-free variants allow both `Empty` and
`Empty()`; a bare payload-bearing variant is not a function value.

Qualification bypasses a same-named local. Explicit generic arguments select the
written specialization before contextual inference. Pattern lookup is different:
it uses the matched enum, not global unique-name discovery. A plain name that is
not a variant introduces a new binding; it does not compare against an existing
local. Normal no-shadowing rules still apply. Constructor-shaped or qualified
patterns cannot silently become bindings.

Keep diagnostics at the right boundary. Unknown names, ambiguous alternatives,
missing payloads, wrong nominal owners, and payload arity errors are different
failures. A parser rejection or compiler exception is not evidence that the
intended semantic restriction works.

## Specialize enum templates without a second cache

Generalize the existing specialization's concrete `Function` relationship to
`Declaration`, constrained to the template's declaration kind. Preserve both
ends, construction refusal, and explicit destruction. Filter callable consumers
so they see function specializations only.

A concrete enum specialization owns cloned declaration syntax, concrete variants,
and resolved payload fields. Bind type parameters through its real member scope.
Expose those type bindings to resolution without exposing payload fields as
ordinary lexical variables.

Use the existing key: template identity plus ordered canonical arguments. Publish
the concrete identity in the cache before resolving recursively referenced fields.
An exact recursive instance then reaches finite-layout checking instead of cloning
forever. Check the cache before the existing expansion-depth bound; changing-type
expansion still needs that bound.

Lazy specialization must not make declaration validity depend on use. Validate
unused template headers for duplicate parameters, duplicate variants, duplicate
fields within a variant, variant/parameter collisions, and an empty alternative
set. Do not instantiate an unbound `T` merely to perform those header checks.

For constructor inference, choose the unique variant declaration name first.
Do not use payload compatibility to choose among ambiguous names. Check arguments
once, left to right, then match their canonical types against parameter syntax.
Repeated type variables must agree exactly. When matching an applied generic enum,
require the same actual template and recursively match its ordered specialization
bindings. Two unrelated templates with identical fields are not interchangeable.
A payload-free generic variant needs enough contextual information to determine
its arguments.

## Canonicalize anonymous unions

Read every written alternative normally. Flatten nested unions with a temporary
worklist and remove duplicate canonical identities. If one identity remains,
return it directly: `T | T` is `T`, not a one-tag wrapper.

For two or more alternatives, use the analysis's canonical type buckets. An
order-independent hash selects a bucket; exact membership comparison establishes
equality. A hash collision is not identity. Retain one internal component order
for the canonical instance and use that order consistently in IR and C helpers.
Do not expose its order as a language guarantee.

Generalize a component occurrence's parent from `Tuple` to `Container`. Tuples
still compare ordered positions; unions compare sets. Both own their occurrence
links and maintain the component's reverse dependency. Destroying a container
removes its links but does not destroy shared alternatives. Retiring an alternative
invalidates dependent containers. Reject foreign-analysis components before
publishing relationships.

Named enums remain useful even when payload types are equal: `Width(i32)` and
`Height(i32)` are distinct variants. An anonymous `i32 | i32` cannot express that
distinction because duplicate alternatives collapse.

## Separate injection from widening

Expected-type boundaries may wrap a value into an enum's single-payload variant
or a union alternative. The implemented selection policy admits identity or one
direct nullable conversion, and requires exactly one compatible candidate.
An exact candidate does not outrank another nullable-compatible candidate.
No context means no invented tagged type. Reference arguments still require exact
storage identity; never point a reference argument at a wrapped temporary.

Keep this policy separate from arithmetic widening. Do not search speculative
numeric conversions or recursive wrapping chains to find an alternative. Evaluate
the source once, convert it to the uniquely selected payload type, transfer its
owner if necessary, and construct the tagged destination.

Union-to-union widening is a different operation: every source alternative must
occur identically in the destination. Lower a branch for each possible source tag,
extract that exact payload, and construct the destination using its corresponding
component index. Existing structured `If`/`Yield` joins carry the destination
value. Never inject through the general compatible-candidate search: a valid
subset conversion must remain valid even if standalone payload injection would
be ambiguous. Never copy tags numerically between differently ordered unions.

## Admit storage only after following its real dependencies

Use a shared stateless union-storage predicate in semantic checking and IR
validation. It traverses tuple components and completed struct fields, preserving
the supported leaf restrictions. An ordinary nonowning handle or explicit
reference field cannot become persistent tagged storage just because a tuple or
struct hides it. Counted handles, including nullable counted handles, are owners;
they are a different case.

Enum payload validation walks completed struct fields and tuple components too.
Do not conflate enum leaf policy with union alternative policy. A union has its
own admission contract; applying the enum leaf rules again inside it caused a
real regression for a unit-valued union. Keep that boundary explicit.

Type admission and finite layout answer different questions. Check finite layout
with active and complete sets. Follow inline tuple/union components, nonreference
struct fields, and every enum variant field. Encountering an active type is a
cycle; encountering a completed type is harmless reuse. Array descriptors and
object handles stop inline traversal. Test direct, mutual, and generic cycles,
including a specialization first encountered in a function body.

A forward struct can initially have no resolved fields. Therefore initial type
reads cannot be the final proof of storage validity. After declared fields resolve,
validate completed enum payloads. After checking bodies and creating their generic
instances, traverse the authoritative canonical type collection and validate union
storage before lifetime-effect analysis. This is a read-only enumeration, not a
second registry of types awaiting checks.

Semantic queries must also see through wrappers. Extend contained-borrow,
owned-content, and contained-class traversals through enum fields and union
components. A new kind falling through a permissive default is a safety risk.
Tagged values have no source default: an internal empty cleanup tag is not a
usable initialized value. Propagate nondefaultability through tuples. Array
shrinking remains legal; growth requiring such a default fails before publishing
new elements, in both safe and unsafe modes.

## Check patterns before lowering them

Resolve the structural shape recursively. A nested enum pattern records its
actual variant and checks nominal owner and arity. A typed pattern
`binding: Type` selects an exact canonical union alternative. Tuples require
exact shape. Literal leaves record checked values, not generated spellings.
Then register true binding leaves as immutable locals in their real scopes.

Use the same locals across an arm's alternatives, after checking identical names
and canonical types. Payload positions may differ. Do not duplicate the body or
create a second persistent binding inventory.

Ordinary whole-value names work at roots too. They copy the whole enum, tuple,
union, or admitted leaf subject, unless an enum variant takes precedence. Preserve
reference-target provenance when copying a tuple containing existing local borrows;
a correct runtime copy is not sufficient lifetime analysis.

Integer patterns reuse checked integer literals with the component's context,
including signed minimum and exact suffix compatibility. Boolean leaves require
boolean types. Null leaves require nullable types and lower to the typed empty
handle, not a hardcoded pointer or index sentinel. String leaves match decoded
`[u8]` bytes: compare length first, then bytes. Embedded zeros and UTF-8 are data;
do not use C string functions or descriptor identity. No comparison-literal array
is needed, though selection of an owning payload may itself make a copy.

### Prove coverage with correlated rows

Represent unguarded pattern alternatives as rows and the current product of types
as columns. A wildcard or a true whole-value binding is unrestricted. An entirely
unrestricted row covers the remaining product immediately.

Otherwise specialize the first column and retain each selected row's tail:

- Expand tuple columns into their component columns.
- For booleans, require coverage for both values.
- For enums, require coverage for every variant and prepend its payload columns.
- For unions, select rows matching each exact typed alternative, or unrestricted
  rows, then check the remaining columns.
- For integers, split only on distinct constants that actually occur. Include
  unrestricted rows in every split. Unless the distinct constants exhaust the
  finite integer domain, also check the residual category using unrestricted rows.
- For strings and nullable domains, literal samples do not prove exhaustion;
  require unrestricted coverage of the remaining values.

No rows means failure. No remaining columns with at least one row means success.
Do not check each tuple column independently: `(true, true)` and `(false, false)`
mention both booleans in both columns but omit the crossed pairs. Guarded rows
never establish coverage because the guard can fail.

## Lower selection before copying bindings

Evaluate and retain the subject snapshot once. A structural selector tests the
outer tag before extracting an inner value. It recursively tests nested tags,
tuple leaves, and literals using structured control flow. Only after the whole
pattern succeeds does the binding walker copy selected values into local holders.
A mismatched tag must never cause even a temporary read of inactive payload bytes.

Share the tuple/variant/typed binding-copy walker. The earlier enum-only binder
assumed every payload was a local or another variant; admitting tuple payloads
exposed that assumption as a compiler crash. Reusing the existing component walker
restored composition without a second matching framework.

Track selector-created owners relative to the owner-list length at selector entry.
Clean up only those new owners, in reverse order. Cleaning the whole surrounding
region releases the caller's snapshot or borrowed source too early. A successful
transfer may empty a temporary holder; cleanup must tolerate that empty holder.

The first matching alternative installs its copies and evaluates the arm's guard
once. A false guard releases those copies before trying the next arm. A true guard
runs the shared body. Transfer any owned result out before arm cleanup. Definite
assignment intersects continuing paths; paths that return do not contribute a
continuing state. The implemented value-match join does not support an expression
whose every arm is noncontinuing.

## One match, ordinary declarations

Chapter 3 already establishes `match` as the pattern-selection syntax and rejects
`if let` and `let-else` during parsing with `LYC201`. This chapter implements the
semantics of that existing syntax; do not add alternative binding forms or a
parser rewrite. An ordinary `if` expression may still initialize a declaration:
its `else` belongs to that expression, not to the declaration.

A value-producing match keeps a successful continuation flat:

```lyric
let number = match tagged {
    selected: i32 => { selected }
    _ => { return }
}
```

The arm owns `selected`; the enclosing block owns `number`. Transfer the yielded
result before cleaning the arm. A returning failure arm contributes no result
type and publishes no binding. This uses the ordinary match result and cleanup
protocol, not a special declaration rule. Use different names under the
no-shadowing rule. For multiple outputs, yield a tuple and destructure the match
result in an ordinary declaration.

Read the original `Match` node directly: its first child is the subject and its
remaining children are arms. Each arm has a pattern list, optional guard, and a
block. Each arm owns its binding scope. There is no synthetic fallback arm or
nullable body, and no projection of another construct's syntax.

When lowering an already-selected arm, `LowerMatch.SelectedBlock` tests that
block's `Fact.CanContinue`, not the whole match's fact, before widening its result
or emitting continuing-arm cleanup. The match can continue through
another arm while this one returns, breaks, or continues. Do not invent a unit
result and convert it on a path that never reaches the join.

Removing the conveniences removes their transient view and special enclosing-scope
publication paths. Preserve the underlying checks: one-time evaluation, exact
typed selection, independent copies, lifetime invalidation, and cleanup on every
control-flow exit. Express them with match.

## Carry tags and ownership through IR and C

Use `EnumValue`, `EnumIs`, and `EnumPayload` with actual variant or field symbols.
Use `UnionValue`, `UnionIs`, and `UnionPayload` with a checked canonical component
index. Validate source/result identity, payload counts and exact types, and index
bounds. Enum symbols must belong to the actual nominal owner, not merely have the
right name. Construction consumes owned operands through explicit transfers;
extraction produces an independent owned copy where the type requires one.

Emit a tag and a C union of payload records. Order aggregate declarations by inline
dependencies, using class forward declarations where handles break layout recursion.
Copy and drop helpers switch on the active tag only. Nested helpers recursively
copy arrays and retain counted handles. Clear a holder before dropping its saved
active payload, so finalization cannot observe a second live owner in that holder.
Use `DropEnum` and `DropUnion` only for types with owned contents.

Safe payload extraction checks the active tag before access. Unsafe mode may omit
that established runtime check; it must not omit static typing, lifetime, layout,
or initialization requirements. Do not execute invalid lifetime fixtures.

Static effects deliberately differ from runtime dispatch. Every possible counted
class inside any alternative contributes potential finalizer effects. Otherwise
moving a `Trigger` through a tuple, struct, enum, or union could hide the destruction
that invalidates a borrow. Before/after-last-use pairs prove this boundary without
executing the invalid program.

## Exercises and verification

Start from the accepted Chapter 14 Lyric implementation. Work in your own candidate
repository; public graders and fixtures belong outside that solution and must be
read-only to you. You may inspect them, but not this chapter's reference solution
or private repair history. Do not change expected results to fit your compiler.

1. **Introduce nominal tags.** Register enum shells, variants, and payload fields;
   implement construction, tag tests, and exhaustive scalar matches. Preserve
   nominal identity across same-shaped declarations. Prove that a wrong nominal
   qualifier and a missing alternative reject with their intended diagnostics.
2. **Generalize specialization.** Support generic enum declarations and inference
   without sending enum instances to callable lowering. Validate unused headers,
   exact recursive instances, and bounded changing-type expansion. Re-run retained
   generic-function tests; passing enum tests alone does not establish compatibility.
3. **Construct structural unions.** Normalize unordered alternatives, maintain
   reciprocal component links, and implement exact subset widening separately from
   compatible injection. Test reordered types, singleton normalization, ambiguous
   injection, and a widening that changes tag positions.
4. **Compose storage safely.** Add nested tuples, structs, enums, and unions under
   the documented storage rules. Check completed forward fields and late generic
   instances. Reject inline cycles and hidden nonowning/reference fields. Keep
   initialized-length growth checks and unsafe-mode static checks intact.
5. **Compose selection and cleanup.** Implement nested shapes, literals, correlated
   coverage, alternatives, guards, whole-value bindings, and flat extraction through value matches.
   Preserve original syntax trees and actual local scopes. Prove copy independence,
   finalization timing, and before/after-last-use lifetime behavior. Never execute
   a rejected lifetime program.
6. **Validate the internal model too.** Keep IR ownership checks authoritative and
   reject wrong union indexes, wrong payload types, untransferred owners, and scalar
   drops. Check canonical reuse and retirement using the external model-observation
   grader, not a production debug API or a substitute implementation.

Historical Edition 1 recipe: the following prerequisites and commands describe
the original C# implementation. At chapter entry, align invocation with the
accepted Lyric predecessor, preserving the public checks and comparison contracts.
These are not established Edition 2 launcher commands.

Use .NET 10/C# 14, Python 3, and the installed C toolchain. Compiler dependencies
must already be restored; the targets use `--no-restore` and do not install tools.
From the candidate repository root, substitute the actual SDK executable and public
grader directory:

```sh
make test-ch15 DOTNET=/absolute/path/to/dotnet GRADERS=/readonly/public/graders
make test DOTNET=/absolute/path/to/dotnet GRADERS=/readonly/public/graders
```

The first command builds Debug and Release and runs Chapter 15's default-mode
behavior, initialization, syntax, and model-observation checks. The second also
runs the retained Chapter 1–14 suite. Every command must exit zero. A Chapter
15-only pass is not cumulative success. Before the subsequent removal of deferred
syntax from both parsers, the match-only reference passed the integrated cumulative
command in Debug and Release: this chapter contributed
197 execution cases, 168 diagnostic rejections, 14 syntax fixtures, and 37
model/IR observations per configuration. The changed 30-execution/18-rejection
slice also passed SoA, runtime-debug, and their combination in both configurations,
with emitted C checked at O0 and O2. The revised automated walkthrough passed;
Bill subsequently accepted the chapter and `make spin15`; fresh student
reconstruction remains unperformed.

After removing the deferred forms from both parsers, the full Chapter 15 default
suite passed again in Debug and Release: 197 execution cases, 168 rejections,
37 model/IR observations, and the updated 16 syntax fixtures per configuration.
Parser checks also passed 70 trees, 157 recognition cases, and 7 boundary cases
per configuration; PEG/parser comparison passed 50 base and 16 Chapter 15
fixtures. This targeted rerun is not a new whole-book cumulative run.

All Chapter 15 behavioral cases, initialization cases, syntax fixtures, and model
observations are **retained**; none is classified chapter-only. Stable identifiers
are the case names in `enums.py`, the initialization runner, syntax fixture IDs,
and the named model observations. Retain earlier chapters' classifications rather
than reclassifying their tests here. The [grader contract](../graders/ch15/README.md)
provides direct invocation commands and comparison rules. Execution cases require
exit zero, exact stdout bytes, and empty stderr at C O0 and O2. Rejection cases
must produce the intended diagnostic; a crash or unrelated failure does not pass.

The default target is not the full eight-mode matrix. Use the documented `--soa`
and `--runtime-debug` combinations when checking changed representation-sensitive
behavior. Existing milestone receipts distinguish full default runs from focused
cross-mode checks; do not relabel them as full-matrix evidence. The separately
installed PEG comparison and human walkthrough are distinct from this target.

The model adapter receives an explicit candidate source root. It exercises real
model operations and emits named JSON observations; Python owns expected values,
identity comparisons, exception expectations, and report completeness. A missing
observation, duplicate name, wrong exception, or unrelated process failure is not
a passing rejection. Keep these checks outside the candidate implementation.

## Take it for a Spin

Build the Release compiler first, using the prerequisites above. From the
repository root, run:

```sh
"$DOTNET" build compiler/Lyric.csproj -c Release --no-restore --nologo --tl:off
python3 tools/spin15.py "$DOTNET"
```

The script prints its disposable source, then compiles and runs it in AoS and
SoA layouts, each with and without runtime-debug checks. It uses your local C
compiler (`CC`, or `cc`), not a remote service. No credentials, network access,
or paid services are required. Generated source and executables live in a
temporary directory removed on exit, including failure.

Watch the copied array payload. Replacing the original tagged value does not
invalidate the saved value. Changing one extracted copy prints `xbc`; the
unchanged extracted value still prints `abc`. A value match with a typed pattern then selects
an `i32` payload from an anonymous union. Each of the four modes must print:

```text
xbc
abc
typed payload selected
tagged copies complete
```

Finally, the script checks a separate nonexhaustive enum match. That source is
never emitted or executed. The expected outcome is `LYC304` with “Match must
cover every possible value; guarded arms do not establish coverage.” An
arbitrary compiler failure does not pass. The script prints the rejection and
confirms temporary-file cleanup.

Historical Edition 1 receipt: The revised match-only walkthrough passed all four modes and the compile-only rejection in campaign 2226. Bill subsequently accepted that chapter and `make spin15`. Fresh student reconstruction and rendered-page inspection were not performed.
These receipts do not certify this edition.
The original implementation could also be built and run with the equivalent offline target:

```sh
make spin15 DOTNET=/absolute/path/to/dotnet
```

Agent execution verifies the automated walkthrough; it does not substitute for
your own use or acceptance.
