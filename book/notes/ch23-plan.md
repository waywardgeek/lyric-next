# Chapter 23 planning notes: immutable static data and float bits

Status: Chapter 23 reference implementation and published focused checks are complete; retained regression verification is running, and reviews, student reconstruction, and human acceptance remain pending. See ch23-development.md for actual evidence and limits, and chapter-23.md for the public construction contract. Historical probe and proposed-library notes below are not claims about current verification. Chapter 22 is accepted and committed as 700b93e614c8a9255a3c3c07e1fca4df882aab37; Bill reports it pushed. These notes do not authorize a commit, download, publication, installation, or deployment.

## Purpose and agreed sequence

Chapter 22 supplies real byte, bool, and integer formatting, eager field capture, owned byte results, and ordinary formatted file I/O. Floating-point formatting is an explicit unfinished capability, not placeholder output.

Bill approved the revised boundary after Chapter 22 acceptance:

1. Chapter 23 implements and teaches recursive immutable static data plus `f32_bits(f32) -> u32` and `f64_bits(f64) -> u64`. Complete its own verification, reviews, student reconstruction, and human acceptance independently of a numerical library.
2. After that accepted compiler baseline, separately scope an autonomous ordinary-Lyric Ryu port with its own executable codebook, provenance, independent numerical checks, benchmarks, and fresh student reconstruction.
3. A later language chapter integrates the accepted, pinned library. Its student receives the dependency read-only rather than re-porting Ryu.
4. That integration chapter replaces Chapter 22's chapter-only float-formatting rejection checks with success checks. Chapter 23 retains those rejection checks because it does not implement float formatting.

The following numerical-library and integration notes are future coordination material, not Chapter 23 requirements. No numerical port or website implementation starts under this chapter's scope.

## Immutable static data: agreed declaration direction

The immediate need is efficient, readable numerical tables without runtime initialization, lazy global state, a Tables object passed through every call, or giant generated switches.

The accepted direction includes scalar constants and byte strings, plus recursively eligible arrays, tuples, and structs. Initially exclude managed object handles, borrows, native pointers, and runtime construction. Bill approved module-level `const name: Type = expression;` and `pub const` using existing package visibility. Initializers support literals, eligible aggregates, other constants, and a deliberately small checked operation subset; the precise subset will be specified through bounded examples, not arbitrary function execution.

Required behavior:

- Static read-only backing, including nested data, with no runtime initialization, allocation, reference counting, or shutdown sweep for the constant itself.
- Explicit read-only borrowing accesses stable storage without copying it.
- An ordinary value read preserves Lyric's independent recursive value-copy semantics; it must not expose writable shared static backing.
- Writable acquisition is rejected. Static descriptors and backing must never enter normal owner cleanup as though they were heap-owned arrays.
- Eligibility is checked recursively. Reject constant dependency cycles and unsupported expressions rather than inventing an arbitrary compile-time interpreter.
- Constants do not silently change inert mutable globals or introduce import-order side effects.

The compiler must represent the distinction between borrowed static storage and an owned value copy explicitly enough that ordinary lowering and cleanup remain correct in every runtime layout. Inspect the actual canonical symbols, semantic facts, IR ownership operations, and emitter before selecting that representation; this note does not prescribe new fields or opcodes.

Keep language constant eligibility distinct from the native ABI. A constant array descriptor is not a C inline array or a char pointer. Existing narrow native struct eligibility does not automatically expand to tuples, arrays, bools, or managed data.

### Existing array lesson to retain

Do not globally turn indexed value reads into borrows. Evaluation can require a container snapshot before an index expression mutates the original array. The existing explicit spelling `let cell = const ref words[index];` selects read-only element storage without copying the whole table. Chapter 22's student needed this syntax explained: `for ref` requires writable access and is not a read-only traversal form. Teach indexed read-only acquisition at its construction point, not merely the instruction to 'borrow each element.'

## Narrow float representation prerequisites

Approved operations `f32_bits(f32) -> u32` and `f64_bits(f64) -> u64` expose original-width representation, not numeric casts or arbitrary pointer reinterpretation. Reverse bit construction and general reinterpretation are outside the initial scope.

The earlier fixed-size C memcpy probe checked four patterns on Apple Clang 21 ARM64 and optimized to register moves. That is local probe evidence only, not implemented Lyric support or a portable representation guarantee. Specify and verify the binary layout/bit interpretation needed by the algorithm, separately from Chapter 21's arithmetic-format guards. Avoid unsafe aliasing and hidden widening of f32 to f64 before conversion.

Portable 64-by-64 multiplication can use 32-bit halves and u64 operations; u128 is not an established prerequisite. Inspect overflow, shifts, and boundary behavior in the actual port rather than adding a new integer type speculatively.

## Numerical library and presentation boundary

Use the approved formatting section of `lyric-language-spec.md` as the contract; these notes are not a replacement specification.

Important obligations include:

- Original-width f32/f64 shortest round trip, minimum significant digits, closest exact candidate with ties to even, then the specified fixed/scientific length choice.
- Explicit f/e/g precision with exact binary rounding, not shortest-string conversion followed by another rounding step.
- Locale independence and independence from ambient floating-point rounding mode.
- Negative zero, subnormals, finite endpoints, infinities, and NaNs; specified exponent spelling, special-value spelling, sign handling, and precision defaults.
- Checked sizing and a deliberate policy for the full public u32 precision range. Upstream signed-position assumptions must not silently narrow the language contract.

The numerical library owns conversion algorithms and their tables. Lyric's standard formatting layer owns interpolation integration, alignment, width, sign/padding policy, and output assembly. Final API boundaries must make this separation practical without redundant allocation or duplicated conversion policy. The library's API is not finalized here.

Continue using canonical semantic binding and checked library signatures. Preserve Chapter 22's rule: capture every field exactly once, left to right, before conversion and assembly; later propagation must use ordinary cleanup. Formatting produces a fresh byte value and performs no I/O. Subsequent write_all can partially fail; interpolation offers no atomic external-output guarantee.

## Upstream provenance and adoption

The audit examined Ryu revision `4c0618b0e44f7ef027ebae05d2cc7812048f7c8f`:
https://github.com/ulfjack/ryu/tree/4c0618b0e44f7ef027ebae05d2cc7812048f7c8f

That is an audit pin, not an accepted Lyric release. Reconfirm the selected files and checksums at adoption. Preserve Ulf Adams/upstream attribution, choose the offered Apache-2.0 license as agreed, retain applicable license/NOTICE material, and mark translation, revision, and intentional differences. Do not casually import separately licensed third_party material.

The approved direction isolates adapted algorithms/tables under third_party/ryu, with standard-library policy/integration separate. The eventual dependency must remain usable in a relocated compiler installation. No production port or measured performance advantage has yet been established.

## Development and verification plan

Build small working increments and independent visible graders alongside them, then write the construction teaching from demonstrated behavior. The exact increments follow source inspection, not this provisional outline.

For constant data, check recursive admission/rejection, cycle diagnostics, immutable acquisitions, independent writable value copies, nested cleanup, and actual absence of runtime initialization/ownership traffic on borrowed static reads. Distinguish source/emission evidence from executed ownership behavior.

For numerical conversion, use upstream vectors where licensing permits, independently checked boundary/tie cases, and a trustworthy comparison strategy. Round trip alone does not establish shortest output or correct tie selection. Include precision conversion, original-width f32 cases, specials, negative zero, and ambient locale/rounding controls where supported. Preserve meaningful defect-sensitivity checks.

Measure numerical core, allocation/assembly, complete formatting, and relevant native baselines separately. Report toolchain, platform, optimization, input distribution, output equivalence, and memory measurements. Ryu is a leading candidate, not a predeclared speed winner; host printf or std::to_chars is not automatically a contract-equivalent oracle.

Before integration acceptance, run the applicable retained suites plus new checks in the required configurations/layouts. Public commands must be executed verbatim. Chapter 22 exposed nonexistent command paths despite successful individual runs; validate the published interface, not only remembered invocations.

Keep the numerical library's tests/codebook separate from compiler integration graders. State exact dependency revisions and student access boundaries. Follow normal one-code-review, one-text-review, and fresh-student stages for the agreed chapter scope, without inventing extra post-success campaigns. Human walkthrough acceptance remains distinct.

## Separate infrastructure direction—not Chapter 23 teaching

Bill clarified that website construction and publication do not belong in the language codebook yet. lyriclang.org is infrastructure for distributing Lyric libraries that other codebooks can depend on. Build its own executable codebook alongside its working implementation, rather than adding website-building obligations to Chapter 23. These planning notes retain the connection for coordination only; this section is not intended as Chapter 23 manuscript material.

Bill suggested that this deferred numerical library become the first library on lyriclang.org; Cadence recommends it. The domain is lyriclang.org, not lyriclang.io. The discussion was informed by Bill's supplied Lyric Library Ecosystem Roadmap; this section records the project-relevant proposal rather than importing a website implementation mandate.

It is a useful first example because it has a real consumer, bounded numerical behavior, measurable costs, upstream provenance, and a meaningful executable codebook. It can demonstrate a library as code plus contract, construction knowledge, and scoped evidence.

Proposed initial release page, only after library acceptance:

- Purpose, API, a small runnable example, and supported compiler/platform revisions.
- Pinned source release/archive and integrity hash.
- License, upstream mapping, owner/maintenance contact, and intentional differences.
- Codebook, public graders, exact verification record, limitations, and reconstruction status.

A small page and pinned release can precede a package installer, dependency resolver, registry service, accounts, or paid execution machinery. Ordinary users consume releases; they do not owe an agent reconstruction run to format a number. An integrity hash identifies bytes, not publisher authority; initial publication can use the owner's controlled repository/site without pretending that hashes are signatures.

This would be a narrow proposed exception to the earlier ecosystem-after-self-hosting ordering, not acceleration of the whole ecosystem project. Site implementation, publication, release approval, and any change to that ordering require Bill's authority. Chapter completion must not depend on deploying a registry or website.

## Chapter 23 approved starting contract

Chapter 22 is accepted and committed. Bill authorized Chapter 23 development: module-level `const name: Type = initializer`, optionally `pub`, with existing module availability and visibility rules. Mutable globals retain their separate inert-default/no-initializer contract. Constants admit typed literals, recursively eligible aggregate data, and references to other constants; dependency cycles are rejected. Add only initializer operations justified by the pinned Ryu inputs, not arbitrary compile-time calls or a general constant-propagation optimizer.

Static backing has no runtime initialization, allocation, reference counting, or shutdown work. Explicit `const ref` borrows it without copying; ordinary value reads remain independent values. Implement `f32_bits(f32) -> u32` and `f64_bits(f64) -> u64`, not general reinterpretation or reverse bit construction. Exact target representation checks and internal static-storage representation remain implementation design work to explain and verify.

Chapter 23 ends with these independently verified language prerequisites. The autonomous numerical-library experiment, its API/precision policy/oracles/benchmarks, and subsequent compiler-formatting integration are separate later work. Library packaging and website publication are not Chapter 23 completion requirements.

Current status: Chapter 23 is complete and accepted by Bill, including the human walkthrough. Reference focused and retained Chapters 1–22 checks passed; both single reviews are complete. The same confined Chapter 22-based student completed reconstruction, with public-input/setup clarification and parent-run PEG assistance, and was stopped without rerunning its passing candidate. The parent audited all 420 original public-input hashes and 574 final-manifest files, plus the twelve-suite PEG receipts and frozen-input checks. See ch23-development.md for actual limits and preserved failed attempts.

Next action: create the authorized scoped Chapter 23 commit. The Ryu port and its codebook are separate work, not part of this chapter or its commit.
