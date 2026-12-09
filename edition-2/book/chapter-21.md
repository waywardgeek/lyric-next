# Chapter 21 — Real floating-point values

## The vocabulary we extend

There are no new ownership relationships in this chapter. We extend existing scalar types, the existing relationship-bearing semantic fact, and value-like IR literal data rather than build a second numeric pipeline.

- **SemanticType** remains the canonical identity of a type. `f32` and `f64` already have distinct scalar kinds. These are the two floating-point type spellings; there is no built-in `float` alias.
- **SemanticFact** is an existing relationship-bearing object attached to its analysis, syntax, symbol, and type. It records what checking knows about an expression; only the new floating payload is value-like data. Its optional `FloatingConstant` holds a known floating value for diagnostics. Absence means unknown, not zero. A known value does not imply permission to replace an expression with a literal.
- **IrLiteral** is value-like data attached to an existing IR constant. Add an explicit floating tag and an `f64` payload. Every binary32 value is exactly representable in that payload; the constant's canonical result type still determines its width. These scalar fields do not own objects or require holder back-pointers.

The existing semantic, IR, and type relationships remain as drawn in their construction chapters. We do not draw duplicate arrows for them or turn primitive numeric facts into owned objects.

## Introduction

Having a type named `f32` is not the same as having working floating-point arithmetic. At the start of this increment, Lyric recognized float widths and the C backend knew their spellings. Checking and lowering still refused the values, and several aggregate checks deliberately excluded them.

We will connect the existing pieces, then remove those temporary exclusions only after tests exercise the real paths. The integer implementation remains intact. A floating divide by zero produces an IEEE result; an integer divide by zero keeps its existing diagnostic.

## TL;DR

- `f32` is binary32; `f64` is binary64. An unsuffixed decimal floating literal defaults to f64. Suffixes select a fixed width, including spellings such as `123f32`.
- Floats support ordinary `+`, `-`, `*`, `/`, unary minus, comparisons, and the corresponding ordinary arithmetic assignments. Remainder, bit operations, and wrapping operators remain integer-only.
- Combining f32 and f64 uses the wider floating type. Integer and float categories do not mix implicitly, even for an exactly representable integer literal. Conditions still require bool.
- Conversions between numeric categories use explicit `as`. f64-to-f32 narrowing rounds; f32-to-f64 widening is implicit. Safe float-to-integer conversion truncates toward zero, then checks the destination range. NaN and infinity fail that check.
- Ordinary floats can live in arrays, tuples, records, enum payloads, counted objects, globals, and supported generic/generator paths. Their existing copy and lifetime rules do not change.
- Generated C rejects incompatible advertised floating formats and advertised fast-math modes. Tests establish behavior on the tested toolchain, not every C target or a floating environment changed by trusted native code.

## Start with the contract, not the backend accident

Read Section 14 of the language specification before editing. It defines binary32/binary64 values, signed zero, infinities, NaNs, gradual underflow, comparisons, and explicit conversions. It permits ordinary C contraction in this first backend; it does not promise bit-identical fused-versus-unfused evaluation on every target.

Do not add exponent notation, formatted floating output, a rounding-environment API, or a general math library as prerequisites. This chapter implements ordinary language values and the approved floating-scalar extension to Chapter 20’s native boundary described below; the existing pointer, trust, and lifetime rules remain unchanged.

The public tests print byte-string markers after numerical assertions. That lets us verify arithmetic without making float formatting a hidden dependency.

## Give literals one interpretation

Keep the existing predefined names `f32` and `f64`, each bound to its canonical scalar type. Do not add a `float` alias: one spelling per width avoids an unnecessary synonym and the conflicting width conventions of other languages. Unsuffixed floating literals still default to f64; literal inference does not require a second type name. `float` remains an ordinary identifier.

In the float syntax branch, remove underscore separators and identify the optional f32/f64 suffix. Parse an f32 literal directly with the host's binary32 parser; parse f64 with its binary64 parser. Use invariant culture. Parsing first as f64 and then narrowing adds a double-rounding step that is not needed.

A finite decimal spelling that overflows its selected width is a compile-time error. A sufficiently small spelling may round to a subnormal value or zero. Record the rounded value and canonical type in the expression's semantic fact. The preliminary expression-hint pass must identify the same width: nested expressions still need operand type hints even when their enclosing result type is already known.

Extend the shared IR literal declaration with a floating tag, payload, and matching constructor declaration. Implement the constructor in the IR module. Keep integer and floating construction unambiguous: the payload tag and canonical type must identify the intended numeric category. C# overload selection was an implementation detail, not a required Lyric interface.

Lower a float syntax node to the existing Constant operation carrying that payload. Validate that the tag and result type agree. Preserve the old boolean and integer validation rather than replacing it with a permissive fallback.

Emit invariant scientific notation with enough significant digits to round-trip the selected width. An f32 constant needs the C `f` suffix. Scientific notation ensures that a whole-valued float is still a C floating literal rather than an integer literal. Update textual IR inspection too; inspection must reveal the new value without changing its ownership model.

## Keep arithmetic categories separate

Reuse the existing canonical arithmetic-type selector. It already knows that f32 can widen to f64. Checking must admit float operands only for the supported operators; do not let adding a broad numeric predicate admit float remainder or wrapping arithmetic.

Make the corresponding changes in IR validation. A checker acceptance and a validator rejection are not a working feature. Unary minus, binary operations, comparisons, and conversions each have their own validation path.

The C emitter must branch on the actual numeric category before entering the integer helpers. Emit floating arithmetic directly using floating operands and the declared result type. Keep integer overflow checks, signedness conversions, division guards, and wrapping helpers unchanged.

Comparisons deserve a separate check. The integer comparison machinery may convert values to signed or unsigned 64-bit integers; floats must not pass through it. Ordinary C floating comparisons provide the intended unordered-NaN behavior: equality with NaN is false, inequality is true, and ordered comparisons are false. Mixed f32/f64 comparisons must preserve the wider operand rather than narrow both to f32.

Compound assignment checks the operation and the store back into the destination. Widening the arithmetic result does not authorize an implicit narrowing store into an f32 destination. Preserve the existing destination-selection and once-only evaluation rules.

## Convert only after the range is safe

Extend the existing Convert node and its string operation tags. Do not add a parallel cast registry or a second lowering pipeline. `!as` retains its integer wrapping meaning; it is not a floating conversion operator.

Integer-to-float casts and float-width conversions use ordinary numeric conversion to the destination C type. Narrowing f64 to f32 can lose precision or produce infinity. Widening f32 to f64 preserves the value, including signed zero.

The difficult direction is float to integer. A comparison against an integer maximum converted to float is unsafe: for example, i64's maximum rounds upward when represented as binary64. That can admit a value outside the integer range.

Use this order instead:

1. Evaluate the source through the normal IR temporary path, once.
2. Truncate its floating value toward zero.
3. Check the truncated value against exact bounds.
4. Only after a successful check, perform the C integer cast.

For a signed width `w`, use the interval `[-2^(w-1), 2^(w-1))`. For an unsigned width, use `[0, 2^w)`. These powers of two are exactly representable; hexadecimal C floating constants express them without rounded integer maxima. Negate the conjunction of the lower and upper comparisons for failure: NaN makes the conjunction false, and infinities also fail.

Truncation must precede the check. `(-0.75) as u8` produces zero, and `(-128.75) as i8` produces -128. Rejecting the original fractional value would violate the specified rule.

Use the existing located conversion failure path in safe mode. Unsafe mode assumes valid user code and emits a direct C cast, without the truncation helper or range guard. Valid C casts already truncate toward zero; invalid inputs may inherit C undefined behavior. Execute valid unsafe cases, but inspect invalid unsafe cases only for admission and emitted code—never demand a particular runtime result. Compile-time target-format and fast-math checks remain in both modes.

## Known facts are not permission to fold

For a known constant, report an invalid safe cast during compilation. Propagate floating facts through grouping, unary minus, explicit numeric conversions, and constant arithmetic. Round each f32 operation or conversion at its own width; do not retain extra binary64 precision until the end of a binary32 expression.

For a finite known float-to-integer cast, compare the exact truncated integer value with the destination bounds. Do not compare against floating representations of integer maxima that round out of range. The original C# implementation used BigInteger; the Lyric implementation must preserve exactness without being required or forbidden to use that representation. Reject NaN or infinity without trying to construct an integer from them. Unknown operands retain the runtime check in safe mode.

The following rejection behavior describes safe mode; unsafe mode admits these casts without conversion diagnostics. Constant facts propagate through direct expression syntax: floating literals, grouping, unary minus, supported constant arithmetic, and numeric casts. They are not a general constant evaluator and do not propagate a local initializer through later name reads. Preserve this boundary so the published tests fail in the intended phase. For example, `let x = (127.0 + 1.0) as i8` is rejected during checking with LYC318. In contrast, `let value = 128.0; let x = value as i8` reaches the runtime guard and fails with LYR005. Both prevent an invalid C conversion; the second is deliberately not folded or diagnosed by tracing the local's initializer.

There is an important separation here: a computed fact supports diagnostics, but is not automatically an IR literal. Our first propagation attempt let the existing constant shortcut consume every known float fact. It folded exceptional expressions, then emitted invalid C identifiers for NaN and infinity. The correction was not to hide the failing tests. Restrict floating Constant lowering to actual Float syntax; computed arithmetic and conversions continue through their ordinary operations.

This preserves evaluation behavior and keeps the diagnostic improvement separate from an optimizer project. It also makes the constant-rounding tests useful: they exercise the facts used by diagnostics without silently replacing all runtime expressions.

## Reuse storage rather than invent float containers

Audit admission checks across declared arrays, array literals, enum payloads, record construction, tuple types/expressions, and generator values. Some contain explicit historical exclusions rather than real safety constraints.

Add floats alongside the existing permitted scalar categories. Preserve contained-borrow, field, visibility, constructor, and generator restrictions. For example, allowing a float yield is not permission to admit every previously unsupported generator type.

Remove a temporary graph walk if its only job was to find and reject floats. Leaving an empty traversal is not useful validation. Conversely, do not remove a shared check that also protects ownership or reference-storage rules.

Then verify actual behavior:

- Copy arrays and nested arrays, mutate the copy, and check the original.
- Truncate and regrow a float array; removed values must not reappear.
- Pass float and float-array payloads through enum construction and matching.
- Copy records and tuples containing floats and arrays.
- Yield float tuples and arrays through the real generator expansion path.
- Specialize an ordinary generic function for both widths and an array.
- Read and mutate counted-object float fields through ordinary methods.
- Check inert zero defaults for scalar and record globals.

No new ownership mechanism is required for these scalars. Passing these tests is evidence that the existing machinery handles them, not proof that every aggregate combination has been exhausted.

## Extend the native boundary

The approved Edition 2 floating-point extension maps f32 to C float and f64 to C double in fixed parameters and returns, plain-data fields, and typed pointees. Apply Chapter 20’s completed-layout admission, trusted pointer access, lifetime checks, and storage leases to these types. Floating admission changes the allowed scalar vocabulary, not who owns native storage. Variadics, callbacks, and long double remain outside the extension.

This extension was approved separately from the original integer-only FFI milestone; the historical Chapter 21 results below do not verify it. The maintained bootstrap now implements it. The public `graders/ch21/foreign_float.py` check links a real C adapter and exercises both widths, mixed arguments, nested record results, signed zero, subnormal round trips, and typed pointer reads/writes at native `-O0` and `-O2`. This is local ABI evidence, not proof for every target or an Edition 2 reconstruction. Migrate its invocation and applicable fixtures at chapter entry.

## Enforce the advertised C target

Place generated-program checks in its runtime preamble, not a new hand-maintained native header. Include `float.h` and retain the eight-bit-byte requirement. Assert binary radix, storage sizes, significand precision, exponent ranges, and advertised subnormal support for C float and double.

Reject `__FAST_MATH__` and nonzero `__FINITE_MATH_ONLY__` with an explicit diagnostic. These modes can invalidate NaN, infinity, signed-zero, and subnormal behavior even if a simple arithmetic example still prints the expected answer.

These checks establish only what they test. They do not detect every individually unsafe compiler option, prove an incompatible physical target was exercised, or prevent foreign code from changing the process floating environment. Record the C compiler/version and options with verification results. Keep contraction policy distinct from fast-math policy.

The target grader must first compile and execute an ordinary generated program at both C optimization levels. Its forbidden-mode cases pass only when compilation fails with the intended target diagnostic, not because of a missing compiler, unrelated syntax error, or signal.

## Exercises

The retained [`foreign_float.py`](../graders/ch21/foreign_float.py) check covers the floating native extension through real generated headers and C calls; its invocation and exact output contract are in the [grader guide](../graders/ch21/README.md). It exercises both widths, mixed arguments, nested records, signed zero, subnormals, typed native pointer loads/stores, and cleanup of discarded results at O0 and O2.

The .NET commands and C# source-observer mechanics below are historical Edition 1 recipes. Adapt their invocation to the accepted Lyric predecessor at chapter entry while preserving the existing test purposes. No candidate invocation is claimed here; the separate bootstrap floating-FFI evidence above does not replace candidate verification.

Start from the accepted Chapter 20 implementation. Keep the public graders outside your candidate tree; they may be read but not edited to obtain a pass. Implement the literal, arithmetic, conversion, storage, and target checks above through the existing Common declarations and responsible modules.

The focused commands below run from the book checkout root. `CANDIDATE_ROOT` is your implementation root, not the grader checkout. Supply an installed compatible .NET SDK through `DOTNET` when it is not named `dotnet`. Build Debug and Release using the project's offline configuration before running these commands. The C toolchain must support C11 and the checked-integer builtins already required by earlier chapters.

```sh
set -eu
DOTNET=${DOTNET:-dotnet}
: "${CANDIDATE_ROOT:?set CANDIDATE_ROOT to your implementation root}"
bin="$CANDIDATE_ROOT/compiler/bin"
for configuration in Debug Release; do
    compiler="$bin/$configuration/net10.0/Lyric.dll"
    python3 graders/ch21/floats.py "$DOTNET" "$compiler"
    python3 graders/ch21/floats.py --soa "$DOTNET" "$compiler"
    python3 graders/ch21/floats.py --debug "$DOTNET" "$compiler"
    python3 graders/ch21/floats.py --soa --debug \
        "$DOTNET" "$compiler"
    python3 graders/ch21/target.py "$DOTNET" "$compiler"
    python3 graders/ch21/unsafe.py "$DOTNET" "$compiler"
done
```

The float runner separates layout switches from the compiler executable command and supplies them to emission in the CLI's supported position. It compiles native fixtures at `-O0` and `-O2`; exact marker bytes, expected compile-time diagnostics, and located runtime failures are part of the contract. The target runner accepts `CC` to select its C compiler. Read both graders and their shared runner before diagnosing a failure.

### Cumulative completion

All Chapter 21 checks are retained; see the [grader guide](../graders/ch21/README.md)
for the inventory and comparison contracts. Passing the focused block alone is not
chapter completion.

From the candidate repository root, run both exercise sections in
[Chapter 20](chapter-20.md): **Chapter 20 checks** and **Retained checks through
Chapter 19**, exactly as published. They remain required here. The first includes
the native ABI and I/O graders, pointer observer, and both syntax recognizers.
The second includes `make test` and the Chapter 16–19 block. `make test` already
runs Debug and Release through Chapter 15; do not put it inside another
configuration loop. Source observers retain their documented configuration scope.

Set `DOTNET` to the installed SDK command and `CANDIDATE_ROOT` to the absolute
candidate repository path. The five inherited I/O graders must read that candidate's
examples, not a reference solution beside the graders. During independent
reconstruction, public graders and fixtures remain read-only. The inherited PEG
checks require the documented local Node/Peggy setup; unavailable tools mean a
blocked check, not permission to download or silently omit it.

For an isolated reconstruction, use the **current public grader revision**, not graders archived with the Chapter 20 prerequisite. The candidate owns compiler, standard-library, and example implementation files. The orchestrator supplies current `graders/` at `candidate/graders` through a read-only mount or equivalent enforced boundary; directory separation alone is not sufficient. Run this chapter's block and the inherited Chapter 20 blocks from that candidate root. Their relative `graders/...` paths then select current fixtures, and their compiler/example paths select the candidate. The inherited blocks compute their root from `$PWD`; setting `CANDIDATE_ROOT` does not redirect them.

The Makefile additionally supports an explicit external grader directory: from the candidate root, use `make test GRADERS=/absolute/path/to/current/public/graders`. Do not let this fall back to the prerequisite's older diagnostic expectations. PEG has a different constraint: its harness derives the compiler location from its own filesystem root. A symlink to an external harness can therefore select the wrong compiler. Supply the current read-only PEG inputs in the documented candidate-relative layout, or have the orchestrator run them in a separate staging root against frozen, hashed student Release artifacts and report that accommodation explicitly. Never substitute the reference compiler.

The shared Chapter 5 C runner used by `floats.py` currently compiles C without an explicit `-lm`. Its execution evidence here is on arm64 macOS, where those math functions link through the system library. This is not a verified Linux grader command: on a host requiring a separate math library, ask the orchestrator to align the public harness and rerun it rather than change candidate semantics or treat a linker failure as a numerical rejection. The native CLI and `target.py` already link with `-lm`.

Completion requires all applicable retained checks, structural review under the
coding rules, and independent reconstruction under the book workflow. The practical
walkthrough below is separate from grader execution; automated use does not establish
human acceptance.

## Take it for a Spin

The following commands and observations are the original Edition 1 walkthrough. Adapt invocation for the Lyric candidate at chapter entry; this prose pass has not rerun the demonstration.

From the repository root, run:

```sh
make spin21
```

You need Python 3, the installed .NET 10 SDK, and the same local C compiler used
throughout the book. The target builds Release with `--no-restore`: it downloads
nothing, so the repository's ordinary offline build setup must already be ready.
If `dotnet` is not on PATH, supply `DOTNET=/absolute/path/to/dotnet` to `make`.
To exercise another implementation, add `CANDIDATE_ROOT=/absolute/path/to/candidate`;
the helper and Makefile stay in this checkout, and the compiler comes from that
candidate.

After the build output, expect:

```text
binary32 rounds at its own width
negative zero keeps its sign
truncate before checking the range
out-of-range conversion rejected before the C integer cast
Temporary sources and executables removed.
```

The target runs `tools/spin21.py`. Its first small program demonstrates binary32
rounding, the sign of negative zero, and valid fractional truncation. Its second
passes 128 through a function to an i8 conversion: the value is checked at runtime
rather than rejected as a direct constant expression. The helper requires the
located LYR005 diagnostic and both stack frames; an arbitrary crash is not a pass.
Both programs use default **safe mode**. No invalid unsafe conversion is executed.

The helper creates disposable source files and executables in a temporary
directory and removes them on success or failure. It uses no network, credentials,
or paid services. Read the two short programs in `tools/spin21.py` to change the
examples deliberately. This is a practical walkthrough, not a replacement for the
retained grader suite or evidence of exhaustive floating-point conformance.
