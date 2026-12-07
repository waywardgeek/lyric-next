# KP-ALLOC-UNSAFE — retain allocation integrity in unsafe mode

## Scope and authority

Bill authorized a bounded repair following the self-hosting source audit, followed by Sym work. Baseline: `00b23a7cf2897879ee3a2c18a64b75191d4251fc`. This repair does not start the compiler rewrite, a full regression campaign, or installation/publication. Bill subsequently authorized a scoped local commit of this work; no push or installation was authorized.

## Observed mismatch and cause

The root specification retains allocation failure and allocation-size validation in unsafe mode (array contract and unsafe-mode section). The emitter instead put array size and null-allocation checks behind `LYRIC_SAFE_CHECKS`, and omitted push-length/class-slot exhaustion checks under unsafe. A failed realloc could reach descriptor publication with a null replacement. Chapter 27 and its allocation grader repeated the incorrect policy, so their agreement did not establish specification conformance.

The corrected grader failed against the pre-repair Release compiler because unsafe preprocessing omitted `LYR007: array allocation size overflow`. No host-memory exhaustion was attempted. Source inspection, not an observed production crash, established the pointer-loss path.

## Correction and construction lesson

`compiler/Emission/Compilation.cs` now emits shared new/reserve size and allocation-failure guards unconditionally. Push length-plus-one and class-slot capacity checks are also unconditional. Ordinary bounds/arithmetic preconditions, assertions, reference-count overflow policy and the allocation algorithms are unchanged.

Check count-times-stride before invoking an allocator. Keep realloc's result in a temporary; reject a nonzero-request null result before replacing the live data pointer or capacity. Allocation failures are fatal diagnostics, not recoverable Results; normal cleanup is not promised. Allocation integrity is a separate contract from ordinary unsafe preconditions.

Chapter 27 incorporates this at its original unsafe-policy and runtime-construction teaching points. Broader audit contract drift is not claimed resolved. In particular, the older Chapter 6 assertion wording still needs separate reconciliation.

## Verification

Installed SDK: `/Users/bill/.local/share/ensemble-dotnet10/dotnet`. Warning-free offline Release build of `compiler/Lyric.csproj` using `--no-restore --nologo --tl:off`.

- Corrected existing allocation grader: 20/20 passed after the fix.
- Expanded `graders/ch27/allocation_guards.py`: 44/44 passed. Safe/unsafe, normal/debug runtime emission, native O0/O2; preprocessing checks plus deterministic new/reserve OOM, allocation-size overflow, and zero-size cases. The allocator fake replaces malloc/realloc only. Failed reserve's exit observer verifies the original pointer/length/capacity and expected allocator-call count. Overflow must be rejected before allocation; zero-size requests must not allocate.
- `graders/ch27/optimization.py`: 32 emission configurations, 3 failure traces, 5 refusals, 5 native builds passed. Invocation uses `--dotnet SDK --compiler DLL`; the allocation grader takes SDK and DLL positionally.
- `git diff --check` passed for tracked edits.

Commands from repository root:

```sh
SDK=/Users/bill/.local/share/ensemble-dotnet10/dotnet
DLL=compiler/bin/Release/net10.0/Lyric.dll
python3 graders/ch27/allocation_guards.py "$SDK" "$DLL"
python3 graders/ch27/optimization.py --dotnet "$SDK" --compiler "$DLL"
```

No Debug-compiler build, full retained suite, numerical/performance campaign, installation or human walkthrough was performed. Class-slot and push-limit exhaustion branches were source-reviewed, not experimentally driven to their capacity limits. Earlier campaign success is not relabeled as verification of these changed inputs.

## Work-process corrections

Several exact-anchor preflights failed before emitter writes; a first grader replacement rewrote identical bytes rather than changing policy. Literal block inspection resolved those errors. An initial optimization-grader command used positional arguments and failed at usage parsing; the corrected named-option command passed. These setup failures are not compiler regression results.
