# Ryu Lyric port provenance and status

This ordinary-Lyric adaptation implements binary32/binary64 shortest conversion
and fixed/scientific/general precision rendering. Reference verification, the two
reviews, and independent reconstruction are complete; publication and human
walkthrough acceptance remain separate. Historical development stages follow.

## Upstream

- Project: https://github.com/ulfjack/ryu
- Pinned revision: `4c0618b0e44f7ef027ebae05d2cc7812048f7c8f`
- Adopted license choice: Apache License 2.0, supplied as `LICENSE-APACHE`.
- `src/arithmetic.ly` adapts the split-word `mulShift32` algorithm in
  `ryu/f2s_intrinsics.h`; its Ulf Adams copyright attribution is retained.
- Translation changes: explicit float-to-string input bounds, checked intermediate
  arithmetic, explicit low-word extraction, and checked result narrowing. No
  alternate architecture-specific C path or string-to-float domain is adopted.
- Adopted binary32/binary64 shortest and precision algorithms, tables, and test
  vectors are detailed below and attributed in their source/importers. This does
  not adopt unrelated upstream `third_party` code.

The earlier cached upstream bundle's 19 recorded SHA256 values were recomputed
successfully before porting. This establishes agreement with the recorded fetch,
not independent publisher authentication. The Apache license copy has SHA256
`c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4`.

## Experimental compiler prerequisite

The initial reference experiment uses the frozen Chapter 23 Release compiler DLL
with SHA256
`34531f759baa93a4118138ba5c8c7619f19b48045057a036b55de50a81eb3095`
and its adjacent standard library. Chapter 23's independent reconstruction and
human acceptance are not established by this port's tests. No compiler changes
are authorized implicitly by a library failure.

## First arithmetic slice

`graders/arithmetic.py` is an external Python exact-integer oracle. The initial
four runtime layouts each passed 400 valid results and five intended runtime
rejections against the frozen Release compiler, using native-driver normal
optimization. There is no Debug-compiler or separate C O0/O2 matrix claim.

A disposable source mutation returning zero instead of the computed result
compiled and executed normally, then failed the byte-exact output comparison.
The actual source remained unchanged. This is a narrow grader-sensitivity check,
not proof against every plausible defect.

These are arithmetic checks only: no float conversion, shortestness, precision
rounding, performance benchmark, library reconstruction, release, or human-use
acceptance is claimed. Chapter 1 still needs its other arithmetic helpers and
normal completion workflow. All arithmetic checks are retained regressions.

The Chapter 1 published shell block was extracted and executed verbatim after
the initial matrix; all four invocations passed (400 results and five intended
rejections each). Development receipts: first complete matrix job5634,
zero-result sensitivity job5642, and published command block job5647. These
local receipt identifiers supplement, rather than replace, the public commands.

## Arithmetic extension

Adapted divisibility helpers from the same pinned f2s_intrinsics.h and integer
scale helpers from common.h. The five predicate removes only requested factors;
its nonzero domain remains explicit. The two predicate checks exponent < 32.
Jobs 5668 and 5670 passed 400 multiply/shift and 1,087 divisibility cases plus
seven intended rejections in every runtime layout. No benchmark or conversion
correctness claim follows. Scale-helper testing is a separate expansion; its
first harness attempt (5695) rejected an unsupported standalone scope block and
was corrected to distinct loop variables before execution.

## Scale-helper verification

Job 5696 passed all four runtime layouts: 400 multiply/shift, 1,087 divisibility,
7,801 exhaustive integer-scale comparisons and ten intended rejections per layout.
Job 5700 mutated only a disposable copy of pow5_bits to omit its final increment.
The program compiled and executed, and the oracle rejected wrong output; original
source hashes were unchanged. This is scoped defect sensitivity, not a complete
proof of Ryu or a performance measurement. All runs used the frozen Release
compiler and native driver optimization, not a compiler-Debug or C O0/O2 matrix.
Job 5701 independently checked all 55 inverse and 47 power factors in cached
f2s_full_table.h against exact integer scaling before adopting table data. The
inverse definition is floor-plus-one, including at exponent zero, not ceiling.

## Static table adoption
Binary32 static-table increment:
- Imported f2s_full_table.h at pinned revision
  4c0618b0e44f7ef027ebae05d2cc7812048f7c8f, SHA-256
  ec08e3a1993d29ed5cabd54c97f2bd7dcf9e5f7b61cf854502613d6634855fb3.
- tools/import_f32_tables.py checks the header hash, 55 inverse and 47 power
  entries, and exact integer formulas before emitting private static constants.
  Inverse rounding is floor plus one, including exact division at index zero.
- f32_scaling.ly adapts the two upstream scaling wrappers to explicit borrowed
  element access, checked index bounds, and existing bounded arithmetic.
- Jobs5714/5718: all four layouts with frozen Release compiler passed 400
  multiply/shift, 1087 divisibility, 7801 scale, 408 table outputs and twelve
  intended rejections per layout. Regeneration byte comparison, Python syntax,
  and tracked whitespace check passed. No Debug compiler or O0/O2 matrix claim.
- Initial grader-edit preflight5711 refused before writing; no test ran there.
- Shortest conversion, conditional extra-index reachability, performance,
  review, reconstruction and human acceptance remain unverified.

## Binary32 interval construction

`src/f32_interval.ly` adapts the finite-nonzero interval construction in pinned
`ryu/f2s.c`. It exposes a value-like scalar record, with checked encoding fields,
not a C output-pointer API. Sign and special values remain separate policy.
Jobs5741/5743 passed 1,929 rational-neighbor interval checks in each of four
runtime layouts using the frozen Release compiler and normal native optimization.
This is not decimal scaling, digit removal, shortestness or performance evidence.

The saved domain check `graders/f32_table_bounds.py` passed (job5735). Only
exponent fields 0/1/2 can suggest extra power index47; their minimum scaled
endpoint gaps are14/14/21, disabling the same-decimal-bucket guard. Initial
scratch check5732 used an unnecessarily weak width3 for fields0/1 and failed;
using their actual forced width4 established the bound. This mathematical
check does not certify the future candidate's implementation of that guard.

The table increment accidentally created a separate PROVENANCE record. Its
contents are preserved above; that filename now points to this canonical record.

Final interval checks5750/5751: 1,929 exact neighbor intervals plus three
intended LYR010 domain refusals in each of four runtime layouts. Disposable
lower-bound mutation compiled/executed and was rejected by the rational midpoint
oracle; original source bytes unchanged. No shortest-conversion claim.

## Binary32 scaling and shortest numerical conversion

Adapted pinned f2s.c into `f32_decimal_interval.ly` and `f32_shortest.ly`.
The ordinary value records separate numerical state from eventual sign/special/
rendering policy. Fixed-signature helpers retain checked arithmetic; no compiler
changes, native conversion backend or runtime table construction was introduced.
`f32_scaling.py` independently uses exact rational powers, checking all eight
scaled-state fields. Jobs5761/5764 passed4,039 cases in all four layouts.
`f32_shortest.py` searches exact rational rounding intervals by significant-digit
count, minimum distance and even parity rather than reproducing Ryu digit removal.
Jobs5764/5765 passed4,039 cases per layout;5765 additionally passed22,039 default-
layout cases. These use frozen Release/compiler native optimization, not a
Debug compiler or O0/O2 matrix, exhaustive enumeration or performance evidence.

Pinned `tests/f2s_test.cc` SHA256
4902239b121a39eb67c04b2c2d294aa4e75afa370f5ba8524ae863ec9145377c
is reproducibly adapted by `tools/import_f32_vectors.py`. Retain Ulf Adams'
Apache-2.0 attribution.61 assertions preserved with original text/source lines;
exact rational parsing avoids binary64-mediated literal rounding. Both upstream
conditional regression spellings remain. Initial importer assumptions failed on
unsuffixed0.0 (5774), then NAN macro (5776); neither failure published a fixture
or changed the grader. Actual special spellings inspected, corrected,5778 passed.

Jobs5779/5780 passed4,079 distinct inputs per layout, including56 finite upstream
assertions independently cross-checked. Five zero/special assertions remain
pending public rendering and are not counted as execution passes.5780 compiled
and executed a disposable rounding-threshold5-to6 mutation; the independent
shortest oracle rejected it, and original source bytes remained unchanged.

No final consumer API, f64 conversion, precision conversion, benchmark,
review/reconstruction or port acceptance is established by this milestone.

## Binary64 arithmetic and table adoption

`src/wide_arithmetic.ly` adapts the portable limb multiplication in pinned `d2s_intrinsics.h`, with value-like result pairs rather than output pointers. Low-limb extraction and middle-limb addition are explicitly modular; other arithmetic remains checked. `mul_shift_64` explicitly checks its 55-bit numerator, shift range 65..127, and fitting result. The simpler two-product formulation is used before considering shared-boundary optimizations.

Frozen Release compiler matrix job5794 completed all four runtime layouts: each passed 1,100 full products, 69,300 shifts, 746 fitting scaled products, and six intended assertion failures. Python full integers provide the independent oracle. Earlier job5790 covered only the prior product/shift contract; its terminal receipt was collected separately and is not evidence for the expanded helper. No performance claim or binary64 conversion result follows from these tests.

`tools/import_f64_tables.py` pins `d2s_full_table.h` SHA-256 `2618f6e5fae6c4443899b184efe3d08295dd267dc9f1a994c983c7caca59ebe6` at upstream revision `4c0618b0e44f7ef027ebae05d2cc7812048f7c8f`. All 342 inverse and 326 ordinary factors agree with exact integer formulas. Inverse factor i is floor(2^(bit_length(5^i)-1+125)/5^i)+1; ordinary factor i is 5^i scaled/truncated to 125 significant binary bits. Limb order is low first. Job5801 generated private immutable tuple arrays after verification. `src/f64_scaling.ly` borrows one tuple before reading its scalar fields; no whole-table value read is intended. Runtime table checks are a separate pending campaign at this record's creation, not implied by importer success.

Binary64 table runtime verification completed: job5803 default and serialized job5807 remaining three layouts all exited 0. Each run checked 1,100 full products, 69,300 pair shifts, 746 fitting full-factor scaled products, 2,672 table-wrapper results (all 668 indices × four numerators), and eight intended assertion failures. No allocation or performance measurement was made. The generated per-case table calls made this campaign slower than earlier loop-based arithmetic fixtures, but no timeout occurred; quiet output was not treated as failure or restarted.

Binary64 shortest implementation now begins in `f64_decimal_interval.ly` and `f64_shortest.ly`. It uses straightforward separately scaled bounds and single-digit removal, not upstream shared-boundary/two-digit optimizations. Python `f64_shortest.py` independently searches exact rational neighbor intervals with up to 17 digits; it does not yet include upstream binary64 fixtures. Oracle sanity checks passed 1, 2, 0.1, the least subnormal, and greatest finite encodings. First candidate run job5819 is pending at this record; oracle sanity checks are not candidate execution evidence.

Binary64 finite shortest results: job5819 default and job5821 remaining layouts each passed 18,375 independent rational-search cases; job5821 also retained binary32 4,079 cases/56 upstream assertions. `tools/import_f64_vectors.py` pins upstream `tests/d2s_test.cc` SHA-256 `bf5ac2ae6c54c172eee0c7e65b98f2ead6a2649d7614bbd867965e499037445b`, imports 132 assertions, preserves raw OR field assembly, and rounds each decimal sum operand before the sum. Job5825 cross-checked all127 finite expectations; five special/zero rendering cases remain pending. Revised job5826 passed18,465 distinct encodings per layout, all four layouts, terminal0.

Sensitivity job5828 compiled/executed a disposable `last_digit >= 5` to `>= 6` defect and the rational oracle rejected input13510798882111489 (got8900295434028807e-323, expected8900295434028808e-323). The outer wrapper then failed because it expected a nonexistent phrase. Corrected job5829 matched the actual numerical assertion and verified unchanged source hashes, terminal0. This is an executing numerical defect control, not a compile-error control. No f64 special rendering, precision, benchmarks, review, or reconstruction claim yet.

## Shortest text and fixed precision milestone

Added `src/shortest_text.ly`: original-width float/encoding entry points, signed
zero and specials, shortest complete fixed/scientific spelling (fixed ties),
lowercase signed exponent with >=2 digits, one selected owned output. Grader
`shortest_text.py` independently constructs both strings from rational shortest
oracles. Job5838 failed compilation at a direct byte-literal push (LYC306);
named typed ASCII constants avoid that frozen-compiler limitation. No compiler
change. Jobs5840/5841 terminal0:10690 encoding texts+3 float calls in each of four
layouts. `book/chapter-04.md` teaches this construction; no performance claim.

Added `precision_arithmetic.ly`: portable three-wide-product carry assembly and
base-2^32 reduction for exact shifted product modulo10^9. This intentionally
replaces upstream reciprocal optimization, pending measured cost. Job5849
completed positive cases but failed a diagnostic-wrapper grammar (`at` vs actual
`in` frames). Corrected job5851 terminal0 all4 layouts:1802 exact full-product
cases+2 intended LYR010 refusals each. No source weakening.

Pinned d2fixed_full_table.h SHA256
c505f1f21f5e4658196afd23df50f1ec4d048144095f73d92454705240a14547.
Job5858 independently reconstructed all1224 integer/3133 fraction factors via
exact modular formulas. `tools/import_precision_tables.py` preserves that audit,
checks pinned bytes/shape/offsets/limbs before writing `src/precision_tables.ly`;
job5860 emitted successfully. No unavailable upstream generator attribution.

Added `fixed_text.ly`: original binary64 fixed rounding, exact f32 widening,
precision u32 with u64 sizes/i64 rounding exponents, explicit borrowed table rows,
owned block output and tie-even carry. Job5866 default and5867 other3 terminal0:
2210 exact rational fixed cases+2 float API calls each. Tested precisions through
1080, including exact subnormal expansion/zero suffix. No shortest intermediate,
host printf, compiler edit, or claimed practical u32.max allocation. Chapter05
teaches arithmetic, modular factors, traversal, rounding, cleanup and limits.

All new evidence uses frozen Release compiler/native driver optimization, not a
Debug compiler or O0/O2 matrix. Scientific precision, upstream precision vectors,
mutation controls for new output, allocation/performance benchmarks, complete
walkthroughs, consolidated reviews and reconstruction remain unfinished. No
commit/publication/install. Current jobs all terminal; no live child.


## Scientific/general precision and upstream regressions

Implemented scientific block traversal and exact tie tests in scientific_text.ly; general_text.ly rearranges that once-rounded result according to the rounded exponent, without a second numerical rounding. Widened precision arithmetic avoids u32 increment overflow. Final output may still exhaust memory for huge precision; no practical u32-max allocation test or recoverable OOM claim.

Jobs 5876/5877: scientific 2,210 exact-rational encodings and two float API calls in each of four layouts. Jobs 5882/5883: general same counts plus intended precision-zero rejection in each layout. Initial grader edit 5874 used a wrong anchor, wrote no file, and its non-fail-fast shell attempted a nonexistent grader; fixed with actual source and fail-fast sequencing. Initial general run 5880 included precision zero among positives; corrected both valid fixture lists and added a separate strict LYR010 refusal rather than weakening the API.

Precision fixture import pinned tests/d2fixed_test.cc to freshly measured SHA256 a39eebf9f11087785556e917259e42dd2bc8626518dc8145c20b2e7938df7b9d. An initially unverified hash transcription was corrected before import. Earlier parser assumptions failed safely: nonexistent input_bits helper, three arrays instead of actual two, then omitted ieeeParts2Double form. No partial fixture was published. Inventory and exact supported expression decoding corrected the importer; unsupported forms still refuse. These are setup/process failures, not candidate numerical failures. Lesson: inspect actual input inventory/API and measure the hash before implementing adoption; fail-closed parsing alone does not excuse avoidable retries.

Job5896 imported all 5,491 assertions and cross-checked every expected result against exact rational oracles. Earlier rough 36k estimate was source-line count, not vector count. Only special spellings normalize; all numeric strings remain exact upstream expectations. Job5898 terminal0: all 5,491 assertions execute in each of four runtime layouts, using static input rows and one loop. No upstream C implementation is in the candidate.

Job5901 mutation controls: force fixed half-way rounding upward -> 0.13 instead of 0.12; change scientific threshold to six -> 2.22e-308 instead of 2.23e-308. Both disposable candidates compiled and ran before wrong-output rejection; real source hashes unchanged. All results use frozen Release compiler/native driver optimization, not Debug compiler, explicit O0/O2 matrix, exhaustive numerics, or performance evidence. No reviewer/student launched for the port yet.


## Allocation evidence and initial core performance

New allocations.py uses real malloc/realloc/free with an alignment-preserving private header, tracks live blocks/bytes and peak requested bytes, and instruments only the emitted candidate translation unit. It is not whole-process memory, allocator overhead, or universal leak proof. Job5908: scalar core all finite exponent fields plus subnormals had zero allocation calls; shortest 4, fixed 3, scientific 1257, general 1269 allocations, all released. Scientific/general counts exposed repeated whole-array copies at len expressions. Emitted C in the disposable /tmp/ryu-allocation-inspect workspace showed ly_array_copy then .length. This contradicts the cheat-sheet support claim; no compiler change was made. Local algorithm counts maintained alongside known-size block appends and a cached immutable length avoid repeated copies. They are temporary construction state, not a persistent duplicate array registry.

Job5912 after correction: core0, shortest4, fixed3, scientific4, general7 allocations; all released. Peak requested generated bytes 0/18/2474/3576/4021 respectively for these cases. Counts are observations, not blanket API guarantees; output parameters and fixture matter. Job5913 terminal0: scientific2210+2float, general2210+2float+zero refusal, all5491 upstream expectations, and allocation cases in allfour layouts. No compiler rebuild, target mutation during tests, or broad language-regression claim.

benchmark_core.py compares exact same deterministic finite encodings and checksums, cc C11 O2, in-process CLOCK_MONOTONIC timing excluding startup/compilation, one warmup and five alternating samples,2048 inputs*128repetitions. Results retain platform/compiler/candidate/upstream hashes. Job5916 safe AoS: Lyric/native median ratios1.961(binary32),2.427(binary64), checksums6341919714304/5288213970567982976. No speed win. Job5917 --unsafe-diagnostic (not default contract):1.973/2.470, same checksums. Disabling checks did not materially explain the gap; not proof of one alternative cause. Native uses its supported fast paths; Lyric currently uses portable limb arithmetic and one-digit removal. Recorded JSON files in evidence/. Core benchmark excludes text allocation, notation, precision conversion, and I/O. No full-format speed result yet.

## Package, hub, and owned-format measurements

Added `graders/benchmark_text.py` with identical finite encoded inputs and per-byte
checksums for Lyric owned fixed/scientific results versus native reusable-buffer
and native owned APIs. No timing threshold is a correctness requirement. Initial
16-repeat job 5922 passed matching checksums but was too short for the preferred
baseline. Job 5923 used 1,024 repeats and five samples: fixed median 73,738,000 ns
versus native owned 25,477,000 (2.8943x), scientific 48,159,000 versus 12,988,000
(3.7080x). Native buffered ratios were 3.3013x/5.2364x. JSON retains all samples,
hashes, toolchain, and input/checksum details. These results are slower, not a speed
win; source hashes precede the following declaration-only refactor.

Centralized six scalar-only value records and bodyless function contracts in
`src/common.ly`; generated tables remain immutable Common data companions.
Implementation files retain matching bodies. The first refactor preflight wrongly
expected seven records and refused before writing (job 5928). Its non-fail-fast
shell then checked unchanged source; that trailing success did not verify a change.
Inventory confirmed six; fail-fast retry job 5930 applied the refactor and passed
library checking. No compiler changes. Full 53-check campaign job 5932 is recorded
separately when terminal; intermediate passes are not cumulative success.

Added public README, Chapter 0, Chapter 6, retained inventory, and
`graders/run_all.py` with copied/frozen candidate and input hashes plus individual
logs/exit receipts. Clarified the six value records in text-rendered figures,
removed stale future/pending claims at their original teaching points, and replaced
the accumulated plan with one current work boundary. Exact Chapter-6 shell block
was extracted, syntax checked, and executed in job 5945: exit 0, stdout
`0.1\n1.2\n1.25e+03\n1.25e+03\n-0\n`, empty program stderr, temporary cleanup.
This is agent practical-use evidence, not human acceptance.

Read-only source self-audit identified compact one-line branches to expand and
incorrect license filename references in some comments. Corrections await the
live frozen campaign's terminal receipt; no source edits occur under that campaign.
Independent reviewers and reconstruction have not yet launched.

## Final source cleanup and license-path correction

The first cumulative campaign completed all 53 checks with unchanged hashes.
Single-line control flow was expanded with a token-preservation assertion, and
shared public preconditions were documented. The second campaign uses those inputs.
A checkpoint incorrectly named the existing license LICENSE-APACHE; fresh listing
showed LICENSE-Apache2. Its unchanged bytes were renamed to LICENSE-APACHE (same
SHA-256 recorded above), and LICENSE now points there. No license terms changed.

All six imported tables/fixture artifacts regenerated byte-identically from the
pinned cached inputs after attribution spelling cleanup. The first combined command
completed five comparisons, then failed because the author guessed the precision
fixture path; the exact `graders/fixtures/precision-upstream.json` comparison passed
separately. Local Markdown links and all package text newline/NUL/trailing-whitespace
checks passed. Timing records retain pre-Common source hashes; Chapter 6 now says so
explicitly rather than implying a new timing campaign.

## Final retained matrix before independent review

The cleanup matrix (job5953, `/tmp/ryu-retained-final-b`) completed exit 0.
All 53 saved exit receipts were independently checked as zero. Runner original and
copied candidate, grader, and compiler hashes stayed unchanged. This verifies the
Common/refactored and readability-cleaned source, not a new benchmark run.

## One code review and response

The single consolidated code reviewer found no concrete numerical, ownership, or
architecture defect in inspected paths, while limiting that judgment to source
inspection and sampled/directed evidence. Required readability corrections expanded
the shortest-renderer exponent-sign branch and allocation-instrumentation C branches,
preserving existing overflow/zero-size/refusal behavior. An initial author edit
preflight used the wrong anchor and stopped before writes; exact rereads corrected it.
The original review contains an incorrect compiler hash (`9e6537...`): fresh SHA-256
measurement and both final campaign manifests agree on `34531f...3095`, the unchanged
frozen baseline. This is a review-report error, not toolchain mutation. The reviewer
was stopped; no re-review was requested. Affected checks follow.

All eight affected post-review checks (shortest text and allocation instrumentation
in four layouts) completed exit 0, job6018, receipts `/tmp/ryu-review-fixes-a`.
Comparison with the final 53-check manifest confirms only `shortest_text.ly` and
`allocations.py` changed among candidate/grader files. An initial manifest audit
used a nonexistent key and was corrected from the actual schema before comparison.
No new full-matrix or performance claim is inferred from these focused results.

## One text review and response

The single text review requested explicit Chapter3 signatures for four binary64
numerical helpers and Chapter5's exact general-precision-zero failure contract.
Both were integrated at their construction points after source/grader inspection.
Author preflights refused guessed helper names; final signatures were extracted from
Common. A later heading mismatch left Chapter3 saved and Chapter5 unchanged; the
missing insertion was completed against its actual heading and both were verified.
No implementation or expectation changed; reviewer stopped without re-review.
Reconstruction remains pending.

## Independent reconstruction admitted

One fresh confined builder, `ryu-student-a`, began from an empty candidate with
68 hashed public input files: seven chapters, public README/API, graders/fixtures,
permitted importers, pinned upstream, and frozen compiler with adjacent stdlib.
Reference Lyric source, author repair diary, private reviews, and benchmark history
were excluded. The public provenance sheet contains only inputs/license/toolchain.
The builder owns all candidate code; the author may clarify or repair public
teaching/grader/setup, never supply or apply a target implementation. Required final
boundary is 53 retained checks, practical walkthrough, saved receipts/hash audit,
and declared benchmark evidence/limits. Reconstruction is running, not yet passed.


## Reconstruction closeout and commit boundary

The same independent builder completed all 53 required checks and the exact five-line
Chapter 6 walkthrough. Parent audit verified all 53 individual zero exit receipts,
68 unchanged public inputs, 154 receipt hashes, and actual final candidate hashes.
Benchmark records match that candidate. The student was stopped without a passing
rerun, source comparison, or promotion. The report records no requested implementation
assistance; parent audit used saved evidence, not a new candidate execution.

Correctness reconstruction did not reproduce reference efficiency: the student's
measured fixed/scientific/general controls allocated 5576/4809/4483 times, with
balanced tracked cleanup. Its short text benchmark measured approximately 207x and
587x native-owned time for fixed/scientific. No speed gate was specified. These are
student measurements, not reference timings; no general leak or portability proof.

Bill authorized committing the recent work. This does not authorize publication,
installation, or imply human walkthrough acceptance. The proposed follow-up compiler
fix-it chapters (explicit copying/default bounded borrowing, then named-owner moves)
are not implemented in this commit. The existing source and numerical evidence remain
a baseline for that work. See evidence/verification-closeout.json for exact manifests.

## Chapter 27 compiler prerequisite

The current `multiply_wide` adapter uses the general-purpose `mul_wide_u64`
compiler builtin, returning its low/high words as the existing `WideProduct`.
Numerical algorithms, tables, and public library signatures are unchanged.
The original Chapter 23 reconstruction evidence describes the portable Lyric
limb implementation, not this update. The compiler's native-wide and portable
limb paths do not constitute a native Ryu conversion backend.
