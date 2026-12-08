# Chapter 26 — Making the Semantic Checker Navigable

> **Edition 1 history: expanded chapter text and human walkthrough accepted.**
> The initial checker extraction and its reviews are complete. The expanded
> validator, lowering, and emitter work has also passed its final regression
> campaigns. Earlier reviews cover only the initial checker slice. No language
> behavior change, additional review, or reconstruction trial is claimed.

## Introduction

The preceding chapters strengthened ownership checking, but each change required
finding the same boundaries inside a very large semantic-checking method. Type
checking, body traversal, lifetime graph construction, and fixed-point solving
were interleaved. The lifetime graph used integer operation codes, and its old
legend did not include the newly added source-availability operations.

This chapter audits those responsibility boundaries without changing Lyric. The
original maintenance increment reorganized an existing checker; this edition
teaches the construction boundaries earlier and checks their integration here.
Do not first recreate the tangled implementation in order to refactor it. The
existing canonical symbols, checked facts, diagnostics, evaluation order, and
runtime operations remain authoritative.

The following map shows execution phases, not classes or ownership relationships:

```text
Compilation.Check
  declaration admission, types, permissions, and body checking
  CheckLifetimeEffects
    converge interprocedural summaries
      CheckBorrows for each function
        construct its control-flow lifetime graph
        SolveGraph over that graph
    check transitive restrictions
    validate functions against the converged summaries
  publish success, or use the existing semantic-failure path
```

No new persistent model relationship is introduced. SemanticAnalysis still owns
the semantic model. The phase methods operate on it; graph tables and solver state
are temporary analysis data, not additional owners of symbols or syntax.

## TL;DR

- Name lifetime operations according to their actual state transitions, including
  all their producers and consumers. Do not rename numbers by guessing from one
  call site.
- Extract a phase only after establishing its real inputs and captured state.
  The per-function lifetime checker needs the existing analysis and shared summary
  tables, not a copied checking context.
- Separate interprocedural convergence from ordinary body checking. Keep the same
  summary objects and diagnostic ordering. Use the convergence schedule described
  below rather than introducing a second scheduler.
- Keep graph solving local to the per-function analysis that owns its temporary
  tables. Give the phase a clear boundary without requiring captured local
  functions or a new service object. A large parameter bag would hide, rather
  than remove, those dependencies.
- Preserve behavior with small checked transformations and independent retained
  tests. Review structure separately: correct output does not prove that the code
  is easier to understand.

## 1. Map responsibilities before moving code

Begin with the entry operation and classify its responsibilities. Which inspect
only their arguments? Which depend on initialization or branch state? Which own
an entire later phase? Do not treat every helper as an extraction target.

In this implementation, the large body-checking routines remain coupled to the
current scope, expected types, and initialization state. Moving them behind an
object containing all that state would merely relocate the complexity. They stay
with body checking.

The per-function lifetime operation was different. Its outer capture was the
SemanticAnalysis object, and five supporting operations could work entirely from
their explicit arguments. That gives a meaningful extraction boundary: pass the
analysis explicitly and move the independent helpers without changing their
algorithms. A compiler-backed symbol inspection established these dependencies;
text searches alone also matched ordinary statements and were not adequate proof.

Use the existing hub-and-spoke organization. Common declares shared vocabulary
and callable contracts; the semantic module implements its operations. The
original C# implementation used partial members in one assembly. Those mechanics
are not Lyric prerequisites. There is no new service interface, callback bag,
lookup registry, or second copy of analysis state.

The historical Edition 1 C# source map is:

- `compiler/Common/CheckingOperations.cs`: shared partial operation declarations
  and their contracts.
- `compiler/Common/LifetimeOperation.cs`: value-like graph operation vocabulary.
- `compiler/Semantics/Check.cs`: admission, type and body checking, and orchestration.
- `compiler/Semantics/CheckingFacts.cs`: argument-based checking helpers.
- `compiler/Semantics/LifetimeEffects.cs`: interprocedural summary convergence and
  transitive restrictions.
- `compiler/Semantics/LifetimeChecking.cs`: per-function graph construction and
  its local solver.

These paths explain this implementation; they are not acceptance requirements for
an independently written equivalent design. Cohesion and explicit dependencies
matter, not private helper names or a target number of lines per file.

## 2. Give graph transitions meaningful names

The lifetime graph is not runtime IR. Its operations describe what analysis must
remember or reject along possible control-flow paths. Preserve existing payloads
and successor edges while replacing the operation tag with a named enum.

Audit every producer, helper parameter, comparison, and handler. Keep explicit
numeric values during this mechanical change so the old and new representations
can be compared. Those values are internal bookkeeping, not a public ABI.

Several distinctions deserve names rather than a generic cleanup operation:

- `ReleaseHolder` applies release effects and clears occupancy. `MoveHolder`
  clears occupancy without releasing the transferred contents.
- `PartiallyReleaseHolder` does not clear possible occupancy: some contents can
  remain live.
- `EndLocalStorage` invalidates aliases to local storage independently of whether
  the local owns counted contents.
- `RequireAvailableSource`, `ConsumeSource`, and `ResetSource` track whether the
  whole local owner may be used after transfer and reinitialization.
- Contained-reference operations attach, load, select, and store referent slots.
  They must preserve the actual target and invalidation history, not merely the
  wrapper's identity.

Source availability, alias validity, and holder occupancy remain separate facts.
Resetting a consumed variable does not revive an old alias. Moving its holder does
not run the finalizer that releasing the holder would run. Naming the operations
makes these differences visible without changing their implementation.

A mechanical replacement still needs checking. One attempted substitution matched
an operation-number prefix and produced malformed names for larger codes. A
reversible textual transformation alone did not catch that error. Validate the
resulting enum members, compile, and compare normalized executable code before
relying on behavioral tests.

## 3. Extract the per-function analysis without copying its state

The lifetime operation receives the current SemanticAnalysis, function symbol,
checked body, and interprocedural summary tables. The summary tables remain the
same mutable objects across calls. Replacing them with copies would change
convergence even if each individual function appeared to work.

Preserve its two uses: summary discovery and final validation. Discovery reports
whether summaries grew; validation uses the converged information to diagnose
unsafe paths. Keep optional checking hooks and the failure behavior intact rather
than introducing a second checking pipeline.

Keep independent helpers with their contracts and explicit inputs. Implement the
operations declared in Common without depending on implementation-only sibling
vocabulary. Matching partial declarations and framework imports were mechanics
of the original C# extraction, not requirements for the Lyric implementation.

There is a subtle C# consequence. A local helper that always throws can contribute
to the compiler's local control-flow reasoning. After extracting that helper into
an ordinary method, one caller no longer satisfied definite-assignment analysis.
The correction was an explicit unreachable throw after the diagnostic call,
matching an existing pattern. It did not invent a default semantic value or change
the diagnostic. Do not silence such a failure with fabricated initialization.

## 4. Separate graph construction from solving at the right scale

After graph construction records the normal-fallthrough FunctionExit, run the
solver phase. Explicit return paths already have their own exits. Its worklist
and per-node arrays remain temporary state of this per-function analysis, with
one authoritative set of graph tables. Preserve that lifetime and access boundary;
a captured local function is not required.

Why not extract another class or a many-argument method? The solver region reads
35 surrounding values and uses nine helpers. Some helpers also publish ordered
interprocedural obligations. A service bag would obscure these relationships and
create a misleading independent component. The original C# local function gave the phase a
name and bounded its working state without pretending its graph was independent.
The Lyric construction preserves that cohesion without requiring closures.

Preserve the solver body, joins, iteration, and operation handling during this
step. This is not an opportunity to change the fixed-point algorithm, optimize
storage, or alter conservative rejection behavior. A newly discovered correctness
problem requires its own agreed correction, not an undocumented refactoring fix.

For interprocedural summary convergence, alternate forward and reverse complete
sweeps of the existing function order. Continue until a complete sweep changes
no summary. The original Ryu integration demonstrated that forward-only sweeps
propagated information slowly through deep helper chains. Alternating direction
keeps the same authoritative summaries and conservative result without adding
a dependency scheduler. This is the measured scheduling correction from Chapter
28, not permission to change joins, local graph solving, or diagnostic timing.

## 5. Make interprocedural convergence an explicit phase

After all function bodies and concrete layouts have been checked, call the
interprocedural phase with the analysis and the function-to-body map. This phase
creates the summary tables, repeatedly analyzes functions until those summaries
stop growing, prepares transitive restrictions, and performs final validation.

Keep the table identities and order unchanged. In particular, the absence of an
established returning path is not an identity replacement: prematurely publishing
an unchanged target could contaminate recursive or forward-call summaries.
Contained-reference exit information includes invalidation causes and expiration,
not only target paths. Initializer graphs use result positions rather than handles
from a particular graph build.

The phase remains inside the existing semantic failure boundary. Extracting it
must not publish partial success, reorder diagnostics, or bypass rollback. Its
only required outer inputs are the analysis and checked bodies; its finalizer and
relationship preparation state stays inside the phase.

Finish with a source-seam review. Move comments with the operations they explain.
A block-reachability comment left above a void generator-loop checker was misleading
even though every executable statement still worked; it belongs above the boolean
block-checking operation. Remove unused imports only after checking actual uses.

## Extend the responsibility map beyond checking

Inspect large handwritten operations throughout the compiler, rather than treating
line count as a limit or the checker as the only problem. Generated Unicode data
is a different case: its size represents pinned language data, not tangled control
flow. Preserve that data and its acceptance rules.

### Separate structural validation from opcode contracts

The IR already declares two independent operations in Common: `ValidateStructure`
and `ValidateOperations`. The first validates membership, ownership, and control-flow
shape; the second validates typed opcode contracts. Keep those responsibilities
separate. The original extraction used `IR/StructuralValidation.cs` and
`IR/Validation.cs`; those filenames are historical. Both operations belong to the
same `IrProgram`; do not
introduce a validator object, duplicate program state, or change validation order.
Compare the moved body and remaining operation before testing both valid IR and
intentionally invalid ownership cases.

### Separate program assembly from function lowering

`LowerIr` assembles the program and retains the failure handler responsible for
cleaning up a partially built result. `LowerFunction` implements one function's
storage selection, expression scheduling, and cleanup. Its temporary state belongs
inside that invocation, not in a shared lowering context.

Check the function's complete dependencies before extraction. Here the function
body has no outer-state captures and needs only the stateless unsupported-diagnostic
helper. Declare both operations in Common and implement them in
`IR/FunctionLowering.cs`, retaining the original parameter list and execution order.
The diagnostic operation is named `UnsupportedLowering` to distinguish its role.
Do not move error recovery into individual expression helpers or release an owner
at a different point merely to make extraction easier. Compare the bodies, then
exercise IR validation, ownership, emitted C, and local ownership transfers.

### Name discovery before emitting layouts

An emitter's sections are not automatically independent modules. This emitter
shares an output buffer, generated names, and layout inventories. Passing a bundle
of those facts to new objects would hide rather than remove the dependencies.

Within the existing emitter, separate `DiscoverAggregateLayouts` from
`AggregateLayouts`. The discovery phase follows all required roots, including
native signatures that may be unused by ordinary code. It assigns names and fills
the same per-invocation inventories. Keep its visited sets local to that phase.
The emission phase calls discovery first, then writes forward declarations and
complete definitions in the previously established order.

Discovery follows arrays and native pointers to find required types. Complete
C definition ordering follows inline aggregate components instead: a pointer can
refer to an incomplete declared type. Confusing those traversals can reject legal
indirection or emit a field before its layout exists. Preserve traversal order
exactly because it also determines generated names. Check both ordinary aggregate
emission and native struct/header and pointer cases.

### Leave coupled operations together when that is clearer

A helper's immediate captures do not describe its full dependency chain. Type-hint
lookup reaches type reading, which in turn reaches layout readiness and generic
specialization. Moving the first helper alone does not create an independent phase.
Similarly, parser operations share cursor and backtracking state, and native-name
encoding is already cohesive with its naming operation. Do not extract these merely
to shorten a file. Record the dependency-based decision, not a claim that their
current organization can never improve.

## Exercises and completion contract

Start from the accepted Chapter 25 implementation and preserve its public behavior.
Review and, where necessary, correct the responsibility boundaries above without changing language rules,
diagnostics, ownership, or evaluation order. Keep Common declarations separate
from implementations and retain one authoritative analysis state.

For each needed extraction, record its actual inputs and dependencies, compare the moved body,
build, and run focused lifetime/transfer checks. Inspect operation producers and
consumers together. Review the final source map as a reader: can you find body
checking, convergence, graph construction, and solving without reconstructing the
whole checker?

The required retained verification is:

1. `make test` for Chapters 1–15 in Debug and Release.
2. The complete shell matrix in [Chapter 25's grader contract](../graders/ch25/README.md),
   including both compiler configurations, four runtime layouts, intended refusals,
   and allocation observations at C O0/O2.
3. The four suites in the [retained grader contract](../graders/fixit-copy/README.md):
   `focused`, `later`, `layouts`, and `model-syntax`.

The linked command blocks are historical C# invocation recipes. At chapter entry,
reconcile their invocation with the accepted Lyric predecessor while preserving
the listed checks and their purposes; do not invent a replacement launcher here.
Use the resulting public commands with your own compiler, public-grader, and
candidate paths. The original blocks document differing invocation interfaces. The retained runner takes a fresh results directory and
writes individual command logs and exits; it does not build the compiler or hash
inputs for you. Build before running it, freeze inputs during each campaign, and
record source and compiler hashes before and after. A complete receipt containing
failed checks is not a pass.

All existing behavioral checks remain retained. No chapter-only exemption or
source-layout gate is introduced here. Expected refusals must produce their
specified diagnostics, not a crash or arbitrary nonzero exit. Source review,
independent reconstruction, and human use are separate from these automated checks.

## Take it for a Spin

This historical Edition 1 walkthrough uses an already built Chapter 26 compiler with its adjacent
standard library. It creates a disposable native program, runs it, and removes the
workspace. It needs Python 3, the existing .NET SDK, and a working C compiler; it
performs no network access or installation. Set DOTNET and COMPILER to your own
absolute paths first. Adapt this invocation at chapter entry for the Lyric
candidate; no such invocation has been verified here. The program demonstrates unchanged default borrowing and
explicit-copy independence, not a performance result.

```sh
set -eu
: "${DOTNET:?Set DOTNET to the dotnet executable}"
: "${COMPILER:?Set COMPILER to the built Lyric.dll}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cat > "$work/main.ly" <<'LYRIC'
func main() {
    let owner = [10i32, 20i32]
    let alias = owner
    let independent = copy owner
    alias[0] = 30i32
    assert(owner[0] == 30i32)
    assert(independent[0] == 10i32)
}
LYRIC
"$DOTNET" "$COMPILER" "$work/main.ly" -o "$work/program"
"$work/program"
printf 'Borrow and copy behavior preserved.\n'
```

Expected output is exactly `Borrow and copy behavior preserved.` followed by a
newline, with successful compilation and program exit. The native program itself
is silent. A nonzero exit prevents the success message. Human walkthrough acceptance
remains a separate decision.

## Verification status

In Edition 1, the expanded implementation and construction teaching were completed. Final
frozen-input campaigns passed: `make test` Chapters 1–15 in Debug and Release,
the published Chapter 25 configuration/layout and allocation matrix, and all
288 retained commands (23 focused, 114 later, 112 layouts, 39 model-syntax).
All 227 frozen retained-campaign inputs, including both compiler DLLs, were
unchanged. Focused extraction checks and final evidence paths are recorded in the
[development record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch26-development.md).

These regressions support behavior preservation; they are not an exhaustive
equivalence proof. The reviews and executed practical walkthrough described below
cover only the earlier checker slice, not the subsequent validator, lowering, and
emitter work. No additional reviewers or student trial were authorized. Bill accepted the expanded chapter text and walkthrough, then explicitly
authorized a local commit. This does not extend the scope of the earlier reviews.

For that earlier slice, `make test` passed
Chapters 1–15 in Debug and Release. The Chapter 25 matrix passed with unchanged
source inputs, followed by all 288 retained commands (23 focused, 114 later,
112 layouts, and 39 model/syntax) with unchanged source and compiler DLL hashes.
The corrected practical walkthrough passed with exact output and empty stderr.
One independent code review and one text review are complete. Neither found a
required implementation or construction-teaching correction; the text review's
stale review-status wording has been corrected here. No independent student
reconstruction was performed. The later human acceptance of the expanded chapter
is recorded above; it does not broaden the earlier reviews. This edition places
the construction lessons at their earlier teaching points and retains this
integration audit. These historical receipts do not verify an Edition 2 compiler
or constitute Edition 2 human acceptance.
