# Explicit copying and default borrowing — fix-it plan

## Authority and phase

Bill approved two separate fix-it chapters, developed against the current compiler.
The first changes source selection of existing copy/borrow operations; the second
adds source-level moves from named owners. Absorb the lessons into earlier teaching
and exercises before the next book execution. Earlier blanket instructions to
rewrite every construction chapter immediately do not govern this maintenance slice.
Maintenance implementation and regression migration are now in progress. These
opening sections retain the original agreement; the milestones below record actual
implementation, checks, failures, and limits. Completed cumulative verification,
independent reconstruction, and human acceptance are not yet claimed.

The completed Ryu port/reconstruction exposed expensive ordinary aggregate reads.
Reference ownership workarounds and passing numerical tests did not make the easy
student implementation efficient. Design for straightforward student code: no
implicit whole-container copy merely to observe length or read a scalar element.

## First chapter: agreed boundary

- Arrays, structs and tuples borrow existing writable storage by default in local
  bindings and ordinary parameters; fresh aggregate results remain owned storage.
- Explicit `copy` selects existing recursive independent value copying. Ordinary
  object handles keep their existing semantics; no shared aggregate ownership/GC/COW.
- Aliases keep fixed targets. Assignment through an alias replaces the target value,
  not the alias target. Teach this difference from Python rebinding prominently.
- Retain scalar explicit `ref`, read-only `const ref`, and existing reference syntax.
  Scalars and ordinary handles keep value behavior. No automatic mutability escalation.
- Retain storage/lifetime checks, cleanup, and no borrowed returns/reference globals.
  Return/global ownership boundaries can require explicit copy of named aggregates;
  existing fresh-result ownership transfers remain supported.
- Add reserved prefix `copy` to ordinary and header expression grammar/parser paths.
  No `move` syntax in this first chapter.
- Aggregate fields remain owned fields, not implicit reference fields.

## Accepted local permission mapping

Current CheckBinding makes an owned local mutable only for `var`; writable `let`
reference aliases already exist. Therefore `let owner = [1, 2]; let alias = owner`
cannot acquire a mutable borrow under unchanged permissions. Bill approved making let fresh/copied aggregate local declarations select existing
writable-owner behavior, without changing scalar let behavior or allowing aliases
to retarget. Static constants and explicit read-only borrows remain protected.

## Second chapter (not first-chapter implementation scope)

Explicit move of whole named owning composites into returns/globals, using existing
IR transfer-and-empty machinery with moved-state/borrow safety checking. Fresh owned
results need no extra marker; relax other syntax only where existing facts make it
trivial. No silent copy fallback, general last-use optimizer, or partial moves.

## Construction and delegation

Cadence personally establishes the contract, compiler slice, and representative
independent tests first. Then at most two initial workers migrate disjoint test groups
against a frozen compiler. They preserve test intent, cannot weaken/delete/reclassify
requirements to obtain passes, and escalate ambiguous cases. No overlapping edits or
shared-output concurrent compiler builds. Authoring assistance is not reconstruction.
Cadence integrates diffs and runs a serialized cumulative campaign. Normal one code
review, one text review, and fresh independent student remain later distinct stages.

## Required evidence and teaching

Cover alias write-through, explicit copy independence (including nested aggregates),
length/scalar-element reads without container allocation, readonly refusal, invalidated
borrows, later-argument effects, owned cleanup, and return/global escape refusals.
Keep behavioral tests and generated-code/allocation evidence distinct. Migrate tests
requiring snapshots by spelling copy, not by changing expected outputs to aliasing.
Performance parity with native Ryu and algorithm changes are separate work.

Record actual changes/failures/checks alongside construction teaching. Current spec
will describe the revised contract; old construction chapters receive a clear pointer
until absorption. No re-execution of the already-passing Ryu student is implied.

## First syntax milestone

Reserved `copy` in the lexer and admitted it through the existing Unary parser shape
and both ordinary/header PEG prefix rules. No source-level copy semantics or default
borrowing implementation yet. Thirteen public syntax fixtures cover local/field/index/
argument/return/header/group forms, missing operand, reserved names, prefix identifiers,
and retained ref/const-ref syntax.

Release build job 6222 succeeded with zero warnings/errors, then recognition failed
because fixture negatives lacked the harness's required id field (KeyError; setup
failure, not compiler evidence). Added ids. Corrected job 6224 terminal exit 0:
13/13 handwritten recognition, 13/13 PEG new cases, 50/50 default PEG cases, grammar
negative controls, whitespace check. Shared lexer means this is not independent lexer
proof. No Debug/full retained/runtime/ownership verification yet.

Next: inspect and implement explicit copy checking/lowering using existing recursive
copy operations, then default local aggregate storage selection and permission rules,
with behavioral and allocation graders developed alongside. Parameter defaults and
worker test migration follow a working first slice. No live jobs or workers at this
milestone; no commit made.

## Explicit-copy prefix: initial owned-value slice

- Added `graders/fixit-copy/explicit_copy.py`: four retained execution cases for nested independent arrays, a selected array field, expected-type propagation into `copy []`, and an effectful operand evaluated once. Uses the existing external Chapter 5 runner at C -O0/-O2.
- Baseline job 6260: three intended unsupported-Unary refusals; selected-field fixture instead had an invalid `var` field declaration. Corrected that fixture. Job 6263 confirmed all four reached the intended LYC306 unsupported-Unary boundary.
- Checker now propagates expected type through `copy` and publishes its operand type. Lowering routes the operand through existing owned expression evaluation, avoiding an additional copy around an already-owned result. This is an initial slice under existing value-read semantics, not the completed default-borrow implementation.
- First build, job 6271, failed because the lowering call used a nonexistent `EvaluateValue` name. Inspection established the actual local API is `Expression`; corrected the call. Lesson: checkpoint terminology is not a source API.
- Job 6275: fresh Release build, zero warnings/errors; all four execution cases passed; `git diff --check` passed; terminal exit 0. Provider interruption occurred while observing the running job; the same job was recovered, not replayed.
- Limits: no Debug/layout matrix, cumulative regression, allocation claim, new local-binding defaults, parameter defaults, or safety-completeness claim. Next: local aggregate default borrowing/writable fresh owners and explicit-copy ownership across the changed defaults, with lifetime and allocation checks.

## Initial local binding slice

Default aggregate locals now select existing storage as fixed aliases using the canonical local `IsReference` fact. Fresh/copy aggregate owners are writable even with `let`; scalar permissions remain unchanged. Checked inline selections follow their original storage, while selections from fresh aggregate computations remain owned. Static/readonly authority is checked through existing `WritableRoot`; native pointer storage remains forbidden for Lyric references. Lowering selects storage directly instead of evaluating an owned copy, and lifetime registration accepts both explicit-prefix and default initializers. Parameters and efficient ordinary element/length reads are not changed yet.

Retained `graders/fixit-copy/local_borrow.py` initially produced four intended LYC308 failures plus a passing scalar control (job6301). After implementation, job6316 completed a fresh Release build, all five local cases and all four explicit-copy cases at C O0/O2, and whitespace checks, exit0. This is default-layout focused evidence, not Debug, other layouts, allocation, invalidation, readonly, temporary-lifetime or cumulative verification.

Failures preserved: first edit preflight refused before writes; its shell lacked fail-fast and built unchanged code (6308), not implementation evidence. Exact source inspection confirmed no local changes landed. Corrected edit6312 landed, then build6313 found a C# local-name collision (`target`); renamed to `borrowTarget`, and6316 passed. Lesson: preserve actual optional-initializer and declared-symbol APIs rather than patching reconstructed source shapes. Next add negative/lifetime/selection/temporary and allocation checks before parameter defaults or test migration workers.

### Local safety and allocation evidence

Release focused checks now include seven execution cases (C O0/O2): the prior
five plus copying readonly storage into a writable owner and retaining ownership
of an aggregate field selected from a fresh temporary. Four located rejection
checks protect readonly parameters, static constants, readonly fields (LYC308),
and an array-element alias used after backing growth (LYC326). Job6326 passed.
The initial safety harness expected the wrong location spelling; the compiler
correctly emitted a quoted path followed by colon-separated line and column.
Corrected the harness, not the compiler or expected rejection.

`local_allocations.py` compares actual generated-C allocator calls for owner-only,
default-alias and explicit-copy programs. Scalar borrowed observations deliberately
exclude ordinary indexing's still-pending changes. Job6329 default layout O0/O2:
owner and alias each 1 allocation/1 release; explicit copy 2/2. This is a narrow
binding-cost differential, not process memory, speed, general leak freedom or
proof that ordinary element reads and len are cheap. Other-layout results are
reported separately after their terminal command receipt.
Job6330 terminated 0: the same 1/1 owner and alias, 2/2 explicit-copy counts
held for SoA, runtime-debug, and combined layouts, each at O0/O2. Python syntax
and whitespace checks passed. All use the existing Release compiler build;
there is no fresh Debug or cumulative-language claim.

### Ordinary length query — focused evidence

Added an ordinary-length control to `graders/fixit-copy/local_allocations.py`. Baseline job6336 failed intentionally: owner-only and alias had 1 allocation/1 release; two len calls had 3/3; explicit copy had 2/2. Changed canonical BuiltinKind.Length lowering to SelectStorage with computed temporaries allowed, and extended the existing capacity lifetime observation branch to Length. No spelling-based builtin dispatch or new ownership representation.

Job6344 completed exit0: fresh Release build, allocation controls in all four runtime layouts at C -O0/-O2, and git diff --check. Each measured owner-only=1/1, alias=1/1, ordinary-length=1/1, explicit-copy=2/2. This is generated-TU allocator-call evidence, not process memory, general leak freedom, speed parity, or ordinary indexing proof. Computed-argument side effects/cleanup need additional focused coverage.

Failed editing attempts: job6337 preflight assertion refused edits but shell continued building because fail-fast was missing; its exit0 was not edit verification. Job6342 failed preflight with fail-fast, no build/tests. Fresh exact source showed actual lowering API IrNode/region/loop and BuiltinKind identity; job6344 used those actual interfaces. Lesson: do not reconstruct source anchors or APIs from remembered shapes.

### Computed `len` argument control

Added a retained allocator/execution control for `len(make_bytes())`: the function increments a global counter and returns a fresh three-byte array. Assertions require length three and exactly one call; allocation/release counts must equal the owner-only baseline. Job 6360 completed exit 0 against the existing Release DLL, all four runtime layouts at C -O0/-O2: owner, alias, ordinary length, and computed length each 1 allocation/1 release; explicit copy 2/2. Whitespace passed. This measures generated allocation calls, not process memory or universal cleanup. No compiler edits/rebuild in this slice. An attempted `--help` invocation was a setup failure (this grader accepts a compiler command directly), not test evidence.

### Scalar index reads: selected storage rather than container snapshots

Added an ordinary-index allocation control before implementation. Job 6376 failed at the intended allocation assertion: two scalar reads produced (3 allocations, 3 releases), versus the owner-only (1, 1). The program compiled and executed before that comparison.

Lowering now selects storage for non-array Scalar results from managed indexing, then uses the existing ReadKind operation. Aggregate-valued indexing and native-pointer indexing retain their previous paths. The ArrayDepth == 0 guard is essential because array types retain their element kind. Lifetime Visit observes the original container descriptor, builds index-expression effects, then checks descriptor use. This preserves container-before-index ordering without an owned snapshot.

Fresh Release build and default-layout allocation checks passed in job 6397 at C -O0/-O2; ordinary scalar indexing now matches (1, 1). Job 6402 passed nine execution cases and five intended diagnostic rejections: in-place index-helper mutation is observed; growing the same named descriptor is permitted and its updated element is observed; growing an outer array after selecting an inner descriptor is rejected with LYC326. Existing readonly and element-invalidation controls still pass. These behavioral cases used the default layout.

Job 6403 exited 0: the remaining three runtime layouts passed allocation controls at C -O0/-O2, four explicit-copy execution cases passed, and git diff --check passed. Thus all four layouts have bounded scalar-index allocation evidence, not a cumulative language or general performance claim. No Debug compiler build, full regression campaign, review, student, or human acceptance is claimed.

Several exact-anchor preflights refused without changing their target. An initial lowering-only edit was completed with lifetime analysis before building; actual APIs use node.Fact and ObserveArray/BuildExpression/Use. No failed preflight was counted as implementation evidence. Lesson: descriptor storage stability differs from backing replacement; preserving this distinction allows inexpensive ordinary reads without rejecting all index side effects.

## Scalar field observation — intermediate slice

Scalar fields of immediate struct/tuple receivers now select storage and read the scalar instead of copying the receiver's unrelated aggregate fields. Computed receivers remain owned temporaries. Lowering and lifetime analysis use matching conditions; native/object fields and aggregate-valued fields remain unchanged. Direct nested-member receivers still use the previous path pending an audit of inline projection/contained-reference handling in lifetime Select. This is an intermediate limitation, not the final cheap-read contract.

The new scalar-field allocator control failed before the compiler change: two reads produced (3 allocations, 3 releases), versus the one-owner baseline (1,1), job6415. The computed-field control asserts a global call counter equals one. Initial compilation failed because the new checks used SyntaxKind.Struct rather than SymbolKind.Struct; corrected before execution. Job6423 passed, but review found newly inserted grader comparisons outside the optimization loop: both builds executed, only final counts were compared/reported twice. Corrected indentation and reran rather than claiming that receipt established both levels.

Job6429 terminal exit0: corrected allocator comparisons in all four runtime layouts at C -O0 and -O2, using freshly built Release compiler; scalar-field and computed-scalar-field each (1,1), explicit copy (2,2), other controls (1,1). Also nine local-borrow execution cases, five intended safety rejections, four explicit-copy execution cases in default layout, and git diff --check passed. Build log /tmp/fixit-scalar-field-build.log. No Debug compiler/cumulative/lifecycle completeness/performance parity claim. No workers/reviewers/student or commits in this slice.

### Nested scalar field reads

Removed the temporary direct-member exclusion from scalar inline-field lowering and lifetime observation. Extracted existing inline projection bookkeeping into `SelectInlineComponent`, shared by selection and observation: reference-valued fields retain occurrence dereference (event 18), ordinary fields retain projected storage (event 17), and saved object identities remain tracked. Observation recursively follows inline receivers; computed owners evaluate normally and have no external storage root. No new runtime ownership representation.

Added nested owner and computed-nested owner allocator controls, including single-evaluation assertion. First insertion preflight refused without writes (6438); corrected fixtures reproduced five allocations/releases versus one baseline (6440). Fresh Release build and default-layout O0/O2 allocator controls, nine execution cases and five intended safety refusals passed (6445). Remaining three layouts O0/O2, four explicit-copy cases and whitespace passed (6446, exit 0). All scalar-field controls now match owner-only one allocation/one release; explicit copy remains two/two. Generated-TU allocator observations are not process-memory or speed proof. No Debug compiler build or cumulative campaign. Nested invalidation and tuple-specific scalar-field tests remain to add; broader parameter and owned-return changes remain unfinished.

Follow-up 6451: added `projected-descriptor-invalidated-during-index` (`rows[0].packet.bytes[index()]`, index grows outer rows). All six safety refusals passed against the same Release build with intended located diagnostics; whitespace passed. This checks nested field projection invalidation, not general lifetime soundness. Tuple-specific scalar-field coverage remains pending.

### Tuple scalar-field allocation control

Added `tuple-scalar-field` to `local_allocations.py`: a tuple directly owns one byte array and two ordinary scalar-field reads must match the owner-only allocation/release baseline. Initial fixture draft would have owned a separate array plus an explicit copy; corrected before execution to construct the tuple array directly, avoiding a confounded baseline. Jobs 6461 (default) and 6462 (other three runtime layouts) completed exit 0 against the unchanged Release DLL, at C `-O0` and `-O2`. Tuple reads measured one allocation/one release, matching owner-only; explicit-copy control remained two/two. Job 6461 also passed whitespace checks. This adds tuple coverage to the existing storage-read path; no compiler change, Debug-compiler campaign, cumulative suite, or human acceptance is claimed.

### Ordinary aggregate parameter baseline and integration audit

Added retained `graders/fixit-copy/parameters.py`, using the existing public execution harness: array mutation, whole-array replacement, record/tuple mutation, explicit-copy argument independence, single-evaluation fresh argument, scalar value control. Job 6471 exited 1 as expected before implementation: five aggregate cases reached intended LYC308 immutable-parameter diagnostics; scalar control passed. This is a missing-feature baseline, not runtime verification of new parameter semantics.

Read `ParameterType`, `CheckArguments`, call lowering and lifetime call handling. Canonical parameter mode currently recognizes explicit reference syntax only. Argument checking and lifetime acquisition have explicit-prefix assumptions; changing only IsReference would be incorrect. Foreign-buffer ABI read/write behavior must remain explicit. Compiler formatting-helper signature validation also needs audit. `CheckGeneratorFor` explicitly rejects every reference parameter (Check.cs around 5002); default aggregate modes therefore require auditing generator expansion/lifetimes rather than silently adding an exception or deleting the restriction. No parameter implementation changes have been made in this slice. Next: inspect those consumers, agree any consequential scope decision, then implement the coordinated contract and extend lifetime/no-copy checks before bounded migration workers.

Generator audit detail: `GeneratorExpansion` owns cloned syntax/symbols; it does not synthesize ordinary local binding declarations for arguments. Lowering.cs around 2415–2431 evaluates each argument as an owned value and transfers it into a Local. Lifetime `BuildBlock(entryExpansion)` in Check.cs around 4456–4476 likewise moves aggregates and registers owned cleanup holders/object bindings. Producer and consumer bodies already share the expanded lifetime graph across yield/resume. Thus default aggregate parameters require coordinated alias binding in both entry paths plus acquisition/checking changes; removing the CheckGeneratorFor reference rejection alone is insufficient. No generator implementation was changed by this audit.

### Parameter acquisition design boundary

- Canonical parameter defaults are not implemented. A coordinated attempt at ordinary aggregate modes, semantic acquisition and IR storage capture was removed before any parameter build or execution claim. Several exact-anchor preflights refused without writes; later partial edits were explicitly removed. Existing verified local/read improvements were preserved.
- Named mutable aggregate arguments can reuse selected-storage lifetime paths. Fresh mutable aggregate arguments need a temporary-specific lifetime identity when mapping callee effects and contained-reference dependencies. Treating them as having no external root is not sufficient evidence of safety; it risks dropping obligations. Recommended next design: extend existing analysis with temporary roots while retaining the same owned temporary cleanup and runtime representation. Discuss this bounded extension with Bill before proceeding.
- Generators remain a separate required integration: canonical aggregate reference modes must be honored by expanded argument capture, lifetime entry registration and cleanup. Foreign buffer permissions and foreign struct-by-value ABI must remain unchanged.
- Job6539: fresh Release build and explicit-copy 4/4 plus local-borrow 9/9 passed. Wrapper then exited2 at nonexistent local_safety.py (setup mistake); safety assertions and trailing whitespace check did not run in that wrapper. Corrected invocation uses local_borrow_safety.py; its terminal receipt is separate. No new Debug, allocation-matrix, parameter-runtime or cumulative claim.

- Job6541 completed with exit0: all six local-borrow safety cases and whitespace checks passed; this design-boundary note was saved. Human decision on temporary-root analysis is pending. No live jobs or workers remain.

### Approved continuation: temporary storage identity

Bill approved proceeding after clarifying that a fresh aggregate argument need not be empty: it can be a populated function result. He observed that lowering likely materializes such values as locals already; the analysis needs the corresponding identity earlier. Inspection confirms SelectStorage's computed fallback returns an owned IR value, and existing borrowing clients materialize an addressable local when needed. Existing expressionHolders already own cleanup.

The previous concern was an identified mapping gap, not a demonstrated unsafe executable. Next implementation must retain that distinction. Recommended checker-local root key identifies either a real SemanticSymbol or a computed SyntaxNode, rather than fabricating source variables. Temporary identity and cleanup ownership remain separate. Extend the existing path/effect analysis; do not add escaping references, runtime owners, or duplicate cleanup. Establish focused fresh-argument/effect tests alongside implementation. Ordinary parameter defaults, foreign ABI preservation, generics, split declarations and expanded generators remain unfinished.

### Explicit-reference compatibility boundary

Bill clarified and approved call-bounded borrowing of fresh aggregate arguments: lowering already materializes storage as needed, and the checker should identify that storage without adding a runtime owner. Fresh means newly produced, not empty. Existing explicit reference acquisition does not admit a call result directly; this is an enhancement, not evidence of a previously admitted unsafe call.

Added `explicit-reference-to-named-fresh-owner` to `graders/fixit-copy/parameters.py`: the factory runs once, its named result is explicitly borrowed, and the mutation is observed. Job 6568 passed that execution control; its subsequent historical-diagnostic assertion failed because the actual diagnostic was LYC306 rather than the guessed LYC323. Corrected diagnostic-only probe 6575 completed with exit 0: the compiler rejected `update(ref make())` with exit 1, empty stdout, and located LYC306 Unsupported semantic construct: Call. This is historical evidence, not a future rejection requirement. Earlier probe jobs 6565/6566 failed in Python setup before compiler assertions (import path, then nonexistent harness method). Whitespace check 6575 passed.

No lifetime-root refactor landed in these probes. Edit preflights 6570 refused before writing; earlier checkpoint helper names were inaccurate for current source. Current analyzer uses symbol-rooted path tuples and `FixedTarget`/`Acquire`; existing temporary cleanup is separately recorded through aggregate temporary holders. Before adding fresh roots, preserve symbol-only exported summaries and audit contained-reference projection, effect substitution, and cleanup. The proposed internal identity distinguishes a real symbol from a temporary expression; it must not manufacture another cleanup owner. Parameter defaults remain unimplemented. No new compiler build, allocation matrix, or cumulative verification is claimed for this test-only addition.

### Named-storage identity refactor before temporary argument admission

Internal `CheckBorrows` path roots now distinguish a real symbol from a temporary
expression with a tagged tuple. All flow-state target/cause sets preserve that
identity. No temporary root is produced yet; parameter defaults remain unchanged.
Named acquisitions import through `NamedPath`; public effects/obligations and
initializer summaries remain symbol-only, with `SymbolicPath` guarding export.
Symbol-specific class/global checks and named-holder lookups explicitly select the
symbol arm. This changes analysis representation, not runtime ownership or cleanup.

Job 6594: fresh Release build (zero warnings/errors), explicit copy 4/4,
local borrowing 9/9, safety 6/6, whitespace check all passed, terminal exit 0.
This is focused default-layout evidence, not a cumulative or Debug campaign.
Earlier representation builds exposed old symbol assumptions and were corrected;
the first boundary preflight refused before writing. A subsequent readability-only
edit names guards and wraps signatures; it needs its own build check before the
next behavioral change. Temporary admission, holder connection and parameter
capture remain unfinished. No temporary-borrow safety claim follows from this pass.

### Temporary-aware holder lookup (preparatory, not argument admission)

The lifetime graph's expression-to-holder map covers counted aggregate contents,
not every aggregate storage location. A temporary array of integers still needs a
borrow identity even when it has no counted-content holder. Storage roots must
therefore remain separate from cleanup-holder existence.

Added `TryStorageHolder` inside `CheckBorrows`: a named root looks up its existing
local holder, and a temporary root looks up its existing aggregate expression
holder. Four mutation/replacement sites now use this lookup. It does not create
owners, holders, or temporary roots. Ordinary aggregate parameter defaults and
fresh borrowed arguments remain unimplemented.

Job 6610: fresh Release build and explicit-copy 4/4, local-borrow 9/9,
local-borrow-safety 6/6 passed, followed by whitespace validation, terminal exit 0.
This also builds the prior named-root readability edits. Default runtime layout
only; no new Debug compiler, allocation matrix, or cumulative campaign claim.
Failed preflights 6606/6607 wrote nothing (bad carried hash, nonexistent helper
anchor respectively). Current helper is RegisterHolder, not RegisterTemporary;
subsequent edits validated all anchors and original bytes before writing.

### Computed observation storage identities

`CheckBorrows` now gives computed storage observed through `ObserveArray` a
checker-local root keyed by its expression syntax. `AcquireTemporary` runs after
normal expression evaluation, captures the path with event 1, and seeds contained
reference occurrences through the same `FixedStorageTarget` / `StoreContained`
operations as initialized locals. It does not register a cleanup holder. Integer
arrays therefore have an identity even when no counted-content holder exists.
Inline projections preserve this root. Ordinary parameter modes are unchanged;
this is not yet temporary-argument borrowing or summary-export completion.

An initial anchor preflight refused without writing. The subsequent edit built
with errors because it used nonexistent helper names; these were replaced with
the actual local-initialization operations before verification. No graders ran
against that failed build. Job 6627 then completed with exit 0: warning-free
Release build, explicit copy 4/4, local borrowing 9/9, six intended safety
refusals, and whitespace checks. Job 6630 completed with exit 0: allocator controls
in all four runtime layouts at both C -O0 and -O2. Observation controls retain
one allocation/release, and explicit copy retains two; computed controls check
once-only evaluation. This is generated-allocation evidence, not process memory,
performance parity, Debug-compiler coverage, or a cumulative language suite.

Next: call-capture storage mapping and summary-export boundaries, then canonical
parameter defaults and matching lowering. Generator, foreign ABI, generic/split
signature, and formatting contracts remain integration obligations.

### Temporary summary export and shared storage classifier

Temporary observation identities now remain internal when initializer or parameter-replacement reference slots are exported. Symbolic targets and causes retain their existing summaries; temporary-rooted targets/causes set the existing expired-slot fact rather than being passed to `SymbolicPath` or silently discarded. This prepares call-bounded temporary borrowing; parameter defaults are still unchanged, so these new export branches do not yet have a direct temporary-argument behavioral fixture.

Lifted the unchanged `ExistingStorage` classifier from binding checking to the surrounding checker scope so future argument admission can share the existing local distinction between stored projections and fresh owned results. No parameter mode or call admission changed.

Verification: jobs 6639 and 6648 each completed Release build plus explicit-copy 4 executions, local-borrow 9 executions, local-borrow safety 6 intended rejections, and whitespace checks, exit 0. Build logs: `/tmp/fixit-temporary-export-build.log` and `/tmp/fixit-shared-storage-build.log`. These checks establish focused compatibility, not temporary-call escape coverage, Debug-compiler equivalence or cumulative coverage. Earlier allocation matrix 6630 precedes these two analysis/refactoring changes; it was not rerun here.

Inspection lesson: ordinary calls capture reference arguments before later argument evaluation and read their contained-reference slots after all arguments; preserve that ordering. The actual lifetime selector is `Select`, with `ObserveArray` already selecting storage or evaluating/acquiring a computed temporary. Generic explicit-reference inference and generator reference restrictions/capture remain integration obligations before enabling ordinary aggregate parameter defaults. No workers or commits.

### Explicit aggregate generator borrowing prerequisite

Before changing canonical parameter defaults, expanded generators now admit
explicit aggregate `ref`/`const ref` parameters. Scalar reference parameters and
values containing stored references remain rejected by the existing generator
value-domain check. Lifetime entry registers borrowed parameters in the existing
alias map using the selected caller path and omits owned cleanup registration.
Lowering captures an `IrKind.Borrow` address, not an owning `Local`; ordinary
value captures retain their original copy/store/cleanup path. This makes producer
and consumer effects across yield use the same storage identity.

`graders/fixit-copy/generator_borrow.py` verifies mutable and readonly captures,
in-place consumer changes observed by the resumed producer, and break leaving
caller storage alive. The safety grader adds a producer element reference used
after consumer array growth; compilation must reject it with located LYC326.
Job6690: fresh Release build, 3 executions (C O0/O2, default runtime layout),
and all 7 safety rejections passed. The first implementation incorrectly used
`Local` for a captured address and all three executions failed IR validation;
using the existing `Borrow` node corrected the representation without weakening
validation. Initial harness setup also failed (wrong runner API and dictionary
anchor); those attempts ran no behavior assertions. A shell lacked fail-fast
and continued after the edit preflight failure; corrected campaigns use set -e.

Job6691 found 2 old generator execution fixtures needing the previously agreed
copy migration: local independent copies had become aliases, and `copy` was a
reserved local name. Their independence assertions and expected output were
preserved: `working = copy input`, `changed = copy items`, and `snapshot = copy
pair`. Job6694 then passed generator 45 executions/20 rejections, explicit-copy
4 executions, local-borrow 9 executions, whitespace and Python syntax checks.
The generator fixture migration is source-contract adaptation, not backward
compatibility evidence. No Debug-compiler, new allocation matrix, full cumulative,
or speed claim. Ordinary default parameter borrowing and unprefixed temporary
argument capture remain disabled; canonical modes, generics, foreign/formatting
contracts and unprefixed generator capture still need coordinated integration.

Several exact-anchor attempts refused before writing. The successful edit used
fresh source bytes and checked both original files before publication. No evidence
of concurrent writers was found; stale/reconstructed APIs were the cause of the
failed attempts. No workers, commits or installation were involved.

### Default aggregate parameter vertical slice

Canonical `ParameterType` now selects reference mode for ordinary array, tuple,
and nominal struct parameters, retaining explicit readonly mode and excluding
foreign function declarations. `CheckArguments` admits unprefixed existing storage
through the shared permission check, or a computed owned expression; explicit
scalar/reference acquisition retains its existing route and exact type rule.

Lowering shares `BorrowArgument` across ordinary calls, class methods, and
expanded generators. It selects storage once; computed values get an owning local
in the current cleanup scope, logical places become addresses, existing addresses
are reused. Reference captures do not transfer ownership into the callee.
Lifetime ordinary-call and generator capture distinguish explicit acquisitions
from unprefixed expressions, using the previously verified storage-or-temporary
observation path for the latter. Public temporary export guards remain in place.

Several exact-anchor preflights refused before writing. Two subsequent build
attempts failed because the ordinary-call helper used guessed `argument`/`a`
identifiers; the actual selected expression is `child`, preserving the loop's
receiver/record selection. No behavior was inferred from those failed builds.

Job 6726: fresh Release build and parameter grader 9/9 execution cases passed
(default runtime layout, harness C O0/O2). Added controls verify later-argument
in-place mutation is observed through the borrow and two fresh arguments execute
left-to-right. Before implementation, the former observed the old copied byte;
other mutation cases failed at immutable parameter checking.
Job 6727: explicit_copy 4/4, local_borrow 9/9, local_borrow_safety 7 intended
rejections, generator_borrow 3/3, and whitespace check passed on that build.

Limits: no Debug compiler, allocation matrix, broad cumulative, foreign ABI,
generic/method-specific, unprefixed generator, formatting-validator, or escaping
contained-reference evidence yet. This is a working vertical slice, not completed
parameter migration or a general lifetime-safety claim. No workers launched.

### Default-parameter boundary checks

The unchanged Release compiler from the initial parameter slice passed expanded
public checks. Job 6730 passed all 11 safety rejections: unprefixed readonly
parameter/static constant/readonly field calls retain LYC308, and a later argument
that grows the outer array invalidates an earlier inner-descriptor argument with
LYC326. The grader requires the intended located diagnostic, exit 1, and no stdout.

Job 6732 passed seven generator executions at C O0/O2 in the default layout:
explicit captures remain compatibility controls; default mutable/readonly capture,
break behavior, and a once-constructed fresh owner used across a yield also pass.
Job 6734 passed the generated allocator matrix in all four runtime layouts at
O0/O2. Named aggregate calls, fresh aggregate calls, and fresh generator arguments
each matched the owner-only baseline of one allocation and one release. Explicit
copy remained the discriminating two-allocation/two-release control. These counts
are generated allocator activity, not process-memory, timing, or universal leak
proof.

Job 6737 passed 11/12 parameter cases: the method fixture omitted its required
constructor and was rejected with LYC329 before exercising capture. Adding the
ordinary `func Editor(self) {}` constructor corrected the fixture. Job 6743 then
passed 12/12 cases, including inferred generic aggregate specialization, split
function declaration/body, and class-method aggregate arguments; whitespace passed.
Expected outputs and independence requirements were not weakened.

No compiler edits occurred during these campaigns. Debug compiler, broad cumulative
checks, foreign ABI regressions, formatting-helper signature validation, and
fresh temporary contained-reference/escape checks remain outstanding. The lesson
is to verify canonical signature consumers separately: ordinary, generic, split,
method, and generator capture are distinct implementation paths even when source
syntax is uniform.

## Formatting and foreign boundary integration

Default borrowing exposed a formatting contract mismatch: `join_fields` was
canonically borrowed while the formatter validator and synthetic IR call still
required/transferred an owned argument. Declared its read-only borrowing explicitly,
updated the validator, and materialized the pieces array in a scoped owning local
before passing its address. The joiner neither owns nor releases that storage.
Renamed the reserved `copy` local in the to_string fixture without changing output.
Initial edit preflights refused stale anchors without writes; first landed build
failed because Store arguments were ordered incorrectly, then corrected against the
existing helper. Job6765: fresh Release build, boundary10/10 and execution9/9 passed
(default runtime layout, grader C optimization settings). Includes snapshot-before-
mutation and later-question-mark cleanup cases, not a full formatting matrix.

Native scalar widths/order passed (6767), and native struct/header nested by-value
roundtrips passed four layouts (6748, repeated6771). Buffer regression initially
accepted a missing explicit ref: declaration-mode exclusion alone was insufficient.
Restricted unprefixed aggregate-reference admission to non-foreign callees.
Preserved the missing-ref rejection. Migrated the immutable-write fixture from a
now-writable fresh aggregate let to an explicit const-ref alias, preserving LYC308.
Job6771: fresh Release build, five buffer refusals, buffers four layouts, structs
four layouts, ordinary parameters12/12, and whitespace all terminal success.
No Debug compiler, full cumulative suite, or temporary-contained-reference escape
coverage claimed. Formatting run precedes the narrow foreign admission guard;
stdlib comment-only update afterward does not change behavior. No live jobs.

## Temporary contained-reference investigation (open)

New temporary View{cell:ref number} call exposed a compiler invariant crash:
contained dereference had no live referent slot (6775/6776). AcquireTemporary
seeded referent targets but omitted event16 storage-to-slot attachment. Added that
attachment using the same occurrences and existing analysis event; no new cleanup
owner. Fresh Release build6783 succeeded; corrected mistaken test diagnostic
metadata from LYC323 to actual LYC343 for prohibited reference-bearing returns.
Returning such a wrapper was initially proposed as positive incorrectly; moved to
negative without broadening the language. Job6784 terminal0: parameters13/13 and
safety13 passed, including temporary mutation and later-argument invalidation.

Further control6785: nested temporary containing a reference correctly rejected,
but callee-invalidates-temporary-contained-reference compiled successfully instead
of LYC326. Compile-only; unsafe program NOT executed. Safety grader currently has
15 cases and fails on this open defect; downstream generator command did not run.
Need trace callee ordered invalidation/use obligations and contained-slot mapping;
do not weaken test or claim temporary-reference safety complete. Several preceding
anchor preflights refused without writes; actual helper uses result/occurrences and
StoreContained(node, occurrences, values), not reconstructed names.

### Resolved callee-use omission

The ordered-effect machinery was not the missing piece. Scalar member-read
optimization observed node.ChildAt(0), checking wrapper storage but omitting the
selected reference field's referent use. Changed it to ObserveArray(node), reusing
existing inline projection/reference dereference logic. This preserves cheap reads
while tracking the actual dependency. Fresh Release build6791 and safety15/15,
parameters13/13, generators7/7, locals9/9, explicit-copy4/4, whitespace all passed
terminal0. Default runtime execution layout with existing grader optimization
settings; no Debug compiler or general lifetime proof. The unsafe callee test only
compiled and was never executed. Allocator four-layout O0/O2 rerun6792 running at
this record; not yet a result. Earlier failure above is retained as investigation
evidence, not current unresolved status. No commit/push/install.

Allocator follow-up: job6792 completed with exit0 across four runtime layouts and
C O0/O2. Borrowed observations and named/fresh/generator arguments matched the
one-allocation/one-release baseline; explicit copy remained two/two. No timing
or whole-process memory claim.

Compatibility baseline job6795 collected separate exits: ch07, tuples, struct_values,
borrowed_structs failed; structs and generics passed. Collection exit0 is not suite
success. Chapter7 migrated independence cases to explicit copy and readonly cases
to const-ref aliases, preserving expected outputs/diagnostics. Named return copies
made explicit in those fixtures. Job6804 completed exit0, 112/112 execution cases;
full log /tmp/fixit-ch07-migrated-a.log. Named aggregate return/global ownership-intent
enforcement remains an open implementation obligation, not completed behavior.

Normative Section5 now describes writable aggregate let owners, fixed-target default
aliases, explicit copy, ordinary aggregate borrowed parameters and foreign exceptions.
This is an agreed contract update, not proof all implementation obligations are done.
Named aggregate return/global intent enforcement remains pending; construction chapters
and cheat sheet still require absorption before another whole-book reconstruction.
No existing historical chapter endpoint is claimed to implement these new defaults.

## Bounded fixture migration and copied-reference dependencies

Two authorized authoring assistants completed disjoint migrations (not reviewers or
independent students): tuples/struct_values and borrowed_structs/const_ref. Both
were stopped before rebuilding. Expected outputs and rejection codes retained;
fixture-owned reserved `copy` names renamed, independence now explicit, readonly
fixtures use actual readonly paths. Tuple report: 19 executions/14 rejections pass;
const-ref report: 14 acceptance/20 rejection and 8 executions pass on frozen Release.
Parent audited borrowed_structs/const_ref diff; value-file diff still needs parent audit.
Struct_values remains 17/18 executions, 4/5 rejections: expected LYC304 nominal mismatch
reports LYC300, and return-parameter-cleanup expected LYC330 is accepted. Neither
expectation weakened. Cleanup hazard compiled only, not executed; investigate whether
missed invalidation or changed temporary lifetime before selecting a correction.

Borrowed-struct migration exposed a real explicit-copy analysis defect: copying a
reference-bearing wrapper lost its contained-reference dependency facts. Existing
runtime copy preserves the referent, so later invalidation must still reject use.
CheckBorrows expression completion now snapshots contained targets for unary copy
just as for grouping. This changes analysis, not runtime ownership. Stale-anchor
preflights6863/6864 made no edits/builds; actual dictionary-return helper inspected
before successful6867. Fresh Release build plus borrowed_structs20 executions/23
rejections, explicit_copy4, local_borrow_safety15, parameters13 and whitespace all
passed (job6867 exit0). No Debug, full cumulative, or new allocator matrix after this
analysis-only correction claimed. Build log /tmp/fixit-copy-contained-build.log.

Lesson: independent aggregate storage does not imply independent referents for
reference-valued fields. Dependency snapshots must survive explicit recursive copy.

### Fresh borrowed-call cleanup investigation

The retained `struct-return-parameter-cleanup` rejection remains unresolved and was not executed. Its `Drop.final` destroys a newly constructed `Item`; the expected LYC330 uses the compiler's conservative same-class invalidation rule, not proof that this finalizer destroys the returned instance itself.

Source inspection confirms ordinary `BorrowArgument` materializes a computed value into a region-owned local, but does not hand that owner to call-completion cleanup. `ReleaseBorrowedArguments` currently covers participant parameters only. In `CheckBorrows`, the ordinary call-completion loop still invokes `MoveAggregate` for every argument, including newly borrowed parameters. Thus runtime scope lifetime and analysis ownership transfer both require correction to the agreed call-bounded temporary contract. No fix or new test pass is claimed here.

Planned correction: retain the actual owner created by computed storage selection, including a parent record when selecting its field; ordinary/method calls release these owners after capturing the result. Existing named borrowed storage must never be released. Generator captures retain expansion-scoped owners across yields. Lifetime analysis must retain borrowed temporary holders, register the result first, then use existing holder-release events for call-bounded owners. Preserve the failing rejection and add exact cleanup-order behavior controls. Earlier guessed event numbers and reconstructed helper signatures were not reliable; current source uses Event(node, 9, holder) for holder release.

### Fresh borrowed-call cleanup correction (parent verification)

- Lowering now optionally reports computed owners through `SelectStorage`, including the whole computed parent of a selected field. Ordinary and method calls retain these identities and release ownership-bearing owners after capturing their result. Named argument storage is not collected. Generator capture deliberately omits this call-end collector and retains expansion-scoped lifetime across yields.
- Lifetime analysis retains selected argument paths, releases temporary-root holders after result registration, and no longer marks ordinary reference arguments as value transfers. Existing holder-release event 9 and normal lowering cleanup operations are reused; there is no new runtime ownership model.
- The original `struct-return-parameter-cleanup` case now passes its required rejection. It tests conservative same-class destruction, not actual destruction of the returned instance. It remained compile-only.
- Added `fresh-argument-cleanup-boundary`: counted finalizer counters verify direct fresh-wrapper cleanup at call end, whole fresh-parent cleanup after borrowing its array field, and survival of named storage until its owning function ends. Release parameter grader: 14/14 executions passed, including this control, at the harness's C optimization levels. Generator 7/7 and safety 15/15 passed before adding the test-only counter fixture. Struct values: 34/34 executions and 41/42 rejections; nominal mismatch remains unresolved (`LYC325` versus expected `LYC304`).
- Failure record: repeated preflight anchor failures changed no files; some read-only commands were not fail-fast and their terminal exit alone was not evidence of earlier success. The coordinated build first failed on a nonexistent `Drop` helper. After using the existing release IR, a plain non-owning reference wrapper exposed invalid unconditional DropStruct emission; guarding with `Owned(type)` and passing the cleanup type corrected it. The next Release build and focused campaign passed.
- Navigation lesson: current source uses `Visit`, `IrResult`, `target`, and component-keyed actual paths; earlier reconstructed names and signatures were unreliable. Exact small source reads and unique operation/context anchors are required. No concurrent writer was established.
- Allocation matrix job 6937 is running against unchanged Release inputs (four layouts, C O0/O2). Its result is pending here, not a claimed pass. No Debug compiler/cumulative/performance/reconstruction/human acceptance claim. No commit or installation.
- Follow-up: allocation matrix job 6937 completed exit 0, all four layouts at C O0/O2. Borrowed/fresh/generator cases retain (1 allocation,1 release), explicit copy (2,2); final whitespace check passed. Inline report clipped; full receipt retained by host. Generated allocation/release evidence only, not timing or process-wide leak proof.

### Ordinary argument diagnostic preservation

Default aggregate borrowing initially changed the nominal `P` versus `Q` argument
mismatch to LYC325. `CheckArguments` now uses the existing `RequireType` diagnostic
for unprefixed ordinary aggregate arguments before retaining the exact-storage
check. Explicit reference and foreign acquisition paths are unchanged.
Fresh Release build and Chapter 10 struct-values grader passed (34 executions,
42 intended rejections); all 15 focused borrow-safety rejections passed, and
whitespace checks passed (job 6942). This is focused evidence, not cumulative
verification or Debug-compiler coverage.

### Explicit owned return/global boundaries

The unchanged compiler accepted four named-storage cases (local return, parameter return, field return, whole-global assignment), establishing the missing admission rule. `graders/fixit-copy/owned_boundaries.py` retains these rejections plus four fresh/explicit-copy positive controls. It requires located LYC306 with the explicit-copy message, exit 1 and no stdout; positive controls require silent exit 0.

The checker now rejects existing aggregate storage at ordinary returns and whole-global binding assignment after existing type/contained-reference checks. Fresh constructions/calls and explicit copies remain valid. No move inference or owned-field change was introduced. Standard-library byte-array return sites in format.ly and the error-message field return now explicitly request independent copies; no library exemption was added. The initial test after admission correctly exposed an unmigrated library return and did not count as a fixture rejection pass.

Job6964: fresh Release build, all eight boundary cases passed. Job6965: explicit_copy, local_borrow, local_borrow_safety, parameters (14), generator_borrow and Chapter22 formatting completed exit 0; git diff --check passed. Build log /tmp/fixit-owned-boundary-build.log; focused logs /tmp/fixit-owned-*.log. No Debug, cumulative, new allocation matrix or performance claim. Remaining: expand nominal/tuple/qualified-global boundary coverage, broader migration, documentation/reviews/student. Several exact-anchor preflights refused without writes before the final paired checker edit; no verification is attributed to those attempts.

### Ownership-boundary shape and qualification coverage

Expanded `owned_boundaries.py` from eight to eighteen checks: paired rejection
and explicit-copy controls for struct and tuple returns/global replacement, plus
qualified `state.saved` replacement. Source inspection found qualified globals
resolve to the canonical Global symbol before the same assignment guard; no
compiler change was needed. Job 6973 passed all eighteen against the existing
Release DLL, and whitespace checks passed. These are semantic admission checks,
not new native-execution or allocation evidence.

Added `graders/fixit-copy/README.md` documenting public invocation, stable case
identifiers, retained status, comparison contracts, allocation evidence limits,
and separation from cumulative/review/student/human completion. The whole README
command block has not yet been run as one walkthrough. Job 6980 checked source
contracts and whitespace. A frozen seven-grader Release regression collection is
running as job 6975 with receipts in `/tmp/fixit-owned-regression-a`; do not infer
its final outcome from this entry or intermediate passes.

The frozen Release collection (6975) completed with exit 1: Chapter 7, tuples,
structs, struct values, borrowed structs, and generators passed; generics had
16/17 executions and all 10 rejections pass. Saved compiler/grader before/after
hashes matched. The sole failure was `generic-aggregate-independent-copy`: its
identity function returned named aggregate storage without explicit copy.
Migrated that return to `return copy value`, preserving array/tuple independence
assertions and expected bytes. No compiler edit. First edit preflight (6984)
failed on a guessed next-fixture anchor before writing; actual block inspection
and unique edit corrected it. Full generic rerun is job 6987, receipt
`/tmp/fixit-owned-generics-migrated.log`; outcome pending in this entry.

Lesson: generic identity does not exempt an owned aggregate return boundary.
An identity helper promising independent aggregate results must request copying;
scalar specializations retain their value behavior. This migration preserves the
original independence contract rather than changing its expected output.

### Cumulative entry migration

The selected Release generic rerun completed successfully: 17 executions and 10
rejections after making the independent-result fixture explicitly copy its input.
The first fresh cumulative run (`/tmp/fixit-cumulative-a.log`, job 6990) stopped
with exit 2 at Chapter 4 after its Debug build succeeded. Five semantic fixtures
needed source migration: three immutability/assignment-flow cases now use scalar
storage (preserving the unchanged permission rule), the string-return positive
explicitly copies its borrowed input, and a local named `copy` is renamed `result`.
Expected diagnostics remain unchanged. The full migrated Chapter 4 grader passed
against Debug (job 6995, `/tmp/fixit-ch04-migrated.log`); whitespace checks passed.
This is fixture migration, not a compiler fix or a cumulative pass. Tests after
the first failure were not reached in campaign A.

Campaign B (`/tmp/fixit-cumulative-b.log`, job 6996) terminated with exit 2
at Chapter 5: 79/80 execution cases passed; branch-assignment's named string
return required explicit copying. Changed only `return result` to `return copy
result`, preserving both branch outputs. The full Chapter 5 Debug grader then
passed (job 7009, `/tmp/fixit-ch05-migrated.log`), as did whitespace validation.
Later cumulative commands were not reached. The book index now visibly marks the
unabsorbed maintenance boundary; historical accepted chapters remain historical,
not certification of this working compiler. No compiler changes in these migrations.

### Debug remainder collection and teaching draft

After cumulative campaign B stopped in Chapter 5, diagnostic collection job 7012
ran the 40 remaining Makefile Python commands against the frozen Debug compiler.
It terminated with exit 1: 25 commands passed and 15 failed. Saved evidence is
`/tmp/fixit-debug-remainder-a/receipt.json`, individual numbered logs, and before/
after manifests. The receipt records complete collection and unchanged tracked
inputs; its hash set covered selected compiler source directories, library sources,
public Python/JSON graders, and the DLL, not every repository file. This is neither
a full `make test` pass nor Release verification.

Failures included reserved `copy` identifiers, independent aggregate fixtures now
selecting aliases, named aggregate returns requiring explicit copies, and a
condition-holder observer whose former scope assumption needs reconciliation with
call-bounded temporary cleanup. Preserve safety and ownership assertions while
migrating; a parser failure before an assertion is not evidence for that assertion.

Added `book/fixit-explicit-copy.md` as explicitly unfinished conceptual teaching,
linked from the maintenance notice. Exercises, practical walkthrough, cumulative
verification, reviews, and reconstruction are not complete. The authoring guide
now records Bill's explicit exception permitting two fix-it chapters and deferred
historical absorption, which remains required before whole-book reconstruction.

Chapter 8 migration is in progress: explicit copies preserve field-return,
stale-object copy rejection, field-copy independence/capacity, survival after
owner destruction, and counted-array independence. Expected outputs and diagnostic
contracts are unchanged. Initial batch preflight refused an inaccurate anchor and
wrote nothing; a trailing successful whitespace command did not make that edit
successful. Corrected all-anchor, original-byte-checked batch landed; job 7041 is
running the three affected graders. Its result is not yet claimed here.

### Continued Debug migration and condition ownership observer

Jobs 7053 and 7056 collected: typeof, matchtype, multiclass migration,
object-field migration, nullable handles, Chapter 8 ownership, and canonical
inspection passed. Chapter 8 layout still failed at counted-array independent
descriptor behavior. Subsequent migration makes that descriptor copy explicit.
Chapter 9 independence/owned-return fixtures and counted finalization emission
control now request explicit copies; object-handle alias cases stay unchanged.
Participant aggregate copies and round-trip owned returns likewise request copy;
expected outputs and diagnostics are unchanged.

The condition ownership observer previously prohibited every initialized holder
release before the loop body. Actual inspected IR for
array-condition-eager-later-break materializes a fresh argument, calls its
borrower, then releases that argument before consuming the boolean result.
The observer now permits an initialized holder's early release only after that
holder appears among completed call operands. Empty Local initialization clears
remain legal; directly produced owned values start initialized. Existing fixed
address/no-transfer-from-borrow assertions and interpreter checks remain.
This changes an obsolete lifetime expectation, not the call-bounded contract.
Further sensitivity verification of this observer remains pending.

Several exact-anchor preflights refused before writes. One attempt saved the
observer before a later participant anchor refused; no tests ran in that attempt.
Corrected edits passed Python syntax and whitespace checks. Job 7083 is the
pending four-grader Debug rerun (layout, ownership observer, C emission,
participant aggregates), logs /tmp/fixit-structural-c. No compiler changes,
Release cumulative result, full cumulative pass, or performance claim here.

### Structural migration closeout and cumulative campaign C

Job 7083 completed with layout and default participant checks passing, but both
Chapter 9 graders failing at four remaining implicit-copy fixtures. Those exact
class-array/string/index-copy/owned-ref-return sites were migrated to explicit
copy without changing expected behavior. Job 7090 then completed with exit 0:
Chapter 9 ownership and C emission, and participant aggregate checks in all four
runtime layouts. Receipts: /tmp/fixit-structural-d/results.json and 0..5.log.
No compiler source change was needed for this migration slice.

The isolated condition-observer probe (7087) passed five synthetic controls:
empty initialization clear and release after borrowing call were accepted;
release before borrowing call, release after unrelated call, and early release
of an owned Copy result were rejected. These were development probes, not a new
retained grader. The real condition case also passed in the compiler-backed run.

Job 7093 starts a fresh full Makefile test campaign with the established offline
SDK, Debug then Release; /tmp/fixit-cumulative-c.log. At this record only the
Debug build and early checks are observed. No cumulative success is claimed.
Later chapters, focused fix-it checks, teaching completion, reviews, independent
reconstruction, and human acceptance remain separate outstanding work.

### Documentation while cumulative campaign C runs

Kept compiler, stdlib, and grader inputs unchanged while job 7093 runs `make test`
(Debug then Release, Chapters 1–15). Expanded the fix-it draft with construction
exercises linked to the public focused-grader command contract. Added a disposable
Take it for a Spin example covering caller mutation, fixed-alias replacement, and
explicit independent copying. Its extracted shell block passed `bash -n` in job
7128; actual compiler/native execution remains pending. No human acceptance claim.

Read the entire frozen-Chapter-23 cheat sheet before writing the Lyric example;
its historical rules remain labeled for that compiler. Corrected two contradictory
current-spec remnants: the binding introduction's independent-assignment claim and
requirement 55's independent ordinary string-parameter claim. The detailed binding
rule already stated the new contract. Lesson: introductory summaries and numbered
requirements must agree with the detailed rule, not retain implicit-copy promises.
Whitespace passed. Several exact-anchor preflights refused without writing; final
spec corrections and walkthrough append were read/checked separately. No compiler
change or new regression result is implied by these documentation edits.

### Practical walkthrough verified while cumulative Release checks continue

Job 7143 executed the published shell block with only DOTNET and COMPILER paths substituted. A disposable copy of the already-built Release output tree isolated the walkthrough from cumulative job 7093; no compiler, library, or grader inputs changed. Terminal exit 0, exact lines `original=9 snapshot=1` and `original-length=3 snapshot-length=2`, and cleanup completed. This verifies the small alias/copy demonstration, not performance or human acceptance. Draft status updated accordingly. Cumulative job 7093 remains pending.

### Later integration collection prepared, not yet executed

Prepared `/tmp/fixit-later-behavior.py` and its 57-command plan for Release compiler-command behavioral checks across Chapters 16–23. It records per-command logs/exits, continues after failures, and fingerprints compiler/library/runtime/grader sources plus the Release DLL before and after. This diagnostic collection is not the complete runtime-layout matrix, syntax campaign, or source-model observer coverage. Source-root/model observers remain separate obligations. No commands from this plan have executed at this point; cumulative job 7093 remains active.

Preflight caught stale Chapter 23 README filenames: `semantics.py`, `modules.py`, and `bits.py` are absent; actual retained files are `scalar_rejections.py`, `module_constants.py`, and `float_bits.py`. Their interfaces were inspected and the temporary runner corrected. README repairs await the frozen campaign boundary. Chapter 16 actual model observers are `scope_ir.py` and `expansion_model.py`; older remembered names must not be used. Chapter 20 README still describes ordinary parameter copying and needs alignment. Chapter 19 `status_values.py` has a struct-copy-purpose fixture whose implicit local binding now aliases; audit and preserve its original purpose rather than assuming its pass proves copying. No grader-tree edits made during the cumulative campaign.

### Cumulative C failure, scope correction, and implicit-wrapper borrow defect

Job 7093 terminated exit 2. Corrected earlier progress wording: Makefile's main Chapter 1–14 sequence completed in both Debug and Release, then its separate nested `test-ch15` target failed during its first Debug run (176/197 executions, 165/168 rejections). The switch to Release did not prove Chapter 15 had already passed Debug. Overall cumulative verification remains failed; Chapter 15 Release was not reached by that wrapper.

Most enum failures exposed old implicit-copy or readonly-pattern fixture assumptions. One was a compiler defect: `let text: Text = bytes` with an admitted array-to-enum payload conversion selected an implicit reference using the initializer's array type but declared the local as the enum. IR validation crashed with `Borrow: result must preserve operand type`. Added retained focused case `implicit-wrapper-is-owned-not-storage-alias`; job 7166 reproduced the crash (9/10 local cases passed). Exact-type guard in CheckBinding now requires `actual == declaredType` before default local borrowing. Implicit wrapping remains an owned construction, not a differently typed storage alias. Job 7171 built fresh Release and passed local_borrow 10, local_borrow_safety 15, owned_boundaries 18, and whitespace checks. No fresh Debug or cumulative result for this compiler fix yet.

Several guessed edit anchors refused before writing; no fixes or tests are attributed to those refusals. A first enum migration plan also failed preflight; corrected plan used actual failed tuple fixtures and checked unchanged expected outputs/diagnostics. Job 7179 is running the complete Release enum grader after 23 fixture-source migrations: explicit independence, explicit copies from readonly pattern bindings, owned returns, and reserved identifier renames. Unsafe rejection fixtures remain compile-only. Later 57-command integration collection remains prepared but unexecuted.

The normative string-alias introduction was also corrected: fresh aggregate let owners are writable; changed text explicitly copies original; byte/text bindings alias existing storage. This removes another historical example contradiction, not a new contract change.

### Chapter 15 Release migration verification

The full Release enum grader completed with exit 0 after the exact-type local-borrow correction and 23 source-only fixture migrations: 197 execution cases and 168 rejection cases passed (`/tmp/fixit-enums-after.log`, job 7179). Expected outputs and diagnostic expectations were preserved. This resolves that focused Release boundary, not the failed cumulative wrapper: the main Chapters 1–14 sequence passed both configurations before Chapter 15 stopped its first Debug run. Fresh Debug build plus local-borrow, safety, owned-boundary, and complete enum checks are running separately (job 7185); no Debug result is claimed here. The prepared later-chapter integration collection has not started.

### Constructor call-boundary defect found during read-only audit

Fresh Debug build and focused local-borrow 10, safety 15, owned-boundary 18, and full enum 197 execution/168 rejection checks completed successfully (job 7185). Later Release behavioral collection job 7190 is active with frozen inputs. During a read-only lowering audit, the computed-argument owner release loop was found inside the non-constructor branch. A disposable counted-finalizer probe constructs `Sink(Wrapper { token:Token(), bytes:[7] })` and checks the finalizer counter immediately after construction; it fails with the intended assertion, showing delayed cleanup. No unsafe access is executed. The first disposable Python wrapper forgot to propagate runner.main's return code and falsely exited 0 despite 0/1 in its log; chat's initial pass claim was corrected immediately on reading the receipt. Corrected wrapper job 7201 exits 1 (`/tmp/fixit-constructor-owner-probe-corrected.log`). No compiler or retained grader edit has been made while collection runs. Next: retain this regression and separate constructor argument-owner cleanup from participant cleanup after the frozen collection terminates.

### Later integration collection and constructor correction

Job 7190 completed its 57-command Release diagnostic collection with 45 passes and 12 failures (exit 1; receipts under `/tmp/fixit-later-behavior-a`). This is not a full matrix or cumulative pass. Failures include source migrations, a qualified-global lifetime-analysis crash, native struct access incorrectly treated as managed borrowing, and a collector setup error for `posix_files.py` (missing candidate-root argument). Preserve each receipt while resolving its actual cause.

Constructor cleanup correction: moved computed-argument owner release outside the `!constructing` condition while retaining participant-specific release inside it. The new receiver is not in the computed-argument owner list. Retained `constructor-fresh-owner-call-boundary` in `parameters.py`; fresh Release build and all 15 parameter executions plus the 15 safety refusals passed (job 7204, `/tmp/fixit-constructor-*.log`). This repairs the demonstrated delayed-finalizer behavior; no new Debug or allocator matrix claim yet.

Qualified-global crash: scalar inline-field observation dereferenced the syntactic receiver's missing semantic fact for package qualification. A field-shaped qualified name is not necessarily a runtime field projection. Added a receiver-fact guard in the existing optimization; first exact-anchor attempt refused without writes, corrected edit is under verification in job 7211 (fresh Release, global_modules.py, focused safety). Do not claim its outcome until the terminal receipt.

### Qualified names and native value reads — verified corrections

Job 7211 completed a fresh Release build, Chapter 18 qualified-global checks,
focused borrow-safety checks, and whitespace validation. Scalar member observation
now requires an actual receiver fact: package qualification has a canonical symbol,
not a runtime receiver. The former null dereference is not an intended rejection.

The later collection manifest confirms complete=true and unchanged=true: 57
commands, 45 passes and 12 failures. This remains diagnostic Release coverage,
not the final full-layout/model-observer campaign.

Native struct-access failure was not fixed by migrating its snapshot fixture.
The normative native contract requires detached indexed values. ExistingStorage
now excludes NativeStorageIndex paths (including inline projections), preserving
that contract rather than trying to make unchecked native addresses managed
aliases. Job 7221: fresh Release build; native struct access all four layouts and
four intended refusals; parameters 15/15; safety 15/15; whitespace, all terminal 0.
Explicit native references remain forbidden. First anchor preflight refused without
writes/build. No fresh Debug, allocation matrix, or cumulative proof for this fix.

### Remaining integration migrations in progress

Job 7228 passed Chapter 18 globals (19 executions, 13 rejections) and Chapter 19
propagation (6 executions). Explicit copy now preserves the global-array snapshot
and the ordinary Status return; expected outputs and diagnostics are unchanged.
Construction teaching now includes native detached reads, runtime-receiver checks
for qualified names, and constructor call-bounded cleanup. It describes actual
typed release-and-empty operations rather than a nonexistent helper name.

Job 7238 is the next live fail-fast Release campaign: array iteration, floats,
directories, then posix_files with its required candidate-root positional argument.
Source migrations preserve independent byte/float/tuple snapshots, use explicit
readonly aliasing in the iteration permission refusal, rename reserved identifiers,
and explicitly copy the directory walker's readonly path before appending.
The earlier posix_files failure was collector setup, not I/O behavior. No terminal
result is recorded here yet. Chapter 23 constant migrations remain unperformed.
Several earlier migration preflights refused inaccurate anchors before writes;
no test or edit success is inferred from those refused attempts.

### Later fixture migrations and constant reruns (jobs 7238–7247)

Job 7238 passed array iteration (18 executions, 16 refusals), then stopped on the remaining float generic identity's implicit aggregate return; directories/files were not reached. Changed only that helper to `return copy value`. Job 7242 passed floats (45 executions), directories and file I/O across their four layouts. File invocation supplies candidate root: its original collection failure was setup, not I/O behavior.

Chapter 23 aggregate/static-allocation fixtures renamed reserved local `copy` to `duplicate` and explicitly copied constant data. Expected outputs, allocation assertions and borrowed-static controls remain unchanged. Job 7247 passed module_constants, aggregate_constants, module_execution and static_storage against current Release. Qualified constant checks passed unchanged after the receiver-fact correction. No new Debug, full cumulative or universal allocation/safety claim follows from these focused reruns. Exact terminal logs are `/tmp/fixit-constants-{module_constants,aggregate_constants,module_execution,static_storage}.log`; prior failed collection remains retained.

### Prepared final focused collection; cumulative run still active

Prepared `/tmp/fixit-focused-final.py` outside the project. Its `--plan` validates 23 commands: published fix-it handwritten recognition and six behavioral/safety/boundary graders for Debug and Release; four allocation layouts per compiler configuration (allocation harness internally checks C O0/O2); one PEG recognition run. Saved plan `/tmp/fixit-focused-final-plan.json`. Script syntax, entry-point paths and allocation option ordering checked; no command in this collection has executed yet. The collector refuses an existing receipt directory, records each exit/log, and fingerprints source inputs plus both compiler DLLs before/after. Planned output `/tmp/fixit-focused-final-a`.

Fresh cumulative job 7251 remains active with compiler/library/runtime/graders frozen. Latest inspected current-configuration progress includes Chapter 5 80 executions, Chapter 6 250 executions, and Chapter 8 154 checking cases; these are intermediate results, not overall completion. Later behavioral collector remains prepared but unstarted. A read-only ownership-boundary audit confirmed return escape checks precede explicit-copy admission and qualified whole-global assignments use the canonical Global-symbol branch; no source change followed that audit.

### Cumulative main-sequence boundary and follow-up inventory

Job 7251 reached `make test-ch15` after the main Chapters 1–14 sequence passed in both Debug and Release. The Chapter 15 Debug rebuild succeeded with zero warnings/errors; its tests are still running. This is not yet a full `make test` pass. Executable campaign inputs remain frozen. The focused 23-command collector and later 57-command collector remain unstarted.

Read-only inspection identified two pending corrections after the freeze: `status_values.py`'s `status-values-and-copies` fixture still says `let copied = failure`, which now borrows rather than tests the intended Status copy; restore explicit `copy` without changing expected output. Both Chapter 20 POSIX write/file graders require candidate root before the compiler command, but their README commands omit that argument. Correct the public commands, not the grader interface.

Saved `/tmp/fixit-model-plan.json`, a verified but unexecuted 14-command source-observer plan. Named-argument observers cover Chapter 16 scope/expansion, Chapter 17 diagnostics/module/discovery/package model/package checks, Chapter 18 global IR, and Chapter 19 library lifecycle/fallible identity. Pointer and formatter observers use positional SDK then candidate-root arguments and run in Debug and Release. Incorrect guessed observer filenames were read-only preparation errors, not test failures; actual paths and parsers supplied the saved plan.

Teaching audit: the fix-it chapter explains exact-type borrow admission, native detached reads, receiver-less qualified names, and constructor argument cleanup. Its broader regression obligation still needs exact public commands/scope before reconstruction; the phrase “applicable cumulative suites” alone is insufficient. Later syntax and runtime-layout obligations remain separate from the default-Release behavioral collector. No formal review or student has started.

### Fresh cumulative completion and focused-matrix launch

- Job 7251 (`make test`, `/tmp/fixit-cumulative-final-a.log`) finished with exit 0. The main Chapters 1–14 loop passed Debug and Release, followed by Chapter 15 in both configurations. Final Chapter 15 evidence includes 197 executions, 168 rejections, union-initialization checks, 37 canonical union/IR observations, and 16 syntax cases per configuration. This campaign postdates the exact-type binding, constructor argument cleanup, qualified-name Fact guard, and native detached-storage fixes. It excludes Chapters 16–23 and the fix-it-specific matrix.
- After that freeze ended, restored `let copied = copy failure` in Chapter 19's `status-copy-and-message-independence` fixture, preserving expected output. Default borrowing had silently stopped this fixture from exercising its named copy operation. This correction needs later-chapter execution; the cumulative campaign does not cover it.
- Corrected Chapter 20's POSIX write interface summary and file invocation to include the required candidate root. Replaced the adjacent stale ordinary-parameter copying sentence with the current default aggregate borrow/explicit-copy distinction. Two exact-anchor preflights refused before any writes; the final applied edit and whitespace check succeeded.
- Launched `/tmp/fixit-focused-final.py /tmp/fixit-focused-final-a` as job 7323. Its 23-command Debug/Release focused, allocation-layout, and syntax campaign is active, not yet a pass. Compiler/library/runtime/graders remain frozen. The 57-command later behavioral runner and 14-command model plan remain unstarted. No review, student, human acceptance, commit, or installation occurred.

### Focused final matrix completed; later behavioral rerun active

The prepared focused campaign (job 7323, `/tmp/fixit-focused-final-a/results.json`) finished with exit 0. Fresh receipt inspection confirmed `complete: true`, all 23 commands exit 0, and identical before/after input hashes. This covers Debug and Release compiler recognition plus six focused behavior/rejection suites, allocation checks in all four runtime layouts for each compiler configuration (each at C O0 and O2), and the fix-it PEG fixtures. It is not later-chapter cumulative, source-model, review, reconstruction, or human-use acceptance.

The serial 57-command default-Release later-chapter rerun is now live as job 7330, using `/tmp/fixit-later-behavior.py` and `/tmp/fixit-later-behavior-b`. It includes the corrected explicit Status-copy fixture. Keep compiler/library/runtime/grader inputs frozen until its terminal receipt. The 14-command source-model plan remains unstarted, as do remaining final later-chapter matrix obligations, reviews, and reconstruction.

### Later behavioral campaign and model-observer correction

- Job 7330 (`/tmp/fixit-later-behavior-b/results.json`) completed with exit zero: 57/57 later-chapter default-Release commands passed, complete receipt and identical input hashes independently checked. This includes the explicit Status-copy correction; it is not full two-configuration/layout coverage.
- Prepared source-observer collector `/tmp/fixit-model-final.py`. Campaign 7347 completed with unchanged inputs and 11/14 passes. Chapter 16 scope/expansion invocations incorrectly used named arguments instead of positional SDK/candidate arguments (setup failures). Chapter 17 package-check reached reserved identifier `copy` before the intended visibility check (fixture migration).
- Corrected the two invocation forms and renamed only scalar `let copy = item;` to `let observed = item;` in the package-check fixture generator. Expected outputs and diagnostics are unchanged. Failed edit preflights wrote nothing; one earlier explanation incorrectly called an absent anchor nonunique, corrected after reading actual source.
- Corrected Chapter 22 grader README milestone wording: float-format rejection remains applicable through Chapter 23; integration, not the static-constants chapter, replaces it with success. No grader expectation changed.
- Job 7354 is the live complete 14-command model rerun, using `/tmp/fixit-model-final-b.py`, output `/tmp/fixit-model-final-b`. Inputs frozen until its terminal receipt. First campaign receipts retained. Broader later-chapter configuration/layout/syntax coverage, formal reviews, and isolated reconstruction still pending.

## Typed-member guard after corrected model campaign

Corrected model campaign 7354 finished with 13/14 passes and unchanged input
hashes. The package observer exposed a real NullReferenceException at the scalar
member lifetime fast path, not an expected visibility rejection. Disposable
case-name probe 7364 identified `construct-class-public`; its failure receipt is
retained in /tmp/fixit-package-probe.log. The fast path guarded the receiver fact
but dereferenced the member fact unconditionally. Check.cs now pattern-checks
both facts before selecting this optimization; general traversal remains intact.
Public package observer 7368 passed all 127 scenarios and two C executions, exit 0,
recorded in /tmp/fixit-package-member-guard.log. Teaching was corrected at the
original scalar-observation construction point. No test expectations changed.

Job 7370 is rebuilding Debug and Release offline, then running the existing
23-command focused matrix into /tmp/fixit-focused-final-b. It is pending, not a
pass. Prior cumulative and later-behavior evidence predates this narrow guard.
The failed receipt extraction used `exit` instead of actual `exit_code`; corrected
inspection confirmed model hashes unchanged. No commit, push or install.

### Typed-member guard: build and collector setup follow-through

Job 7370 built Debug and Release successfully with zero warnings/errors, but
its focused collector exited before tests: the script has a fixed output path
and ignored the supplied positional directory, refusing to overwrite existing
`/tmp/fixit-focused-final-a`. This is setup failure, not focused verification.
A separate collector changes only the output directory to
`/tmp/fixit-focused-final-b`; job 7375 runs the unchanged 23-command plan on
those rebuilt DLLs. Its terminal result remains pending at this entry.

Prepared `/tmp/fixit-later-behavior-c.py` expands the existing 57-command later
behavior plan to Debug and Release (114 commands) and fingerprints both DLLs.
Plan validation passed, but execution has not started. This is default behavior
coverage, with internally supplied matrices where a grader has them; it is not
a claim of all separately required layouts, syntax, or source-model checks.

The corrected focused campaign (7375) subsequently completed with exit 0.
Saved `/tmp/fixit-focused-final-b/results.json` was audited: complete=true,
23/23 exit codes zero, and before/after input hashes identical. This verifies
the typed-member guard revision in Debug and Release across the public focused
suite, allocation layouts/C optimization levels, and syntax checks.
Job 7383 now runs the prepared 114-command later behavior campaign in
`/tmp/fixit-later-behavior-c`; its result is pending. Earlier full cumulative
results still predate the narrow member guard. No review, reconstruction,
human acceptance, commit, installation, or performance result is implied.

### Fresh later-chapter verification and supplemental matrix

- Job 7383 completed the 114-command later-behavior campaign: 57 commands each against freshly rebuilt Debug and Release compilers. Saved `/tmp/fixit-later-behavior-c/results.json` was audited: complete, all 114 exit codes zero, before/after input hashes identical. This includes internally managed matrices but is not blanket explicit-layout/model/syntax coverage.
- Prepared `/tmp/fixit-layout-final-a.py` and validated its 112-command plan at `/tmp/fixit-layout-final-plan.json`. Job 7394 is running, not passed: three nondefault layouts for 17 published runners per compiler configuration, eight unsafe Err(OK) mode combinations, and Status representation checks in each configuration. Default modes reuse the preceding campaign. Chapter 16 uses leading `--runtime-debug`; Chapter 22 and Chapter 23 module execution use trailing flags. Individual receipts and input fingerprints will be retained in `/tmp/fixit-layout-final-a`.
- Remaining: terminal supplemental results; final source-model/syntax and cumulative evidence appropriate to the final guard change; publish exact reproducible regression entry point; one code review, one text review, isolated student, and human acceptance. No commit/push/install authority inferred.

### Supplemental layouts verified; final model/syntax campaign started

Job 7394 completed with exit 0. `/tmp/fixit-layout-final-a/results.json` was independently audited in job 7413: complete, 112 individual exits zero, and identical before/after executable-input hashes. These supplemental checks add nondefault layouts in both compiler configurations, all-layout unsafe Err(OK) guards, and Status representation checks to the previously audited 114-command later-chapter campaign. They are not review, reconstruction, or human acceptance.

The prepared 39-command model/syntax collector required two setup corrections before launch: supply DOTNET/DOTNET_ROOT for PEG, and allow relative Node script paths in progress reporting. Its plan still contains the same 14 source observers, 12 handwritten later syntax checks, and 13 PEG suites. Job 7413 is now running that plan; results remain pending.

A read-only normative audit found stale struct copy wording and a reserved `copy` local in the reference-field example. The example now says `let duplicate = copy holder`, preserving an actual wrapper-copy demonstration without extending the referent lifetime. The struct introduction now states default borrowing and explicit-copy ownership, while retaining explicit ref and distinct method-receiver rules. These are documentation-only corrections. Two attempted prose edits failed before writing; one shell ended zero after a Python failure because a trailing whitespace command masked it. The final exact-anchor edit and readback/whitespace check passed (7412). No runtime claim derives from those failed edits.

Temporary normalized command inventories exist under `/tmp/fixit-public-*-commands.json`; they are drafts, not published student contracts. Public grader paths must be distinguished from candidate paths before publication. Do not use the current drafts as a reconstruction harness.

### Model/syntax closeout and public regression interface

- Job7413 completed 38/39 with unchanged input hashes. The sole failure was the
  Chapter11 structural matchtype syntax fixture retaining reserved local `copy`.
  Renamed its two scalar locals `element`; expectations unchanged. Job7419 passed
  all11 handwritten cases in both compiler configurations and all11 PEG cases.
- Public regression inventory/runner now separates public graders from candidate
  compiler/source. Plan counts23/114/112/39 validated. Job7425 ran the public
  model-syntax suite39/39 exit0 (reference-root configuration). No compiler change.
- Inspection found PEG ignored an assumed positional candidate-root argument.
  Corrected the claim and added explicit LYRIC_CANDIDATE_ROOT selection in the
  shared grammar tool; runner sets it and no longer passes the ignored argument.
  Job7431 rejected an intentionally malformed disposable candidate grammar (no
  reference fallback) then passed13 fix-it PEG cases with the explicit real root.
  Whole public suite predates this narrow harness change; no broader rerun claimed.
- Failed preflights on nonexistent root declaration changed nothing. Initial
  manifest validation caught wrong default fixture before tests; actual default
  is tools/peg/cases.json. These were author setup errors, not candidate failures.
- README and fix-it exercise now publish exact regression entry; existing make
  test remains required separately. New runner saves exits/logs but does not hash
  inputs; external freeze/revision capture remains an acceptance responsibility.
  Earlier private collectors did verify hashes. Reviews/student still pending.
- Chapter prose replacement preflight failed before writes; actual two-line
  instruction was then inspected and replaced successfully. No test change.

## Code-review correction: native values at ordinary call boundaries

One consolidated code review completed; reviewer stopped. Its concrete native-argument finding reproduced in the public struct-access grader: ordinary helpers mutated whole and nested native structs, and the unchanged C verifier printed `bad access` (baseline7472 exit1). This was wrong output, not a crash. The checker already classified native reads as detached; SelectStorage still handed their addresses to BorrowArgument. Lowering now reads native indexed values into typed locals when computed value selection is allowed, registers computed owners, and continues nested selection from that local. Native assignment selection remains unchanged. No new native-reference permission.

Initial correction used a nonexistent Read helper and failed compilation7475; replaced with existing ReadKind/Add/Input operations. Fresh Release build and four-layout native regression7478 passed, including four existing trust/reference refusals. Debug build then succeeded; verification wrapper7479 stopped on nonexistent struct_abi.py (setup error; actual names foreign_struct.py and foreign_scalar.py). Corrected twelve-invocation Debug/Release campaign7481 is pending: struct access, foreign struct/scalar, buffers, parameters, safety. Earlier cumulative/matrix results precede this narrow lowering correction. Review incidental wording that legacy ref was removed is not adopted: explicit ref remains supported. No second code review requested.

Correction verification7481 completed exit0: all twelve specified invocations passed in Debug and Release; native/ABI/buffer graders exercised their internal layout matrices, parameters and safety used their published default modes. Whitespace passed. Code review is closed without re-review. Full prior campaign evidence remains pre-correction; no fresh whole cumulative claim. Text review next, then independent reconstruction; neither completed yet.

### Text review closeout and prerequisite preparation

The single text reviewer `explicit-copy-text-review-a` submitted and was stopped. Corrected live specification's stale immutable-value/no-implicit-borrow claims in the readonly-call discussion, distinguishing ordinary aggregate borrowing from explicit-reference calls and scalar/handle values. The reviewer’s separate ordinary-parameter location did not match current text: direct inspection confirms the current “Ordinary parameter modes” paragraph already states the agreed rule, so it was preserved. Corrected standalone focused PEG command to set `LYRIC_CANDIDATE_ROOT`; job7570 executed that command and passed 13/13 fixtures. Whitespace validation passed. No second reviewer or reconstruction has run.

Prepared accepted prerequisite archive only at Agent storage `explicit-copy-student-inputs-v1/prerequisite.tar`, from accepted Chapter23 revision `9106bbf`. First archive command failed because top-level runtime does not exist; inspected actual tree and replaced failed artifact. Valid archive contains101 entries (compiler, stdlib, tools/peg, unicode, build/license/grammar files), no links/build products/Git, SHA256 `24f88a523d51c2e730d671c95930f1afffbd2a805fbc31b8bcc9ac8142525ecb`. Public inputs still need freezing and independent trial setup. Makefile supports GRADERS override for read-only public tests. No student launched, no live jobs/children, no commit/push/install.

### Reconstruction admission

- Frozen public bundle `explicit-copy-student-inputs-v1`: 330 SHA256-verified files; accepted prerequisite revision `9106bbf10147dfaed669f9a15dc95eb6e9dd7a41`, archive SHA256 `cf37337760389b52a75ac8e5b4de2f9829d240717590702c70abac84b5233ba2`. Includes accepted examples required by directory tests, excludes target implementation and private repair history. Current public teaching, graders and PEG harness are separate read-only inputs.
- Corrected chapter opening's stale review/verification status before freeze; reconstruction and human acceptance explicitly remain pending, whole cumulative predates narrow native-argument fix.
- Primary-skill launch was refused before creation; default-profile launch admitted confined `explicit-copy-student-a`, job7581. Student must confirm tools. Only bundle and offline SDK imported read-only; all candidate/cache/results writes child-owned. No helper/reviewer/download authority.
- Required completion: four public suites (288 commands), external-GRADERS make test, exact walkthrough, source/input hashes and terminal receipts. Setup-only parent PEG assistance permitted if Node confinement blocks it, never counted without actual evidence. Parent never edits candidate; passing student stops for saved-receipt audit, no automatic rerun/promotion.

## Reconstruction trial stopped at Bill's direction

The single isolated student `explicit-copy-student-a` verified all 330 public-input hashes and began implementing the accepted-prerequisite candidate. Parent assistance identified the already-supplied offline SDK path and clarified the published writable fixed-target default-borrow rule; the student acknowledged its readonly-default interpretation was incorrect. No public requirements were changed for that clarification. Parent PEG-only assistance was agreed but had not been performed at this boundary.

The child subsequently reported `Codex authorization unavailable`; join job 7584 terminated without a submission. Child status reported Codex billing, substantial cache-read usage, and no public-OAuth or API-key fallback. This does not establish the exact endpoint or the cause of the authorization failure; the parent conversation remained operational. No credential change or alternative route was attempted.

Bill explicitly directed skipping this reconstruction test. The child was stopped with joined teardown; saved partial candidate and receipts remain preserved. Reconstruction is incomplete and not a pass. Do not resume or launch another student without renewed authorization. Completed reference tests and the one code/text review remain separate evidence; human acceptance and commit authorization remain separate decisions.

## Chapter 24 designation

Bill requested making this increment Chapter 24 before his review. The teaching is now `book/chapter-24.md`, titled “Chapter 24: Explicit Copies and Default Borrowing”; the book index and authoring agreement identify it accordingly. Earlier references here to `book/fixit-explicit-copy.md` name the same document before its rename. Grader paths and historical receipts remain unchanged. The opening records the skipped/incomplete student trial and pending human acceptance. No compiler change, new test campaign, commit, or installation accompanied this documentation change.

## Human acceptance of Chapter 24

Bill stated: “Chapter 24 and its walkthrough LGTM.” This records human acceptance of the chapter and practical walkthrough. The isolated reconstruction trial remains stopped/incomplete, not passed. This acceptance does not itself authorize staging, committing, pushing, or installation; the scoped chapter commit remains pending authorization.

## Scoped commit authorization

After accepting Chapter 24 and its walkthrough, Bill explicitly authorized the scoped local chapter commit. Include the implementation, current specification, teaching, public graders and fixture migrations, candidate-selecting PEG harness, and this evidence record. Exclude unrelated scratch files and generated caches. No push, installation, renewed student trial, or named-owner move implementation is authorized by this commit. The reference verification limits above remain unchanged; commit inspection is not a new regression run.
