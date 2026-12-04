# Chapter 22 development

## Standard-library I/O promotion: first slice

Bill authorized Chapter 22 to include I/O promotion, formatting, and f-string
execution. The independent student must reproduce all these changes from the
accepted Chapter 21 prerequisite, not receive a pre-promoted implementation.

The library uses package `std.io`, not automatic unqualified `std` exports.
Existing qualified public library visibility suffices; no new semantic lookup
exception or callable registry is required. The promoted File and Directory
owners retain their original explicit close/finalization behavior. WriteProgress
fields are now public because callers are outside the implementation package.
The descriptor-write and File wrappers share one NativeWrite declaration rather
than duplicate it. Native helpers and owner constructors remain private.

The compiler ships `stdlib/native/*.c` alongside Lyric library sources. Native
builds enumerate those files beside the compiler, in ordinal order, before
explicit user C sources and libraries. A missing native directory is valid for
minimal libraries. This adds no working-directory search or package manifest.
Raw C emission remains separate: consumers that use native I/O must supply the
adapters themselves. Generated headers remain the ABI authority.

A temporary probe first established normal qualified access, unused-I/O C
linkability, and real file output without changing compiler semantics. Promotion
exposed duplicate NativeWrite declarations and previously package-local
WriteProgress fields. These were library-boundary issues, not new language needs.

Retained grader `graders/ch22/stdlib_io.py DOTNET CANDIDATE_LYRIC_DLL` copies only
the candidate output tree, relocates it, invokes it from a directory containing
a misleading stdlib, and compiles without --c-source. It checks all four runtime
layouts, exact binary contents, no implicit execution during compilation, and a
plain program. Job 3415 established the pre-change LYC301 std.io lookup failure.
Job 3425 passed the Debug build and all grader cases. Release and native-link
regressions are pending Job 3426 at this record point.

Setup corrections: package assumptions in temporary probes were wrong; actual
sources mix implicit and explicit main packages. Project packaging uses Content,
not None. One multi-file edit copied the promoted sources before its project-file
anchor failed; no build ran then. A subsequent build rejected an unnecessary LINQ
Order call; local Array.Sort replaced it. These failures are not passing evidence.

The old Chapter 20 examples and five source-consuming I/O graders still need
migration to candidate stdlib APIs/adapters. In particular the write-all fake
must exercise the public File API rather than require public exposure of the
private descriptor helper. No cumulative I/O compatibility, formatting execution,
review, student result, human acceptance, or chapter completion is claimed yet.

Job 3426 completed with exit 0: Release relocation grader all four layouts and
plain client passed; Chapter 20 native_link.py passed with Debug and Release
(each four native-input checks and two executions); Python syntax and tracked
diff whitespace passed. This is focused packaging/link evidence, not the five
I/O suites or cumulative language regressions.

### Retained I/O grader migration, first four graders

The retained graders preserve a Chapter 20 route for candidates without promoted
`stdlib/io-*.ly` files. Promoted candidates use installed `std.io` declarations and
candidate-owned native adapters, never a reference checkout fallback. This retains
the historical construction boundary while testing the later library boundary.

- `posix_write.py`: qualify public `write_once`; omit local wrapper and explicit
  adapter for promoted candidates. Job3436 Debug all four layouts passed.
- `posix_files.py`: qualify factories; keep the independent descriptor observer;
  omit old wrapper/adapter. Job3439 passed Debug files, Release writes, and Release
  files in all four layouts, with unchanged behavioral assertions.
- `directories.py`: retain candidate application traversal, qualify reader types
  and factory, omit old reader/adapter. Job3446 passed both configurations/all four
  layouts. An initial unchecked replacement matched nothing; the unchanged grader
  failed on duplicate native declarations. Corrected using unique checked anchors.
- `directory_errors.py`: include candidate native directory adapter beneath the
  narrow readdir fake. For promoted candidates explicitly emit C and the native
  header, then compile with cc rather than automatically link the real adapter
  alongside its replacement. Job3452 passed both configurations/all four layouts,
  including exact injected error versus EOF assertions. Initial failed edit ran
  old checks because the shell lacked fail-fast; no migration was saved then.
  Later CLI refusals exposed that --emit-c-header rejects layout flags: emit only
  program C with layout flags, since the header is layout-independent.

Final jobs above exited zero; whitespace checks passed. No compiler changes or
rebuilds in this grader slice. These are focused native checks, not cumulative
language verification. Historical Chapter 20 branches have not been freshly run.
The write-all grader still needs migration away from the private descriptor loop;
examples still contain old wrappers and must become clients before completion.

### Write-all public-owner migration

`write_all.py` now retains its historical Chapter 20 path and builds promoted
fixtures through `std.io.open_file`/`File.write_all`/`close`. The bounded sink fake
has explicit single-resource open/closed state; the same policy assertions still
check successful accumulation, preserved prefix on failure, zero progress, and
impossible native counts. The pipe-specific adapter replaces only open with
`dup(1)` and includes the candidate file adapter for real writes and cleanup.
Duplicating the pipe descriptor retains its nonblocking open-file description;
the independent drain still compares actual bytes with the reported prefix.
Promoted builds emit C/header and explicitly select adapters to avoid linking a
replacement alongside automatic real adapters. No production bypass flag added.

Job3455 Debug and Job3456 Release passed policy, real-file and real-pipe cases in
all four layouts. Job3456 also passed Python syntax and whitespace checks; its
full diff was inspected. Together with the preceding receipts, all five focused
I/O graders pass promoted candidates in Debug/Release/all layouts. This does not
claim a new historical Chapter 20 branch run, cumulative suite, or human use.
Examples-as-clients, grader documentation/inventory, and formatting remain next.

## Example clients after I/O promotion

Converted write/files/write-all clients to qualified std.io calls and directory
walker's reader vocabulary to std.io. Removed the three duplicate Lyric wrappers
and three native adapters from examples; traversal remains application policy.
Directory grader now qualifies only unqualified names, preserving the historical
Chapter 20 candidate route without double-qualifying current clients.
Updated actual README walkthroughs and standard-library packaging documentation;
added initial Chapter 22 grader instructions (formatting inventory still pending).

Job3462 partially saved client/grader edits and removals before a README anchor
failed. No documentation/build success was inferred. Exact commands were inspected;
Job3465 completed documentation and passed relocation plus all five promoted I/O
graders Debug/Release, all four layouts. Job3468 ran actual shell blocks from
write, files (read and write-all), and directories READMEs successfully, including
binary checks and symlink traversal. Whitespace passed. These are focused checks
and agent-run walkthroughs, not cumulative tests, historical-branch reruns, or
human acceptance. No compiler changes in this client-conversion slice.

Lesson: package API visibility, installed assets, and example usability are separate
obligations; removing duplicates exposes stale commands that API tests alone miss.

### Literal format-option syntax

Added 22 public syntax fixtures before implementation. The initial
baseline run reported 6/22; valid suffixes
were still lexed as expressions. Lexer now recognizes `:options` only when the
existing delimiter stack is at the outer interpolation field. Nested records,
calls, and f-strings retain their own colon behavior. Options use one source-backed
token; parser stores its span on the existing Interpolation node with one expression
child. No duplicated option string or new ownership relationship. Canonical PEG
adds optional FormatOptions; token adapter consumes the validated lexical atom.
Literal spelling rejects with LYC104; bounds and type constraints remain semantic
work. Both parsers share lexer validation, not independent lexical proof.

Exact-anchor setup attempts failed before any project writes. Initial attempts
used reconstructed lexer helpers and grammar shape; fresh reads corrected these
before compilation. All-file preflight prevented partial implementation changes.
Job3511 built Release successfully and passed accepted cases; malformed cases were
correctly rejected but lacked the harness's lexer-phase annotation. Job3513 built
Debug and passed handwritten 22/22 in Debug and Release; its PEG step failed because
lexer errors have no PEG errorByte. Removed that unsupported expectation while
retaining exact full located LYC104 checking in syntax.py. Job3515 terminal0:
new PEG22/22, default50/50, Chapter20 syntax17/17, const-ref10/10, whitespace passed.
No cumulative suite, execution formatter, reviews, student trial or human acceptance.

### Syntax contract correction before semantic implementation

Source review found the first syntax slice admitted an empty suffix and leading-zero precision, contrary to the approved specification. Corrected lexer spelling validation and PEG rule; added zero-precision and leading-zero boundaries. Job 3535 rebuilt Debug and Release and passed handwritten 25/25 for each plus PEG 25/25; whitespace passed. Earlier 22-case receipts remain historical, not proof of this corrected contract. No formatting execution implemented.

### Typed-format semantic baseline

Added independent `graders/ch22/semantics.py`: 9 admission cases and 15 exact intended-rejection cases, via --check-library; no execution claim. Initial run exposed missing separators in two aggregate fixtures and the grader's wrong assumption about CLI diagnostic formatting. Corrected fixtures and quoted-path/byte-offset comparison. Job 3543 then reached Unsupported semantic construct: InterpolatedString in all 24 cases (verified from full receipt); this is the expected preimplementation baseline, not a pass. Python compilation and whitespace passed. Next: value-like checked format metadata on SemanticFact, field type/options validation, then separate lowering/execution work.

### Checked format metadata and admission

Added value-like immutable FormattingOptions on each interpolation SemanticFact.
Field types retain normal canonical type relationships; options introduce none.
Checker visits field expressions in source order, validates byte/bool/integer/float
categories and literal option combinations, and checks numeric bounds without
size-dependent allocation. The enclosing expression is canonical [u8]. Runtime
capture and assembly are not implemented by this change.

First patch preflight stopped before writes. First saved build caught private child
storage access, unqualified predicates, and switch-local width collision; corrected
to ChildCount/ChildAt, SemanticTypes predicates, and formatWidth. First semantic run
passed 20/24: omitted suffix source spans have a sentinel offset, so decoding their
empty text crashed. Guarding TextLength fixed that representation mistake.
Job3577 fresh Debug/Release builds and 24/24 each, whitespace terminal0.
No lowering, execution, cumulative, review, reconstruction or acceptance claim.

### Semantic reference boundary and source hygiene

Job 3583 completed the focused post-semantic campaign: Chapter 22 syntax 25/25
and Chapter 21 float execution 45/45 in both Debug and Release, plus Python syntax
and whitespace checks. This preceded the narrow reference diagnostic change below.

Source inspection found nine literal NUL bytes in checker character literals left
by the editing script. Replaced only quoted NUL literals with readable `\0` escapes;
this is spelling cleanup, not a change in character value. A count preflight first
refused without writing; later a fixture-anchor failure occurred after this cleanup
had been saved. Subsequent edits used the actual dictionary fixture schema and the
actual checker block rather than reconstructed anchors.

Added admission coverage for reading an array through a reference alias and rejection
of writable, const, and grouped reference acquisition fields. Alias reads already
passed; acquisitions previously failed with generic unsupported-Unary diagnostics.
The interpolation checker now rejects acquisition explicitly before checking the
value, while ordinary alias reads retain the existing value semantics. Job 3610
freshly built Debug and Release and passed all 28 semantic cases in each, followed
by whitespace checks. These are admission checks, not execution proof of snapshots
or failure-path cleanup. No interpolation lowering or float formatting yet.

### Runtime contract baseline and float-backend decision

Added `graders/ch22/formatting.py`, using the Chapter 5 independent execution runner and its explicit layout options. Seven retained cases cover escaped braces, arbitrary binary bytes, byte/bool width, integer presentations, capture before later in-place array mutation, exactly-once left-to-right fields, and later-field Status propagation. Initial propagation fixture incorrectly named `Code`; corrected to actual `StatusCode` before recording baseline. The baseline log `/tmp/ch22-formatting-baseline.log` records all seven reaching LYC340 missing IR lowering; 0/7 execution passes. This is an expected preimplementation baseline, not completed behavior or cleanup proof.

Source inspection: builtin symbols have canonical BuiltinKind identity; ordinary call lowering widens to declared parameter types and retains builtin argument owners. Therefore a polymorphic formatter needs an explicit checked type contract, not a fixed-signature ordinary function disguised by emitter name matching. Ordinary strings lower to owned arrays; existing array-copy/drop mechanisms remain the intended ownership foundation. No runtime or IR implementation added in this slice.

Open decision raised with Bill: evaluate a pinned licensed float-conversion implementation (for example Ryu) versus building a new exact algorithm. Recommendation is evaluation of existing work, not blind adoption: original-width shortest/ties, explicit precision, locale, ambient rounding independence, target portability, and licensing all require verification. No third-party source obtained, no dependency selected, and no permission inferred to download. Host printf is not established as satisfying the approved contract. No review or student stage started; no commit or deployment.

### Separate Ryu codebook and prerequisite audit

Bill approved a separate codebook for the Ryu Lyric port and the recommendation to audit prerequisites before bounded delegation. The eventual Chapter22 student receives a pinned accepted numerical library as an explicit read-only dependency, not the hidden Chapter22 integration solution; numerical library reconstruction is a separate authorized scope. Chapter22 completion still requires real formatting, not a passing stub. Parent owns compiler/integration; a delegated author owns library work after agreement on interface/primitives.

Worker `ryu-port-design-a` admitted in Job3652 for design audit ONLY: API/table storage/upstream mapping/codebook increments and evidence, no full port/compiler changes/reviews/student runs. Initial primary-skill launch refused before child creation; normal launch succeeded with explicit skill activation requested. Network sandbox could not resolve archive host; parent arranging pinned selected source supply, not canonical adoption.

Parent audit found no existing float-bit reinterpretation builtin or u128. Upstream d2s_intrinsics.h supplies portable 64x64 multiplication from 32-bit halves, so u128 need not be a prerequisite. Proposed but not approved/implemented narrow f32_bits/f64_bits operations would copy representation via fixed-size C memcpy, not numeric conversion or pointer aliasing. Job3657 compiled and ran four bit-pattern checks (f32/f64 1.0 and negative zero) on Apple clang21 ARM64; -O2 assembly is one fmov plus ret per helper. Probe /tmp/lyric-float-bits.G29zM8. This is local native evidence, not Lyric execution/all-target layout proof. Existing float guards check sizes/radix/precision/exponents/subnormals; the bit interpretation contract requires separate consideration. Globals remain inert with no initializers; efficient table representation remains under audit, not permission to add hidden initialization.

### Audit source supply and indexed-read semantics

Parent-assisted fetch Job3667 supplied 19 pinned upstream files plus checksum manifest to the audit child's workspace, not the canonical project. Apache2 licensing option and original revision remain explicit; no production library adopted. Worker reported a working const-ref array indexing probe whose emitted C copies the whole array before selecting a scalar. Parent inspected compiler/IR/Lowering.cs Index case: Capture(TypeOf(container), Expression(container)) precedes Expression(index), so that snapshot may preserve behavior if index evaluation mutates the original. Initial parent suggestion that scalar indexing should never copy was too broad and corrected in chat. Do not remove snapshots generally or redesign the library around an assumed compiler defect. Explicit const-ref element selection is under bounded probe as an efficient existing spelling. Float representation guards still require an explicit contract beyond arithmetic-format guards. No compiler change made in this audit.

### Agreed chapter split after the Ryu prerequisite audit

Bill approved completing Chapter22 with real byte/bool/integer formatting and an explicit unfinished float boundary, then Chapter23 constant data, a personally developed Ryu port with its own codebook, and real integration in Chapter23. Ordinary float formatting must reject rather than produce placeholder output. Chapter23's student receives an accepted pinned library read-only and replaces the boundary with actual conversion; this is planned next-chapter work, not an unapproved repeat of the Chapter22 trial. Audit worker submitted and was shut down; no full port worker remains. Portable wide arithmetic needs no u128 prerequisite; bit extraction and immutable static data still need implementation. Explicit element borrow probe avoids table copies; direct indexed value reads retain snapshot semantics. Three semantic float admission cases are now chapter-only capability rejections, with all integer widths retained as a separate positive. Initial edit partially saved compiler guard before grader-anchor failure; corrected grader uses actual POSITIVE/NEGATIVE dictionaries. Job3739 owns the fresh Debug check; do not infer Release results.

## Unsigned digit core: first runtime library increment

Added private `std.format.integer_digits` in `stdlib/format.ly`: repeated unsigned division/remainder produces bytes, followed by in-place reversal of the owned array. Zero produces one digit; decimal u64 maximum, lowercase/uppercase hexadecimal, octal and binary are covered. No static tables, native formatter or compiler formatting opcode is involved yet. Sign/padding and interpolation lowering remain unfinished.

`graders/ch22/integer_digits.py` tests the actual candidate-installed helper. Application code cannot claim the reserved std namespace (initial same-package client correctly failed LYC302). The grader instead copies the candidate output tree to temporary storage and adds a tiny standard-library forwarding declaration there; it contains no digit algorithm and never edits the original installation. An initial guessed runner entry point failed before compilation; corrected to the existing Chapter5 runner.main interface. The corrected preimplementation baseline failed LYC301 at the absent integer_digits helper.

Job3773 completed exit0: fresh Debug/Release builds, two execution cases in all four runtime layouts per configuration, Python syntax and git diff --check. Shared runner executes each successful case at its existing C optimization settings. This is focused private-algorithm evidence, not interpolation/public to_string/capture cleanup/cumulative verification. No review, student, human acceptance or commit occurred.

Lowering inspection: ordinary owned array reads already register temporaries. IrFunctionLowerer Add owns results only for explicitly listed operations; any new array-producing operation must participate or use existing owning calls. Canonical calls carry function identities. Prefer library algorithms and semantic binding over emitter-side name lookup or a parallel C formatting implementation. All fields must still be captured before assembly; later propagation must clean earlier captures using ordinary return cleanup.

### Signed digits and byte padding

Extended the private `std.format` implementation with `signed_digits` and
`pad_field`. Signed minimum magnitude uses `(-(value + 1)) as u64 + 1`, avoiding
signed overflow without unsafe arithmetic. Padding takes a const-reference input,
allocates independent output once, counts bytes, and inserts numeric zero padding
after a leading sign. Explicit element borrows avoid full-array indexing copies.
The caller remains responsible for admitted options and text/numeric defaults.

Extended the independent digit grader to five execution cases: signed endpoints,
negative hexadecimal, binary byte preservation, left/right minimum widths, empty
text, and sign-aware zeros, alongside unsigned endpoints/radices. The temporary
installed-library forwarding adapter contains no formatting algorithm. Baselines
3778 and 3783 rejected the missing helper declarations; all cases were blocked by
library admission, not independent runtime defects. Campaign 3780 passed three
cases and campaign 3785 passed all five, each Debug/Release across all four runtime
layouts, followed by Python syntax and whitespace checks (terminal exit 0).
Build logs: `/tmp/ch22-signed-{Debug,Release}-build.log` and
`/tmp/ch22-padding-{Debug,Release}-build.log`. No cumulative or interpolation
execution claim: canonical binding, capture-before-assembly, bool conversion,
`to_string`, cleanup/propagation integration, reviews and student trial remain.

Typed private entry points `format_signed`, `format_unsigned`, `format_bytes`,
and `format_bool` now share the same digit/padding implementation. `pad_number`
preserves minus and inserts a requested plus/space for nonnegative values before
padding. Campaign 3798 freshly built Debug/Release and passed all six direct
library cases in all four layouts, then Python syntax and whitespace checks
(terminal exit 0). Build logs are `/tmp/ch22-typed-{Debug,Release}-build.log`.
These are direct library tests, not interpolation or `to_string` execution.

Compiler integration inspection found `SemanticFact` declarations in
`Common/SemanticModel.cs`, not the remembered `Common/SemanticFact.cs` path.
Its existing Symbol relationship maintains reverse uses and can bind a formatter
on an interpolation-field fact while the child expression keeps its own symbol.
This is the selected integration direction, not yet implemented. Builtin setup
is currently Check.cs around 513–534; field metadata publication around 9558.

### Canonical formatter binding and assembly helper

Interpolation field facts now retain the selected private `std.format` function
through their existing tracked Symbol relationship. Selection follows validated
options and the Chapter-22 float rejection; expression-child facts retain their
own identities. Lookup follows analysis -> package -> nullable scope -> member,
then CheckSignature resolves the actual declaration. Missing formatter produces
LYC306, not an emitter name search. Two build failures corrected an incorrectly
called package LookupMember and an unchecked nullable scope; neither ran graders.
Job 3828 freshly built Debug/Release and passed all 29 semantic cases in each,
then whitespace. This is semantic binding evidence, not runtime interpolation.

Private `join_fields(parts: [[u8]])` owns completed pieces, counts bytes through
read-only element borrows, resizes one independent result, and copies bytes in a
second borrowing pass. It avoids repeated prefix concatenation and nested-array
snapshot copies. A new isolated-library forwarding case checks empty pieces,
empty output, and embedded 00/FF bytes. The missing-declaration baseline failed
as intended. Job 3841 freshly built Debug/Release and passed all seven library
cases in all four runtime layouts, then Python syntax and whitespace. Build logs:
`/tmp/ch22-join-Debug-build.log`, `/tmp/ch22-join-Release-build.log`.

Remaining: bind the assembly declaration on the enclosing interpolation fact;
lower and retain every field expression before generating conversion calls and
assembly; implement shared to_string dispatch; prove capture/snapshot/? cleanup
with execution graders. No cumulative campaign, review, student trial or human
acceptance is established by this slice.

## Interpolation lowering: capture, convert, assemble

The enclosing interpolation now binds the admitted private `std.format.join_fields`
function through its ordinary SemanticFact symbol relationship. Each field already
binds its typed formatter. No emitter name lookup or formatting opcode was added.
Lowering evaluates all expression children once in source order before creating any
formatting calls. Array reads therefore keep ordinary owned snapshots. Byte
snapshots transfer into anonymous owning locals that supply addresses for the
formatter's const-ref parameter. Scalars widen to the selected signed/unsigned
64-bit helper (bool stays bool). Checked options become ordinary typed arguments.
Literal segments reuse the lexer's decoded-byte payload. Formatted pieces transfer
into an owned array of byte arrays, which transfers into join_fields. Normal owner
cleanup still tracks emptied moved holders, including on a later field's `?` exit.

Implementation corrections: retained helper-name recollections were inaccurate;
actual lowering uses Add with explicit IrResult, Transfer/Move, and a work-stack
Expression callback. Two exact-anchor preflights refused unapplied drafts. The first
shell lacked fail-fast and built unchanged code after a failed edit; that build was
not interpolation evidence. The successful edit initially failed compilation on
child traversal, scalar promotion, and integer-literal overloads. A script-created
literal NUL was replaced with the textual C# escape. After those corrections, all
seven executions failed IR validation because transfer operands were inserted after
their consumers. Creating Moves before NewArray/Call corrected execution order.
No failed campaign was treated as an intended rejection or weakened expectation.

Job3892: fresh Debug default-layout execution 7/7. Job3893: fresh Debug and Release
builds, semantic boundary 29/29 each, interpolation execution 7/7 in each of default,
SoA, runtime-debug, and combined layouts; final whitespace check passed. Build logs:
/tmp/ch22-interpolation-Debug-build.log and /tmp/ch22-interpolation-Release-build.log.
The propagation case proves the selected error returns without assembled output;
it is not a direct leak measurement. Ownership/cleanup reuse and IR validation are
separate structural evidence. No cumulative suite, to_string, reviews, student
reconstruction, human acceptance, or chapter completion is claimed.

### Default conversion through the shared typed library

`to_string` now has a canonical builtin identity, one value argument, and a byte-array result. Admission checks exact byte-array/bool/integer types; float formatting remains a deliberate Chapter 22 capability rejection. Reading through an alias is a value read; explicit `ref`/`const ref` acquisition is rejected. A bool-array negative guards against confusing leaf scalar kind with the complete type.

The call fact retains the builtin identity for lifetime handling. Its separate weak `Formatter` relationship points to the selected actual `std.format` function. `AddFormatterUse`/`RemoveFormatterUse` maintain both ends, refuse invalid admission before mutation, and formatter destruction invalidates the selected facts. Fact destruction removes both symbol relationships before analysis detachment. This avoids emission-time name lookup and avoids making an ordinary function call pretend to have source-supplied default arguments. A dedicated relationship lifecycle observer remains to be added; successful output is not structural destruction proof.

`FormatCaptured` in lowering is extracted from the verified interpolation conversion block. Both frontends call it: interpolation after capturing all fields, `to_string` after evaluating its sole argument. It borrows an owned byte snapshot through a local holder, widens scalar values to the typed helper input, and supplies checked or default options. Digit generation, sign/padding, and assembly policy remain ordinary Lyric library code. No new IR operation or C formatting algorithm was added.

Baseline Job3901: the new default-conversion execution case failed only at unknown `to_string`, while seven interpolation cases passed. Several subsequent exact-anchor preflights failed; one saved only the Formatter field, and another saved the builtin declaration/enum before stopping. These partial writes were completed explicitly, not treated as tested support. An initial checker build failed because the draft used reconstructed constructor/enum names; fresh reads established the actual SymbolKind/constructor/scope contracts. The helper extraction first failed on a stale local variable name without writing. No test expectation was weakened. Lesson: narrow complete source reads and exact live contracts prevent repeated draft/API mistakes.

Job3923 built the relationship change. Job3933: fresh Debug checker and existing semantics 29/29. Job3939: fresh Debug lowering and execution 8/8, including signed endpoints, bool and independent binary byte conversion. Final focused Job3941 exited 0: fresh Debug and Release builds, expanded semantics 34/34 each, execution 8/8 in each default/SoA/runtime-debug/both layout for both builds, Python syntax and git whitespace checks. Build logs: /tmp/ch22-to-string-Debug-build.log and /tmp/ch22-to-string-Release-build.log. This is not cumulative coverage, direct allocation-leak measurement, reviewer/student evidence, or human acceptance.

Next: targeted formatter relationship lifecycle/invalid-admission observation; missing-library/signature and builtin arity checks; broader formatting edges and real formatted-file output; public grader README/teaching updates; retained campaigns and normal one-time reviews/student stages when ready. Float conversion remains Chapter 23 work, not a stubbed success.

### Selected-formatter lifecycle observer

Added `graders/ch22/formatter_model.py`, using the existing source-observer harness pattern: a compiled observer performs model operations and emits facts; Python owns exact expected observations. Invocation: `python3 graders/ch22/formatter_model.py DOTNET CANDIDATE_ROOT Debug` (or `Release`). Six observations check reciprocal attachment, unchanged endpoints after cross-analysis and duplicate refusal, explicit detach without destruction, fact destruction detaching its formatter, and formatter destruction invalidating its selected fact and syntax link.

Job 3971 completed both configurations, 6/6 each, zero build warnings/errors, followed by Python syntax and whitespace checks. Production source was unchanged in this slice. This is relationship evidence, not a new formatting execution or cumulative pass.

Setup failures preceded that result: generator anchors incorrectly assumed source/expectation names and output protocol; a missing separator caused Python syntax failure; the invocation omitted the required SDK positional argument; observer namespace and required nullable symbol arguments were corrected. The first executable observer created syntax after analysis, retiring the analysis and aborting. Moving syntax construction before analysis fixed the actual setup cause. The harness now reports stderr on failed execution rather than hiding it behind CalledProcessError. No crash counted as a passing rejection. Lesson: inspect the complete harness contract before adapting it; syntax mutation invalidates semantic state even in small observers.

## Expanded conversion and real-file coverage

Added explicit const-reference acquisition rejection, zero/two-argument to_string rejections (LYC303), and a runtime case checking all eight integer widths through both interpolation and to_string. The first semantic run printed 37/37 but executed only 35 cases: an unchecked replacement did not add the new ARITY dictionary to the loop. Corrected the loop and code-specific diagnostic check, and derived totals from the executed case list. Job3988 preflight failed without saving; Job3989 genuinely passed 37/37 in both Debug and Release, including both named arity cases. Lesson: totals must correspond to executed cases; fixture presence is not execution evidence.

Job3979 passed the nine execution cases in default Debug/Release layouts. Job3993 passed the remaining three layouts per configuration, completing the eight-combination focused matrix, plus Python syntax and whitespace checks. No production code changed in this slice.

New retained formatted_file.py copies only the candidate installation to temporary storage, compiles from an unrelated cwd, confirms compilation did not execute the client, then runs it explicitly. The Lyric client eagerly formats binary bytes (including NUL/FF), bool, padded signed integer and hexadecimal, calls public File.write_all, checks progress/status, and closes. Python checks exact file/stdout bytes, empty stderr and zero exit. Job3992 Debug and Job3993 Release passed all four layouts each. This checks integration and packaging, not fresh partial-write/error-policy coverage or human acceptance.

Updated grader README with actual counts, model/conversion/file commands and evidence limits. to-string-float is explicitly Chapter-22-only alongside the other deferred-float capability rejections; Chapter23 must replace those with real success checks. Formatter lookup currently resolves signatures but inspection found no explicit expected-shape validation. Next investigate missing/malformed installed helper diagnostics in disposable candidate copies; no claim that this boundary has been tested yet. Full cumulative checks, construction teaching, reviews and student remain outstanding.

### Installed formatting-helper signature boundary

- Added `graders/ch22/library_boundary.py`, which mutates only disposable copies of built candidate installations. Missing and incompatible declarations for all five compiler-selected helpers require exact located LYC306, exit 1 and empty stdout. Incompatible declarations are valid zero-argument byte-returning functions.
- Baseline after harness corrections: missing signed formatter rejected correctly, but incompatible signed formatter was admitted. Existence plus `CheckSignature` did not enforce the compiler-generated call contract.
- Added local `CheckFormattingSignature` in `Semantics/Check.cs`: resolve ordinary signature, then compare canonical return/parameter types, count, reference mode/read-only permission, and reject foreign functions. Interpolation field helpers, join helper and `to_string` all pass through it. Existing missing-helper messages remain unchanged; incompatible helpers get a specific LYC306 before lowering. No new IR operation, relationship or formatting algorithm.
- Setup failures were not implementation evidence: initial harness assumed text streams and a different diagnostic format. Repeated edit preflights refused guessed method names/parameter names/anchors before source writes. Once applied, the first build rejected unsupported direct SemanticType construction and a wrong local name; corrected to analysis-owned scalar types and actual formatterName. Do not rerun the temporary applied edit script.
- Job4025: fresh Debug build and all ten boundary cases, terminal exit 0. Job4026: fresh Release build and ten boundary cases; both configurations' 37 semantic cases and nine default-layout execution cases, Python syntax and whitespace, terminal exit 0. Runtime runner checks C O0/O2. Earlier full layout matrix remains historical evidence; this semantic-only repair did not rerun every layout or cumulative suite.
- Lesson: compiler-generated library calls require an explicitly checked signature contract, not just canonical name lookup. Boundary fixtures detect missing/wrong-arity helpers; they do not establish correctness of arbitrary replacement helper bodies or exhaustive signature-defect coverage.

## Construction teaching and diagram draft

Added the Chapter 22 construction draft and the single formatter-selection dependency figure (`book/figures/ch22-formatter.dot`, SVG, and relationship companion). The diagram draws the dependency once; reciprocal formatter-use bookkeeping is explained in prose. Inspected the PNG rendering: labels legible, no overlaps. Actual book-size rendering remains unverified. Added a disposable formatted-file walkthrough, explicitly marked pending verbatim execution. An initial exact-anchor refusal wrote nothing; the corrected draft is saved. No human acceptance implied.

Retained Chapters 1–15 campaign is running separately with compiler/library/grader inputs frozen. These documentation edits do not certify its outcome or the remaining cumulative checks. The chapter's exercises, book integration, print verification, mutation controls, one-time reviews, and isolated student remain unfinished.

### Retained mutation repair and practical walkthrough

Job4064 (`make test`) exited2 at Chapter9 ownership IR, 91/92. Redirected receipt:
/tmp/ch22-retained-01-15.log. Later cumulative stages did not run. The sensitivity
control class-method-identities selected the first two functions named read.
Promoted std.io adds File.read, so the mutation could leave fixture calls unchanged.
A temporary --inspect-ir probe confirmed three read methods; the initial probe used
invalid --emit-ir and produced no IR evidence.

Changed only the mutation selector to the two read identities actually called by
fixture use, redirecting one call as before and asserting exactly one changed call.
Valid-program expectations and compiler behavior are unchanged. Job4089 passed92/92
ownership cases in Debug and Release, Python syntax and whitespace. Lesson: mutation
controls must prove the intended defect was injected; name-only selection is brittle.

Job4094 executed the final Chapter22 walkthrough shell block verbatim using Release:
report written; exact binary report verified; exit0, with normal trap cleanup.
This is agent walkthrough evidence, not Bill acceptance. Documentation update first
failed preflight with no writes; corrected using the actual final status paragraph.
The figure/inventory exist, but final book print-size inspection remains pending.

### Retained canonical-type observer adaptation

Job 4097 ended with exit 2: Chapter 10 canonical inspection rejected the newly
admitted native-pointer types from promoted std.io. The observer also maintained
a Status/StatusCode-only exception for non-class nominal declarations. Adapted
`graders/ch10/canonical.py` to validate canonical pointer element identities and
reachability, and distinguish class IDs through emitted Destruction owners rather
than library names. Compiler source and valid program expectations unchanged.
Existing 21 defect controls preserved; added dangling-pointee, duplicate-pointer,
and illegal-pointer-component controls. Job 4132: Debug and Release each 5/5
canonical cases, 24/24 malformed documents rejected; Python syntax and whitespace
passed. Earlier attempts failed preflight or observer setup (wrong local name,
missing synthetic destructor, stale loop variable, duplicate/unreferenced fixture
ID); none counted as candidate evidence. Pointer display spelling is not validated
as ptr<T>: current inspector emits unit, while kind/element carry identity.

Added Chapter 22 exercise commands and corrected book index Chapter 21 status.
First documentation replacement failed before writes; its trailing successful
whitespace command masked the shell status, corrected with fail-fast sequencing.
New manuscript command block and links still require execution/render checks.
No Chapter 22 review, reconstruction, or human acceptance claimed.

## Construction-contract and print audit

During cumulative job 4134, compiler/library/grader executable inputs stayed
frozen. Expanded Chapter 22 teaching with exact private formatter signatures,
argument defaults, canonical signature validation, installed std.io source/native
paths, Content packaging, and BuildExecutable adapter ordering/error boundary.
Updated the specification's stale implementation-status paragraph: focused
byte/bool/integer formatting and I/O promotion work; float formatting remains
rejected, and cumulative/review/student/human completion remain separate.
Aligned the Chapter 10 grader guide with the verified canonical observer repair:
node class IDs derive from Destruction owners, nominal records include values and
opaque declarations, pointers use canonical pointee links, and selfcheck rejects
24 defects. No further grading logic changed in this documentation slice.

Supported make book renders completed (jobs 4139, 4145, 4152, 4170).
Latest output /tmp/lyric-ch22-print.rfcsdv: 289 interior pages, 126 reading-PDF
links preserved. Inspected actual pixels: helper-contract page 285 readable;
final opening page 281 and walkthrough pages 288–289 readable. Initial horizontal
edge label crossed the relationship; external label then overlapped the node.
Vertical layout corrected both. Initial generic heading search mistakenly
selected Chapter 21's walkthrough; corrected using the actual Chapter 22 title.
No Chapter 22 visual claim relies on that wrong page. Source/generator retained.

Print inspection exposed a shell command without an explicit continuation and a
mid-field f-string wrap. Added the continuation and shortened walkthrough locals
without changing output. Job 4170 reran the final shell block verbatim before
rendering: report written, exact binary report verified, exit success/cleanup.
This remains an agent walkthrough, not human acceptance. Several exact-anchor
preflights failed; one DOT edit saved before a manuscript-anchor failure, then
regeneration completed explicitly. Final whitespace check passed (job 4178).

Cumulative job 4134 remains live at this note; no cumulative pass claimed.
Next collect its terminal result, investigate actual failures, execute the new
focused exercise block verbatim once no competing builds remain, and complete
normal one-time review/student workflow. No Chapter 22 reviewer/student has run.

### Output sensitivity: sign-aware zero padding

With cumulative job 4134 still running, copied the installed Release tree to a disposable directory (path receipt `/tmp/ch22-padding-mutation-path.txt`) and changed only the copied `stdlib/format.ly`: zero-padding fill byte 48 became 49. No canonical compiler, library, or grader input changed. Job 4188 ran the existing nine-case formatting grader against that copy: grader exit 1, eight cases passed, and `integer-presentations` failed with normal program exit 0, stdout `-11142|ff|FF|377|11111111`, and empty stderr. Thus the exact-output oracle detects a plausible padding defect rather than merely a compile failure/crash. Full receipt `/tmp/ch22-padding-mutation.log`. This is one focused mutation control, not exhaustive formatter correctness or ownership/leak evidence.

### Cumulative wrapper path correction pending

While job 4134 continued its frozen retained campaign, inspection found that its
final Chapter 22 PEG command names nonexistent `tools/grammar/test.mjs` rather
than the published `tools/peg/test.mjs`. The live script was left unchanged.
Completed retained sections remain evidence, but this wrapper cannot establish
whole-campaign success. After its terminal receipt, run the documented Chapter
22 PEG command separately and retain both results. This is a campaign setup
error, not a compiler rejection or a failed grammar assertion.

Fresh inspection then found the same incorrect path in the published Chapter 22
exercise itself; the earlier attribution to only the private wrapper was wrong.
Corrected that manuscript command to `tools/peg/test.mjs`. The live script remains
unchanged; terminal evidence and the corrected separate PEG run are still pending.

## Retained campaign terminal receipt and published-exercise follow-up

Job 4134 terminated with exit 1. `/tmp/ch22-cumulative-current.log` contains COMPLETE markers for retained-01-15, chapter20-native-io, retained-16-19-and-peg, and chapter21-floats. The final chapter22-peg command never ran its assertions: Node reported MODULE_NOT_FOUND for the nonexistent tools/grammar/test.mjs. Job 4229 verified all four completion markers and that exact setup failure. This is successful retained-section evidence, not a successful whole-wrapper receipt.

The manuscript command was corrected to tools/peg/test.mjs. Job 4227 extracted its first two shell blocks exactly to /tmp/ch22-published-block-{0,1}.sh and checked readback equality. Job 4230 now runs corrected PEG first and the focused exercise block second, sequentially, with explicit DOTNET, DOTNET_ROOT, SDKROOT and CANDIDATE_ROOT; log /tmp/ch22-published-exercises.log. Its result is pending. Compiler/library/grader inputs remain unchanged during that run. Reviews, student reconstruction, human acceptance and chapter commit remain pending.

Author read-only self-check: the construction text explains helper signatures, signed-minimum magnitude, byte padding, capture-before-conversion, transfer-before-consumer and formatter backlinks. Existing print/println remain unit-returning single-byte-array builtins; no new variadic or streaming contract was inferred from future-facing specification text. This is not the independent code/text review.

Published exercise attempt 1 (job 4230) ended exit 2: corrected PEG passed, then Debug build and stdlib_io/syntax/semantics/library_boundary/formatted_file completed before Python could not open nonexistent integer_core.py. The real public grader is integer_digits.py, confirmed against the directory and grader README. Corrected the manuscript loop, not the candidate or expectations. Preserved the first log at /tmp/ch22-published-exercises-attempt1.log. Lesson: exact published-command execution detects setup defects that individual grader passes and prose inspection miss.

### Corrected published exercises complete

Job 4236 completed with exit 0. `/tmp/ch22-published-exercises-attempt2.log`
records both `COMPLETE published-ch22-peg` and
`COMPLETE published-ch22-focused`. The exact revised manuscript blocks passed
PEG and Debug/Release builds, installed-I/O relocation, syntax, 37 semantic
cases, ten malformed-library boundary cases, formatted-file checks in four
layouts, integer_digits and formatting execution in four layouts (both C
optimization levels), and six formatter relationship observations per build.
This repairs the invocation defects recorded above; it does not erase either
failed wrapper receipt. Retained section successes remain separately recorded.
No independent student reconstruction or human acceptance is claimed.

### Single code review and author verification

`ch22-code-review-a` submitted the single consolidated code review. Initial
primary-skill launch was refused before creation; loading the reviewer skill in
the parent succeeded, then the actual child was admitted with explicit review
rules. No additional reviewer or re-review was requested.

Its required finding was valid: the promotion paragraph named nonexistent
`files_native.c`, `write_native.c`, `directories_native.c`. Corrected these to
actual `stdlib/native/files.c`, `write.c`, `directories.c`; source was unchanged.

The report's broad no-code-blocker conclusion is a reviewer judgment, not new
execution evidence. Author verification found inaccurate details in the report:
lowering uses `FormatCaptured`/`Transfer`, not its cited
`Capture`/`TransferOwnership`/`RegisterOwnedResult`; formatter-symbol destruction
destroys dependent facts rather than merely detaching them; signature-boundary
coverage is missing plus incompatible signature for each of five helpers, not
ten distinct contract mutations. Its broader signature-mutation inventory must
not be claimed as tested. Actual source, public grader code and terminal receipts
remain authoritative evidence. Optional readability/test-expansion suggestions
were not made new requirements. No implementation changes resulted from review.

### Single text review complete

`ch22-text-review-a` submitted one consolidated inspection-only review and was
shut down. It read the full chapter, voice guide, relevant specification,
formatter source/relationships/lowering, public graders and verification record.
It requested no required corrections. It correctly distinguished the ten
missing/wrong-arity helper tests from broader signature validation, and automated
walkthrough evidence from human acceptance. No new builds or executions were
claimed by the reviewer. Independent Chapter22 student reconstruction remains
pending; neither review is that reconstruction. Both one-time review allowances
are now used, with no re-review requested.

## Student clarification 19: immutable traversal and helper contracts

The fresh student passed Debug syntax (25) and semantics (37), then asked how
to borrow nested-array elements from immutable `join_fields` input. The chapter
said to borrow but omitted the construction syntax. Clarified existing indexed
local `const ref` acquisition; `for ref` remains writable, no new loop syntax,
checker weakening, or whole-array copy. Added the three private helper signatures
that the visible library-core adapter already requires. This is teaching repair,
not a candidate patch or changed expectation. Original 410-file input manifest
remains unchanged; amendment 01 contains a separately hashed revised chapter.
Student owns implementation and checks; no runtime pass claimed at this point.
Lesson: naming borrowing as a requirement is insufficient when the obvious loop
form grants different permission; teach the actual existing acquisition form.

### Student Node setup assistance (questions 20–22)

The confined Chapter 22 student reported `node: command not found`; no PEG pass was inferred from that setup failure. Used the trial plan's parent-run route with existing Node 24.20.0, without widening child access or downloading tools. Student supplied a frozen Release compiler/output and public harness snapshot (163 hashed files), then separately staged the two Chapter 20 fixtures. No reference compiler or target implementation was substituted.

Parent job 4600 exited zero: Chapter 17 PEG 20/20, Chapter 18 15/15, Chapter 22 25/25; all 163 files matched before and after. Job 4607 exited zero: Chapter 20 syntax 17/17 and const_ref_syntax 10/10; all 165 files matched before and after. Receipts are retained in Cadence's agent directory as ch22-student-peg-parent.log and ch22-student-peg-additional-parent.log. Parent initially misstated the const-reference filename with hyphens; student corrected it to the actual underscore spelling before execution. Chapter 21 has no additional published PEG command.

Lesson: offline JavaScript packages alone do not make a confined PEG setup executable; a runnable Node route must also be supplied. These are setup-assisted student-candidate PEG results, not final reconstruction acceptance. At recording, the student's retained compiler campaign was still live; its reported Chapter 22 compiler passes await final receipt audit.

### Student question 23: qualified client calls and adapter inspection

The student reported retained job 4626 stopped in Debug Chapter 20 POSIX write with LYC201, “Expected a quoted module path,” at byte 7. It identified its invalid example import as a candidate defect and asked whether public adapter qualification would double-prefix corrected std.io calls. Parent inspected the frozen public posix_write.py: its actual replacement is `match write_once(` to `match std.io.write_once(`, so already-qualified calls are unchanged. posix_files.py qualifies its own fixed fixture, not the candidate example. The broader replacement quoted in the question was not the actual write adapter. No grader or expectation amendment was justified. Parent clarified qualified client calls and returned implementation ownership to the student, requesting affected retained reruns and preservation of the failed receipt. Lesson: inspect exact replacement anchors and fixture provenance before classifying an adapter defect. Main make reportedly completed both configurations; parent receipt audit remains pending. Cancellation of a redundant second make wrapper is not evidence that the completed first campaign failed.

### Student completion and parent receipt audit

The same confined student submitted FINAL-RESULT.md and was shut down after passing; no replacement student, post-success rerun, candidate merge, or reference-source handoff occurred. Parent independently recomputed all 410 original public-input hashes, 81 final candidate source hashes, and 106 receipt hashes: all matched. The candidate graders link to the frozen public bundle. The separately issued prose amendment and parent-run PEG remain explicit assistance.

Audited focused receipts show both configurations, 25 syntax and 37 semantic cases per configuration, ten malformed-library cases, six lifecycle observations, seven library-core and nine formatting execution cases in all four layouts (the execution harness also checks both C optimization levels), and packaging/formatted-file checks. Retained make completed Chapters 1–15 in both configurations; only the redundant next outer-loop make was cancelled. Retained Chapters 16–19 and Chapter 21 completed with explicit section markers. Chapter 20 block 0 coverage spans its original native checks, corrected POSIX-client rerun, and final resumed Debug/full Release run. Inspected the resume script: omitted Debug commands are identified by already-passing receipts, not silently dropped. Final adapter filename corrections preserved contents and were followed by both-configuration packaging reruns and affected retained checks. No claim that all wrapper logs exited cleanly: failed client-import and temporary-directory attempts remain preserved.

Question 24 concerned sandbox mktemp selecting an unwritable host temporary directory. Parent authorized only `mktemp -d "$W/tmp/ch22-spin.XXXXXX"`, preserving the walkthrough program, compiler invocation, execution, exact binary assertion, and cleanup. The authorized walkthrough passed and removed its disposable directory. This is setup-assisted agent use, not Bill's human walkthrough acceptance.

Final student Release DLL SHA256 recorded in its report: 0ba2529f4d055c81e0d7fac9a040881217be7aef4013abbb5d9b3c741a3dccd525d. Candidate/report/receipts remain in the stopped child's workspace. Parent audits read these artifacts; they did not edit candidate code or rerun the passing candidate. Two parent audit reads initially guessed nonexistent report/index filenames and stopped before their checks; subsequent reads used actual artifacts. Those setup failures are not verification passes.

Result: clarification- and setup-assisted reconstruction passed the applicable published checks. Human acceptance, scoped commit permission, and any promotion remain separate. Chapter 23 planning notes do not start its implementation or expand this trial.

Post-submission binary identity correction: the student's FINAL-RESULT.md/input-identities-final.txt report `0ba2529f…` for Release Lyric.dll, but parent fresh hashing found `b6ea57f60309db03c56bc2697b0335899e6b1de30377379c8883cc2eb64541ed`. The latter exactly matches receipts/peg-frozen-sha256.txt for the independently preserved compiler used in parent PEG checks. Treat the submitted final binary identity as a reporting error; do not cite it as verified. Source and receipt manifest checks still matched. The separately issued Chapter 22 prose amendment was freshly verified at SHA256 `0c97a0e78572202c72aa3dae0f49de0825350ed541f592e9e08d28daf948b6a2`. Initial guessed amendment path failed before rendering; the subsequent actual amendments path verified and launched rendering. Lesson: audit final identity claims against bytes and retained manifests, not merely another report containing the same claim.

### Final teaching and print closeout

After the stopped student's assisted success, parent re-rendered the amended chapter and visually inspected the borrowing/helper-contract page and exercise/walkthrough pages. The final render (job 4696, exit 0) has 290 interior pages and 126 preserved reading-PDF links, retained under /tmp/lyric-ch22-final-print.8qxssd. Page 285's const-reference explanation and helper signatures fit. Visual inspection found command wrapping; split the compiler path into output-directory plus DLL assignments and added explicit shell continuations to long test-list/layout commands. Corrected stale 'six inherited PEG suites' wording to the four fixture sets actually listed by Chapter 20. Final shell blocks pass sh -n; the path split resolves the existing Debug/Release DLLs. Final page 288 was inspected from the regenerated PDF; the unchanged walkthrough program, binary assertion, and cleanup fit on page 289. These post-trial edits change presentation/count wording, not implementation or grader requirements; no passing student rerun was requested.

Several parent exact-anchor preflights failed before writing because remembered names, indentation, and Markdown structure were wrong. Actual raw-line inspection resolved them; no concurrent edit was established. Failed batches did not render or verify edits. Final status updates in book/README.md and lyric-language-spec.md distinguish completed automated/reference/review/assisted-reconstruction work from pending human acceptance and scoped commit. Whitespace check passed; Git index is empty. No commit, push, installation, restart, or promotion occurred. Chapter 23 planning notes were added at Bill's request; the website/codebook direction is separate infrastructure, not a Chapter 23 gate or implementation start.

### Human acceptance and completion commit

Bill approved Chapter 22 together with the walkthrough and explicitly authorized a scoped local commit; Bill will push. This supersedes the pending human-acceptance and commit-permission status above. The commit retains the reference implementation, not the student candidate. No student rerun or additional test campaign was performed for this acceptance/status update. Chapter 23 planning, unrelated roadmap edits, and scratch files remain outside the Chapter 22 commit.
