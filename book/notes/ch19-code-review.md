# Chapter 19 independent code review

## Disposition

One required implementation correction, with a corresponding missing regression, identified by source inspection. The recorded successful campaigns support the shipped library and tested modes; they do not cover the admitted Result payload-renaming case below. No edits, commits, installations, downloads, new workers, or duplicate campaigns were performed. This is the single privileged reference-code review, not the separate text review or a student reconstruction review.

## Required correction

### P2 — Result layout admission and propagation disagree about payload-field names

**Locations:** `compiler/Semantics/Check.cs:7547–7568` (`ValidateResultContract`); `compiler/IR/Lowering.cs:825–860` (`Propagate`); `stdlib/Result.ly`; `graders/ch19/library_contract.py`.

The validator requires canonical `Result<T>` to have exactly the `Ok` and `Err` variants, each with one appropriately typed field. It validates the field types by taking each variant's sole `SemanticSymbol` child. It does **not** require those fields to be named `value` and `error`.

Propagation nevertheless obtains those fields with `ok.LookupMember("value")` and `err.LookupMember("error")` (lines 830–834). It subsequently dereferences `statusField.Type` in the failure block, and uses the nullable `valueField` to decide whether there is a successful payload.

Consequently, an adjacent library with otherwise valid `Ok(payload:T); Err(status:Status);` passes the stated layout validation but cannot be correctly lowered by this path. Renaming `Err`'s payload makes `statusField` null; the failure-block construction dereferences it. Renaming only `Ok`'s payload can make a non-unit payload appear absent. This matters because the implementation deliberately validates its adjacent library before lowering and reports malformed contracts through LYC346–LYC351. It should not admit a representation and then fail through an internal null dereference or incorrect payload handling. The root language spec's illustrative declaration itself uses `Err(status: Status)` rather than the shipped `error` spelling (`lyric-language-spec.md:1347–1350`), so the extra spelling dependency is particularly undesirable.

**Recommended correction:** consume the validated sole field symbols for both variants, as the Status lowering fix already does for its sole field. This preserves canonical identity and the existing IR model without introducing persistent caches. Alternatively, explicitly validate required field names and diagnose mismatches, if those names are intentionally made contractual; that is less consistent with the current type/count-based contract and the spec's example.

**Regression:** extend `graders/ch19/library_contract.py` with an adjacent Result library whose payload names are changed consistently, then exercise both successful extraction and failure propagation for a non-unit Result in emitted C. Existing private-Status-field-renaming coverage does not reach this separate assumption.

**Evidence limit:** this finding is a direct source-path analysis, not a reviewer-executed mutated-library reproduction. The shipped library uses the expected names and is not alleged to fail the recorded campaigns.

## Architecture, ownership, and correctness assessment

- **Common/spoke organization:** the changes keep shared module-origin state and cross-module callable declarations in Common, with implementations in Model, Source, Semantics, IR, and Emission. `SourceModule.IsStandardLibrary` is immutable value-like classification, not a second owner or cache of semantic identity. I did not find added persistent compiler state hidden in implementation-only partial sections.
- **Canonical live identity:** `IsStatus` and `ResultValueType` derive their answers from the current analysis/package declaration identities and Result specialization-template identity. They do not recognize user lookalikes by spelling or shape. The lifecycle observer tests inspect reanalysis, old types, removed modules, and reloaded declarations. No new independent canonical registry needs destruction. Existing module/import relationships remain reciprocally registered/removed.
- **Loading and privacy:** standard-library modules are located relative to `AppContext.BaseDirectory`, sorted deterministically, loaded through the program's existing ownership model, and copied by the project configuration. The source loader preserves entry-root resolution for user imports and uses its existing rollback ownership boundary. Library-loading tests inspect missing deployment, cwd independence, private import targets, reserved canonical declarations, rollback, and retry. Privacy is checked using the declaring module rather than blindly trusting ambient package visibility.
- **Propagation:** `LowerExpr` dispatches propagation explicitly; `Propagate` evaluates the operand once, creates an ordinary success/failure branch, emits an ordinary return on failure, and resumes in the success block. It reuses Field, EnumTag, EnumPayload, Binary, EnumConstruct, and the existing return/cleanup path rather than introducing dedicated propagation IR operations. Result payload extraction produces an ordinary value copy from the held source; failure return goes through ordinary transfer and region cleanup. The retained execution fixtures observe once-only evaluation and final-hook lifetime ordering, including counted enum/class/array cases. The payload-name defect above is the exception to otherwise sound canonical representation handling.
- **Successful returns:** `SuccessfulReturn` synthesizes ordinary Status aggregate/Result enum values, using the actual validated Status field identity; unit is represented by a zero-payload Ok construction. `End` then performs the established return transfer and cleanup, rather than maintaining a separate success-return lifetime mechanism.
- **Mandatory handling:** `CheckFallibleHandling` implements the documented syntactic rule: an unused fallible binding is rejected, `_` is rejected, and a simple assignment destination does not count as use. A use in an unreachable branch can still discharge the rule. That limitation is explicit and tested; it is not a defect requiring path-sensitive analysis. I checked a possible grouped-assignment loophole: existing assignment checking rejects grouped destinations, so I am not reporting it as a finding.
- **Err(OK):** `CheckProvablySuccessfulErrs` runs after normal checking, avoiding source-order dependence for the deliberately shallow proof. The proof recognizes the supported local canonical success forms and deliberately stops at opaque calls. `Emission/Compilation.cs:1923–1935` emits an unconditional canonical Err construction guard against null success details, independent of debug/unsafe settings. Thus static incompleteness is not being mistaken for runtime safety. The library helpers implement ordinary counted ownership and copy-on-write-compatible message value semantics.

## Grader review

The Chapter 19 graders meaningfully separate source inspection, semantic rejection, emitted-C execution, library contract/deployment, identity, and lifecycle evidence. Runtime cases exercise success/failure propagation, single operand evaluation, unit payloads, implicit successful returns, shallow proof rejection, opaque runtime Err(OK), mandatory-use limits, and cleanup ordering. The identity observer checks existing IR usage, while the lifecycle/loader observers test relationships that C execution alone cannot demonstrate.

I reviewed the requested retained grader adjustments in Ch09, Ch10, Ch13, Ch14, Ch15, and Ch16. The principal change is to select the user fixture by identity/name/package instead of assuming the entire analyzed program has only that fixture's function/type set. This is appropriate once std contributes real declarations. Ch15's local `Result`→`PayloadBox` rename preserves its enum ownership/rejection intent while avoiding the now-reserved canonical declaration. I found no required correction to those adjustments.

Two non-blocking maintainability observations:

1. Ch10's inspection grader special-cases the new Status/Result value aggregates by name. That is bounded test accommodation, not proof of compiler canonical identity. Keep the dedicated identity observers as the evidence for the latter.
2. `graders/ch14/debug_mode.py` raises a function-count tolerance from 140 to 220 for ambient library specialization. The mode-equivalence and concrete fixture assertions remain useful, but the numeric allowance itself is a coarse regression signal, not a principled invariant. Filtering fixture/library contributions would be clearer if this becomes brittle again; no redesign is required for this review.

The missing Result payload-name regression belongs with the required implementation correction, rather than being interpreted as a general failure of the test suite.

## Evidence inspected and limits

Inspected the current Chapter 19 chapter, relevant root language-spec sections and diff, actual stdlib sources, Chapter 19 README and Python graders, the requested compiler changes and surrounding source, the requested older grader diffs, and the development notes/receipt summaries. Untracked Chapter 19 files were read directly rather than assumed to appear in git diff. Unrelated roadmap work and caches were excluded.

The tail of `/tmp/ch19-cumulative-9.log` reports the cumulative suite passed after the retained enum fixture correction. `/tmp/ch19-exercises-final.log` ends with the Chapter 19 propagation, fallible-return, mandatory-handling, unit, safety, and admission checks reporting success; the development notes record its campaign context and earlier failures. I treated the parent's job/terminal descriptions and those retained receipts as prior execution evidence—not as tests I personally ran.

The coverage remains layered: cumulative Debug/Release through Ch15; later retained Ch16–18 runs separately recorded; focused Chapter 19 Debug/Release layout/runtime-debug combinations plus unsafe guard coverage; source observers in Debug. This is not a claim that every retained chapter ran in every eight-mode combination, nor a fresh full-campaign verification by this reviewer.

Some initial combined reads exceeded their output budgets and two inferred observer filenames did not exist. I corrected those reads using actual paths and bounded source ranges; missing or clipped output was not treated as inspected evidence. An initial Git pager was closed; the repository was not changed by this review.

## Lesson and completion

Canonical declaration identity is necessary but insufficient: lowering must consume exactly the representation that validation admits. The Status fix demonstrates the right approach—use the validated field symbol rather than private spelling. Applying the same principle to Result eliminates the remaining mismatch without new IR or persistent ownership machinery.

The author can incorporate the required correction and its focused regression, and then proceed. This report requests no iterative review or new approval gate.
