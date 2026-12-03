# Chapter 20 — Native C interfaces and POSIX I/O

## Agreed development boundary

Bill authorized personal pair-development of the next increment and delegated
syntax choices to Cadence after inspection of existing Lyric syntax. Prefer
explicit, consistent, LLM-friendly declarations that remain readable and reviewable.
Bill subsequently authorized normal chapter building: develop and grade the
reference increment, teach it, then follow the usual single code review, single
text review, and isolated reconstruction sequence when ready. Human acceptance
remains separate. No installation, push, or publication is authorized.

- Start with synchronous Lyric-to-C calls and thin native C wrappers, with usable
  ordinary Lyric APIs above them. Do not build the website or package registry here.
- Initial wrappers target POSIX. The lyric executable must link supplied C
  libraries; libc is available by default through the normal C toolchain.
- Demonstrate a scalar call and a borrowed byte-buffer call before expanding I/O.
- File byte I/O and directory reading are required. Recursive traversal belongs
  in Lyric above enumeration. Changing current directory is useful but deferred.
- A byte is exactly eight bits. Enforce CHAR_BIT == 8 at the C boundary; plain C
  char signedness is not a byte interpretation policy. Runtime strings remain
  arbitrary byte arrays, not UTF-8-only text.
- Secure random bytes are a possible subsequent integration, not a prerequisite
  for directory reading. Do not claim getrandom is a portable POSIX interface.
- Callbacks, retained borrowed addresses, foreign threads, variadics, and a
  general pointer language are outside the proposed first boundary.

The separate lyriclang.org chapter follows self-hosting and uses knowledge
patches. Major owner-funded libraries follow that chapter: cryptography, HTTP,
WebSockets, JSON, and others selected by Bill. See roadmap and ecosystem design.

## Inspected starting points

The PEG and hand parser support ordinary bodyless func declarations for separate
Lyric implementations. Semantic checking rejects a missing body with LYC342.
Foreign declarations must not silently change that existing contract.
The native driver emits temporary C, invokes cc with an argument list (not a
shell), adds -lm, replaces output only on success, and never runs the result.
Additional C source/library input options are not implemented yet.
The specification requires conservative foreign effects or rejection when safety
would depend on unknown effects; the annotation surface is not settled.

## Open construction decisions

An explicit extern "C" prefix on ordinary func syntax is a candidate, not an
accepted syntax or implemented behavior. Work through the ABI and actual checker
before fixing it. In particular, ref [u8] describes Lyric descriptor storage;
that is not automatically permission for C to replace or resize it. Keep raw
pointers in the C adaptation layer and define buffer mutability, length, lifetime,
and effects explicitly. Preserve normal Lyric ownership and return cleanup.

Descriptor-based POSIX open/read/write/close and directory enumeration are the
recommended first foundation rather than implementing both descriptor and FILE*
APIs. Wrapper contracts must cover short operations, EOF versus error, immediate
errno capture, operation-specific interruption policy, resource ownership,
embedded-NUL path rejection, directory-entry name copying, and symlink traversal
policy. These recommendations still need concrete examples and graders.

## Evidence

Inspection only so far: no Chapter 20 compiler implementation, build, execution,
or grader result. Some broad searches clipped; only bounded inspected excerpts
support the observations above. Existing unrelated roadmap work is preserved.

## Accepted pointer and ABI refinements

Bill accepted the narrower recommendation after asking Cadence to challenge broad
claims rather than immediately agree. C-compatible plain-data structs are a
checked subset, not an unrestricted interchange promise for every Lyric struct.
Generate C declarations and verify layout and by-value round trips. No new C
qualifier/type-import system is required. Opaque pointees are nominal; their
pointers can escape into ordinary fields/containers and be compared with null or
same-type pointers, but are not retained/owned by copying. Other operations remain
unavailable. Stale native pointers are not guaranteed safe even to compare.

Raw pointers do not encode one-element versus array allocation. Indexing needs
the pointee stride and an external valid extent. Fixed-width integer pointees and
compatible structs are the initial data subset; floats follow real float support.
Read and write buffer permissions remain explicit. The trusted boundary must be
compiler-enforced, not a package-name convention, and must not globally disable
ordinary checks. No silent raw-pointer-to-ref conversion.

The first construction slice extends native invocation with explicit C sources,
archive/shared-library paths, include/search directories and named libraries.
Keep library order, direct argument passing, normal libc linking, and atomic
output replacement. Then prove scalar calls, struct ABI and borrowed buffers
before implementing POSIX file and directory APIs. Random bytes are deferred
until the required I/O works; changing current directory is not required.

Lesson: layout compatibility does not establish ownership compatibility, and
opaque storage does not establish resource validity. The spec now records these
accepted requirements; syntax, implementation and verification are still pending.

## Native build-input milestone

Implemented repeatable --c-source FILE, --c-library FILE, -I DIR, -L DIR and -l
NAME in Driver/Program.cs. Invocation-local source and library argument lists
preserve library ordering and place translation units first. Explicit file inputs
become absolute paths so a leading dash cannot become a cc option. Process
arguments remain shell-free; this is trusted compilation, not a sandbox. Existing
libc toolchain defaults, -lm, temporary outputs, atomic destination replacement,
and no automatic execution are preserved.

Independent Python native_link.py uses real cc/ar and an unresolved wrapper
reference to require its archive. Unchanged-compiler baseline job67 failed at the
intended unsupported-option usage rejection (/tmp/ch20-native-link-baseline.log).
Job69 built Debug and passed four checks/two separate executions. Job72 completed
with exit 0: Chapter17 native CLI Debug 8 cases/5 executions, clean Release build,
new Release checks 4/2, and Chapter17 native CLI Release 8/5. Logs are
/tmp/ch20-native-link-build.log, /tmp/ch20-native-link-after.log,
/tmp/ch20-native-retained-Debug.log, /tmp/ch20-native-link-build-Release.log,
/tmp/ch20-native-link-Release.log, /tmp/ch20-native-retained-Release.log.
Both builds report zero warnings/errors. No cumulative suite, foreign call,
pointer semantics, struct ABI, or I/O wrapper verification is implied.

Next: design and implement explicit foreign declarations and trusted wrapper
bodies, beginning with a scalar native call and accompanying independent grader.
Candidate spellings extern "C" func and ffi func remain proposals; inspect actual
modifier construction before editing. Earlier guessed Common/Syntax.cs path did
not exist; actual syntax declarations are in Common/SyntaxNode.cs. Broad search
reports repeatedly clipped, so use bounded actual declaration reads. No live jobs
remain from this milestone. No commit/install/push or workers have occurred.

### Explicit foreign syntax: first scalar baseline

The contextual spellings are `extern "C" func` for a native declaration and
`ffi func` for a trusted Lyric implementation. The hand parser retains the ABI
string as a child of the modifier; ordinary function signature child roles stay
unchanged. The PEG recognizes the same prefixes. ABI support and placement are
semantic obligations, not lexical restrictions.

`graders/ch20/foreign_scalar.py` compiles a real fixed-width C addition function
and calls it through a trusted wrapper, then separately checks exact program
output. Its initial baseline failed at `extern` with LYC201 (job 88). After the
parser change it reaches the existing LYC342 missing-body rejection instead
(`/tmp/ch20-foreign-scalar-parser.log`): foreign semantic admission and emission
are NOT implemented yet. Debug build job 106 passed. Job 108 passed all ten new
hand-parser recognition cases and all ten PEG cases, including malformed-prefix
negative controls. These checks do not establish a trusted-code boundary or ABI
execution. No Release or cumulative claim follows from this syntax slice.

### Scalar admission slice (native execution still pending)

Added declaration-derived SemanticSymbol queries: foreign identity comes from
Declaration; trusted FFI authority comes from BodySyntax, including a separate
implementation. No parallel registry or persistent modifier flags were added.
The checker validates explicit C ABI declarations before exempting them from the
ordinary missing-body requirement, rejects generic/native-body forms, restricts
this first signature slice to fixed-width integer values (explicitly not ref
parameters), and requires a trusted ffi body for native calls. Foreign functions
still receive signature checking but skip Lyric body checking. Lowering and C
emission have not yet been adapted, so this is not native-call execution proof.

Independent foreign_admission.py covers eight retained rejection cases. Its first
baseline had the wrong existing LYC342 message fragment; corrected to the actual
"exactly one body" contract, then confirmed the intended foreign admission failure.
Debug build and all eight cases passed in job177; receipts:
/tmp/ch20-foreign-admission-build.log and /tmp/ch20-foreign-admission-after.log.
An exact-anchor patch preflight refused before writing; the later patch initially
failed to build due to a guessed IsGenericTemplate API, corrected to the existing
GenericParameters query. No Release, cumulative, native-call, or pointer-safety
verification is claimed by this slice. Next: lowering exclusion and external C
prototype/name emission, then the saved real-C foreign_scalar execution grader.

### Scalar native emission milestone

Foreign declarations now skip ordinary IR-body lowering. Emission discovers their
canonical symbols through source syntax declarations, emits extern prototypes,
and uses native names for ordinary IR calls; normal Lyric functions remain static
with generated names. No second callable registry or native call IR was added.

Debug build passed with zero warnings/errors; foreign_scalar.py compiled and
separately executed one real C addition through an ffi wrapper. All eight admission
rejections passed again. Receipts: /tmp/ch20-scalar-emission-build.log,
/tmp/ch20-scalar-emission-test.log, /tmp/ch20-scalar-admission-after-emission.log.
No Release, cumulative suite, or chapter-completion claim at this boundary.

Corrections: an edit script initially matched no lowering condition and stopped
on an emitter anchor; lack of fail-fast shell sequencing allowed a build/test
attempt afterward. The test rejected missing IR return (LYC340). Exact checked
anchors corrected lowering. An emitter draft then used nonexistent SourceFile
SemanticScope; build failed, and its old test log was not new evidence. Discovery
now follows the actual SyntaxRoot/declaration/DeclaredSymbol relationship.
Assert every replacement and remove stale downstream receipts before rerunning.
Native symbol validity/collisions and foreign method placement still need checks;
this first success must not be interpreted as completing admission or safety.

### Scalar foreign declaration placement

An independent unused struct-method fixture exposed a gap: the compiler accepted
an `extern "C"` method even though this slice provides only top-level native
symbols and no receiver ABI. Foreign admission now rejects a callable whose
scope has a member owner, before the missing-body exemption. The initial build
caught a nullable scope dereference; nullable relationship access corrected it.
Debug rebuild passed with zero warnings/errors; all nine admission rejections
and the real scalar native execution passed. `git diff --check` passed.
Receipts: `/tmp/ch20-method-build.log`, `/tmp/ch20-method-admission.log`,
`/tmp/ch20-method-scalar.log`; the baseline accepted the method with exit 0
(`/tmp/ch20-method-baseline.log`). No Release or cumulative claim.

Lesson: validate unsupported declarations even when unused; successful parsing
and absence of a call do not establish a supported ABI.

### Native symbol names

The declared foreign name is the C symbol: no alias mechanism is introduced.
Admission requires an ASCII C identifier and rejects C11 keywords, leading
underscores (C's reserved external namespace), `ly_` (generated runtime), and
`main` (executable entry). Ordinary Lyric names are unchanged. Platform-header
conflicts remain native compiler diagnostics; this is not universal symbol
availability. Adapters can normalize upstream names/signatures.

The new Unicode fixture was accepted with exit 0 before the fix, establishing
that semantic admission was missing (`/tmp/ch20-native-name-baseline.log`).
After the fix: clean Debug build, thirteen intended admission rejections, one
real scalar native execution, and whitespace check all passed. Receipts:
`/tmp/ch20-native-name-build.log`, `/tmp/ch20-native-name-admission.log`,
`/tmp/ch20-native-name-scalar.log`. No Release/cumulative claim.

Lesson: unchanged native spelling imports C's naming constraints; those rules
must be visible in the language contract, not discovered through emitter errors.

### Focused scalar boundary, Debug and Release

Expanded the independent native execution fixture to all eight fixed-width
integer types, using negative signed values and unsigned values above each
corresponding signed range. An order-sensitive two-argument C function replaces
the commutative addition example. Both configurations passed thirteen admission
rejections, the scalar execution, four native-link checks (two executions), and
eight retained Chapter 17 native-driver cases (five executions). Release built
with zero warnings/errors; Debug's preceding build was also clean. Whitespace
check passed. This is focused verification, not the cumulative compiler suite,
all runtime layouts, foreign effects, pointers, structs, or Chapter 20 completion.

Receipts: `/tmp/ch20-scalar-build-Release.log` and, for Debug and Release,
`/tmp/ch20-scalar-admission-CONFIGURATION.log`,
`/tmp/ch20-scalar-widths-CONFIGURATION.log`,
`/tmp/ch20-scalar-link-CONFIGURATION.log`,
`/tmp/ch20-scalar-native-retained-CONFIGURATION.log`.
Lesson: a small positive integer and a commutative operation conceal signedness,
narrowing, and argument-order defects; boundary values and asymmetric operations
make independent ABI checks more discriminating.

## Generated byte width and separate-body authority

Inspection found no generated CHAR_BIT guard. Added limits.h and a C11 static
assertion in every emitted translation unit: sizeof(char)==1 cannot establish
an eight-bit byte. New independent byte_width.py first failed because controlled
CHAR_BIT=16 still compiled successfully; after the change it rejects with the
specific diagnostic. Its include_next test header is a GCC/Clang test prerequisite,
not production C and not evidence from an actual sixteen-bit-byte machine.

Added a negative separate-body case: ffi on a bodyless contract cannot grant
trust to an unmarked implementation. It passed immediately. Moving the positive
scalar fixture to an unmarked contract plus ffi implementation exposed LYC306:
ValidateSeparateResult rejected all modifiers. It now permits the ffi body marker
only, without changing signature matching or adding authority state. The lesson
is to test both sides of the declaration/implementation split, not just inline
trusted functions. A refused emission edit used a guessed helper; actual header
emission is a raw string, corrected after inspecting the exact source.

Job259 terminal exit0: Debug and Release builds each zero warnings/errors;
byte-width normal and controlled-rejection cases, fourteen admission rejections,
and eight-width/order scalar execution through the trusted separate body passed
in both. Whitespace check passed. Logs /tmp/ch20-byte-build-{Debug,Release}.log
and /tmp/ch20-byte-{byte_width,foreign_admission,foreign_scalar}-{Debug,Release}.log;
baseline /tmp/ch20-byte-baseline.log. This campaign did not rerun cumulative or
native-driver suites; their preceding focused receipts remain separate evidence.

### Native plain-data structs: first working increment

Added derived `SemanticTypes.IsNativePlainData`: finite-layout fixed-width integers
or nonempty nominal structs recursively containing those values, with reference
fields refused. Uses canonical resolved fields; no ABI registry or cached flags.
Fields resolve before function signatures. Foreign parameter references remain
separately forbidden. This is not unrestricted compatibility for all Lyric structs.

Emission now roots layout discovery at foreign signatures, including unused ones.
Structs reachable there receive package-qualified `ly_native_` names: ASCII
alphanumerics unchanged, every other UTF-8 byte escaped `_xx`, components separated
by `__`. Existing `itemN` fields remain in declaration order. One declaration path
feeds self-contained emitted C and the buffered header; header publication follows
successful emission. `--emit-c-header FILE` exposes that header. Native compilation
writes `lyric_native.h` beside temporary C and prepends that include directory for
adapters; existing temporary-directory cleanup remains responsible for both.

Independent `graders/ch20/foreign_struct.py` compiles the generated header against
measurement-only C control structs (no cast or alternate call definitions), checks
size/alignment/all offsets, then deletes the inspection header before native builds
to prove automatic delivery. Nested by-value parameters/returns change returned
fields while preserving the caller's original value. Debug compiler passes all
four layouts. Receipt: `/tmp/ch20-struct-after.log`, job368 exit0; clean Debug build
`/tmp/ch20-header-driver-build.log`. Admission14, scalar eight widths, byte-width
control/rejection, native-link4/2 passed Debug afterward (jobs369/371). No Release
or cumulative-suite claim for this increment.

Failures corrected: edit preflights repeatedly refused guessed anchors before
writes; eligibility initially used nonexistent Struct kind (actual nominal +
SymbolKind.Struct); header traversal used MemberScope instead of FunctionScope,
and called aggregate Components on scalar leaves, causing crashes. A subsequent
nonexistent IsAggregate helper failed compilation; stale grader output was then
identified, cleared, and rerun. Fixture originally returned i32 from main and tried
integer println, both unsupported; it now uses unit main and byte success marker.
Fixture native flags were incorrectly before the input and used runtime-debug
instead of debug; corrected to existing CLI. A regression invocation used a relative
DLL across a changed cwd; absolute invocation passed. These setup/implementation
failures are not successful ABI checks. Do not rerun temporary edit scripts.

Next: unsupported-field/empty-struct admission fixtures; unused-signature and stable
name coverage; document public header contract in spec/README, inspect comments and
API teaching, then Release/focused retained checks. No structs beyond this narrow
subset, pointers, effects, I/O, chapter prose/reviews/student completion claimed.

### Native struct boundary hardening

Six new retained rejection fixtures cover empty, bool-field, array-field,
tuple-field, borrowed-field and nested-array structs (20 total rejections).
The struct grader also proves unused-signature discovery and distinct encoding
of underscore, escape-like and UTF-8 names without linking the unused function.
The root spec and README document header output/delivery, stable names, field
slots and compatible target/toolchain requirements. Common documents buffered
header publication.

Job388 exit0: Debug and Release each passed admission20, scalar eight widths/order,
struct four layouts, byte-width control/rejection, native linking4/2 and retained
Ch17 native CLI8/5. Release built with zero warnings/errors. Receipts are
/tmp/ch20-pod-release-build.log and /tmp/ch20-pod-{Debug,Release}-*.log.
This is focused coverage, not cumulative compiler or chapter completion.
Source field comments were added afterward. The edit script then failed a usage
anchor assertion: emitter saved, usage unchanged, this record saved separately.
Affected rebuilds/header reruns follow. Lesson: unused foreign signatures must
root public type discovery independently of executable IR.

Post-campaign comment verification: first build failed because ElementAt required
an unavailable LINQ import. Replaced it with one local field-symbol list, preserving
canonical declaration order. Job395 exit0 rebuilt Debug and Release and passed the
four-layout struct/header grader in each; git diff --check also passed. Logs:
/tmp/ch20-pod-comments-{Debug,Release}-{build,test}.log. No cumulative rerun claimed.

### Opaque-pointer syntax boundary (implementation incomplete)

Selected `extern "C" opaque Directory` with ordinary declaration separators and `ptr<Directory>` for the intended pointer type. Opaque declarations are top-level only and carry a name and ABI modifier, no body or fields. The parser and PEG now recognize the declaration; semantic pointee/pointer identity, storage, comparisons and emission are NOT implemented.

Added independent `graders/ch20/foreign_opaque.py`: static native objects keep pointees alive throughout comparisons; intended checks cover ordinary local/field/array/parameter/return transport, null and same-type equality, explicit trusted native wrappers, and four layouts. Baseline `/tmp/ch20-opaque-baseline.log` failed exactly at the missing opaque declaration (`LYC201`, expected func); none of its native checks ran. The fixture itself remains unverified beyond this baseline.

Debug build and both recognition implementations passed 17/17 Chapter 20 cases (job 427): `/tmp/ch20-opaque-parser-build.log`, `...-recognition.log`, `...-peg.log`. No Release or retained parser campaign in this slice. Several exact-anchor preflights failed before writes; initial build failed from a nonexistent Identifier helper, corrected to the established Name-token syntax node. Lesson: use actual local parser APIs and shared separator conventions, not remembered signatures.

### Canonical pointer dependency (model-only increment)

Added `SemanticTypeKind.NativePointer`, canonical `NativePointerType`, and explicit
pointee/reverse-use operations in `Semantics/NativePointerTypes.cs`. Reuses the
canonical key/index and `Element` component slot; no second type registry. Shared
constructor validation, attach, rollback, unlink checks and dependent retirement
now account for native pointers. Pointer retirement does not destroy its pointee;
pointee retirement invalidates dependent pointer types and their dependents.
This relationship owns no native resource. `Scalar` and `Class` queries stop at
pointer nodes rather than inheriting the pointee's category; the existing non-scalar
`ScalarKind.Unit` fallback remains, so callers still inspect the kind.

Independent Python grader `graders/ch20/pointer_model.py` uses an observation-only
C# adapter against supplied compiler source. Initial baseline compilation failed
on missing APIs and also exposed observer mistakes (`IsDestroyed` instead of
`Destroyed`, invented non-scalar enum name); corrected to real model vocabulary.
Several exact-anchor preflights refused guessed source snippets before writes.
Final model edits built and the fifteen observations include direct duplicate
construction to exercise reverse-link rollback, not merely successful interning.

Job 462 terminal exit zero: Debug and Release compiler builds, 15/15 pointer model
observations each, retained Ch15 union/IR observer 37/37 each, retained Ch10 canonical
inspection 5/5 each with selfcheck rejecting 21 defects, and whitespace validation.
Receipts: /tmp/ch20-pointer-build-{Debug,Release}.log,
/tmp/ch20-pointer-model-{Debug,Release}.log,
/tmp/ch20-pointer-union-{Debug,Release}.log,
/tmp/ch20-pointer-canonical-{Debug,Release}.log.
No cumulative suite claim. Source-level opaque symbols, ptr<T> resolution,
transport/equality rules and native pointer emission remain unimplemented; the
opaque execution grader has not passed. No commit, installation or restart.

Lesson: dependency traversal must not silently confer value-category privileges.
A native pointer can depend on an integer or class declaration without being an
integer or a managed class handle. Constructors must also roll back reverse links
if canonical publication refuses a duplicate.

### Opaque identity and semantic pointer transport

Added a distinct opaque symbol role and a canonical nominal factory using the existing declaration backlink. Opaque declarations validate the C ABI and introduce no fields/member scope or constructible value. Bare opaque types (including parameter, field and array-element uses) receive LYC306. The built-in `ptr<T>` resolver currently admits opaque pointees only; concrete pointees remain a subsequent increment because forward struct resolution needs explicit treatment. Distinct opaque declarations yield distinct pointer identities. Foreign ABI admission remains unchanged and does not yet accept pointers.

A declaration must not use its own nominal type through `SemanticSymbol.Type`. An initial direct assignment broke reciprocal bookkeeping; changing it to SetType exposed the deeper self-dependency during retirement. Removed that invented value-use relationship entirely: OpaqueType is obtained lazily when a pointer needs it, retaining only the existing nominal declaration relationship. The extended model observer now explicitly destroys the opaque declaration and verifies complete retirement/unlinking of its nominal type, pointer, and pointer array.

New public `opaque_admission.py`: five specified rejections (ABI, direct parameter/field/array values, nominal pointer mismatch) and one compile-only transport check through parameter/return/struct storage. Initial baseline was unsupported Opaque; the first positive fixture had incorrect parenthesized struct construction and was corrected to ordinary braces before establishing the missing-ptr baseline. This is semantic checking, not native execution. `pointer_model.py` now has twenty observations, including opaque declaration retirement.

Verification: job521 terminal exit0; clean Debug/Release builds, each opaque admission 5 rejections + 1 transport, prior foreign admission20, native struct header/layout/by-value execution in four layouts, pointer-model20, git diff --check. Logs `/tmp/ch20-opaque-build-{Debug,Release}.log`, `/tmp/ch20-opaque-{opaque_admission,foreign_admission,foreign_struct}-{Debug,Release}.log`, `/tmp/ch20-opaque-model-{Debug,Release}.log`. Earlier job488 ended zero despite a failed grader because its tee pipeline lacked pipefail; that is NOT a passing campaign. Later checks use strict propagation and fresh receipts. No cumulative-suite claim, native opaque execution, concrete pointer access, pointer equality/null implementation, resource ownership, file/directory I/O, or chapter completion claim.

### Opaque native signature and comparison admission

Added `IsNativeSignatureValue` separately from `IsNativePlainData`: opaque
pointers can occur in foreign signatures without admitting pointer fields into
the plain-data struct ABI. Debug build passed with zero warnings/errors and all
20 existing foreign-admission rejections passed (`/tmp/ch20-opaque-signature-*`).

The executable opaque fixture initially failed because its native parameter
`value` shadowed the wrapper named `value`; renamed only that parameter to
`resource`. The corrected baseline reached LYC304 for null context, not native
execution. Added semantic checks for null comparisons in both operand positions,
same-type equality, rejection of ordering, and rejection of equality across
nominal resource types. The pre-change comparison baseline failed at null as
intended. After checker changes, Debug build and expanded opaque admission passed
(`/tmp/ch20-opaque-comparison-{build,after}.log`). C emission and native execution
remain unfinished; no Release or cumulative claim for this increment.

Lesson: foreign signature eligibility and recursively copyable struct layout are
separate contracts. Pointer equality compares valid native pointer values, not
managed resource identity or lifetime. Fixture setup errors must be corrected
without weakening ordinary language rules.


### Opaque pointer execution: first native transport slice

Opaque arrays initially failed LYC306 because the array-expression whitelist
omitted NativePointer. Added that non-owning value category without changing
borrowed-reference restrictions or foreign plain-data struct eligibility. The
semantic grader now includes array store/retrieval; its baseline failed at the
intended array expression, then passed seven rejections and positive transport.

Lowering now skips type-only opaque declarations. NativePointer null lowers to a
distinct NullPointer operation, with its own zero-operand/type validator contract
and emission admission. Native null uses NULL, not counted-handle debug sentinels.
IR comparison validation admits only same-canonical-pointer equality/inequality.
C emission maps pointers to shared incomplete typedefs, discovers pointees from
foreign signatures and ordinary IR storage, and emits direct C equality and NULL
defaults. The adapter alone defines the resource body; no resource ownership or
finalization is introduced by pointer transport.

Integration failures exposed missing IR operation admission, comparison validation,
and emitter admission after semantic acceptance. Several exact-anchor preflights
also stopped without saving because patch preparation assumed nonexistent APIs;
source inspection corrected them. Lesson: inspect actual helpers and complete each
IR contract layer; a semantic pass is not executable-native evidence.

Verified Debug and Release focused campaign (job 610, terminal exit 0): opaque
admission, foreign admission, scalar execution, four-layout struct ABI, byte-width
enforcement, four-layout opaque execution, native linking, and retained Chapter 17
native CLI checks. Both builds had zero warnings/errors. Receipts:
/tmp/ch20-opaque-final-{Debug,Release}-*.log; Release build receipt
/tmp/ch20-opaque-final-build-Release.log; Debug build receipt
/tmp/ch20-opaque-emitter-build.log. git diff --check passed in the campaign.
The opaque fixture requires exact `opaque transport\n`, exit 0 and empty stderr;
static C resources remain alive for every comparison. No post-lifetime pointer
comparison, new model-observer run, cumulative language suite, concrete-pointer
operations, native buffer contract, I/O wrapper, chapter completion, or installation
is claimed. No commit or push performed.

### Opaque defaults and explicit array storage

The extended executable fixture exposed a mismatch: array literals accepted native pointers but explicit `[ptr<Directory>]` annotations rejected them. Added NativePointer to ReadType's array element whitelist, retaining RequireValidArrayStorage and the existing reference/struct restrictions. Lesson: inferred and explicit array types must share the same storage contract; neither grants ownership of pointed-to native resources.

The first growth fixture incorrectly called free `resize`/`truncate` functions (LYC301); corrected it to the retained `.resize`/`.truncate` syntax, without changing language behavior. Added an opaque indexing rejection (LYC321). Debug and Release builds report zero warnings/errors; eight admission rejections and positive transport pass, and native execution passes four layouts per configuration. Runtime assertions cover global pointer/struct inert null, fresh slots, and truncate/regrow clearing of a previously populated slot. Static native resources remain alive. Receipts: `/tmp/ch20-opaque-defaults-{Debug,Release}-{build,admission,execution}.log`, terminal job632 exit0, read job633. No new cumulative suite, model-observer, or resource-lifecycle claim.

### Integer-pointer transport (focused Debug/Release verification)

Added `graders/ch20/integer_pointer.py` before compiler edits. Baseline reached
LYC306 on ptr<i8> (receipt `/tmp/ch20-integer-pointer-baseline.log`). Source
resolution now accepts canonical scalar fixed-width integer pointees as well as
opaque declarations. Struct pointees remain deferred: field resolution is not
complete at every ReadType call. Direct native signatures use the same eligibility;
plain-data struct eligibility remains pointer-free.

C emission reuses CType for scalar pointees; only opaque pointees enter the
incomplete typedef set. The canonical pointer model and ownership rules did not
change. Pointer copies neither retain nor close native resources.

An exact-anchor preflight refused the first script without saving. The corrected
resolver initially added an unreachable null return after throwing Fail; nullable
analysis rejected it, and removing that return restored the non-null API contract.
The first execution passed AoS then exposed a grader mistake: -soa instead of the
actual --soa CLI spelling. Corrected the fixture, not the compiler interface.

Terminal campaign job664 exited 0. Both Debug and Release builds report zero
warnings/errors. In each configuration: three specified integer-pointer rejections,
eight widths in four executable layouts, eight opaque admission rejections plus
positive transport, opaque execution in four layouts, twenty foreign admission
rejections, scalar execution, and native struct header/layout round trips in four
layouts all pass. Receipts: `/tmp/ch20-integer-{Debug,Release}-build.log` and
`/tmp/ch20-integer-{Debug,Release}-{integer_pointer,opaque_admission,foreign_opaque,foreign_admission,foreign_scalar,foreign_struct}.log`.
Whitespace check passed. No fresh cumulative suite, pointer-model observer,
byte-width grader, or native-driver regression run in this campaign.

Lesson: pointer representation is distinct from pointee layout and authority.
Only opaque pointees need incomplete typedefs; integer pointees reuse scalar C
spelling. Transport does not grant dereference, buffer mutation, or ownership.
Next: trusted integer-pointer access, with public rejection/authority tests first;
concrete struct pointees still need post-field eligibility integration.


### Trusted integer native access: focused Debug/Release verification

Added independent `graders/ch20/integer_access.py` before implementation. Baseline
`/tmp/ch20-integer-access-baseline.log` reached LYC321 array-only indexing rejection.
Implemented trusted integer pointer reads/writes with explicit checked-ref refusal.
`SelectNativeIndex` captures a raw element address, distinct from checked array
selection; normal scalar Load/Store reuse it. Pointer and index evaluate once,
then assignment evaluates its RHS. No native bounds/null/lifetime proof is implied.
Immutable pointer bindings do not make native pointees immutable. Opaque indexing
stays rejected. Declaration-only ffi cannot authorize a separate ordinary body.

A preflight with guessed checker anchors refused without writes; exact source
reads corrected it. Initial execution crashed when lifetime analysis tried to
find a managed root for computed native storage. Native assignments now visit
pointer/index/RHS effects in order without inventing a managed destination owner.
Lesson: external storage is not a managed ownership root, but its expressions
still have ordinary effects that must be analyzed. IR integration covers lowering,
arity/result/type validation, emitter admission, and address emission.

Campaign job 732 completed exit 0 with frozen inputs. Debug and Release builds
and logs: `/tmp/ch20-access-{Debug,Release}-build.log`; per-grader receipts use
`/tmp/ch20-access-{Debug,Release}-{grader}.log`. In each configuration: integer_access
8 widths / 4 layouts / evaluation order / 4 specified rejections; integer_pointer
transport 8 widths / 4 layouts / 3 rejections; opaque_admission 8 rejections and
positive transport; foreign_opaque 4 layouts including defaults/regrowth;
foreign_admission 20 rejections; foreign_scalar 8 widths/order; foreign_struct
4 layouts. Retained Ch16 array_iteration default layout 18 executions/16 rejections
and array_codegen 2 executions also passed in each compiler configuration.
No cumulative suite, model-observer rerun, native-driver/byte-width rerun, or
Chapter20 completion claim. No commit, push, installation, or restart.


## Compatible struct-pointer transport

Added the independent struct_pointer.py grader before compiler changes. Its
baseline reached LYC306 rejecting ptr<Packet>. Source admission now establishes
struct pointee identity during early field reads; a checker-local phase flag
validates already-interned native pointers at the existing post-field boundary.
Later reads validate immediately. The canonical type inventory remains the sole
inventory, with no cached compatibility flags. Plain-data finite-layout checks
remain authoritative; pointers do not make owning/pointer-bearing structs ABI-safe.
Both C layout discovery passes follow struct pointees; foreign-root discovery
publishes shared layouts, ordinary storage discovers internal layouts. Integer-only
native indexing remains unchanged.

Preparation failures: an emitter-anchor preflight failed without saving; a shell
without set -e then built unchanged code, so its zero exit was not change evidence.
A rejection fixture lacked a declaration separator; corrected to escaped newline.
A subsequent warning that this escape had become a literal source newline was
incorrect: source inspection and Python compilation confirmed it was already valid.

Frozen campaign job757 exited 0: Debug and Release builds zero warnings/errors;
struct_pointer twelve executions/four rejections; integer_access, integer_pointer,
opaque_admission, foreign_opaque, foreign_admission and foreign_struct all passed.
Receipts /tmp/ch20-structptr-{Debug,Release}-{build,struct_pointer,integer_access,
integer_pointer,opaque_admission,foreign_opaque,foreign_admission,foreign_struct}.log.
No cumulative suite, model observers, native-driver, byte-width or array regression
rerun in this slice. No struct dereference, buffer exposure or I/O completion claim.
Lesson: resolve canonical identity before layout is complete when necessary, but
validate eligibility at the existing completed-layout boundary, independent of
source declaration order.


### Trusted plain-data struct access

Added `struct_access.py` before implementation; the Debug baseline reached the
intended integer-only LYC321 rejection (`/tmp/ch20-struct-access-baseline.log`).
Native selection now admits compatible plain data. Existing IR address selection,
field projection and typed loads/stores handle detached copies and whole/nested
writes. A checker-local storage-origin query follows groups and inline fields to
native indexing, never through copied locals. It blocks checked-reference creation
and avoids invented managed owners during assignment/lifetime analysis. Ordinary
field mutability checks remain intact.

Several exact-anchor preparation attempts failed before writing; a subsequent
fail-fast edit/build/grader chain passed. Incorrect initial expected diagnostic
codes were aligned with existing LYC321/LYC323 contracts, not compiler changes.
Lesson: native storage origin follows projections, not copies; accepting a native
struct type alone is insufficient to enforce borrow and ownership boundaries.

Frozen campaign job799 exited 0. Debug/Release builds had zero warnings/errors;
struct_access (4 executions + 4 intended rejections), struct_pointer,
integer_access, integer_pointer, opaque_admission, foreign_opaque,
foreign_admission, foreign_struct, and retained Chapter16 array_iteration
(18 executions + 16 rejections) and array_codegen (2 executions) all passed.
Logs: `/tmp/ch20-structaccess-{Debug,Release}-{build,struct_access,struct_pointer,integer_access,integer_pointer,opaque_admission,foreign_opaque,foreign_admission,foreign_struct,array_iteration,array_codegen}.log`.
Native execution graders cover all four layouts; retained array graders used
default layout. No cumulative, model, byte-width, native-driver, human walkthrough,
or completed Chapter20 claim. Buffer exposure and POSIX wrappers remain unfinished.

### Borrowed buffers and native integer conversions: bounded next slice

Bill approved expanding a foreign buffer parameter in place into adjacent pointer/count arguments: read-only `[u8]` versus explicitly writable `ref [u8]`. This does not expose Lyric array descriptors. Borrowing is synchronous; no native retention, resizing or reentry that invalidates exposed storage. Buffer lifetime and write permission must remain explicit. Current array lengths stay u64; configurable integer length widths are deferred until after self-hosting. Avoid assuming u64 forever in conversion rules, but do not build future array machinery now.

Bill approved letting real code determine complexity and requested consultation if the feature becomes unwieldy. Initial scope is byte buffers and the native integer types needed for actual I/O, not a C importer, general parameter mapping system or automatic error-protocol inference. Thin adapters remain acceptable. Platform headers can supply real native prototypes; implicit C narrowing is not a checked conversion. Header binding syntax is not yet settled or implemented.

Development-only `graders/ch20/native_conversion_probe.py` tests a C recipe, NOT a candidate Lyric compiler. Real POSIX headers, 64-bit size_t/ssize_t asserted, no replacement write prototype. Fresh `/tmp/ch20-native-conversion-probe.log` passes five observation groups at both -O0 and -O2: u32-to-size_t, signed-to-u32 boundaries and unchanged destination on rejection, native output checked before copy-back, three-byte binary pipe round trip, and write(-1) with immediate EBADF capture. No oversized real write, no invalid buffer dereference, no retained native pointers. Native output pointer parameters must use native temporaries rather than pointer casts into narrower storage. This host-only evidence is not cross-platform or compiler implementation verification.

Lesson: normalize supported native integers losslessly into fixed-width values, then reuse existing checked numeric conversion semantics. Preserve the native result until validation, and distinguish numeric rejection from API-specific errno handling. No need for a parallel arithmetic IR merely because the source is native.

Added `graders/ch20/borrowed_buffers.py` as an implementation-under-development grader. Baseline `/tmp/ch20-borrowed-buffers-baseline.log` exits 1 at intended LYC306 foreign array parameter rejection. It specifies read-only input and writable output, two adjacent pointer/u64 count pairs between scalar arguments, binary bytes including NUL/255, empty count-zero buffers, generated-header compatibility, and four runtime layouts. It has not passed against the compiler. Authority, aliasing, later-argument invalidation, and no-copy coverage still need additions before completion.

Inspection establishes that existing calls transfer ordinary array ownership, while reference arguments pass descriptor addresses. IR validation also enforces ownership consumption. Therefore implementing only C argument flattening would be incorrect: borrowed buffer parameters need a consistent call contract across semantics, lowering, validation and emission. No compiler source changes made in this conversion-probe/buffer-baseline slice.


### Synchronous borrowed byte buffers: implemented increment

This supersedes the failing buffer baseline above, not the separate conversion
probe's evidence limits. The parameter query derives its answer from the owning
function and canonical byte-array type; no persistent ABI flags or second registry
were added. Read-only arguments select existing storage or retain a computed
owned temporary. Writable arguments retain explicit reference selection. IR
validation accepts these storage categories and excludes both buffer forms from
ownership consumption. C emission expands each parameter to byte pointer/count;
the descriptor stays private and ordinary Lyric array calls still copy values.

Lifetime analysis derives a backing-storage lease one level below each rooted
array descriptor, then uses it after later arguments have been evaluated. A
separate local list preserves positional reference-parameter bookkeeping.
Descriptor survival alone does not protect relocated backing. Same-array aliases
remain permitted, consistent with Lyric's nonexclusive reference rules.

Debug and Release builds reported zero warnings/errors. Campaign job 927 exited
0: borrowed buffers (five specified refusals and four native layouts), foreign
admission (20 refusals), scalar/struct ABI, opaque/integer/struct pointer transport
and access, plus retained array iteration (18 executions and 16 refusals per
configuration, default layout). Logs are /tmp/ch20-buffer-{Debug,Release}-*.log.
This is focused evidence, not a fresh cumulative suite or multi-platform proof.

Development corrections: several exact-anchor preflights refused before writing;
the final coordinated compiler patch preflighted all anchors before writing. A
scheduler name error failed the first build and was corrected to SyntaxKind.Call.
Negative test setup initially used the wrong helper argument and CLI mode, then
requested unsupported unit-result foreign signatures; these ran no intended
borrow assertions. A Python local overwrote the positive source path and was
renamed. All five intended refusals and positive runs passed afterward. The old
byte-array admission refusal was explicitly migrated to unsupported [i32].
Incomplete source reads and omitted checkpoint detail were incorrectly interpreted
as possible missing work; actual symbol/revision inspection refuted that suspicion.
Lesson: inspect complete current contracts, not guessed helper names or remembered
offsets. Source changes, builds and native execution remain separate evidence.

Native header imports/conversions, file and directory wrappers, complete chapter
teaching, independent reviews, and student reconstruction remain unfinished.
No commit, push, installation, or restart was performed.

## First real POSIX write through a thin adapter

Bill chose the thin-adapter path rather than implementing native-header bindings
first. Added `examples/ch20/write`: one-call `write_once -> Result<u64>`, shared
plain-data native outcome, generated C header, immediate errno capture, checked
native count conversion, and deliberate coarse Status mapping. Descriptor lifetime
stays with caller; no close or retry. Ordinary public array argument still copies;
the inner foreign borrow is not an end-to-end zero-copy claim. Kept this as an
example to avoid making native linkage mandatory for all stdlib consumers.

Independent `graders/ch20/posix_write.py` uses actual POSIX pipes, not fake write.
Debug and Release each passed four layouts: binary bytes, invalid descriptor,
positive short write, full nonblocking pipe -> Unavailable, no reader ->
FailedPrecondition rather than signal termination. Logs:
`/tmp/ch20-posix-write-Debug.log`, `/tmp/ch20-posix-write-Release.log`.
No compiler source changed or fresh compiler build was needed in this slice.
The README walkthrough was extracted and executed successfully. Human walkthrough
acceptance is separate. No cumulative suite, other-platform, EINTR/ENOSPC, or
oversized-count execution claim; no reviews/student trial/chapter completion.

Development corrections: guessed library directory did not exist (actual stdlib).
First fixture used enum equality; semantic rejection led to proper StatusCode
pattern matching, not an unrelated equality extension. Lesson: a successful write
is progress, not necessarily completion; would-block needs caller policy, not a
busy retry. The adapter illustrates a bounded platform bridge without a general
interop framework. write-all, open/read/close and directory traversal remain work.

## const ref spelling checked against PEG and reference contract

Bill proposed `const ref [u8]` and approved proceeding after checking the PEG and
specification. Existing specification already defined read-only storage borrows,
non-deep-freeze permissions, stable lifetime, explicit acquisition, and writable
to read-only forwarding; spelling was open. Selected `const ref T` and
`const ref storage`, with fixed `let` aliases and contextual rather than reserved
`const`. Ordinary value reads still copy where value semantics require it.
Borrowed-pattern syntax remains open; this does not resolve that separate feature.

PEG now shares ReferencePrefix across PrefixType, PrefixExpr and HeaderPrefixExpr.
All 188 rules compile, negative grammar controls pass, and ten focused cases pass.
Existing PEG regression suite also passes; logs are
`/tmp/ch20-const-ref-peg.log` and `/tmp/ch20-const-ref-peg-regression.log`.
Compiler parser/permission implementation is still pending and explicitly labeled
in the specification. No compiler execution evidence is claimed for const ref.

Several initial exact-anchor preflights/searches used incorrect reconstructed rule
names/layout and changed nothing. Corrected by reading actual PrefixType and
recursive PrefixExpr rules. Lesson: the canonical grammar, not remembered grammar
shape, must drive both the edit and parser implementation.


### Const-reference execution and borrowing write wrapper

Const acquisition now lowers using the existing non-owning address representation.
Generic inference respects acquisition permission; generic separate-body contracts
compare both reference presence and constness. Reference receiver recognition
accepts the const prefix. Native byte-buffer prototypes derive constness from
write permission rather than reference representation. No inferred may-write
summary, automatic copy elision, new ownership policy or reference representation.
Const fields remain rejected pending construction-path support.

write_once explicitly accepts const ref bytes; examples and grader callers name
storage before borrowing. The inner native call borrows the same storage. This
removes the Lyric argument copy, not necessarily any operating-system copy.
Ordinary value parameters remain independent snapshots.

Campaign job 1116 completed exit 0: warning-free Debug and Release builds; const
reference checks (five positives, ten refusals, four native layouts), borrowed
buffers, real POSIX writes, foreign admission, retained Chapter 16 array iteration
(18 executions/16 refusals per configuration), and whitespace check. Native
fixtures cover four layouts; retained iteration is default layout. Not a full
cumulative suite, cross-platform proof, human walkthrough or chapter completion.
No commit/install/restart. Real writes cover binary bytes, invalid descriptor,
short progress, would-block and broken pipe, not every errno.

Several guessed edit anchors failed before saving; one initial shell continued
to an unchanged build after preflight failed. Later commands used fail-fast
sequencing. A positive fixture insertion missed its list anchor; observed output
exposed that omission, and checked insertion plus fresh execution supplied coverage.
A documentation script saved the spec before its README anchor failed; the index
and this record were then completed separately. Lesson: address representation
and write permission are separate facts. Native constness follows permission;
lifetime protection follows selected storage, including later argument effects.

## Owned read-only files: demonstrated increment

Added `examples/ch20/files/{files.ly,adapter.c,main.ly,README.md}` and independent
`graders/ch20/posix_files.py`. No compiler changes in this slice. `open_file`
borrows path bytes, returns a counted File owner after successful native open,
and rejects embedded NUL. C copies/terminates the path and captures errno before
cleanup. Read borrows initialized writable bytes, returns actual count, leaves
short-read tail unchanged, and never resizes. Zero establishes EOF only for a
nonempty request. Initial mode is read-only; creation/truncation are not built.

Handle copies share descriptor ownership and closed state. Explicit close clears
the descriptor before one native attempt; repeated close succeeds. Finalization
best-effort closes only an open owner. Initial finalizer `self.close()` was refused
with LYC334 (possible same-class destruction); corrected by sharing a scalar-only
close helper, never passing the finalizing File through an ordinary receiver.
Only native-calling bodies retain ffi authority. Lesson: finalizer reuse must
preserve lifetime rules, not merely avoid duplicate source. No blind EINTR retry:
POSIX close state varies, so this is not a universal platform leak-freedom claim.

First grader attempts failed on unsupported let-pattern syntax and a shadowed
payload name; neither executed native checks. Corrected fixtures, not language.
Debug job1149 and Release1152 passed four layouts each. Job1153 executed saved
files and updated const-write README shell walkthroughs verbatim: `hello\n` and
the write grader's binary-output confirmation, both exit0/empty stderr; Python
syntax and diff whitespace checks passed. Human walkthrough acceptance is separate.

Strengthened lifecycle check opens a replacement descriptor after explicit close,
then verifies old-owner finalization leaves that descriptor live. Job1154 reran
Debug+Release four layouts each successfully, including binary/short/EOF/empty
reads, missing/NUL paths, alias shared closure, automatic finalization and replacement
survival. Bounded real native observer checks descriptors0..255; not a universal
leak detector. No injected close/EINTR/allocation-failure or multi-platform evidence,
no cumulative compiler regression campaign or formal chapter review/student yet.
No commit, staging, installation, restart or push.

### Exclusive file creation

Added `create_file(const ref path)->Result<File>` beside read-only `open_file`.
The adapter shares path validation and uses `O_WRONLY | O_CREAT | O_EXCL` with
0600 permissions subject to umask. EEXIST maps to AlreadyExists. Checking existence
separately would introduce a race; native exclusive creation is the required operation.
Ownership, close-before-release state clearing, and finalization are unchanged.
No File.write or write_all yet. The independent file grader now checks empty-file
creation, permission upper bound, descriptor cleanup, and unchanged existing binary
contents after refused creation. Jobs 1170/1171 passed all four layouts in Debug
and Release; Python syntax and git diff --check passed. No compiler rebuild or
cumulative-suite claim, and no commit/install/restart.

### Owned single-attempt writes

Added `File.write_once(const ref bytes)->Result<u64>` with the existing closed-state
check and synchronous const-buffer borrow. Its C adapter checks count/descriptor
ranges, supplies a valid dummy address for an empty request, captures errno
immediately, and returns actual progress without retry. File errors now map ENOSPC
to ResourceExhausted and EPIPE to FailedPrecondition; those branches were not
injected by this owned-file test. The independent grader checks three binary bytes
on disk, empty writes, read-only rejection, and closed-owner rejection, retaining
all earlier lifecycle/read tests. Jobs 1176/1177 passed Debug and Release, four
layouts each; Python syntax and whitespace passed. No compiler edits/builds,
cumulative-suite claim, or human walkthrough acceptance for this new operation.
Before write_all, settle how failure retains already-written progress: ordinary
Result<u64> cannot carry an error and the successful prefix count together.

### Progress-preserving write-all

Bill approved a result containing bytes written plus Status. Implemented the
value-like WriteProgress and File.write_all(const ref bytes). The File method
checks closed state before delegating to the borrowing descriptor helper. The
helper keeps the loop in Lyric: advance by actual count, stop on first native
error, reject zero progress with Unavailable, reject an oversized count with
Internal before addition, and return OK only at full completion. Empty input
makes no native call on an open File; closed owners still refuse.

Array slices are not implemented in the checker. Rather than expand the language,
the existing native write adapter now accepts an offset, checks it against the
borrowed full buffer length, and forms only a valid remaining suffix. Existing
write_once passes zero. Native range checks precede conversion/arithmetic; empty
requests use the existing valid dummy-byte address. No copying, native descriptor
ownership transfer, retries, or durability promise was added.

Important limitation: WriteProgress is an ordinary struct; containing Status does
not grant canonical Status/Result mandatory-handling enforcement. Teaching and
example explicitly inspect progress.status. Public resume-at-offset remains
unimplemented; callers must preserve the count and must not blindly resend the
whole buffer after a partial failure.

The independent write_all.py uses a working two-byte-at-a-time native sink for
concatenation, capacity failure after progress, stalling after progress, and empty
input/no calls. These tests assert actual stored bytes and attempt counts, not
mocked internal compiler calls. Real adapter tests separately verify binary files,
closed state, and partial nonblocking pipe output followed by Unavailable, with
Python comparing actual received bytes to reported progress. The pipe fixture
assumes capacity below one MiB and no drain during writing. No EINTR/disk-full
injection, complete lifetime proof, or multi-platform claim.

Job 1187 first passed policy/file Debug four layouts; 1189 added passing real pipe
cases. Job 1190 completed Debug and Release write_all, posix_files, and posix_write,
all four runtime layouts, plus Python syntax and git diff --check. Compiler source
unchanged; no new build or cumulative-suite claim. Job 1194 executed the saved
write-all README block verbatim: exact two-line output and binary contents, exit0,
empty stderr. Human walkthrough acceptance is separate. No commit/push/install/
restart. Chapter 20 remains incomplete; directory operations/traversal are pending.

## Directory enumeration and bounded traversal (autonomous dinner continuation)

Bill authorized autonomous Chapter 20 continuation and enabled goal reminders;
no staging/commit/push/install/restart permission was added. Implemented
`examples/ch20/directories/{directories.ly,adapter.c,walk.ly,main.ly,README.md}`
and independent `graders/ch20/directories.py`.

One counted Directory owns an opaque native state containing DIR*, immediate
captured open error, and the current borrowed readdir name. The state avoids a
process-global error slot and a handle registry. Null allocation reports resource
exhaustion; failed opens are freed before returning an error. next skips dot
entries, clears errno before readdir, distinguishes EOF/error, classifies with
fstatat/AT_SYMLINK_NOFOLLOW rather than d_type, and copies names to independently
owned Lyric bytes before advancement. Entry/End are an ordinary enum inside
Result. Close clears ownership before native close/free; finalization calls the
pointer helper rather than passing the finalizing object through a counted method.
Copies share cursor and closed state. Errors during classification are returned,
not silently skipped.

walk_directory is a small example, not a visitor framework. Lyric recursion builds
independent child paths, prints children, never chdirs, does not descend observed
symlinks, and uses an explicit depth bound. It propagates errors and releases active
owners; successful paths explicitly report close failure. The root may itself be a
symlink. Concurrent replacement between classification and path-open remains a
race: this is not filesystem confinement or snapshot traversal. Newline-containing
names are byte paths, not an unambiguous output protocol.

Development exposed a real compiler crash: comparisons inside a struct initializer
nested in an enum call reached CheckExpression with missing child hints.
DiscoverHints knew the nominal record type but skipped field-value traversal.
Added bottom-up field-value traversal while retaining nominal type inference.
The first patch incorrectly assumed field value child 1; actual parser field node
stores name in its token and value at child 0. That first patch built but crashed;
correcting to child 0 produced warning-free Debug build and clean admission
(job1235). Lesson: knowing a result type does not excuse skipping children needed
by later compiler visitors; use the actual parser node contract, not guessed shape.
The directory fixture retains a minimal nested Box.Item(Flags { ok: value == 1 })
regression. Initial finalizer syntax and nonexistent fixture panic were corrected
without extending language behavior; neither failed run counted as native evidence.

Verification: job1244 terminal exit0: warning-free Release build; Debug and Release
both passed directories, const_ref, posix_files, write_all, including their four
runtime layouts; Python compilation and diff whitespace checks passed. Directory
cases compare unordered entry and recursive path sets, preserved names after close,
EOF/repeated EOF, missing/NUL paths, alias closure, empty-directory finalization,
and depth-limit cleanup. Native descriptor counts cover 0–255 only. The real tree
contains ordinary files, a subdirectory/child, directory symlink and dangling link.
No native readdir/closedir failure, allocation exhaustion, or concurrent replacement
has yet been induced. Job1250 executed the published walkthrough verbatim with exact
sorted paths and empty stderr; this is agent execution, not human acceptance.
Retained ch10 structs/struct_values and ch15 enums campaign job1247 is still running
at this note; Debug passed 20 layout, 34 execution/42 refusal struct cases and
197 execution/168 refusal enum cases. Record the terminal Release result separately.
Chapter prose/reviews/fresh student/cumulative suite remain unfinished. No commit.

Directory milestone follow-up: retained aggregate campaign Job1247 completed
with exit zero for Debug and Release (Chapter10 structs/struct_values and
Chapter15 enums). This is focused retained coverage, not the cumulative suite.
Job1260 passed directory_errors.py in both compiler configurations and all four
layouts. It builds the production adapter with a narrow readdir fake: EIO on
one read, real reads thereafter, stale errno after successful entries. It proves
error-versus-EOF handling on the same stream, not a naturally occurring host I/O
failure. No production change was needed. Lesson: null readdir alone cannot
identify EOF; errno must be cleared and examined around that exact call.

## Chapter authoring continuation: portable commands and runtime figures

The file README's two shell walkthroughs now use an existing `DOTNET` executable
and the exact `Lyric.dll` assembly name rather than a developer-specific runtime
path. Job1309 executed both blocks verbatim: exact hello output and exact binary
write-all output/content passed. The chapter's directory Spin initially failed
because its adapter path was guessed as directory_adapter.c; the actual file is
adapter.c. Corrected that documentation, then Job1333 executed the block verbatim
with exact traversal output (including no traversal through the observed symlink).
No language or grader contract was weakened for these documentation failures.

Added chapter exercises and draft completion commands. Fresh source inventory
invalidated several command names in the continuation summary, as well as an
initial guessed parser entry point. Replaced the invalid block at its original
location with actual grader interfaces: source observers and compiler-command
graders are distinct. Chapter 16 has no standalone syntax.json; Chapter 19 has
none either. Chapter 17/18 do. The Chapter 20 syntax runners are the existing
ch03 recognition grader and tools/peg/test.mjs. These command blocks still await
execution; interface inspection alone is not a passing suite.

Added resource and result-value diagrams beside the compiler dependency figure,
plus source-checked relationship coverage in figures/ch20-relationships.md.
Resource figure distinguishes File -> OS descriptor, Directory -> allocated
native state -> DIR stream, stream-owned entry storage, and the state's temporary
borrow of the current name. Result figure distinguishes independent copied name
bytes and stored Status/entry payloads. External libc/OS objects do not receive
fabricated model back-pointers. All images inspected; resource layout changed
from overly wide horizontal to vertical, preserving visible hollow arrowheads.
Final page-scale rendering still pending.

Live cumulative campaign Job1306 was launched with an outer Debug/Release loop,
but Makefile test already runs both internally and ignores CONFIG. The first log
/tmp/ch20-cumulative-debug.log therefore covers both configurations, not Debug
alone. It is currently progressing through Release. The second invocation would
be redundant; preserve first terminal success and stop only the redundant work
if it starts. Do not claim two independent necessary configuration runs. Lesson:
inspect target implementation before wrapping a configuration loop around it.

No compiler/fixture changes during this campaign. Chapter manuscript remains a
draft: command execution, page-scale layout, teaching/readability audit, exactly
one code review, exactly one text review, and isolated student trial remain.
No commit/stage/push/install/restart. Human acceptance and commit permission are
still separate pending boundaries.

## Independent example-source selection and authoring verification

The first `make test` invocation completed its internal Debug and Release suites
through Chapter 15. The outer wrapper had incorrectly supplied CONFIG and looped
twice, although the target ignores CONFIG and itself loops both configurations.
After the first completion marker, the redundant second invocation was cancelled
(Job 1306 therefore ends killed; it is not a terminal-success receipt for the
whole outer wrapper). `/tmp/ch20-cumulative-debug.log` records the completed first
invocation, despite its misleading filename. Do not rerun merely to repair that
label. Public exercises now prescribe one `make test`.

Inspection found five I/O graders loading example implementation source relative
to the grader location. That would compromise an independent reconstruction even
when its compiler command selected the candidate. `posix_write`, `posix_files`,
`write_all`, `directories`, and `directory_errors` now require an explicit
CANDIDATE_ROOT before the compiler command. No fallback to adjacent reference
source remains. The write helper receives the example path explicitly; other
paths are main-local. Public commands were updated. Two documentation anchor
preflights refused without saving; a bounded exact loop replacement completed.

Job 1393 copied the five graders to an unrelated temporary directory and ran all
against the explicit reference candidate: all Debug four-layout cases passed.
Job 1394 first checked every grader against an empty candidate root: all refused
with that root in the missing-input diagnostic, rather than finding reference
source. It then began the chapter's published current-check shell block verbatim;
that campaign is still running and is not yet a recorded pass.

Lesson: independent compiler selection is insufficient when tests also consume
wrapper/adapter source. Every implementation input must come from the explicitly
selected candidate; grader location is not candidate identity.

A private print preview used BOOK_OUTPUT_DIR and existing python3.13 dependencies,
without changing the canonical book output or installing anything. Job 1375 failed
because Chrome exited abnormally after writing the PDF. This is not a verified
print build. The diagnostic PDF's Chapter 20 opening pages 256–257 were rendered
and visually inspected: labels and hollow arrowheads are readable, ownership,
borrowed links, and stored-value links remain distinct. Clean print completion
and final regenerated-page verification remain pending. The preview predates the
candidate-root command amendment. No human acceptance, review, student trial,
commit, push, installation, or restart is implied.

## Published command completion and clean print verification

Job 1394 finished exit 0: the complete published Chapter 20 command block passed
in Debug and Release, including native execution, pointer-model observation, and
both syntax recognizers. Job 1403 failed before Chapter 17 discovery assertions:
the draft incorrectly passed a compiler invocation to source-observer scripts.
Fresh argument-parser inspection identified discovery, package_check, and
diagnostics as source observers. The chapter moves them outside the compiler
configuration loop with explicit --candidate-root and --dotnet. Job 1406 then
executed the corrected published Chapter 16–19 block verbatim and finished exit 0.
Those observers use their own configured build modes; this is not eight-mode
cumulative coverage. The completed first make test invocation in Job 1306 remains
the Chapter 1–15 Debug/Release evidence; its redundant second invocation was
cancelled, not counted as another pass.

The consolidated command block and several README commands were updated to supply
the explicit candidate root. The later text review found four local commands
missed by this repair; see the text-review correction below.
The write walkthrough uses an overridable DOTNET instead of a host-specific path.
Several exact-anchor preflights failed without writes; one follow-up read used a
nonexistent PRINTING.md after command edits saved. Subsequent diff checking passed.

The documented make book target supplies the existing controlled renderer setup
that direct build-print.py invocation bypassed. Job 1414 completed exit 0 using
BOOK_OUTPUT_DIR=/tmp/ch20-final-preview.bfcYgR, without installation or modification
of canonical output. The 270-page clean interior's Chapter 20 opening pages 256–257
were rendered and inspected: figure labels, hollow ownership heads, borrowed links,
and stored-value links are legible. This supersedes the failed direct-render
attempt as print-build evidence, not as human acceptance. A punctuation-sensitive
PDF text lookup initially failed; locating the actual heading resolved extraction.

After retained completion, a readability-only edit expanded directory result
fields, constructor, selected guards and path-building loops. Job 1423 reran
directories.py and directory_errors.py in Debug and Release, all four layouts:
exit 0. No compiler change followed the published campaigns. The clean PDF predates
these source-only readability changes, which do not alter chapter prose or figures.

Lessons: verify command interfaces from executable argument parsers, and use the
project's documented build entry point rather than bypass its installed renderer
configuration. Passing command preflight is not execution evidence. All current
and published retained commands now have terminal receipts; formal independent
reviews, isolated student construction, human acceptance, and commit permission
remain pending. No staging, commit, push, installation, or restart occurred.

## Consolidated code review and bounded repairs

The single code reviewer, ch20-code-review-a, submitted its consolidated review
and was shut down. No re-review was requested. It identified public usage text
missing the explicit candidate root, an obsolete const-reference status statement,
and compressed fixture code. Its positive summary is not an independent claim
that traversal is sorted: enumeration order remains unspecified.

Corrected module usage contracts and several README commands for the five
candidate-source graders; four local README commands remained stale and were
subsequently identified by the text review.
Updated the root specification's obsolete semantic-only const-reference status
and replaced an unsupported block-comment example with a line comment. Expanded
the write-all sink guards, generated integer-pointer functions, and injected
directory-error helpers/branches without changing assertions or expected results.

Job 1481 passed Python syntax and whitespace checks for usage repairs. Job 1486
passed integer-pointer and write-all graders in Debug and Release, all four
runtime layouts. Job 1488 passed injected directory error/EOF in both configurations
and all four layouts. Python syntax and whitespace checks passed. Earlier complete
current and retained campaign receipts remain recorded above; no new cumulative
run is claimed for these prose/fixture-layout repairs.

Lesson: a review's reported location must be checked against source. The root
specification really did contain the stale implementation status; correcting only
the grader module description would have left conflicting student instructions.
Human walkthrough acceptance and commit permission remain pending. Next is the
single consolidated text review, followed by justified corrections and the isolated
Chapter 19-prerequisite student trial when inputs are ready.

## Text-review correction and verification

The single consolidated text reviewer identified four remaining local commands
missing the mandatory candidate root: write_all, directories, and directory_errors
in the grader README, plus the directory example README. Corrected those original
locations with explicit candidate root and overridable DOTNET invocation. Narrowed
the earlier code-review repair claim above: it had overstated command coverage.

Job1572 extracted and executed all four edited shell blocks verbatim from repository
root with the installed SDK override. Debug compiler, all four layouts: write-all
policy/file/real-pipe checks, directories, injected directory error/EOF, and the
repeated directory walkthrough grader all passed; terminal exit 0 and whitespace
check passed. No new Release or full cumulative run is claimed for these command-only
repairs. Reviewer stopped after its one consolidated submission. Human acceptance
and isolated-student reconstruction remain pending.

Lesson: every runnable command is an interface; repairing a consolidated block
does not establish that nearby local commands have also been repaired.

## Independent student trial — completed, human acceptance pending

One confined student reconstructed Chapter 20 from accepted Chapter 19 commit `36564ca192451c7178f26f4a31b98c27882bc014` and public teaching/graders, without the Chapter 20 reference compiler or example implementation sources. The same candidate continued across a tool-limit interruption; no replacement student or solution patch was supplied. Both one-time reviews preceded launch. The student submitted and was shut down; no post-success rerun was requested and no candidate code was copied into the reference.

The final report records clean Debug/Release builds, cumulative `make test` through Chapter 15, the published Chapter 16–19 checks (including separately caught inventory omissions `expansion_model` and `package_check`), and Chapter 20 native/language/resource checks. Saved receipts distinguish corrected failures from final passes. Parent audit verified all 421 public input hashes and 66 recorded candidate-source hashes, inspected runner scope and final receipts, and confirmed the remaining corrected Chapter 20 runner entries exited zero. This is not a new reference cumulative run or an architectural equivalence review of the two implementations.

Assistance and setup limits:

- The first package omitted Unicode data at the public grader-relative path. Revision 2 added seven existing local public data/license/checksum files after checksum verification; all original 414 entries remained unchanged. The initial cumulative failure is retained as setup evidence. No test expectation changed and no download occurred.
- The student asked whether regression reruns after compiler repairs violated the stop-after-success rule. Clarification: the whole trial was still incomplete; affected regressions and required cumulative checks were appropriate. The successful completed trial was then stopped.
- Node was unavailable within confinement, including an explicitly denied executable path. The parent ran the unchanged public PEG harness in a separate staging root against the frozen student Release compiler. The harness selects its Release DLL relative to its own root; the parent's earlier assumption that `LYRIC_COMPILER` could override it was incorrect. No runtime was installed or copied into the candidate, and no harness changes were needed.
- All six parent PEG invocations exited zero: default corpus (50/50), Chapter 3 (161/161), and Chapter 17, 18, Chapter 20 foreign syntax and const-reference syntax fixtures. All public inputs and regular Release artifact hashes remained unchanged across execution. This is orchestrator-run Release-only evidence, not student-local or Debug PEG coverage. The frozen DLL SHA256 was `451a116e5d839eb146c52e38b8926c6c34f6e2264df9539ce32ab3d11cb6bbbf`.

Lessons: package dependencies where the grader actually resolves them; a valid manifest does not prove completeness. Inspect compiler selection at the harness invocation rather than assume an environment override. Preserve failed setup receipts and distinguish partial-suite success from completion of the whole reconstruction. The result is assisted independent reconstruction, not proof that the initial package was sufficient without clarification.

Human Take it for a Spin acceptance remains unperformed in this trial. Chapter-boundary commit is blocked by the explicit no-commit instruction until Bill authorizes it. No staging, commit, push, installation, restart, or candidate promotion occurred.

## Human reading correction — call-site borrowing without repeated const

Bill questioned the cost of repeating `const ref` at calls. We agreed to keep explicit call-site `ref` because it distinguishes borrowing caller storage from independent value semantics, but let the parameter declaration supply read-only versus writable permission. `open_directory(ref path)` now accepts initialized immutable storage because its parameter is declared `const ref [u8]`. This is signature-directed permission, not inferred constness, copy elision, or weakened lifetime checking.

`CheckReference` and recursive `WritableRoot` validation now follow the required receiver permission rather than treating every plain `ref` spelling as a writable acquisition. Explicit `const ref` arguments remain supported; forwarding them to writable parameters remains rejected. An unannotated local `let alias = ref storage` still requests writable storage; read-only local aliases retain `const ref` acquisition or annotation. Generic forwarding uses the same permission-aware checker. Native byte-buffer pointer constness still comes from the parameter declaration.

Updated the reference specification, Chapter 20 teaching, and example calls/README walkthroughs at their original locations. Extended the public const-reference grader with plain-ref variants, generic and separate-body forwarding, an immutable inline field, immutable-to-writable rejection, and the later-argument growth hazard. Native execution now exercises plain-ref calls while retaining explicit-const compatibility fixtures.

Development correction: the first patch reached recursive storage validation but missed the outer reference checker; the new generic-forwarding test exposed the remaining unconditional write requirement. An initial test-edit assertion also failed, after which a non-fail-fast shell ran unchanged tests; those results established compatibility only. Corrected the edit and used fail-fast commands for subsequent verification. Lesson: contract-directed permission must agree at both initial argument checking and recursive storage selection.

Verification: Debug and Release builds succeeded. Job 2372 exited zero for const_ref, borrowed_buffers, posix_write, posix_files, write_all, directories, and directory_errors in both configurations, including their four native layouts. Whitespace checks passed. This is focused maintenance verification, not a new cumulative suite or rerun of the earlier successful independent student. Human walkthrough, commit, installation and candidate promotion remain separate.

## Status method API maintenance

At Bill's request, Chapter 20 wrappers, examples, walkthroughs and public graders now use Chapter 19's `Status.ok()` / `Status.error(...)` static factories and `status.is_ok()` / `status.code()` / `status.message()` value methods. The library and integrated teaching changed together. The implementation corrections and verification record are in `ch19-development.md`, “Maintenance: Status methods used by Chapters 19 and 20.” Job 2418 passed all five affected I/O graders in Debug and Release after the complete published Chapter 19 suite; Job 2419 passed retained struct-method checks. This maintenance does not rewrite the earlier independent student's outcome or authorize rerunning it. Human acceptance and commit permission remain separate.

## Human acceptance and next-chapter authorization

Bill reported that he finished reviewing Chapter 20 and taking it for a spin, and requested proceeding to the next chapter. This establishes human acceptance after the call-site ref simplification and Status-method migration. The next planned increment is real floating-point support. Cadence asked for explicit scoped local-commit permission because the earlier no-commit restriction remains explicit; no staging or commit has occurred at this checkpoint. The unrelated preexisting `book/roadmap.md` changes are excluded from the proposed chapter-boundary commit. No push, installation, or restart is authorized.

Bill subsequently explicitly authorized the scoped local commit and autonomous Chapter 21 floating-point development while following progress by phone. This supersedes the pending commit-permission checkpoint above. The completed chapter is human-accepted; the existing roadmap edits and live editor swap file are excluded. No push, installation, or restart is authorized.
