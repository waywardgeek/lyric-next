# Chapter 0 — Build a numerical library, not a plausible formatter

## Introduction

This book constructs an ordinary-Lyric adaptation of Ryu. A decimal that parses
back to the same float is not necessarily shortest, nearest among shortest answers,
or correctly rounded at an explicit precision. We will keep those obligations
separate and test them with exact arithmetic outside the implementation language.

The implementation remains a Lyric library, not a native Ryu backend. The current
compiler prerequisite is Chapter 28, including the general-purpose `mul_wide_u64`
builtin. The original reconstruction used Chapter 23 and portable Lyric limb
multiplication; its retained evidence describes that version, not this update.
Report further compiler limitations rather than quietly adding language features
or substituting native Ryu for the port.

## TL;DR

1. Read the [consumer contract](../README.md) and the Lyric coding sheet supplied
   with the compiler. Use the latter as a guide, not proof of a performance claim.
2. Build one candidate module across Chapters 1–6. Keep your work; do not restart
   with a fresh implementation at every chapter.
3. Use the pinned upstream inputs as permitted algorithm/provenance material.
   During independent reconstruction do not read the existing Lyric solution or
   private development notes. Public grader code and fixtures are readable.
4. Run the current and retained checks. A negative case passes only with its
   intended located diagnostic; a crash is not a valid refusal.
5. Finish with the full matrix, the practical walkthrough, and honest measurements.
   Slower-than-native output is a result to explain, not hide.

## Construction sequence

- [Chapter 1](chapter-01.md): bounded binary32 arithmetic and exact static tables.
- [Chapter 2](chapter-02.md): binary32 intervals, scale/rounding state, shortest digits.
- [Chapter 3](chapter-03.md): wide products and binary64 shortest conversion.
- [Chapter 4](chapter-04.md): owned shortest text, signs, specials, notation.
- [Chapter 5](chapter-05.md): decimal blocks, direct fixed/scientific precision, general notation.
- [Chapter 6](chapter-06.md): usable package, allocation evidence, timings, and practical use.

## Shared vocabulary and module shape

Use one module directory with package `std.ryu`. `common.ly` declares the value-like
records and bodyless callable contracts. Functional files supply matching bodies.
Generated `f32_tables.ly`, `f64_tables.ly`, and `precision_tables.ly` are immutable
Common data companions. They do not execute initialization code.

`WideProduct` is two integer limbs. `Binary32Interval` and decimal interval records
hold scalar endpoint/rounding state. `Decimal32` and `Decimal64` hold an integer
significand and a decimal exponent. These are values, not identities or owners;
there are no parent links or teardown relationships to invent. Text-producing
functions instead return owned arrays with ordinary value-copy and cleanup rules.

The plain-text record figures in Chapters 2 and 3 show scalar fields inside each
value-like record. They are readable without color or a diagram renderer. There
are no persistent model-to-model relationships in this library: the six records
contain scalars, table rows contain integer values, and local borrowed references
do not persist. This is the relationship inventory; do not draw ownership arrows
between successive algorithm stages. If a later design adds persistent object
links, update this inventory and depict each relationship once at its introduction.

Keep algorithms out of the declaration hub. Do not add a registry, service object,
callback bag, runtime table constructor, or native implementation dependency.
Read the complete later chapter's record/operation contracts before choosing field
names; those names are part of the public construction grader interface.

## Independent grading and retained inventory

The implementation language is Lyric; graders use Python and exact integers or
fractions. Small emitted-C allocator/timing adapters observe the real candidate;
they do not contain the conversion algorithm being graded. Fixtures are not hidden
answers. Never edit a grader or expected result simply to make a candidate pass.
Report a suspected grader/setup error to the orchestrator, who owns amendments.

All of these checks are **retained**; there are no chapter-only exceptions:

- RYU-SETUP: `environment.py` — candidate replacement, unchanged installation,
  environment fingerprint sensitivity, and a real diagnostic from supplied source.
  Run separately before the numerical campaign; it is not one of its 53 checks.
- RYU-1: `arithmetic.py`, `f32_table_bounds.py` — products, divisibility, scale
  helpers, every table entry through its wrapper, and conditional index bounds.
- RYU-2: `f32_interval.py`, `f32_scaling.py`, `f32_shortest.py` — exact midpoint
  geometry, intermediate state, minimal decimal digits and nearest/even selection.
- RYU-3: `wide_arithmetic.py`, `f64_shortest.py` — full products/shifts, binary64
  tables, and independent rational shortest search with imported regressions.
- RYU-4: `shortest_text.py` — exact owned text, signs/specials, notation and float APIs.
- RYU-5: `precision_arithmetic.py`, `fixed_text.py`, `scientific_text.py`,
  `general_text.py`, `precision_vectors.py` — exact product reduction, rational
  rounding, precision refusal, float APIs, and every imported precision assertion.
- RYU-6: `allocations.py` — allocation-free numerical core and balanced tested
  owned-result cleanup using real counted allocations.

At an intermediate chapter run all introduced suites in the four layouts shown by
its exercises. At final completion use `graders/run_all.py`; it runs the union of
these obligations. The source/data coverage is sampled except for explicitly
exhaustive bounded helper domains and imported fixture inventories. No full binary32
or binary64 exhaustive claim follows.

## Exact final command and completion

Prerequisites: Python 3, C11 `cc` on PATH, .NET 10, an absolute compiler DLL path with
its matching adjacent stdlib, and writable disposable storage. No network access
or package installation is needed. Run from the repository root (the directory
containing `third_party/ryu`). Supply your own candidate module, not the reference:

```sh
: "${CANDIDATE:?Set CANDIDATE to your module directory}"
: "${DOTNET:?Set DOTNET to the .NET executable}"
: "${COMPILER:?Set COMPILER to lyric.dll}"
: "${RECEIPTS:?Set RECEIPTS to a new directory}"
python3 third_party/ryu/graders/environment.py \
  --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER"
python3 third_party/ryu/graders/run_all.py \
  --candidate "$CANDIDATE" --dotnet "$DOTNET" \
  --compiler "$COMPILER" --receipts "$RECEIPTS"
```

The runner makes a disposable candidate copy, serializes all suites, preserves
merged logs and exact exit codes, and verifies candidate, grader, compiler, and
consumed standard-library environment hashes.
Numerical success requires all 53 checks, final exit zero, and `complete: true`
in the manifest. Final acceptance additionally requires Chapter 6's performance
protocol: Debug and Release numerical receipts, then matched unsafe/O3 measurements
with all four workload medians at most 1.10 times the corresponding upstream
median. Numerical correctness comes first; a timing checksum is not its substitute.
A partially completed directory is evidence, not completion; use a new receipt
location after an authorized correction. Do not rerun a healthy live campaign.

Compilation must succeed silently. Executions compare exact stdout bytes and exit
status. Refusals require the published error code/message/location and permit only
recognized stack-frame continuation lines. Read each grader for the exact contract;
there is no whitespace or numeric-tolerance blanket normalization.

The original reconstruction used an older frozen compiler: contextual byte
literals failed in one renderer call, and repeated `len` observations copied some
array values. Those are historical observations, not current Chapter 28 compiler
requirements. Typed ASCII constants remain clear; the current workspace cursor
tracks completed output within initialized storage, not a workaround for copying
on `len`. Chapter 6 separates that history from the current unsafe/O3 performance
protocol. Unsafe timing never substitutes for the required numerical checks.

## Take it for a Spin

Follow Chapter 6's disposable consumer walkthrough once you have built the API.
It uses only your candidate and compiler, prints exact expected text, and cleans up
its temporary directory. This practical use is separate from the graders. Human
acceptance is also separate from an agent running the walkthrough.

For an independent trial, stop after the required passing boundary and return
receipts, source hashes, questions, and teaching feedback. Do not automatically
launch a second reconstruction, promote your candidate, publish a release, or
install anything. The owner decides acceptance and any follow-up work.
