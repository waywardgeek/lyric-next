# Chapter 28 — floating-point standard-library integration (accepted)

Bill authorized completing float formatting and approved promoting the canonical
Ryu package to `std.ryu`. No new reviewer/student trial or commit is authorized.

## Design and demonstrated slices

- `third_party/ryu/src` remains authoritative. Build/publish maps its 18 Lyric
  files and Apache license into `stdlib/ryu`. `std.format` imports the sibling
  directory and aliases `std.ryu`; standard packages are automatically loaded.
  Import strings are paths, not dotted package names. An outside-repository
  installed-library smoke passed after correcting that initial misconception.
- Typed `format_f32`/`format_f64` helpers preserve original width and delegate
  numerical spelling to Ryu. Existing `pad_number` owns sign/alignment/padding;
  IEEE exponent bits disable zero padding for nonfinite values. No native
  formatting backend, new IR opcode, or duplicate numerical implementation.
- Both interpolation and `to_string` bind typed helpers. Shared lowering keeps
  eager field capture and passes presentation, precision, sign, width, alignment,
  zero padding. Omitted presentation with precision means general formatting;
  omitted both means shortest. Existing float-option rejection rules remain.
- NaN's stored sign is hidden, but explicit plus/space formatting still applies.
  This corrects an earlier conversational summary; it follows the existing spec.
- Independent graders stage a disposable compiler runtime/stdlib and replace
  only stdlib/ryu with their supplied candidate. A deliberately invalid candidate
  marker produced the expected diagnostic naming that file, demonstrating that
  the bundled implementation cannot silently mask candidate input.

## Focused evidence (not final chapter acceptance)

Release build passed with zero warnings/errors. Four public-interface smoke lines
matched. Chapter 22 semantic admissions/rejections: 37/37. Expanded formatting
execution: 13/13, including float width, ties-to-even/default precision, nonfinite
padding, negative zero, and capture order. Staged arithmetic: 400 multiply/shift,
1,087 divisibility, 7,801 scaling, 408 table comparisons and 12 intended rejections
passed (job 1409; /tmp/ch28-formatting-corrected.log and
/tmp/ch28-staged-arithmetic-corrected.log).

Failed preparations are not test passes: stale anchors sometimes saved an earlier
file before refusal; a C# interpolation spelling in a Lyric smoke and a global
initializer in a fixture failed before meaningful execution. Staged arithmetic's
negative fixtures initially retained an obsolete directory import. These setup
errors were corrected without weakening numerical assertions. Inspection, not
reconstructed function signatures, determined actual lowering argument order.

## Still required

Finish candidate-staging verification across all numerical/benchmark consumers,
write Chapter 28 construction teaching and update direct-call instructions/spec
status, inspect static and ownership behavior, run frozen Debug/Release/layout
numerical and cumulative campaigns and public performance acceptance, then report
human walkthrough/acceptance separately. Earlier Chapter 27/Ryu receipts do not
certify these integration changes. No new commits, installs, or pushes performed.


## Candidate environment and construction teaching

Migrated all 15 numerical/benchmark consumers to disposable compiler staging.
The candidate replaces the staged `stdlib/ryu`; direct clients alias `std.ryu`
rather than importing another physical copy. Arithmetic and shortest oracles
passed (shortest: 10,690 renderings plus three API calls). Other migrated consumers
still await the complete frozen campaign.

Added a compiler-environment fingerprint covering consumed managed runtime files
and standard-library content, excluding replaced bundled Ryu. Numerical receipts
record before/after environments; performance rejects absent or stale environments.
The new retained `graders/environment.py` passed filesystem replacement/isolation,
fingerprint sensitivity, and a real malformed supplied-candidate diagnostic.
Its first attempt passed a nonexistent staging root and failed before compilation;
corrected fixture creates the root as the helper's existing contract requires.

Chapter 28 construction draft now explains typed dispatch, existing padding,
package/path distinction, and independent staging. Direct-use Ryu documentation
uses the installed package, while candidate checking remains explicit in graders.
The exact extracted Chapter 28 walkthrough passed with expected four-line stdout
and empty stderr (job 1435). This is agent execution, not Bill's personal walkthrough.

Added `--unsafe` to the retained formatting runner's actual positional-command
interface. An initial invocation incorrectly used named SDK/DLL options and ran no
fixtures. Corrected eight-mode Release run (job 1430) passed all 13 cases in each
of safe/unsafe × ordinary/SoA/debug/both layouts. Frozen Debug/Release numerical
campaign job 1438 is running in
`/Users/bill/ensemble-edition3-cadence/tmp/ch28-numerical-5oprpp1p`;
both builds passed. Numerical completion and renewed performance remain pending.
No final acceptance is claimed.

## Numerical audit recovery

Debug's full 53-check campaign completed successfully. Original outer job 1438
then failed its audit because the wrapper invented underscore-separated/reversed
check names. Actual names are `table-bounds`, followed by `layout-suite` in the
runner's declared order. Release had not started. Recovery preparation also
incorrectly assumed outer `source_hashes`, a persisted environment map, and per-check
`exit` fields. Actual outer source map is `before`; each check has `exit_code`.
These were orchestration failures, not numerical failures; no successful suite was
rerun. Recovery job 1489 verified all 53 Debug exits/logs, candidate/grader/DLL and
consumed environment hashes, plus the original source map, then started Release.
Debug's own manifest retains its before/after compiler environment; the original
outer wrapper had held its environment map only in memory. Recovery explicitly
saved Release's current environment before launching its first campaign.

Recovery job 1489 completed with exit zero: Debug and Release each passed all 53
checks. Both manifests are complete, every saved check exit is zero, and candidate,
grader, compiler-environment and original frozen source identities were audited.
The combined receipt records `complete: true`, `passed: true`, and the audit recovery;
Debug was not rerun and Release ran once.

The broader wrapper (job 1477) has now started cumulative checks, followed serially
by the Chapter 25 matrix, Debug's eight formatting modes and the four retained
regression suites. Results are in
`/Users/bill/ensemble-edition3-cadence/tmp/ch28-followup-3si2c0_z` and remain pending.
Job 1499 waits for that wrapper's successful receipt before invoking the public
performance gate once. Timing has not started. The staging grader has a harmless outdated
"optional" comment describing its mandatory real-compiler probe; frozen grader
inputs were not changed merely to polish that comment during numerical execution.

## Cumulative regression blocked after numerical success

Follow-up job 1477 terminated with exit 1 at its cumulative prerequisite. The
cumulative runner preserved unchanged frozen source inputs, but Chapter 11's
`generic-discovery-depth-boundary-reuse` timed out after 30 seconds while the Debug
compiler emitted C. This is not an expected rejection or a passing regression.
The later matrix, Debug formatting modes and retained suites did not start.
The dependent timing waiter (job 1499) was explicitly canceled before timing.

A bounded diagnostic (job 1524) retains the exact valid 1,024-level specialization
fixture and times Debug and Release serially with a separate 180-second diagnostic
limit. It does not change the public grader's 30-second contract. Cause remains
under investigation; no timeout weakening or compiler fix has been applied.

Diagnostic job 1524 completed: current Debug emitted the fixture successfully in
74.021 seconds; current Release took 62.970 seconds, both with empty stderr.
Control job 1529 used the exact same Debug DLL and fixture in a disposable runtime
copy, restoring only committed `stdlib/format.ly` and removing bundled `stdlib/ryu`.
It completed in 5.364 seconds with empty stderr. Evidence, copied inputs and emitted
C are retained at
`/Users/bill/ensemble-edition3-cadence/tmp/ch28-generic-timeout-rs6tlycs`.
This isolates a substantial cost to the integrated library environment, not yet a
specific compiler phase. Measurements are single diagnostic samples, not a general
benchmark. Public test deadline remains unchanged; no production fix applied.

The current Debug `--check` diagnostic took 73.401 seconds with exit zero and no
output, locating almost all observed cost before lowering/emission. Inspection of
`Semantics/LifetimeEffects.cs` found its fixed-point loop rebuilds/solves every
function each round. A deep call chain repeatedly processing unrelated Ryu bodies
is the leading hypothesis; round counts have not been instrumented, so that cause
is not yet proven. A bounded compiler-performance repair is proposed; no scheduler,
diagnostic order, public deadline or production implementation has changed.

## Lifetime convergence repair after integration regression

Bill authorized a bounded compiler-performance repair. Disposable instrumentation retained at `/Users/bill/ensemble-edition3-cadence/tmp/ch28-lifetime-profile-vdv2hyuj` confirmed 1,027 complete sweeps over 1,106 function bodies, usually gaining only one changed summary per round. Convergence consumed 71.78 seconds of 72.39 seconds total checking. This is measured evidence, not merely the earlier hypothesis about checking cost.

The isolated alternative alternates complete forward/reverse sweeps. It required five sweeps, 0.56 seconds convergence and 1.17 seconds total checking on the identical fixture. Production `LifetimeEffects.cs` now uses a local list of existing function references and reverses it after each convergence sweep. All authoritative summaries, complete visitation, unchanged-sweep termination, preparation/finalizer checks and final diagnostic order remain unchanged. Inspected summary updates only add set members or turn flags true. No dependency scheduler, persistent model state, timeout increase or checker bypass was introduced. Arbitrarily ordered graphs may still require multiple rounds; this is not a complexity guarantee.

Offline Debug/Release builds and the unchanged Chapter 11 grader passed in each configuration: 17 execution cases and 10 intended rejection cases, including the original 30-second depth-boundary/reuse test. Evidence is located by `/tmp/ch28-sweep-checks-path`. The first instrumentation anchor and first orchestration-preparation anchor refused before writes/builds; corrected scripts used literal current source. Diagnostic experiments were serial and disposable, not production instrumentation.

Broader compiler regressions and fresh numerical validation against the changed compiler are next. Previous numerical success remains historical evidence for its original DLL, not certification of this repair. Performance timing remains blocked until renewed correctness is complete. Chapter 28 teaches the convergence reason alongside automatic package integration; human acceptance, commit, push and installation remain separate.


## Human review and printed-book repair

Bill reviewed Chapter 28 and ran its walkthrough, reporting both LGTM while the renewed automated campaigns were running. This establishes that human-use acceptance; renewed compiler/numerical/performance verification remains separate and pending.

Bill also reported `make book` failing on Chapter 28. Reproduction failed because default Poppler reading-order extraction dropped the printed line-end hyphen in “Floating-Point,” so the extracted heading did not match its TOC title. Layout-preserving extraction retains that hyphen; `first_line` now joins word-hyphen-newline-word without removing punctuation globally. The accepted chapter title is unchanged. Added a wrapped-title identity check and a real-PDF extraction regression. All 15 print tests passed, and `make book` completed with 30 TOC references validated and 140 reading-PDF links preserved. Logs: `/tmp/ch28-book-build.log` (original failure) and `/tmp/ch28-book-build-fixed.log` (success). Two patch preflights refused before writes; the first test attempt used a nonexistent helper and was corrected to actual `first_line`/`build_map` interfaces before the successful run. No compiler or grader input was changed for this print repair.

## Acceptance and nonblocking verification boundary

Bill accepted the chapter text and personally ran its walkthrough successfully.
He subsequently explicitly authorized completing acceptance and committing the
chapter without waiting for the long regression campaign. The print repair passed
all 15 print tests and `make book`. The convergence repair passed the unchanged
generic suite in Debug and Release; the earlier 53-check numerical passes precede
that repair and do not certify the current compiler.

At this commit boundary, the renewed cumulative campaign is still running. Later
matrix, retained, numerical and performance results remain pending, not passes.
The existing campaign is not restarted; a delegated verification monitor audits
its receipts and runs the public performance gate once after correctness succeeds.
Failures will be recorded and corrected in follow-up work, without concealing the
accepted snapshot's evidence limits. No new reviewer or student trial was run.

Future long verification campaigns run in isolated sub-agent workspaces against
frozen snapshots rather than blocking interactive development. This changes
execution and acceptance timing, not test expectations or the duty to report failures.

## Post-acceptance package visibility repair

The background Chapter 25 matrix exposed `qualified-global-owner`: its application
package `state` collided with the local receiver `state` in the automatically
loaded Ryu library. Recognition previously searched all loaded packages before
checking availability, so an importer could change dependency lexical resolution.
Bill approved a visibility-based contract correction: only a package with a source
module available to the referring file competes with lexical qualifiers. Visible
collisions remain errors; selected members retain module/privacy checks. Aliases
do not grant availability. The specification and Chapter 17 now teach this rule.

The implementation uses existing package source memberships and module/import
relationships, without a new cache. A first focused run built cleanly but exposed
an error-reporting regression in `enum-indirect` (LYC306 instead of LYC302). The
first attempted correction imposed LYC302 uniformly, but `qualified-no-import`
requires its existing context-specific diagnostic instead. The final correction
bypasses unavailable packages only for actual lexical receivers, preserving the
original invalid-package/member path when no lexical alternative exists. This
retains caller-specific diagnostics and unknown-name lookup. The new Chapter 17 positive fixture exercises an importer's `package state`
against a dependency's local `state`; existing visible ambiguity and indirect
access refusals remain mandatory. Focused rerun is pending at this entry.

Bill authorized an isolated full-book test campaign without blocking Chapter 29.
Worker `ch28-full-book-visibility` owns that validation, not implementation; its
snapshot must include the final corrected source. No broad pass, timing result,
new commit, or installation is claimed by this repair record.

Focused final verification: job 1907 exited 0; offline Release build clean, Chapter 17 package checker passed 128 scenarios plus two emitted-C executions, and Chapter 25 transfers passed all 12 cases including qualified-global-owner. Existing diagnostic expectations were preserved. Full-book worker released to snapshot this final source; broad results remain pending. The resolver-only patch and spec/Chapter 17/grader updates were carried into the unfinished Chapter 29 worktree without replacing its generic changes.
