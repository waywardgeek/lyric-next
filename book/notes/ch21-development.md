# Chapter 21 development: floating-point execution

## Authority and starting point

Bill accepted Chapter 20 after reading and using its walkthrough, authorized its scoped local commit, and authorized autonomous development of the next floating-point chapter while following along by phone. Accepted prerequisite: `d317d527638911d2c7559dce0e87ea50d355d597`. No push, installation, restart, download, or paid-route authorization is implied. Preserve unrelated roadmap edits and editor swap files.

## Contract first

The current root specification, especially Section 14 (Floating Point Semantics), governs the increment. It specifies binary32/binary64, `float` as f64, IEEE exceptional arithmetic/comparisons and gradual underflow, f32-to-f64 widening, explicit integer/float conversions, safe truncating float-to-integer checks, and truthiness with both zeros false and NaN true. Exponent spelling, hex floats, explicit fma, a portable rounding-environment API, and reproducible cross-backend contraction are not current requirements. Initial C contraction may follow the backend defaults; fast-math is not the default. Unsafe float-to-integer casts may omit checks, but that is permission rather than a requirement to emit undefined C behavior.

A stale checkpoint gave incorrect line numbers and stronger rounding/conversion claims. Fresh reading corrected those before implementation: detailed rounding-mode policy remains open. Lesson: implement the current specification, not recalled summaries.

## Initial independent baseline

`graders/ch21/floats.py` uses the existing public Chapter 5 execution harness, generated C at O0/O2, exact stdout and exit status. Four initial cases exercise f32 and f64 arithmetic through function parameters, the float alias/widening, and signed-zero/infinity/NaN comparisons. Exact binary fractions avoid reliance on float formatting or fuzzy comparison. These are retained behavioral checks, not chapter-only milestones.

Job 2456 against the existing Debug compiler exited 1: 0/4 execution cases passed. Three cases were rejected with LYC312 (integer-only arithmetic); the alias case was rejected with LYC301 (unknown float type). No native execution occurred. Source inspection also found an explicit floating-type IR-lowering rejection. Existing C scalar type spelling and semantic float-width helpers are scaffold, not execution evidence.

Next: implement literals and ordinary float arithmetic/comparisons through the canonical semantic/IR/emission pipeline, then expand independent coverage for casts, truthiness, subnormals, exceptional values and aggregates. In particular, safe integer bounds must not compare against a maximum integer rounded upward to a float.

## First literal and comparison increment

Added `float` as a name for the existing canonical f64 type, not a distinct type.
Added an explicit value-like floating payload to IrLiteral, plus an int constructor
that delegates to BigInteger: without that overload, existing integer constructor
calls became ambiguous after adding double. Debug build exposed this immediately.

Float literals now parse invariantly at their selected width (direct binary32 parse
for f32 avoids an intermediate binary64 rounding), reject nonfinite overflow with
LYC307, and publish their parsed value in SemanticFact. Lowering uses the same
constant IR path; validation requires a floating payload. C emission uses scientific
round-trip text and an f suffix for binary32. IR inspection records invariant text.
The blanket lowering rejection was removed; arithmetic, casts, and aggregate
admission still need their own complete implementation. Float comparisons require
two float operands and emit ordinary C comparisons rather than integer casts.

Verification: Job2520 compiled the model-only extension Debug with zero warnings
and errors. Job2563 compiled the literal pipeline similarly. Job2583 compiled the
comparison increment with zero warnings/errors. Whitespace passed at the earlier
build checkpoints, not yet rerun after all subsequent comparison/fixture edits.

The original grader had two setup defects masked by earlier semantic failures:
print(integer) is not the output API, and the ch05 runner expects byte strings for
expected stdout. Jobs2583/2585 exposed those; all five markers were corrected to
println(byte-string literal), and expectations to Python bytes without changing
numerical assertions. Job2586 then passed literal-width-and-comparison at the
runner's C O0/O2 settings; four arithmetic cases still fail with intended existing
LYC312 admission diagnostics. Overall suite exit1, 1/5: not chapter completion.
The passing case checks float-returning functions, f32 16777217 rounding to
16777216, f64 retaining the distinction, a positive f32 subnormal, and comparison.
No Release, full runtime-layout matrix, or retained-suite claim for this increment.

Several multi-file edit preflights stopped without writes on mismatched anchors;
subsequent small edits were explicitly tracked. One combined comparison edit saved
the checker but not validator/emitter; those were completed before building.
Lesson: inspect actual APIs and use small verified anchors rather than reconstructed
signatures. A passing build alone is not numeric execution evidence; a grader's
comparison contract also needs execution before its results can be trusted.

## Arithmetic implementation milestone

- Reused canonical `ArithmeticType`/`CanWiden` float promotion. Checker and IR validator now admit ordinary `+`, `-`, `*`, `/`, and unary `-` for floats; wrapping, remainder, bitwise and shifts remain integer-only. Named-variable compound assignments use the same promotion/store-back checks. Added float literal width hints for composed expressions.
- C emission uses direct floating operators before integer helper selection. This preserves IEEE division by zero, signed zero and NaN behavior instead of invoking integer traps. Existing widening emission already used C casts and needed no change.
- Public `graders/ch21/floats.py` now contains six positive cases and three exact-diagnostic refusals. Coverage includes literal rounding/subnormals, both widths, mixed-width addition, widening returns, named compound assignments, signed-zero infinity, NaN comparisons, and refusal of remainder/wrapping/mixed-variable arithmetic. Grader uses shared independent Python runner and C O0/O2, not float formatting.
- Debug Job2627 passed all nine checks after a warning-free build. Job2618 earlier passed six positives and whitespace. Job2628 is the broader Debug/Release float plus retained Chapter5 campaign; terminal result is recorded separately when available.
- Construction failures: several exact-anchor checks stopped before writes; one script saved unary checking before stopping, then later edits completed validation/emission before testing. Job2616 saved compound checking but failed fixture insertion; shell fail-fast was placed too late, so its successful old five-case run was compatibility only. Corrected fixture insertion with fail-fast first, then obtained actual new-case evidence in Job2618. No failed edit was counted as implementation verification.
- Remaining scope includes explicit casts with safe float-to-integer guards, contextual literal rules, truthiness and aggregate admission, broader IEEE/boundary checks, teaching, reviews and independent reconstruction. Arithmetic evidence is not full Chapter21 conformance.

Job2628 completed with exit0: warning-free Release build, Debug and Release each passed all nine Chapter21 float checks and all 80 Chapter5 runner checks; Python syntax and git diff --check passed. Native execution uses the runner's O0/O2 checks in default layout. This is not all-layout or cumulative Chapters1–20 evidence. No live campaign remains at this milestone.

## Explicit numeric casts: runtime milestone

The existing Convert IR node now admits explicit numeric casts; wrapping `!as` remains integer-only. Float targets use a C conversion. Float-to-integer conversion truncates the scheduled scalar operand with `trunc`, checks an inclusive lower bound and exclusive power-of-two upper bound, and only then performs the C integer cast. The comparison rejects NaN and infinities. Guards remain enabled even in unsafe mode (permitted by Section 14.5), avoiding undefined C conversion behavior. The generated runtime includes math.h; Linux linking portability has not been executed here.

Job 2674 passed 17/17 focused Debug checks. Job 2675 built Release with zero warnings/errors and passed 17/17 float checks and 80/80 Chapter 5 checks in each of Debug and Release; Python syntax and git diff --check passed. Native cases use the shared runner's C O0/O2 settings. New success coverage includes negative fractional unsigned zero, signed lower-bound truncation, integer-to-f32 rounding, narrowing and i64 minimum. Exact runtime LYR005 checks cover small integer limits, i64/u64 upper powers of two, NaN and infinity. This is not cumulative language coverage.

Two failed grader invocations (2670, 2671) mistakenly supplied general conversion diagnostics through the legacy arithmetic-overflows tuple. Both stopped in the runner before negative assertions; successful cases ran. Corrected to the existing runtime_failures five-field interface without changing the harness. Earlier implementation edit failures included mismatched source anchors, malformed math.h insertion into a C# string (repaired), and a guessed Bits helper (replaced with SemanticTypes.IntegerWidth). Job 2664 was clean-build/old-suite compatibility only, not dedicated cast proof.

Remaining: Section 14.5 requires statically known invalid casts to diagnose at compile time; direct float literals currently still need that validation. Investigate float truthiness, aggregate/storage support and remaining spec obligations. A recalled exactly-representable integer-literal exception was incorrect: current Section 4.2.3 explicitly rejects implicit integer/float conversions even for exactly representable values. Follow current source, not that recollection. No review, student trial or Chapter 21 acceptance yet.

## Static literal cast checking

Preserved floating constants through grouping and unary minus. Safe float-to-integer casts now truncate finite known values and use the existing SemanticTypes.Represents BigInteger range predicate; nonfinite or out-of-range values produce LYC318 before lowering. This avoids rounding i64/u64 maxima to floating bounds. Unsafe casts retain the runtime guard. This slice does not yet propagate constants through floating arithmetic or conversions.

Added five intended compile-time refusals (i8 upper/lower, negative u8, exact i64/u64 upper powers of two) and successful fractional boundary casts. Job2694 Debug build and 23/23 focused checks passed, followed by whitespace. Release and retained integer regressions launched as Job2695; pending at this entry. Several exact-anchor attempts failed: Job2688 wrote nothing; Job2692 saved checker changes before failing on grader layout, with no build. Corrected actual module-level grader lists in Job2694. Lesson: inspect actual variable names and fixture structure rather than reconstructing APIs from checkpoints.

Job 2695 completed with exit 0: Release floats 23/23, retained Chapter 5 Debug and Release each 80/80, followed by Python syntax and whitespace checks. This closes the pending regression receipt above; it does not establish compound floating constant evaluation or complete Chapter 21 conformance.

### Compound floating constants and lowering boundary

Propagated floating facts through numeric casts and constant +, -, *, / expressions, with binary32 operations performed at binary32 width. Added five compile-time LYC318 cases (sum boundary, NaN, infinity, f64-to-f32 rounded boundary, integer-to-f32 rounded boundary) and successful truncation/width controls. Facts do not propagate through named locals; named-operand tests still exercise runtime guards.

Initial patch preflight found zero matching reconstructed anchors and saved nothing. Source-grounded edits then built, but Job 2707 passed only 27/29: lowering's unconditional FloatingConstant shortcut folded computed NaN/infinity into invalid C identifiers. The claim that facts were diagnostic-only was wrong until lowering was corrected. Restricting the shortcut first to a guessed SyntaxKind.Literal broke execution admission (Job 2710); actual float syntax is SyntaxKind.Float. Job 2712 rebuilt Debug and passed all 29 checks and whitespace checks after the correct restriction. Computed expressions now retain normal IR operations; only actual float literal nodes use the floating constant shortcut. Lesson: inspect every consumer of a newly broadened semantic fact, and use actual parser node contracts. Release and retained integer verification pending below; no complete chapter conformance claim.

Compound-constant verification completed: Job 2713 Release build and float suite 29/29, Job 2716 retained Chapter 5 Debug and Release each 80/80 plus Python syntax and git diff --check, all terminal exit 0. Latest Debug and Release builds report zero warnings/errors. No cumulative Chapter 1–20 or full Chapter 21 claim. Fresh specification inspection also corrects stale recalled truthiness: current conditions must be boolean; float truthiness is not authorized. Float array literal admission remains explicitly integer/bool-only in Check.cs and is the next implementation gap to exercise with construction/index/copy/default-growth checks.

## Float array admission and value semantics

Declared-array and array-literal scalar guards in `Check.cs` now admit floating types alongside integers. Other storage/borrow checks are unchanged. Added independent execution cases for f32 array return/copy/mutation, truncate/regrow zero initialization, and recursive f64 array copying. Existing aggregate lowering required no change for these cases.

Several exact-anchor preflights failed before compiler writes (the two guards use `element` and `elementType`); test insertion had already saved. Job2730 built Debug and passed 30/31: one new fixture split a condition after `&&`, producing LYC201 before execution. Corrected only fixture line layout. Job2731 terminal exit0: 31/31 Debug float checks and whitespace passed, including both new array cases. Release campaign Job2732 pending at this entry. This is focused default-layout evidence, not all-layout or cumulative aggregate verification. Enum payloads and other aggregate forms remain to audit.

Job2732 completed exit0: Release 31/31 float checks, Python syntax and whitespace checks passed. Both configurations now verify these two array cases; no cumulative suite or all-layout campaign was run for this slice.

## Enum and record floating storage

Added retained tests for f64 enum payloads, independently copied [f32] enum payloads, and record copies containing f64 and [f32]. Extended the two enum payload alternatives to admit floats. Debug Job2740 passed 33/34: records still failed LYC306. BindRecord contained an entire resolved-type graph walk whose sole purpose was rejecting floats. Removed that obsolete traversal, preserving field binding/type/reference checks; Job2746 built Debug and passed 34/34 plus whitespace.

All-layout verification initially failed in harness setup: Job2748 built Release and passed Debug default, but --soa placed in the base compiler command caused CLI rejection before execution. Added optional emission_options=() to the existing Chapter5 runner, inserted after --emit-c at its two invocation sites; default behavior and diagnostic comparisons unchanged. Chapter21 parses --soa/--debug separately. Job2754 partially saved runner edits before a later grader anchor failed (initial chat claim of no writes was corrected by readback). Job2757 failed before tests because sys import was omitted; corrected. Job2758 runs corrected Debug/Release four-layout float tests, then default-layout retained struct_values, enums, and Chapter5 tests, with final syntax/whitespace checks. Pending until terminal receipt; no all-layout pass yet claimed.

Further audit, not implemented here: RequireTupleSlice exists solely to reject floating values in tuple storage; generator support also has an integer-only scalar gate. These need separate behavioral tests. No source/grader inputs changed during Job2758.

- Aggregate campaign Job2758 completed exit 0: Debug/Release float suite 34/34 in each of four layouts; default retained struct-values 34 execution/42 rejection, enums 197 execution/168 rejection, Chapter5 80 checks in each configuration; Python syntax and whitespace passed. This is focused coverage, not a full cumulative chapter result.

## Float tuples and generator values

- Added retained tuple-copy and generator-yield cases with float scalars and independently copied float arrays. Corrected fixture mistakes before judging compiler behavior: generator syntax is `func samples() -> gen (...)`, and the fixture uses the established `while` loop rather than an assumed range expression. Two initial insertion scripts failed before writing; one had nested Python quoting, the other a nonexistent comment anchor.
- The corrected baseline Job2781 passed the original34 checks and rejected both new cases with LYC306 at their tuple type. Removed `RequireTupleSlice` and its two calls: its entire traversal existed solely to exclude floating storage while the backend was unsupported. Other tuple validation remains. Added floating scalars and float-array elements to `GeneratorValue`, preserving unrelated category restrictions. A preflight failed without saving because it assumed a local array-element name; exact source uses `type.Element!`.
- Job2784: fresh Debug build zero warnings/errors; all36 float checks passed, including independent array copying inside tuples and expanded generator yields; whitespace passed. This is default-layout evidence. Prior Job2758's eight-layout result covers the preceding34 cases, not these additions.
- Job2786 running: fresh clean Release build succeeded; Debug/Release float36, retained tuple and generator graders, then Python syntax/whitespace. Keep inputs frozen and collect its terminal receipt before claiming completion.
- Read-only audit corrected stale recollection: `GeneratorValue` does not generally admit structs. No unrelated generator categories were added. Native pointer contract still explicitly lists integer/compatible-struct/opaque pointees; float pointer ABI support has not been added or verified.

### Tuple/generator receipt and ordinary-storage coverage

Job 2786 completed with exit 0: Debug and Release float suite 36/36,
retained Chapter 10 tuples and Chapter 16 generators (45 execution/20 rejection
cases), Python syntax and whitespace checks. This closes the previously pending
campaign; its default-layout scope is unchanged.

Added independent cases for generic f32/f64/array values, shared counted-object
float fields, and zero-initialized scalar/record globals. No compiler edits were
needed. Job 2798 passed 39/39 in Debug default layout. Fixture preparation had
three setup failures: unmatched insertion anchor (no write), nonexistent Case
name, then nonexistent runner.Case; the actual runner accepts plain tuples.
Those launches ran no compiler checks. Corrected fixtures passed syntax checking.
Lesson: inspect the actual fixture representation before constructing new cases.
An expanded eight-layout campaign is pending; no cumulative or chapter-completion
claim follows from these focused results.

Job 2799 completed with exit 0: expanded float suite 39/39 in each of
Debug/Release × default/SoA/runtime-debug/both, followed by Python syntax and
whitespace checks. No compiler changes were needed for these three new cases.
This is focused coverage, not full cumulative language conformance.

Next audited gap: Section 14.1 requires target binary32/binary64 support and
14.2 disallows fast-math semantics. Source inspection of
compiler/Emission/Compilation.cs found CHAR_BIT checks but no FLT/DBL format
or fast-math checks. Planned next slice: generated-program preamble enforcement
plus independent deliberate compiler-flag refusals. Native header ABI remains
its existing restricted contract; no direct float pointer expansion is implied.
Static format/macros cannot prove that foreign code never changes the runtime
floating environment. Record that limit explicitly.

## Floating target enforcement

The generated program preamble in `compiler/Emission/Compilation.cs` now includes `float.h` and asserts binary radix, scalar sizes, mantissa widths, exponent ranges and advertised subnormal support for binary32/binary64. The native ABI header is unchanged. It rejects advertised `__FAST_MATH__` and nonzero `__FINITE_MATH_ONLY__`; ordinary contraction remains permitted by the specification. These checks are not a complete detector for every individually unsafe C option and do not establish or restore the process rounding environment. Trusted native code must preserve that environment. No incompatible physical target was tested.

New retained public `graders/ch21/target.py COMPILER [ARG ...]` emits real candidate C, requires correct native execution at C11 `-O0` and `-O2`, and requires compilation with `-ffast-math` and `-ffinite-math-only` to fail with the specific Lyric diagnostic. It does not count unrelated compilation failures. CC is overridable. Host: Apple clang 21.0.0 (clang-2100.0.123.102), arm64-apple-darwin27.0.0. Normal builds link `-lm`.

Job 2817: fresh Debug build (zero warnings/errors), target 4/4, existing float suite 39/39, Python syntax and whitespace, terminal exit 0. Job 2819: fresh Release build (zero warnings/errors), target 4/4 and floats 39/39, whitespace, terminal exit 0. This is default-layout focused evidence after the guard change, not a new cumulative or eight-layout run. Prior Job2799 remains the all-eight-layout 39-case receipt before this preamble change.

An initial exact edit anchor failed without saving because the raw C preamble's indentation/include order differed from the reconstructed text; rereading and editing the actual assertion fixed the setup. Several spec reads landed in wrong sections using stale line offsets; section-heading extraction was used instead. Lesson: host execution and target-policy enforcement need separate checks, and neither establishes complete IEEE conformance across all environments.

## Contract audit and construction draft

- Section 14 audit retained strict int/float categories, explicit narrowing, bool-only conditions, and mixed-width comparison preservation. Added one positive comparison boundary and four exact compile-time refusals to `graders/ch21/floats.py`; Job2838 passed 44/44 in Debug and Release default layouts, Python syntax and whitespace. Prior all-eight evidence is for the 39-case predecessor, not these additions.
- Initial insertion preflight failed without writes; subsequent run2831 exposed malformed five-field rejection fixtures (shared runner requires four, with line1 implicit). Mixed comparison executed successfully then the runner stopped before the new rejection assertions. Corrected fixtures and reran full focused checks. No compiler semantic change was needed. Common SemanticFact comment now accurately distinguishes computed diagnostic facts from literal-only constant lowering; comment-only edit was not a new compiler build.
- Drafted book/chapter-21.md from actual parser/fact/lowering/validator/emitter paths, including failed-folding lesson, exact half-open cast bounds, obsolete aggregate gates, and target-enforcement limits. No new model relationships: primitive scalar payloads are facts, existing types/ownership are not redrawn. Guessed voice/diagram paths were absent; actual conventions came from book README, Chapter20, and book/figures companions. No separate voice guide claimed read.
- Draft focused exercise block awaits verbatim all-eight execution with final inputs; full retained command inventory and regression campaign remain unfinished. No chapter completion, reviews, or student trial claimed.
- Take it for a Spin now has a disposable two-program native walkthrough. First edit attempt2855 collided with nested shell heredoc delimiter and wrote nothing. Saved attempt2856 ran all success assertions but failed its wrong expected diagnostic text/location, despite intended LYR005 runtime failure. Corrected to actual integer-conversion diagnostic, exact source line/column and narrow/main frames. Extracted published block rerun Job2857 terminal0: exact three success lines, intended conversion rejection confirmation, cleanup trap, whitespace pass. Agent-executed use, not human acceptance.

### Cumulative command audit and first campaign

Job 2863 passed the Chapter 21 published block verbatim: Debug/Release, all four layouts, 44/44 each, and target 4/4 each. The subsequent make test stopped at Chapter 4 arithmetic-noninteger: rejection and LYC312 were correct, but its expected integer-only wording was stale after float arithmetic admission. Updated only that expected message in graders/ch04/check.py; boolean arithmetic remains rejected with the same source/location/exit obligations. Later cumulative blocks were not reached. Chapter 21 cumulative instructions now reference the exact inherited Chapter 20 exercise blocks; new grader README records retained inventory, comparison contracts and limits. No code review or student trial yet.

### Retained Chapter 6 diagnostic alignment

Job 2872 stopped at 245/250 Chapter 6 checks. Five invalid programs still produced their intended LYC312/LYC313 rejection; expected integer-only wording was stale after float admission. Updated only messages for bad-comparison, boolean-integer-equality, boolean-ordering, compound-bool, and bitwise-bool. Preserved programs, locations, codes, and exit checks. Later cumulative blocks were not reached. Two edit preflights failed without writes before the actual fixture call structure was used. Job 2880 separately completed the supported print build (280 interior pages); visual inspection pending.

### Readable walkthrough and cumulative retry

Job 2887 completed the amended Chapter 6 checks in Debug and Release (250/250 each), followed by syntax and whitespace checks. The full retained campaign restarted as Job 2900; no cumulative pass is yet claimed.

The successful print build, Job 2880, was visually inspected on interior pages 272, 275, 277, and 279. Prose was legible, but long code lines wrapped awkwardly. Expanded the walkthrough's condition bodies and narrow helper, shortened its compiler-path assignment, and updated the expected runtime cast location. Job 2899 executed the revised published walkthrough successfully with exact successful output and the intended LYR005 failure at line 2, column 18; whitespace passed. Failed edit/extraction attempts before the successful edit changed nothing, despite an initially incorrect chat claim that a formatting edit had saved; source readback corrected that claim. This is agent verification, not human acceptance.

### Print inspection and target defect sensitivity

Job 2901 completed the supported revised print build: 280 interior pages and 122 preserved links. Inspected rendered pages 277 and 279 from `/tmp/lyric-ch21-print-readable.iZgsx5`: the expanded walkthrough is readable; the focused matrix still wrapped long paths. Shortened that block using a `bin` variable and an explicit shell continuation. Its edited invocation block still awaits execution after the retained campaign, and a final render check remains pending. No human acceptance implied.

Job 2912 copied current Debug outputs into `/tmp/ch21-target-sensitivity.lzwEjT/compiler` and ran the unchanged public target grader: 4/4 passed. A temporary compiler wrapper removed only the emitted fast-math `#error` line. Both normal optimization checks still passed; the forbidden `-ffast-math` compilation then succeeded and the grader correctly failed its assertion. The outer receipt script itself failed because it expected a custom diagnostic the grader does not emit. Job 2913 verified the actual receipts: control 4/4, mutant assertion with forbidden flag and native compiler returncode 0. This establishes sensitivity to that missing guard, not every floating-point defect. No canonical compiler or grader was mutated.

Job 2900 remains live at this record; no full retained pass is claimed. Reference implementation and grader inputs remain frozen during that campaign. Code review, text review, isolated student, and human acceptance remain pending.

Job 2919 completed the final-format print build in `/tmp/lyric-ch21-print-final.G9b8CV`: 280 pages, 122 preserved links. Page 277 visually inspected after shortening the matrix; filenames and invocations now remain legible with explicit continuation. Human walkthrough/acceptance remains separate.

Numerical sensitivity control Job 2921 used the same isolated Debug snapshot and a temporary emitted-C wrapper replacing only the first `1.677721600E+007f` with `1.677721800E+007f` per emitted program. Public float grader rejected it: 40/44 cases passed, four intended-success cases failed (literal-width-and-comparison, explicit-numeric-casts, constant-width-truncation, mixed-width-comparisons). Three reached runtime assertions; mixed-width-comparisons exited 0 with missing expected output. This demonstrates numerical defect sensitivity without altering canonical source or fixtures. Outer command exited 0 after requiring the mutant grader's nonzero exit; actual failure causes inspected separately.

## Retained campaign diagnostic alignment

Job 2900 completed `make test` (Chapters 1–15, Debug and Release) successfully, then stopped in Chapter 20 opaque admission. Pointer ordering was correctly rejected with exit 1, empty stdout and LYC313; its fixture still expected the old `Integer comparison` fragment rather than `Comparison requires compatible numeric operands.` This was a grader wording mismatch, not an accepted pointer operation. A search found the same stale fragment in the different-opaque comparison case and integer-pointer ordering case. Updated those three fragments and the Chapter 6 guide's published diagnostic, preserving programs, codes, exits and other checks.

The first continuation-script extraction guessed a nonexistent heading and stopped after these edits were saved; no tests ran in that attempt (Job 2938). Read the actual Exercises block and extracted its first shell block exactly. Python syntax, exact edit checks and whitespace passed before Job 2941 began the shortened Chapter 21 matrix, then the unfinished Chapter 20 and Chapters 16–19 retained blocks sequentially. Chapters 1–15 are not repeated for this fixture-only correction. Job 2941 remains pending at this entry; no full cumulative success or review readiness is claimed.

Job 2941 completed the edited Chapter 21 exercise block: Debug/Release, four layouts each, 44/44 float checks each and 4/4 target checks per configuration. It then exited 127 because the continuation driver referenced nonexistent temporary scripts; no Chapter 20 checks ran there. This was my runner setup error, not a compiler failure. Read the original driver and extracted its inline retained blocks at the exact Chapter20 marker. Job 2945 completed those Chapter20 and Chapters16–19 blocks with exit 0, including source observers and published recognizers. Together with Job 2900's completed make-test portion, the retained coverage is now complete for this source revision. Job 2946 verified final log markers, Python syntax for changed/new graders and whitespace. This is composed campaign evidence, not a claim that failed outer drivers exited successfully. Code review, text review, independent reconstruction and human acceptance remain pending.

### Consolidated code review and no-op lowering cleanup

The single code reviewer `ch21-code-review-a` submitted and was stopped. It reported no required correction; its optional finding identified the now-empty `SupportedType` lowering helper. Removed that helper, its eight calls, and the nominal-field loop whose only action was calling it. Real method discovery, field-initializer setup, parameter and expression lowering remain. My initial searches incorrectly used `CheckSupportedType`; direct source inspection corrected the name. Reviewer summaries do not broaden the native ABI to direct float pointers. Job 2900 did complete `make test` before the later Chapter 20 fixture failure.

Job 2978 passed the published eight-layout 44-case matrix and both four-case target checks, but that block uses existing binaries and does not build. My initial claim that it rebuilt was incorrect; this receipt is pre-cleanup-binary evidence only. Job 2985 explicitly builds Debug and Release before rerunning the focused matrix. Its result is pending here. No repeat code review, cumulative post-cleanup claim, text review, student trial, or human acceptance is implied.

- Post-review cleanup verification completed: Job2985 explicitly built Debug and Release with zero warnings/errors, then passed eight 44/44 float build/layout runs and two 4/4 target runs. Job2992 confirmed those log totals and whitespace. This supersedes the pending state above; Job2978 remains pre-cleanup-binary evidence only. Full retained coverage predates this no-op removal; no new full cumulative run is claimed. A later log-inspection command ended unsuccessfully only because it guessed book/chapters; actual manuscript is book/chapter-21.md.

- Single text review ch21-text-review-a completed via join2996, submission retained, reviewer stopped. Required corrections integrated at original teaching points: SemanticFact remains relationship-bearing (only floating payload is value data); diagnostic constants propagate through direct syntax, not local initializer/name reads; isolated execution must use current read-only public graders and candidate binaries, with actual inherited cwd/PEG-root constraints. Also stated shared runner's absent -lm/current macOS evidence limit. Two preflight edits stopped before writes due broad BigInteger/guessed completion anchors; only separately saved opening sentence persisted until corrected full edit3077. Job3078 verified newly published contrast: direct constant expression rejected LYC318, named local compiled then runtime LYR005; whitespace passed. No compiler/grader change in text-review repairs, no second review/student yet.

- Text-reviewed print Job3080 passed:281 interior pages,122 preserved links. Revised diagnostic-boundary and isolated-grader guidance pages276/278 visually inspected legible; not human acceptance.
- Fresh independent trial admitted as ch21-student-a after both one-time reviews. Accepted Chapter20 prerequisite d317d527638911d2c7559dce0e87ea50d355d597 exported separately from current read-only public inputs;404-file hash manifest verified before launch. No Chapter21 target compiler/binaries/private notes included. Packaging preflights corrected nonexistent NOTICE assumption and distinguished npm source bin directories/omitted .bin launchers from compiler build products. Student owns candidate edits; trial pending, not completion.

### Student PEG accommodation, first frozen revision

The confined student lacked Node and requested parent-run PEG checks. Parent verified all 404 manifest-v1 inputs and copied the student's Release artifacts into a separate staging root with the public harness, grammar, and offline dependencies. The harness selects its compiler relative to its module; no reference compiler or unsupported environment override was used. Job3198 exited0: default corpus50, Chapter3 cases161, Chapter17 syntax20, Chapter18 syntax15, Chapter20 syntax17, const-reference syntax10 all passed. All frozen public and staged artifact hashes remained unchanged. DLL SHA256: e5887bde21b0b9d9ed961b537f2cadc834e8f0b3ac7ef950b67bf80665446638. Exact commands, artifact hashes, and log hashes are in the private ch21-student-peg-receipt.json record. This is parent-run Release-only setup assistance, not student-local execution or final trial completion.

After this run, the student reported unintended changes to unrelated diagnostic codes in its candidate (LYC341/342) and requested a staging hold pending correction. The completed snapshot result is retained for its original revision, not attributed to the revised candidate. Parent authorized affected/cumulative verification within the still-incomplete trial, clarified that partial suite success is not the full-trial stop boundary, and required finishing/stopping live campaigns before replacing their binaries. Await revised Release hash before another PEG snapshot. Parent has not edited candidate code.

Corrected student revision: after restoring15 unrelated prerequisite diagnostic codes, student supplied Release DLL SHA256 8f255745962dd67056e6d94535f2c31eaa4b643311f987a7b09bd155cdfc272c. Parent required that hash before staging v2. Job3215 terminal exit0 repeated all six PEG sets (50/161/20/15/17/10) successfully; all404 public inputs and copied Release artifacts remained unchanged. Private receipt ch21-student-peg-receipt-v2.json retains exact commands and hashes separately from v1. Parent requested default-layout float checks in both configurations on corrected builds plus required cumulative checks, preserving the earlier eight-layout result rather than unnecessarily repeating every layout for diagnostic-only restoration. Full student trial remains pending; this is not reopening a completed passing trial.

## Isolated Chapter 21 trial completion and parent audit

The same confined student `ch21-student-a` completed its trial and was shut down after submission. Its reconstruction remains separate; none of its implementation was copied into the reference. Human walkthrough acceptance and commit permission remain pending.

The student corrected unintended prerequisite diagnostic-code/text replacements in its own checker after retained tests exposed them. Original failures and resumed receipts remain preserved. Initial eight build/layout float runs passed 44/44 before these diagnostic-only corrections; corrected final Debug and Release default runs passed 44/44. Through-Chapter-15 completion spans original and resumed receipts. The serialized Chapters 16–20 campaign completed all 170 commands. This is not a claim that the eight-layout matrix was repeated after the diagnostic corrections.

Final parent-run PEG accommodation used only copied student Release artifacts with DLL SHA256 `77f0b3da06e2db323ccc9e1e929f708fc8a70ccb16dee5aa3c61bd6b11658e5a`. Six published sets passed (50, 161, 20, 15, 17, and 10 cases). Node was unavailable in the student sandbox; this is parent-run Release-only evidence, not student-local execution. Earlier PEG snapshots remain intermediate-revision evidence. The final receipt records exact commands and log hashes in the agent's `ch21-student-peg-receipt-final.json`.

Read-only parent audit verified all 404 public input hashes, 51 candidate source hashes, seven final Release artifact hashes, 170 ordered campaign PASS labels against the command inventory, and all six final PEG exits/log hashes. All 213 non-session saved log hashes matched; host session `api.log` and `debug.log` changed after the student's manifest and are not immutable grader receipts. Audit initially used the wrong log base and guessed final float filenames; those setup errors were corrected without rerunning tests or changing the candidate. Final float logs report 44/44 in both configurations.

Lesson: exact diagnostic tests caught collateral changes that a numerical success matrix did not. Preserve revision-specific evidence, repair the implementation rather than weaken expectations, and freeze final artifacts only after source observers finish rebuilding them. A completed reconstruction is evidence for the teaching, not automatic adoption or human acceptance.

## Approved simplification: only f32 and f64 type names

After the completed student trial, Bill asked whether I preferred retaining the `float` alias. I recommended only `f32` and `f64`: the alias adds no capability, and other languages disagree about its width. This is a design judgment for clearer LLM-generated and human-readable code, not measured model-accuracy evidence. Bill approved removal and explicitly asked me to raise language improvements whenever I see them rather than silently defer to an existing specification.

Removed the sole predefined `float` alias registration. Scalar identities, representations, arithmetic, casts, and unsuffixed-literal f64 inference are unchanged. `float` remains an ordinary identifier. Updated construction teaching and specification at their original points; the positive grader covers explicit f64, unsuffixed inference and an ordinary local named float, and a new retained rejection requires LYC301 for use of float as a type. The suite now contains 45 checks.

Both configurations built with zero warnings/errors. Job3311 completed all eight configuration/layout float runs at 45/45 and both target runs at 4/4; Python syntax and whitespace checks passed. Earlier attempts omitted required CANDIDATE_ROOT and ran no graders; supplying the explicit reference root corrected the setup. No new cumulative campaign, reviewer, or student trial was run. The accepted earlier reconstruction evidence remains tied to its original contract and artifacts. No candidate source was changed or adopted, and no commit/push/install occurred.

## Approved unsafe float-to-integer guard omission

Bill clarified that unsafe mode assumes bug-free user code and must omit runtime safety checks for this increment. The earlier choice to retain float-to-integer guards was contrary to that policy. The emitter now returns a direct C cast in unsafe mode; valid casts already truncate toward zero. Safe mode keeps the existing truncation and negated half-open range test, which rejects NaN, infinities, and out-of-range truncated values before the cast. Invalid unsafe conversions may inherit C undefined behavior. Compile-time target-format/fast-math checks remain; no allocation, ownership, or other chapter policy was changed.

Teaching/specification now distinguish mandatory safe guards from their omission in unsafe mode. Corrected negative-fraction examples to parenthesize the operand before `as`; the ungrouped spelling parses as negation of the cast. New retained `graders/ch21/unsafe.py` executes valid inputs only, checking both floating widths, integer boundaries, fractional truncation, and single evaluation at C O0/O2 across four layouts. It inspects safe/unsafe generated conversion sites and admits four invalid unsafe expressions without compiling or executing them. Unused runtime helper definitions need not disappear.

Initial edit/teaching anchors failed before writes; exact-source corrections followed. The first grader incorrectly assumed generated temporary/isfinite syntax; inspection showed direct truncation and a negated range condition. A negative-unsigned fixture initially lacked grouping; it was corrected rather than changing language precedence. No invalid unsafe conversion was executed.

Debug/Release builds were warning/error free. Job3336 completed the published matrix: eight safe float runs45/45, target checks4/4 per configuration, unsafe float checks16/16 per configuration, and retained Chapter6 unsafe checks87/87 per configuration. Python syntax and whitespace passed. The published safe walkthrough was executed again successfully after this change. These are focused and affected-regression checks, not a fresh complete cumulative campaign or student reconstruction. The completed student's candidate and frozen inputs remain untouched. Human acceptance/commit remain separate.

## One-command Chapter 21 walkthrough

Bill found the shell walkthrough complex enough to warrant a Make target. Added `make spin21`, following existing Python-backed spin targets. It builds Release offline and invokes `tools/spin21.py`; optional CANDIDATE_ROOT selects an implementation without moving the helper. The helper creates disposable source/binary files, checks exact successful output and the intended located safe-mode LYR005 rejection with both stack frames, and cleans up through TemporaryDirectory on normal or exceptional exit. No invalid unsafe example is run. The chapter now teaches the one command, prerequisites, expected observations, cleanup, and where to inspect the example programs instead of requiring a long shell/Python paste.

Job3342 executed the target successfully using the installed SDK: build zero warnings/errors, all four expected observations, cleanup completion. Python syntax and whitespace checks passed. This changes walkthrough tooling/prose, not compiler behavior, and does not rerun the completed student trial. No commit, installation, or publication.

## Human acceptance and chapter-boundary commit

Bill approved Chapter 21 and its walkthrough after the float-alias removal, unsafe conversion guard omission, and `make spin21` refinements. He then explicitly authorized the scoped local chapter commit. These post-trial refinements have their focused evidence above; the independent trial predates them and was not rerun. The final walkthrough target also passed after quoting DOTNET and honoring the existing PYTHON setting (Job3344). No push, installation, or restart is authorized or performed. Unrelated roadmap, editor swap, and untracked foo/foo.ly files are excluded.
