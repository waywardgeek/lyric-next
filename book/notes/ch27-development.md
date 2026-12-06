# Chapter 27 development record — optimization and float formatting

## Agreed scope and boundaries

Bill authorized this chapter after accepting Chapter 26 and reporting its GitHub
push. Separate optimization level from safe/unsafe semantics and optional debug
diagnostics. Optimized execution need not retain source-level call-stack fidelity.
Unsafe assumes user code satisfies preconditions: omit generated aborting checks,
including assertion condition evaluation, allocation/size and reference-count
overflow guards. Preserve valid-safe results, explicit wrapping arithmetic,
ownership/destruction and explicit program effects. No implicit fast-math.

Bill approved -O0 through -O3, forwarded to the native C compiler, with default
-O0. Manual call stacks remain at O0 or with explicit --debug. Bill also approved
mul_wide_u64(u64, u64) -> (u64, u64), returning low then high, and omission of the
nondefaultable-array growth guard under unsafe. These are implemented decisions,
not outstanding proposals. Final frozen regressions and human acceptance remain
pending; book/chapter-27.md is the current construction draft.
No new reviewer, student, commit, installation or push is authorized.

## Construction sequence

1. Inventory current runtime failure guards and their safety/debug ownership.
   Implement unsafe assertion elision before argument lowering; retain static
   checking and produce unit without evaluating the condition.
2. Remove remaining unsafe failure guards, distinguishing semantic branches and
   explicit effects from diagnostic checks. Test safe failures, valid unsafe
   outputs and generated-code absence; never execute invalid unsafe inputs merely
   to demand a crash or old diagnostic.
3. Add agreed optimization controls and trace policy, testing CLI propagation and
   generated instrumentation independently of .NET Debug/Release configuration.
4. Audit improver artifacts, then introduce agreed wide multiplication and Ryu
   block-writing/buffer-reuse improvements in bounded verified steps.
5. Teach the earned design and reproduce correctness, allocations and within-run
   comparisons. Performance results remain workload/mode/target-specific.

## Initial inspection

The native driver currently invokes cc without an optimization flag. The emitter
maintains a manual Lyric call chain and explicitly keeps assertions active in
unsafe mode. Allocation and count guards include unconditional failure paths.
SemanticAnalysis already owns Unsafe; lowering already has a Unit operation.
Thus assertion elision needs no duplicated mode field or new IR opcode.

The full 616-line Lyric cheat sheet was read. It labels itself a Chapter 23
baseline: its copies, assertion and allocation policies must not override newer
accepted contracts. Relevant teaching will need updating with this chapter.
The improver report is read, but its measurement artifacts are not independently
audited or reproduced yet. Its patches have not been applied wholesale.

## First implemented slice: unsafe assertion erasure

The new regression failed against the old compiler on unsafe `assert(false)` with
LYR010, establishing the intended behavior change. LowerFunction now checks the
builtin identity and `function.Program!.Analysis!.Unsafe` before pushing any call
argument work. It invokes the existing `done(Unit(region, node))` continuation
and returns. No new IR operation or copied mode state is introduced.

An initial edit preflight refused the wrong call-case anchor without changes.
The first applied draft then failed compilation because it assumed a result
local instead of the actual continuation protocol and omitted nullable-parent
annotations. The corrected implementation follows the real dispatcher. Lesson:
a correct phase boundary does not replace inspecting its return protocol.

Release build passed without warnings. Revised Chapter 6 unsafe grader at the
Chapter 8 feature level passed 100 checks, including both layouts/C O0 and O2,
unsafe assertion erasure, condition side effects, safe NDEBUG-independent failure,
and static rejection of a non-bool condition. IR 21/21 and ownership 92/92 passed.
Logs: `/tmp/ch27-assert-{before,build,after,ir,ownership}.log`.
This is focused Release evidence, not final Chapter 27 acceptance. The existing
assert helper and trace machinery still need their broader emission audit.

## Allocation guard slice

The emitter now writes a fixed `LYRIC_SAFE_CHECKS` preprocessor constant from its authoritative unsafe-mode input. It is not another C build option. Size and null-result guards in `ly_array_new` and `ly_array_reserve` are conditionally compiled; unsafe removes them even at C O0. Array push length exhaustion and class index exhaustion are gated at C# emission. Geometric capacity saturation, allocation order, pointer publication, and ownership operations are preserved. Debug identity diagnostics remain separate. Output failure remains required behavior rather than a safety precondition.

`graders/ch27/allocation_guards.py` uses the actual generated runtime and a small malloc/realloc fake returning null. Safe helpers must exit with LYR008; unsafe helpers return null without a diagnostic, and the harness never dereferences it. Both layouts and C O0/O2 are covered. Preprocessed C is checked for removal of allocation diagnostic guards, without executing unsafe allocation overflow. This is not a proof of arbitrary allocator or target behavior.

Verification: warning-free Release build; allocation grader 20/20; retained unsafe grader (`--chapter=8`) 100/100; ownership IR grader 92/92; diff whitespace check clean. Logs: `/tmp/ch27-allocation-build.log`, `/tmp/ch27-allocation-guards.log`, `/tmp/ch27-allocation-unsafe.log`, `/tmp/ch27-allocation-ownership.log`. Regression job 426 terminated zero. No full Debug/cumulative campaign yet.

Failures and corrections: several exact-anchor preflights refused before writes because initial helper spelling/structure assumptions were wrong. One shell continued to build old source after a failed preflight; that build is not edit evidence. Subsequent commands used fail-fast execution. The first new grader run exposed an omitted array-push size guard; its inventory and implementation were completed before the passing run. A regression invocation mistakenly used `--chapter8`; it admitted no tests. Corrected `--chapter=8` run passed. Inspect actual helper bodies and CLI interfaces rather than reconstructing them from summaries.

Remaining: reference-count guards, Result.Err(OK) guard and its existing unsafe expectation, assertion helper emission, floating representation probes, trace instrumentation, optimization options, wide-product API, and library improvements. The allocation slice does not establish that all generated unsafe failure checks are gone.

## Count overflow and dynamic Result preconditions

The emitter now gates reference-count overflow detection and dynamic `Result.Err`
OK-status detection on safe mode. Count increments, payload initialization, tag
publication, static rejection and explicit debug lifecycle checks remain intact.
The Chapter 19 runner retains its two safe invalid-construction executions and
runs only the two valid cases in unsafe mode. New `graders/ch27/precondition_guards.py`
inspects both diagnostics in emitted C across safe/unsafe and AoS/SoA without
executing invalid unsafe inputs. This is guard-emission evidence, not a dynamic
count-overflow stress test or proof of all unsafe paths.

Release build passed. Guard inspection 8/8; Chapter 19 safe 4/4 and unsafe 2/2;
relationships 21 executions and 32 refusals passed. Jobs 452 and 470 terminated
with exit zero. Logs: `/tmp/ch27-count-result-build.log`,
`/tmp/ch27-precondition-guards.log`, `/tmp/ch27-result-safe.log`,
`/tmp/ch27-result-unsafe.log`, `/tmp/ch27-precondition-relationships.log`.

Test development exposed several fixture mistakes, not compiler regressions:
wrong generic spelling, unused fallible value, compile-time-known invalid status,
and diagnostic capitalization. The corrected fixture uses a helper-returned OK
status and explicit discard to reach the dynamic emission boundary. An earlier
edit preflight refused before writes. Lesson: start with actual accepted fixtures
and distinguish static admission from dynamic guard testing; do not guess syntax
or infer a diagnosis from an error location alone.

## Representation probes and vacuous unsafe tests

The static runtime template now preprocesses away f32/f64 representation probes
and the assertion helper in unsafe mode. Actual memcpy bit extraction, compile-time
target-shape checks and the no-fast-math requirement remain. Safe assertions still
ignore C NDEBUG; unsafe assertion arguments were already omitted during lowering.
The allocation guard grader also checks preprocessing absence/presence of both
probe diagnostics and the assertion helper (its printed 20-case count still counts
layout/mode preprocessing cases plus fake-allocation executions).

Chapter 23 float-bit fixtures now use explicit mismatch output rather than assert,
so unsafe cannot erase the measured operations. The runner accepts --unsafe.
Known patterns, negative zero, subnormals, original-width behavior and operand-once
coverage passed in safe and unsafe modes (3 execution cases each). Release build
was warning-free; allocation/preprocessing checks 20/20 and unsafe assertion suite
100/100 passed; diff --check passed. Job 491 terminal exit zero. Logs are
`/tmp/ch27-probes-{build,guards,safe,unsafe,assertions}.log`.

Fixture editing initially used the wrong exact loop anchor (float fixture was saved,
second file unchanged, tests not run) and guessed representation diagnostic strings.
Corrected against actual source, then ran the full serial sequence successfully.
Lesson: assertion erasure requires auditing graders for observations hidden inside
assert; a passing unsafe run of erased tests is not correctness evidence.

Remaining: optimization/trace policy needs Bill's decision before implementation;
proposed default O0 and explicit O1/O2/O3, no shadow stack in optimized builds unless
explicit debug diagnostics are requested. This proposal is not adopted. Wide multiply
API, improver artifact audit, Ryu changes, coherent Chapter 27 teaching and full frozen
regressions remain. Current contract prose still needs a complete unsafe-mode audit;
no claim every generated failure path or every historical test has been revised.


## Optimization policy implemented — focused verification

Bill accepted default `-O0`, explicit levels through `-O3`, and diagnostic call-stack bookkeeping only at level zero or with explicit `--debug`. The shared driver parser passes one level through the existing TextWriter emission API and native build; native cc receives the same level. The runtime template uses `LYRIC_TRACE_CALLS`, and function entry/return frame mutations are omitted outright when disabled. Immediate failure locations and safe checks remain. Standalone emitted C still requires the consumer to select the C optimization level.

Release build warning-free; `graders/ch27/optimization.py` passed 32 mode/layout/level combinations, three failure-trace cases, five option refusals, and five real native builds. A cc-recording wrapper forwards to the real compiler, proving selected/default flags without faking compilation. Preprocessing checks prove trace absence before optimization. Logs: `/tmp/ch27-optimization-build.log`, `/tmp/ch27-optimization-tests.log`.

Editing failures: repeated draft preflights refused without writing because signatures, return types, writer names and parser structure were guessed rather than carried accurately from current source. Corrected against exact source; no unchanged-source build was counted as evidence. Test fixtures initially used `fn` instead of `func`, then expected unquoted diagnostic names; both corrected. Native tests exposed a missed early option-admission filter; fixed and covered, including default and duplicate levels. Lesson: end-to-end native tests are necessary even when a shared parser serves emit-C.

This is focused Release evidence, not final Chapter 27 acceptance. Wide multiplication, library changes, full teaching, complete guard/test audit and final campaigns remain pending.

Post-optimization allocation and precondition guard regressions passed (20 and 8 checks respectively), with logs `/tmp/ch27-optimization-allocation.log` and `/tmp/ch27-optimization-preconditions.log`. Initial invocation incorrectly supplied named options to these positional-command graders; admission failed before tests, corrected using their actual interface. The optimization matrix job and follow-up sequence both terminated with exit zero. Documentation readback and whitespace check passed.

## Exact unsigned wide-product builtin

Bill approved `mul_wide_u64(left: u64, right: u64) -> (u64, u64)`, low word
first. This supersedes the opening proposal's unsettled API status. Common owns
its builtin identity; admission interns the ordinary tuple type and declares two
parameters. Existing call lowering preserves operand evaluation order. Emission
writes into the canonical tuple's fields, without another aggregate ABI, opcode,
or persistent state. The C helper selects unsigned __int128 when advertised and
otherwise combines 32-bit limb products with bounded carries. Every u64 pair is
valid, and unsafe mode does not change the result.

Release build passed without warnings/errors. `graders/ch27/wide_multiply.py`
passed 16 executions: safe/unsafe × ordinary/SoA × O0/O3 × native/forced fallback;
each checks 228 independent Python-integer products, tuple returns, and argument
order/evaluation count through output outside assertions. Four wrong arity/type
calls were statically refused. Logs: /tmp/ch27-wide-build.log and
/tmp/ch27-wide-tests.log. These are focused Release results, not final chapter
acceptance or a performance claim.

Setup corrections: an invented helper insertion anchor refused before writes;
numeric println in the fixture was rejected by its bytes contract, and fixed
text markers restored the intended observation. A trailing-space raw-string
blank line was removed after the clean build. Another combined documentation
preflight refused before writing; exact separate edits then succeeded.

The core benchmark previously passed O2 only to C. It now passes O2 to Lyric too
and records that flag, so optimized comparisons do not accidentally retain the
default manual call stack. Historical receipts are not relabeled. Ryu adoption,
numerical/allocation/performance checks, Debug and broader regressions remain
pending. No library implementation has been changed in this slice.

### Ryu wide-product adoption and preliminary comparison

Only `multiply_wide` now adapts the approved low/high builtin tuple to
`WideProduct`. The Release wide-arithmetic oracle passed 1,100 products,
69,300 shifts, 746 scaled products, 2,672 table results and eight intended
rejections. The book and provenance distinguish the Chapter 27 prerequisite
from historical Chapter 23 reconstruction evidence.

Same-session safe AoS core comparison: Lyric and C both O2, 2,048 inputs,
200 repeats, seven timed samples, identical compiler and native source hashes.
- f32: 2406000 ns before, 2439000 ns after; before/after 0.986x
- f64: 3648000 ns before, 2541000 ns after; before/after 1.436x

These short local measurements are preliminary, not a universal speed claim.
The exported upstream source was frozen and hashed, not independently matched
to its claimed Git revision. Snapshots, logs, receipts and hashes: `/tmp/ch27-wide-comparison-8udb_273`.
Setup failures (wrong benchmark flags, guessed edit anchors and JSON key) ran
no successful replacement campaign; corrected commands completed. Full
four-layout numerical verification remains separate and pending.

## Unsafe nondefaultable array growth and wide-product campaign

Bill approved omitting the dynamic nondefaultable-growth guard under unsafe,
while retaining the precondition and all static initialization rules. The emitter
now gates that existing ArrayResize guard with !unsafeMode; valid resize, shrink,
destruction, and storage release are unchanged. Chapter 27 inspection verifies
the specific LYR011 guard is present safe and absent unsafe in both layouts.
Chapter 8/10 retained invalid unsafe executions were removed deliberately rather
than execute an invalid precondition; their safe refusal and valid unsafe cases
remain. The spec and current cheat sheet state this distinction.

Release build was warning-free; job 697 exited zero: precondition guards 12/12,
array defaults 8 safe and 6 unsafe executions, layout 204 executions. The layout
summary initially retained the old 212 denominator despite all 204 PASS lines;
corrected it to derive the expected count from the admitted case list. A fresh
layout run follows. Logs: /tmp/ch27-resize-{build,guards,defaults,layout}.log.
An initial exact-anchor preflight refused before writes/build; actual source
branch and test setup were reread before the successful checked edit.

The preceding frozen Ryu wide-product candidate completed job 644, exit zero.
Receipt /tmp/ch27-wide-comparison-8udb_273/numerical/manifest.json is complete;
all 53 recorded exits are zero and all 53 logs exist. Candidate and grader
before/after hashes match. This is the four-layout numerical campaign for the
wide-product adapter, before the subsequent resize compiler rebuild—not a
full Chapter 27 or current-compiler regression claim.

### Decimal block writer: single resize and constant division

The corrected nondefaultable-resize layout run completed: 204/204, terminal
exit zero, `/tmp/ch27-resize-layout-corrected.log` (the former 212 denominator
included eight intentionally removed invalid-unsafe executions).

`append_decimal_block` now leaves a zero-width request untouched, resizes the
output once, and fills only the new suffix backwards using `% 10` and `/ 10`.
The existing bounded-block precondition and leading-zero behavior are unchanged;
no element address is selected before growth. Fixed, scientific, and general
oracles each passed 2,210 exact-rational renderings and two float API calls;
general also retained its precision-zero rejection. Logs:
`/tmp/ch27-block-{fixed_text,scientific_text,general_text}.log`, job 725 exit zero.

The text benchmark now requests O2 from both Lyric and C and records those flags.
Its candidate option takes the source directory: the first baseline invocation
passed its parent and failed with unknown `ryu`; the corrected run measured
`before/src`. No timing was inferred from that setup failure.
Evidence: `/Users/bill/ensemble-edition3-cadence/tmp/ch27-text-comparison-qfhs3br5/`.
Seven samples, 200 repeats: fixed median 10.099 -> 8.444 ms, scientific
7.138 -> 5.961 ms. Matching checksums; all 36 baseline input hashes and 18
candidate hashes unchanged after measurement. Native sources are the same local
export used earlier, not a newly verified upstream Git checkout. Short timing
samples support a roughly 1.20x improvement here, not universal performance.
This focused slice is not final Chapter 27 acceptance or full-layout coverage.

### Scientific digit-owner reuse

Reused the rounded scientific digit buffer for final spelling. After rounding and exponent adjustment, resize to the mantissa length, shift retained digits backwards with scalar reads, insert sign/point, fill zero padding, and append the exponent into the same owner. No changes to numerical tables, rounding, or public signatures. Chapter 5 now teaches both this overlap-safe transformation and the earlier backward block writer, and labels the old Chapter 23 `len` copying observation as historical.

Job 736 exited zero: fixed, scientific, and general rational oracles each passed 2,210 renderings and two float API calls; general also preserved its precision-zero rejection. Logs: `/tmp/ch27-buffer-{fixed_text,scientific_text,general_text}.log`. Job 742 allocation grader exited zero: core 0/0/0; shortest, fixed, scientific each 1 allocation/1 reallocation/1 free; general 2/2/2. Scientific peak generated bytes 1,400 in this fixture. Log `/tmp/ch27-buffer-allocations.log`. These focused checks use Release/default layout, not final full-mode acceptance.

Frozen timing candidate `after-buffer/src` and result `after-buffer.json` live under `/Users/bill/ensemble-edition3-cadence/tmp/ch27-text-comparison-qfhs3br5`. Job 738 exited zero; job 742 verified all 36 baseline, 18 after-block, and 18 after-buffer file hashes unchanged. Same 200 repeats/seven samples/O2 settings and compiler binary. Scientific median 5.961 -> 5.037 ms (about 1.18x); fixed 8.444 -> 8.491 ms (no demonstrated improvement). Scientific is still about 1.97x the native owned wrapper in this session; this does not reproduce the improver's manually substituted C near-parity experiment. Short timing runs and matching checksums are not a universal speed claim or numerical proof. Earlier initial path lookup was wrong and read no file; corrected to `third_party/ryu/src` before editing.

## Unsafe observation audit

Positive runtime observations must survive unsafe assertion erasure. Replaced
assert-only checks with explicit mismatch output in Chapter 10 array defaults,
Chapter 12 nullable handles, Chapter 15 union defaults, Chapter 19 Result payloads,
and Chapter 21 valid float conversions. Result construction now also explicitly
rejects the wrong variant. Static-negative fixtures remain unchanged. Union
nondefaultable-growth refusals execute only safe: invalid unsafe growth is covered
by Chapter 27 emitted-guard inspection, not by executing an invalid operation.
Chapter 8 layout positives run safe only; their assertions remain meaningful.
Chapter 6 arithmetic output and deliberate assertion-erasure tests remain intact.

Focused Release evidence (no compiler rebuild in this audit): nullable 8 safe +
8 unsafe executions and 7 static refusals; float conversion 4 invalid unsafe
emission inspections, 7 valid unsafe probes, 6 safe refusals; union defaults 3 safe
and 1 valid unsafe execution; array defaults 8 safe and 6 valid unsafe executions;
Result construction 4 safe and 2 valid unsafe executions. Terminal jobs 766, 771,
and 778 passed; nullable/float passed in serial job 762 before its union failure.
Logs are `/tmp/ch27-{nullable_handles,unsafe,union_defaults}-observations.log`,
`/tmp/ch27-array-default-observations.log`, and
`/tmp/ch27-result-observations-{safe,unsafe}.log`.

Draft nullable fixtures failed parsing because an inline conditional lacked a
statement separator; expanding that fixture fixed the test, not the compiler.
A later serial run exposed two stale union unsafe runtime-refusal expectations;
safe refusals were retained and invalid unsafe execution removed. Exact-anchor
preflights also refused guessed names/counts; one multi-file script saved the
Result fixture before a subsequent comment assertion failed. The actual Chapter 8
comment was already accurate and was left unchanged. Lesson: audit actual mode
selection and observable results, not merely assertion counts or process exit zero.
This is focused evidence, not final frozen Debug/Release acceptance.

## Generated-guard source audit and construction draft

Inspected current scalar dispatch, runtime helpers, per-operation emission, object
helpers, and destruction. Unsafe dispatch bypasses checked arithmetic/conversion
helpers; unused helper definitions can remain, so string presence alone is not a
call-path test. Variant and nullable checks are safe-only. Retain overflow and
nondefaultable array growth are safe-only; reference changes and cleanup remain.
Object identity, field-validity, and unbalanced-destruction diagnostics are gated
by explicit debug mode. Output and flush failures remain unconditional. Capacity
saturation, holder clearing, and recursive release preserve valid behavior rather
than provide optional diagnostics. This is a bounded source audit, not formal
proof or a substitute for the pending cumulative regression campaigns.

Added book/chapter-27.md with the three independent policies, assertion-lowering
boundary, existing builtin/tuple path, bounded wide-product fallback, backward
block writing and overlap-safe scientific-buffer reuse, and nonvacuous unsafe
tests. Its public focused commands and walkthrough are being executed verbatim
from extracted shell blocks in job 807; results must be recorded only after the
outer terminal receipt. Updated the previously stale proposal wording above.

Public-command verification: job 807 terminated exit 0. Both Debug and Release
built with zero warnings/errors; each passed allocation20, precondition12,
optimization32 configurations/3 traces/5 refusals/5 native builds, and wide multiply
16 executions with228 products each plus4 static refusals. The exact two shell
blocks extracted from book/chapter-27.md ran with only DOTNET supplied; both
native walkthrough executions matched expected stdout and empty stderr, and the
temporary directory was cleaned by the script trap. Log:
/tmp/ch27-public-focused-walkthrough.log. This is not human acceptance.

Final cumulative Chapters1–15 campaign launched as job816 using
/tmp/ch27-final-cumulative.py; evidence /tmp/ch27-final-cumulative-ecv3puw4.
The wrapper hashes compiler/graders/stdlib inputs and Makefile before/after,
excluding bin/obj/cache, and records command exit and integrity independently.
Campaign is pending until its outer terminal receipt and logs are audited.

### Final cumulative receipt and remaining-campaign setup

Job816 completed with exit0: `make test CHAPTER=15` passed Debug and Release;
all257 frozen inputs matched. Receipt and full log remain under
`/tmp/ch27-final-cumulative-ecv3puw4`. Inner test exit lines were not treated as
outer completion; the terminal receipt establishes this result.

The first remaining-campaign wrapper (job836) failed before executing tests:
it expected a `sh` code fence, while the published Chapter25 matrix uses `bash`.
The external wrapper was corrected to extract the actual block, substitute the
candidate and SDK placeholders and lowercase `lyric.dll`, and validate shell
syntax. Fresh job841 runs serially with evidence under
`/Users/bill/ensemble-edition3-cadence/tmp/ch27-final-remaining-zr5mzj1y`.
Its matrix, retained suites, and both-configuration Ryu results remain pending.
The failed attempt is retained separately, not counted as test evidence.

The published Chapter25 matrix completed successfully in job841, with source
hashes unchanged; its receipt retains the successful matrix stage even though
the wrapper subsequently failed. Retained-focused refused setup (exit2) because
`--candidate` was missing; no retained tests ran in that attempt. Corrected the
same omission in the chapter's public command. Consumer-only job849 verifies
the prior frozen source/DLL manifest rather than repeating the matrix. All four
retained `--plan` commands passed before execution. Its evidence directory is
`/Users/bill/ensemble-edition3-cadence/tmp/ch27-final-remaining-g8w4ak7u`.
Before launch, audited actual schemas: retained uses `results.json`; Ryu uses
`complete` and receipt-relative log paths. Corrected those external-wrapper
assumptions before they could misclassify completed evidence. Consumer results
remain pending until terminal collection and receipt audit.


## Final retained and Ryu verification; awaiting human acceptance

The four retained suites passed in job 849: focused 23, later 114, layouts 112,
model-syntax 39, total 288. Receipts are under
`/Users/bill/ensemble-edition3-cadence/tmp/ch27-final-remaining-g8w4ak7u`.
Every results.json complete/passed flag, expected check count, zero exit and log
was audited again by the continuation wrapper before proceeding.

That job then failed Ryu setup: the candidate must be `third_party/ryu/src`,
not its library root. Table bounds passed, but arithmetic refused the missing
source file before numerical testing. The chapter command was corrected.
Job 866 ran Debug Ryu successfully, but its external post-run audit incorrectly
expected a `count` field. Release had not started. The actual manifest keys were
then inspected: complete, checks, candidate_before/after, graders_before/after,
and compiler_sha256. This was an audit failure, not a failed numerical result.

Job 868 audited the saved Debug result without rerunning it, then ran and audited
Release; terminal exit zero. Both configurations passed 53 checks, with all exits
and named .log/.exit files checked, candidate/grader before-and-after hashes equal,
and compiler hashes matching the frozen binaries. The full shared frozen-input
manifest was also checked. Debug evidence:
`/Users/bill/ensemble-edition3-cadence/tmp/ch27-final-remaining-a94sapjj/ryu-Debug`.
Release and successful outer receipt:
`/Users/bill/ensemble-edition3-cadence/tmp/ch27-final-remaining-amg8vvts`.

Lesson: external campaign code needs the same exact-interface review as production
callers. Candidate directories and saved receipt fields must be inspected, not
reconstructed from remembered terminology. All failed wrappers remain retained;
no passing test stage was relabeled from a failed execution or repeated merely
to obtain a cleaner history.

Together with the already-recorded cumulative, Chapter 25 matrix, and public
focused walkthrough, this completes the planned automated verification. The
chapter and index now await Bill's walkthrough and acceptance. No new independent
review, student reconstruction, commit, push, installation or restart occurred.

## Follow-up: full-domain precision reciprocal reduction (verification in progress)

Bill authorized the measured precision-arithmetic improvement and subsequent investigation of remaining output costs. `precision_arithmetic.ly` preserves the existing three-product assembly and replaces four dependent base-2^32 remainder steps with a private reciprocal helper. No compiler changes, public domain narrowing, native Ryu backend, or new builtin. K=ceil(2^157/1e9); K*1e9-2^157=8432128<2^29 proves exact quotient recovery for every 128-bit value. Three full-width products, one wrapping low product, and both column-one carries recover the needed quotient bits. Low-32 wrapping subtraction yields the exact remainder because it is below 1e9. Provenance remains upstream d2fixed.c uint128_mod1e9/umul256, retained license applies. Chapter 5 now teaches the proof and construction.

The precision grader adds constructed shifted products adjacent to billion-multiples across every shift 128..180, plus extreme and random inputs: 11,236 cases. New explicit unsafe/optimization options retain value observations outside assertions and do not execute invalid unsafe shifts. Initial safe Release test passed 11,236 plus both intended invalid-shift refusals. Final Debug/Release four-layout campaigns and unsafe/O3 precision checks are running with frozen hashes; evidence root `/Users/bill/ensemble-edition3-cadence/tmp/ch27-reciprocal-a2pwndqf`. Do not claim completion from this entry.

Failures/corrections: first edit preflight matched a stale source fragment and wrote nothing; shell lacked fail-fast and ran old-source checks, which are not verification of the change. Corrected exact reduction anchor and fail-fast command. Initial constants used unsupported hexadecimal literals. I first incorrectly blamed integer suffixes; current Lyric supports decimal fixed-width suffixes but not hexadecimal spelling. Decimal constants with explicit types fixed compilation. No arithmetic mismatch was observed in the first expanded oracle. Timing comparison is prepared but intentionally waits for correctness tests to finish to avoid contention; no production speed result yet.


### Reciprocal follow-up verified and measured

Campaign 931 completed successfully: Debug and Release each passed all 53 Ryu
checks; all eight unsafe/O3 precision layouts passed. Independently audited all
106 check exits/logs and the ten stage exits; 40 frozen input hashes matched.
Evidence: `/Users/bill/ensemble-edition3-cadence/tmp/ch27-reciprocal-a2pwndqf`.
Corrected two source comments only afterward; `comment-repair.json` records
comment-stripped executable equivalence, including the timing candidate.

Timing job 973 passed: nine randomized measured samples after warmup, 2,000
repetitions, unsafe/O3 Lyric and O3 C, matching checksums, 55 unchanged inputs.
Fixed median 75.935 -> 68.466 ms (1.109x speedup), scientific 42.047 -> 38.146 ms
(1.102x). Native medians 50.234 and 25.517 ms; remaining ratios 1.363x and 1.495x.
Receipt and samples are under `timing/`. Initial setup requested one sample but
the benchmark requires three; job 968 failed before a comparison. Preserved its
log, corrected setup to three samples, then ran the final nine-sample comparison.
No numerical campaign was repeated for that setup failure.

Lesson: shortest and precision formatting use different numerical machinery;
shortest parity did not imply the precision arithmetic was already competitive.
Remaining assembly costs require separate source-level experiments. Human
walkthrough/acceptance is pending; nothing committed, pushed, or installed.


### Isolated zero-padding source experiment (not adopted)

Evidence: `/Users/bill/ensemble-edition3-cadence/tmp/ch27-padding-5y5_puvq`; job 991 exited zero. Candidate only: replace per-byte push with
zero-count return, one resize, then indexed ASCII-zero suffix fill. Production
source unchanged. Fixed/scientific/general exact rational oracles passed; saved
exits and frozen inputs independently audited. Unsafe/O3 timing used the verified
reciprocal executable as baseline, nine randomized measured samples after warmup,
2,000 repetitions; all checksums and timing input hashes matched.
Fixed median 68.192 -> 66.853 ms, 1.020x speedup (about 2% less time).
Scientific 37.725 -> 37.922 ms: no demonstrated benefit, as expected because that
formatter does not call this helper. Native medians 49.978/25.454 ms.

Recommendation: retain the simpler production push loop for now. A small local
benefit exists, but this alternative adds indexed mutation and initialization
followed by overwrite; it is not evidence for a new uninitialized-buffer API.
The remaining allocation/assembly gap is not fully causally attributed. No
production change or expanded numerical campaign is claimed for this experiment.


## Reopened performance gate: generated-C investigation

Bill requested approaching within 10% of upstream in both fixed and scientific owned-result formatting under matched unsafe/O3, and recommended experimenting directly in generated C. No production library/compiler changes in this investigation; all candidates disposable. No new reviews/student, commit, push, installation, or acceptance.

Nine randomized samples after warmup, 2,000 repetitions, matching checksums on every invocation. C substitutions are diagnostic, not full numerical acceptance. Source candidates passed fixed/scientific/general rational oracles before timing.

Results: upstream padded pair-table digit output removes substantial dependent division work. Paired output plus bulk padding achieved about 1.026x native fixed time in generated C; paired output plus a branch-free backward mantissa tail loop achieved about 1.054x scientific. Arithmetic substitution no longer helps. Smaller reserve and bulk initialization alone do not solve the gap; comparison-based width counting regressed.

Ordinary Lyric remains short of target. Four-digit grouping/static pair table regressed fixed; unrolling helped modestly. Selecting destination refs before stores improved fixed materially. A large nine-digit specialization regressed; rejected. Immutable table emits const descriptor/backing correctly. Inlining experiments mixed, no blanket emitter policy justified. Omitting overwritten byte initialization helps diagnostically but remains insufficient and is NOT a language-contract change.

Assembly shows initialization before overwrite and descriptor reloads between stores; pointer caching alone did not reliably help. Do not claim one universal compiler defect. Algorithm shape, stable destination selection, initialization, and optimization visibility contribute. Next: faithful separate nine-digit and padded short writers in ordinary Lyric, rather than speculative uninitialized-buffer API.

Failures: regex assumed ++ instead of += 1 and stopped before measurement; guessed generated paths/temporary names corrected by inspection; append_n_digits was wrong for leading-zero widths, checksum failure caught it, corrected to append_c_digits/append_nine_digits; wrapper adaptation preflight failed before launch, corrected fail-fast; queue anchor preflight failed before any writes. Failed runs not counted.

Evidence ledger (ratios are within each run, not cross-session timings):

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-c-root-cause-ebnuyfbm`
  fixed: baseline=1.3563x, native=1.0000x, bulk=1.3553x, digits=1.3301x, pairs=1.0956x, zeros=1.3219x, arithmetic=1.3589x, small_reserve=1.3552x, output=1.0258x, combined=1.0249x.
  scientific: baseline=1.4974x, native=1.0000x, bulk=1.4995x, digits=1.4611x, pairs=1.1724x, zeros=1.4946x, arithmetic=1.5413x, small_reserve=1.4907x, output=1.1762x, combined=1.1700x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-c-scientific-2ualdzbu`
  scientific: baseline=1.5194x, native=1.0000x, pairs=1.1711x, width=1.5453x, move=1.4128x, pairs_width=1.2263x, pairs_move=1.0787x, all=1.1180x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-c-tail-loop-k5lss8b1`
  scientific: baseline=1.5015x, native=1.0000x, pairs=1.1567x, move=1.3926x, pairs_move=1.0544x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-pairs-56zcrup6`
  fixed: before=1.3584x, after=1.5411x, native=1.0000x.
  scientific: before=1.4825x, after=1.2000x, native=1.0000x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-pairs-cache-beth5a4n`
  fixed: candidate=1.5360x, native=1.0000x, cache=1.5788x, bulk=1.3827x, both=1.3332x, upstream_writer=1.2145x.
  scientific: candidate=1.2052x, native=1.0000x, cache=1.2045x, bulk=1.2104x, both=1.2182x, upstream_writer=1.0521x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-unrolled-ys8xqatn`
  fixed: before=1.3609x, after=1.4216x, native=1.0000x.
  scientific: before=1.4853x, after=1.1812x, native=1.0000x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-pairs-algorithm-jw6q6x5o`
  fixed: candidate=1.4496x, native=1.0000x, our_algorithm_raw=1.1446x, upstream_writer=1.0972x.
  scientific: candidate=1.1964x, native=1.0000x, our_algorithm_raw=1.1145x, upstream_writer=1.0717x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-refs-j7cpa75y`
  fixed: before=1.3632x, after=1.2337x, native=1.0000x.
  scientific: before=1.5018x, after=1.1925x, native=1.0000x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-refs-bulk-3ryfun78`
  fixed: candidate=1.2274x, native=1.0000x, bulk=1.2293x, upstream_writer=1.0908x.
  scientific: candidate=1.1763x, native=1.0000x, bulk=1.2103x, upstream_writer=1.0447x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-nine-tlm0fie3`
  fixed: before=1.3659x, after=1.4936x, native=1.0000x.
  scientific: before=1.4949x, after=1.4093x, native=1.0000x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-inlining-5g9z236u`
  fixed: candidate=1.2331x, native=1.0000x, inline_hint=1.5873x, forced_inline=1.1790x, upstream_writer=1.0947x, upstream_noinline=1.1732x.
  scientific: candidate=1.2054x, native=1.0000x, inline_hint=1.1980x, forced_inline=1.2048x, upstream_writer=1.0563x, upstream_noinline=1.1308x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-noinit-v_g04no_`
  fixed: candidate=1.2335x, native=1.0000x, noinit=1.1852x, noinit_inline=1.1171x, upstream_writer=1.1014x.
  scientific: candidate=1.1971x, native=1.0000x, noinit=1.1110x, noinit_inline=1.1153x, upstream_writer=1.0465x.


### Continued output investigation: byte initialization and fixed-width calls

The 10% gate remains unmet in ordinary Lyric. Production Ryu sources were not
changed by these trials. The compiler now emits guarded bulk zero initialization
for scalar-u8 ArrayResize growth, after reserve and before publishing length.
Other defaults, shrinking, cleanup, safe/unsafe guards, and debug sentinel
initialization remain on their original paths. Release build job1092 passed with
zero warnings/errors. New public `graders/ch27/byte_resize.py` passed all16
safe/unsafe × O0/O3 × ordinary/SoA × debug combinations (job1094), including
empty arrays, nonzero prefix preservation, dirty suffix shrink/regrowth, equal
size, and non-byte defaults. Full compiler regressions and Debug build are pending.
No performance benefit for the adopted production formatter is yet established.

The emitted byte loop interacts with digit-write structure: upstream's writer plus
bulk initialization stays narrowly within10% in one session, whereas restoring the
per-byte descriptor-updating loop worsens scientific. Replacing two-byte memcpy
with explicit byte loads/stores alone is nearly neutral. No new copy primitive,
uninitialized-array contract, blanket inline policy, or unsafe arithmetic assumption
was adopted. Separate helper dispatch and direct known-nine-digit calls did not
close the gap. Staging table loads before stores also did not. All library candidates
here passed fixed/scientific/general rational oracles before timings. The last two
use a frozen copy of the newly built Release compiler for BOTH tests and timings;
old template's frozen compiler was explicitly replaced. Timing receipts retain55
unchanged inputs; oracle receipts separately hash candidate/compiler/graders.

C growth-only diagnostic removed only impossible-in-this-helper shrink/drop
paths. It helped scientific but inlining interactions were mixed; no compiler
inference change follows. Untimed instrumentation in growth-control evidence
counted width9 at3876000/4130000 fixed calls and1652000/2618000 scientific calls;
zero blocks were rare. These are one instrumented executable invocation, not timing
samples or a claim its command-line argument changed compiled repeat counts.

Preparation failures1064,1069,1083–1085,1089–1090,1096 ran no tests. Emitter
preflights wrote nothing; repeatedly reconstructed anchors and mistaken switch/
function structures caused the failures, not established concurrent edits. Actual
emitter is string EmitArrayMutation with hasDefault/DefaultExpression. Successful
edit1092 used inspected source. No source or build result follows from the provider
HTTP520 report. Failed setup directories remain evidence.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-split-9uzbkg0t`
  fixed: before=1.3589x, after=1.4712x, native=1.0000x.
  scientific: before=1.4847x, after=1.4063x, native=1.0000x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-pair-copy-phexjhtn`
  fixed: candidate=1.2275x, native=1.0000x, upstream_writer=1.0945x, byte_pairs=1.0951x, initialized=1.1082x, initialized_byte_pairs=1.1795x.
  scientific: candidate=1.2034x, native=1.0000x, upstream_writer=1.0695x, byte_pairs=1.0644x, initialized=1.1612x, initialized_byte_pairs=1.1709x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-bulk-control-m7p9qd5p`
  fixed: candidate=1.2333x, native=1.0000x, upstream_writer=1.0947x, bulk=1.0978x, bulk_byte_pairs=1.0981x, initialized=1.1097x.
  scientific: candidate=1.2020x, native=1.0000x, upstream_writer=1.0548x, bulk=1.0956x, bulk_byte_pairs=1.0966x, initialized=1.1655x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-loads-bulk-r_57hwn_`
  fixed: before=1.3640x, after=1.2344x, native=1.0000x.
  scientific: before=1.4908x, after=1.2120x, native=1.0000x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-growth-control-lc114obc`
  fixed: candidate=1.2293x, native=1.0000x, grow_only=1.2175x, grow_inline=1.1285x.
  scientific: candidate=1.2349x, native=1.0000x, grow_only=1.1353x, grow_inline=1.1697x.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-direct-nine-qqj0sow_`
  fixed: before=1.3686x, after=1.2336x, native=1.0000x.
  scientific: before=1.5074x, after=1.2213x, native=1.0000x.


### Reduced nine-digit generated-C controls

Continued Bill's requested unsafe/O3 generated-C root-cause investigation. No production library edits or additional compiler edits in this slice. Both controls retain nine randomized measured samples after warmup, identical benchmark checksums, and before/after frozen-input hashes. These are diagnostic substitutions, not full-domain correctness acceptance.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-nine-reduced-6jpjxf4x`: fixed candidate 1.2231, native 1.0000, compact 1.2197, cache 1.2180, growth_compact 1.1239; scientific candidate 1.2002, native 1.0000, compact 1.2004, cache 1.1989, growth_compact 1.1285.
- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-nine-upstream-2mpwei3t`: fixed candidate 1.2271, native 1.0000, growth_compact 1.1235, upstream_nine 1.0926, upstream_both 1.0924; scientific candidate 1.1988, native 1.0000, growth_compact 1.1249, upstream_nine 1.1376, upstream_both 1.0814.

Compact digit stores and caching the destination pointer alone had negligible benefit. Replacing generic resize with growth-only reserve/zero-fill/publication removed substantial cost. Using upstream's exact nine-digit and padded short-block writers with that growth-only path reached 1.0924 fixed and 1.0814 scientific times relative to the native owned-result baseline in this session. Zero initialization remained present. This is not an ordinary-Lyric acceptance result.

Next investigate whether existing checked/unsafe arithmetic guarantees and IR identities permit proving append-only resize without changing language contracts. Do not remove general shrink/release semantics or infer stability across effectful operations. The byte-fill emitter change from the preceding slice still lacks final regressions.

Preparation failures: checkpoint extraction filename and several historical harness paths were inaccurate or unavailable; reads failed without modifying production. First reduced matcher expected temporary rather than symbol parameter names and found zero helpers before compilation. Corrected from actual source: declarations and assignments separate, static digit-table descriptor reached through local aliases. Failed setup produced no performance evidence.


### Unsafe non-overflow information controls

Diagnostic Clang `__builtin_assume` inserted only for the fixed nine-digit helper's ordinary unsigned length addition, retaining the generated general resize. First control assumes computed new length >= old length; second states old length <= UINT64_MAX - 9. Explicit wrapping operators are not candidates. Both completed nine measured randomized samples with matching checksums and frozen inputs; neither reaches the 10% target.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-nine-assume-emtcxnkx`: fixed candidate 1.2323, native 1.0000, assumed 1.1673, compact_assumed 1.1969, growth_compact 1.1189; scientific candidate 1.2016, native 1.0000, assumed 1.1447, compact_assumed 1.1448, growth_compact 1.1374.
- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-nine-bound-ydckkalw`: fixed candidate 1.2212, native 1.0000, assumed 1.1636, compact_assumed 1.1888, growth_compact 1.1135; scientific candidate 1.2102, native 1.0000, assumed 1.1365, compact_assumed 1.1247, growth_compact 1.1350.

Source inspection confirms `CheckedIntegerBinary` handles wrapping before unsafe dispatch, and ordinary unsafe unsigned addition emits C casts/addition without conveying its non-overflow precondition. The specification permits ordinary unsafe unsigned overflow not to wrap. A generalized backend hint is therefore plausible under the existing valid-input contract, but exploiting undefined behavior more aggressively is consequential and is being raised with Bill before production arithmetic changes. No hint has been added to production. Portable compiler support/fallback and safe/wrapping/non-integer behavior would need explicit tests.

Preparation: the first assumption matcher refused before compilation because emitted length passes through temporary copies and uses a different cast form. Actual resize-condition/new-length identity was then inspected and matched. Failed setup is not performance evidence. No live jobs remain.


### 128-byte doubling buffers and block publication

Bill confirmed unsafe has no bounds/overflow checks or assertions; ordinary non-overflow is already the contract, not a new permission. No production arithmetic hint was implemented. Bill proposed 128-byte initial capacity and doubling and directed borrowing upstream ideas to make dynamic arrays efficient.

Diagnostic C controls use formatter-local 128-byte/doubling reserve, paired digit writers, and publish length after writing the whole appended block. Other arrays retain their policy. The additional zero-padding control uses one capacity check and bulk fill. All retained nine randomized measured samples after warmup, equal checksums and unchanged frozen inputs. These are not full-domain correctness proofs.

- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-buffer-128-fn0ru1ym`: fixed candidate 1.2361, native 1.0000, upstream_both 1.0998, append128 1.1149; scientific candidate 1.2287, native 1.0000, upstream_both 1.0969, append128 1.0018.
- `/Users/bill/ensemble-edition3-cadence/tmp/ch27-buffer-zero-a1ndhv8g`: fixed candidate 1.2318, native 1.0000, upstream_both 1.1004, append128 1.1256, append128_zero 1.0562; scientific candidate 1.2094, native 1.0000, upstream_both 1.0896, append128 0.9998, append128_zero 0.9925.

Combined control meets the gate: fixed 1.0562x, scientific 0.9925x native elapsed time. Smaller initial allocation alone increased fixed cost slightly; bulk zero padding compensated. Thus allocation policy and block assembly must be evaluated together.

Ordinary-Lyric experiment uses 128 initialized working bytes, a used cursor, and doubling of initialized length, avoiding indexing beyond live storage or a new API. At completion/rounding boundaries truncate to used length. Scientific reuses collected as collection cursor, then returns to ordinary array length. All source edits remain disposable. Preparation attempts failed stale wrapper boundary and missing u64 suffix before tests. Candidate ch27-workspace-za5ni5s7 passed fixed oracle but failed scientific zero precision: broad replacement used the collection cursor for exponent append and overwrote suffix. Corrected that final call to ordinary append; fresh candidate ch27-workspace-buf7db_n runs under job1165. No timing from the failed candidate.


Workspace candidate ch27-workspace-buf7db_n completed job1165: all three fixed/scientific/general rational oracles passed, nine-sample frozen timing passed. Ordinary Lyric (not C replacement) measured fixed1.1276x and scientific0.9937x native. Fixed is still outside gate; scientific reaches parity. No production library adoption yet.

Generated-C zero-loop controls ch27-workspace-zero-c-3f8er2o8 passed receipts/checksums: fixed candidate1.1446/cache1.1367/bulk1.1322, scientific1.0201/1.0150/1.0103. Zero loop no longer explains the remaining fixed gap. Prepared /tmp/ch27-workspace-eight-experiment.py was syntax-checked but deliberately NOT executed because this control did not support spending another source trial there.

Next C control /tmp/ch27-workspace-block-c.py job1171 compares exact upstream padded block writer with unchanged workspace growth, compact growth with initialized bytes preserved, and both. No production arithmetic hints or additional compiler changes.


Workspace block/growth control job1171 completed at `/Users/bill/ensemble-edition3-cadence/tmp/ch27-workspace-block-c-q8tzfmnu`: exact upstream block writer alone fixed1.0814/scientific0.9863; compact growth alone fixed1.1394/scientific1.0235; both fixed1.1049/scientific1.0455. Candidate control fixed1.1411/scientific1.0140. Thus retain ordinary-Lyric workspace growth and focus on exact block structure, not a new array API or additional compiler changes. Ratios are same-session diagnostic medians, not source acceptance.

Prepared /tmp/ch27-workspace-exact-edit.py and -experiment.py. Source candidate translates upstream append_nine_digits and append_c_digits: nine-digit two four-digit groups with quotient reuse, zero branch, and short padded pairwise path. Shared room operation unchanged, destination references after growth, used cursor published after stores. Three rational oracles then timing run as job1177, evidence ch27-workspace-exact-akly9wx7. This is still disposable.


### Accepted compiler chapter; separate Ryu construction follow-up

Bill accepted Chapter 27 ("LTGM"), explicitly authorized committing all authored work, and will push. No push or installation by Cadence. Isolated candidate ch27-workspace-exact-akly9wx7 completed job1177: fixed/scientific/general rational oracles passed; nine randomized measured samples after warmup yielded fixed1.0720/scientific0.9868 native time. Both receipts passed; 55 stored frozen inputs freshly reverified. Candidate remains outside production, with no new reconstruction claim.

Bill specifically required every useful performance lesson to enter the Ryu codebook and student parity within10% upstream. Audit found conflicting prerequisites (Chapter23 commands versus Chapter27 builtin), four-limb-first teaching followed by a builtin patch, outdated per-block resize/reserve instructions, and Chapter6 explicitly saying speed is not required. Public benchmark scripts still hard-code O2 and text lacks unsafe selection. Follow-up must coherently teach builtin low/high order and adaptation, exact reciprocal, paired digits, initialized128-byte/doubling workspace, used cursor and truncation boundaries, overlap-safe mantissa assembly, and lessons from rejected experiments; provide matched unsafe/O3 executable speed acceptance with correctness prerequisite and retained samples/checksums. Do not demand our private layout or trigger an unauthorized student/reviewer trial. Lyric chapter owns compiler mechanisms; Ryu book owns port construction.

### Ryu workspace adoption and public acceptance tooling

After Chapter 27 acceptance and commit, adopted the isolated exact-pair workspace
candidate into common.ly, fixed_text.ly, and scientific_text.ly. The initialized
workspace starts at 128 bytes and doubles before destination borrows; used length
is published after writes, and truncation separates collection from rounding and
ordinary final assembly. No new buffer API or optimizer assumption was added.

Both public benchmark tools now expose matched optimization/unsafe options,
seeded randomized order, and retained generated artifacts. Short public smoke
runs passed compilation, execution and checksum checks; their two repetitions are
not performance acceptance evidence. The new performance.py requires matching
53-check numerical receipts and runs four unsafe/O3 owned-comparison workloads
with nine samples and 2,000 repetitions, enforcing each median ratio <= 1.10.
Receipt validation was corrected against run_all.py's actual layout-major order
and hashes helper; a retained stale receipt was correctly refused.

Fresh serial Debug/Release numerical campaign is running as job 1253, evidence
/Users/bill/ensemble-edition3-cadence/tmp/ryu-adoption-1pGCaC and log
/tmp/ryu-adoption-public.log. No final numerical or performance acceptance yet.
Source, graders, and compiler outputs remain frozen while it runs. Book revisions
make the builtin primary, teach exact paired writing and workspace transitions,
and replace optional speed policy with the required public gate. Human acceptance,
new review/reconstruction, and any follow-up commit remain separate boundaries.

### Adopted workspace: public numerical and performance gates passed

The public Debug/Release build-and-run_all campaign finished as job 1253, exit 0.
Evidence: `/Users/bill/ensemble-edition3-cadence/tmp/ryu-adoption-1pGCaC`.
Audit job 1303 checked the exact 53 names per configuration, all zero exit files
and present logs, candidate/grader before-after-current identities, and compiler
hashes. Audit preparation errors (nonexistent compiler path key, layout tuple
unpacking) were corrected against actual schemas; no numerical rerun was needed.

Public `performance.py` ran once, job 1305 exit 0, after numerical work ended.
Its receipt retains frozen inputs, nine randomized samples and 2,000 repeats,
generated programs, and matching checksums. All four <=1.10 ratios passed:
f32 core 0.8351659095, f64 core 0.9696694423, owned fixed 1.0808453740,
owned scientific 0.9899777787. Compact audit verified all nine positive samples
and recomputed medians; both benchmark exit files are zero. No retry-to-pass.
This is workload-specific evidence, not universal parity or a student trial.

Broader make test Chapters 1–15 is now running serially as job 1308, after timing,
with compiler/grader/Ryu source hashes frozen around the build-and-test recipe.
It covers the late accepted byte-initialization compiler change beyond Ryu.
Human acceptance, new review/reconstruction, and follow-up commit remain separate.

### Ryu follow-up final regression and walkthrough

The broader `make test` campaign completed successfully in Debug and Release
(job 1308, exit 0), with all 287 frozen compiler-source, grader, library-source,
and Makefile inputs unchanged. The saved cumulative receipt has `complete`,
`exit`, `unchanged`, and equal `before`/`after` maps; the external consumer initially
assumed different field names and failed before the walkthrough. The receipt
was audited using its actual schema, without rerunning the regression.

The exact Chapter 6 walkthrough then passed (job 1330), including expected stdout
and empty stderr. Its first invocation omitted the three required environment
variables and stopped before compilation; that setup-failure log and exit remain
separate from the successful receipt. The final output was `0.1`, `1.2`,
`1.25e+03`, `1.25e+03`, and `-0`, each on its own line.

Evidence remains under
`/Users/bill/ensemble-edition3-cadence/tmp/ryu-adoption-1pGCaC/`.
Together with both 53-check numerical campaigns and the single passing public
four-workload performance gate recorded above, this closes the planned automated
verification. The follow-up is ready for Bill's walkthrough and acceptance;
no new independent review, student trial, commit, push, or installation occurred.

Bill approved committing this follow-up after the verified results were reported
and requested discussion of Chapter 28 next. The agent executed the published
walkthrough; a separate human execution was not reported. This approval authorizes
the scoped local commit, not a push, installation, or new student/reviewer trial.
