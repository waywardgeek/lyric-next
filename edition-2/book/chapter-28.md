# Chapter 28 — Standard-Library Floating-Point Formatting

## Introduction

Edition 2 integrates the formatter with the Lyric compiler. The numerical and
candidate-selection requirements remain; the C# packaging and command recipes
below are historical Edition 1 evidence until invocation migration at chapter
entry. Earlier construction now includes the lookup and convergence lessons
that this integration originally exposed.

A numerical library is not finished integration when users must copy its source to print a number. Our Ryu implementation already supplies independent numerical evidence and measured performance. This chapter makes that implementation the standard library's floating-point conversion engine without adding a native formatting backend, duplicating its algorithms, or changing interpolation's evaluation order.

There are no new persistent compiler objects or ownership relationships. The existing semantic facts select existing function symbols, lowering emits ordinary calls, and the returned byte arrays use ordinary aggregate ownership. Ryu's numerical records remain value-like.

## TL;DR

- Ship the authoritative `third_party/ryu/src` sources as package `std.ryu` in the compiler's adjacent standard library.
- Keep numerical spelling in Ryu and sign/width/alignment policy in `std.format`.
- Bind separate `format_f32` and `format_f64` functions. Widening an f32 to f64 before conversion would change the requested shortest representation.
- Remove the old float-capability rejection, not the type and option checks.
- Extend the existing lowering path with presentation and precision arguments. Do not create a second interpolation pipeline.
- Preserve capture of every interpolation field before converting the first one.
- Stage independently supplied numerical candidates into disposable compiler environments, and hash every environment input consumed by staging.

## Start with the public contract

The language specification already defines floating-point formatting. Implement those rules rather than choosing a backend's defaults:

- No presentation or precision means shortest, correctly rounded text for the original binary width.
- Precision without a presentation means general (`g`) formatting.
- Explicit `f`, `e`, and `g` default to precision six. Fixed counts fractional digits, scientific counts digits after the decimal point, and general counts significant digits.
- General precision zero is rejected statically, including precision-only zero.
- Precision conversion rounds the original binary value to nearest, ties to even. Do not round a shortest decimal approximation a second time.
- Preserve negative zero. Emit canonical lowercase `inf` and `nan`; ignore a NaN's stored sign bit. An explicitly requested plus or space sign still applies to `nan`.
- Nonfinite values use spaces rather than numeric zero padding. Finite sign-aware zero padding, alignment, and width reuse the existing numeric padding rules.

For example, f32 `0.1` has shortest spelling `0.1`. Widening that exact f32 value to f64 exposes its binary approximation and can require `0.10000000149011612`. The two outputs describe different original-width contracts, not an inconsistency in Ryu.

## One authoritative library, shipped with the compiler

Keep the implementation in `third_party/ryu/src`, declared as package `std.ryu`. Place those same sources under `stdlib/ryu` beside the compiler executable and ship the retained license alongside them. A build output is a distribution copy, not a second editable implementation. Edition 1 used build and publish content mappings in `compiler/Lyric.csproj`; those mappings are historical packaging mechanics, not a required Lyric project format.

Lyric imports name source directories; package names are declared by those sources. Do not assume `import "std.ryu"` searches a package registry. `stdlib/format.ly` imports its sibling directory `"ryu"` and uses `alias std.ryu as ryu`. Because the compiler already loads the standard library, ordinary callers need neither a directory import nor a private copy of the numerical source. A direct numerical client may use the same alias.

This distinction matters for independent tests. Loading both a bundled package and a copied candidate with the same declared name produces duplicate declarations. Changing the package spelling alone does not solve candidate selection; the test environment must select exactly one implementation.

Verify distribution separately from compilation: compare shipped source bytes with the authoritative files and compile a direct client from a disposable working directory outside the repository. A successful compiler build alone cannot establish library lookup or relocation behavior.

## Keep library integration affordable during checking

Automatically loading Ryu also makes its function bodies part of ordinary checking. The retained generic-discovery boundary fixture specializes a legal chain to depth 1,024 and reuses an existing specialization at that boundary. Its 30-second limit exposed a cost that numerical formatting tests did not: with the new library, checking took about 74 seconds, compared with about 5.4 seconds for the same Debug compiler using the earlier standard library. These are diagnostic measurements, not a general compiler benchmark.

The Edition 1 lifetime phase in `compiler/Semantics/LifetimeEffects.cs` computes shared interprocedural summaries to a fixed point. A forward-only sweep can run against the direction in which facts need to travel. On this fixture, instrumentation observed 1,027 sweeps of 1,106 bodies: most rounds changed only one summary while rechecking unrelated library functions. Convergence alone consumed about 71.8 seconds.

Audit the alternating complete forward and reverse sweeps introduced in Chapter 26. Keep a temporary traversal order of the existing live functions, visit every function during convergence, and reverse that order after each sweep. The original C# implementation obtained that order from `bodies.Keys`; the container name is not part of the Lyric contract. This list is temporary traversal state, not a second owner of the function model or a copied summary. All effect dictionaries and graph summaries remain the same authoritative objects.

The reason this is sound is monotonicity: effect, obligation, target, and cause sets only gain members; summary flags only become true. An entire sweep that adds nothing establishes the fixed point regardless of direction. Do not stop after a changing sweep, skip functions on an assumed call dependency, or change the final validation order. Keep the existing final diagnostic pass in original body order. Alternating direction is a small ordering improvement, not an optimal dependency scheduler; arbitrary graphs may still require multiple rounds.

The isolated alternate-order experiment reduced this fixture to five sweeps and about 1.2 seconds of total checking. Preserve the unchanged retained generic grader—including its timeout—and the broader lifetime regressions as acceptance checks. Do not raise a deadline to hide avoidable work, or treat a faster diagnostic experiment as full compiler verification.

## Typed formatter contracts

Add two ordinary library operations in `stdlib/format.ly`, with the same option types and only their first argument differing:

```text
format_f32(value: f32, presentation: u8, precision: u32,
           sign: u8, width: u32, left: bool, zero: bool) -> [u8]
format_f64(value: f64, presentation: u8, precision: u32,
           sign: u8, width: u32, left: bool, zero: bool) -> [u8]
```

The presentation byte is an internal call contract, not new language syntax: ASCII `f`, `e`, and `g` request the corresponding precision conversion; zero requests shortest. The checker admits the options before lowering makes this call. The precision argument is unused by shortest conversion.

Each wrapper obtains an owned byte spelling from the width-matched Ryu function. It then passes that spelling to the existing `pad_number`. That helper already handles a leading minus and explicit signs; stripping signs into a new suffix view would duplicate policy unnecessarily.

Identify nonfinite inputs by the all-ones IEEE exponent field through the existing `f32_bits` or `f64_bits` operation. This test selects padding policy only. Ryu still owns numerical conversion, canonical NaN spelling, and negative-zero handling. Supply `zero && !nonfinite` to `pad_number`.

The temporary spelling has ordinary local ownership. It remains live through padding; the padded result is separately owned and returned through existing ownership lowering. No global buffer, cached mutable formatting state, or special cleanup mechanism is needed.

## Admit floats without weakening validation

In `compiler/Semantics/Check.cs`, update both the interpolation helper selection and the builtin `to_string` attachment. Select `format_f32` or `format_f64` from the actual scalar kind. Declare their exact signatures in the existing formatter-signature validation table.

Remove the deliberate “floating-point formatting is not implemented” capability rejection. Also include floats in the ordinary `to_string` admission condition; removing only the diagnostic leaves the later admission gate closed.

Retain all incompatible-option checks. Integer presentations on floats, float presentations on integers, and general precision zero remain errors. The retained Chapter 22 semantic cases that previously expected capability refusal now become positive admissions; unrelated negative fixtures must not change.

## Extend the shared lowering path

`FormatValue` in `compiler/IR/FunctionLowering.cs` already loads a captured field, widens it to the selected helper's declared parameter type, appends option values, and emits an ordinary call. Preserve that structure.

For a float field, append presentation, precision, and sign. Choose presentation as follows:

1. Use the explicit presentation if supplied.
2. Otherwise use `g` if precision was supplied.
3. Otherwise use the zero tag for shortest.

Use the supplied precision or six when omitted. Continue through the shared width, alignment, and zero-padding argument construction. Nonfloat fields keep their existing radix/uppercase/sign argument shape.

Do not eagerly convert f32 into a universal f64 argument. The selected f32 helper's first parameter is the mechanism that preserves original width through the existing widening operation.

Neither this branch nor the library wrapper should reevaluate a field expression. Interpolation first captures all fields once, left to right, and only then performs conversion. Test this with observable mutations and later fields reading the final state. Output comparisons must occur outside Lyric assertions so they remain meaningful in unsafe execution.

## Independent candidates need independent environments

`third_party/ryu/graders/candidate_environment.py` provides setup, not numerical grading. The original C# adapter copied neighboring managed runtime files and the adjacent standard library into a temporary environment, replaced that copy's bundled `ryu` with the supplied candidate, and returned the staged DLL path. At chapter entry, adapt that existing staging operation to the Lyric compiler executable and its actual runtime/library assets. Preserve exactly one selected candidate and leave the original installation unchanged.

Every oracle, vector test, allocation check, and benchmark must actually invoke the staged compiler. Merely creating the staged tree while still executing the original compiler silently tests the wrong library. Generated clients use `alias std.ryu as ryu`, not an import of a second candidate directory.

Keep candidate source hashes separate from compiler-environment hashes. The environment fingerprint covers the compiler runtime assets and the standard library except bundled `ryu`, which staging replaces. Numerical campaigns compare both fingerprints before and after execution. The performance gate requires a numerical receipt for the same candidate, grader tree, compiler executable and required runtime assets, and staged environment. Old receipts without that environment identity remain historical evidence, not current acceptance.

Prove selection directly: a supplied candidate containing a deliberately malformed uniquely named source file must produce a diagnostic naming that file. A generic nonzero exit could instead be a broken launcher and is not sufficient. Also test that a non-Ryu standard-library change alters the fingerprint, while a change to the replaced bundled package does not.

## Exercises and verification

The commands below are the original C# recipes, not yet runnable Lyric-candidate
instructions. At chapter entry reconcile invocation and staging with the accepted
predecessor while preserving these existing test purposes, thresholds, and input
identity checks. No grader is changed during this prose pass.

Bill accepted the chapter and walkthrough. At the accepted commit boundary, broader regression and renewed performance verification continue in the background; their pending status is recorded in the development notes, not treated as a pass. The following focused command is executable from the repository root with the existing offline .NET 10 SDK and a built compiler:

```sh
: "${DOTNET:?Set DOTNET to the installed .NET 10 executable}"
COMPILER="$PWD/compiler/bin/Release/net10.0/Lyric.dll"
python3 third_party/ryu/graders/environment.py --dotnet "$DOTNET" \
  --compiler "$COMPILER" --candidate "$PWD/third_party/ryu/src"
python3 graders/ch22/formatting.py "$DOTNET" "$COMPILER"
python3 graders/ch22/formatting.py --unsafe --soa --debug "$DOTNET" "$COMPILER"
```

The retained runner takes the compiler command positionally. Do not substitute the named options used by the Ryu graders. Passing means exit zero with all exact stdout and specified failure checks satisfied, not merely successful compilation.

Required final coverage includes semantic admission/rejection, all four layout combinations in safe and valid unsafe execution, full Debug/Release Ryu campaigns, the retained compiler regressions, and the public four-workload performance gate. Ryu Chapter 6 documents the latter campaigns and their evidence contracts. Execute timing only after correctness work is idle. No reviewer, student reconstruction, or human walkthrough is implied by a passing automated campaign.

### Broader regression commands

The original cumulative recipe used `DOTNET` set to the installed SDK and the
repository root as the working directory:

```sh
DOTNET_GENERATE_ASPNET_CERTIFICATE=false make test DOTNET="$DOTNET"
```

Run the published matrix in `graders/ch25/README.md` with this repository as
`CANDIDATE` and the same SDK. The built assembly is `Lyric.dll` (capital L); use
that spelling on case-sensitive filesystems. Then run the retained suites into
a fresh evidence directory:

```sh
set -eu
: "${DOTNET:?Set DOTNET to the installed .NET 10 executable}"
REGRESSION_RESULTS=$(mktemp -d)
for suite in focused later layouts model-syntax; do
    python3 graders/fixit-copy/regressions.py \
        --candidate "$PWD" --dotnet "$DOTNET" \
        --suite "$suite" --output "$REGRESSION_RESULTS/$suite"
done
printf 'Retained regression receipts: %s\n' "$REGRESSION_RESULTS"
```

The four suites currently contain 23, 114, 112, and 39 commands respectively.
Require zero exits, complete passing receipts, and unchanged inputs. Retain the
printed results directory until its logs are reviewed; remove only that disposable
directory when the evidence is no longer needed. Ryu Chapter 6 provides the full
numerical and performance commands: 53 checks per compiler configuration, then
the four-workload Release unsafe/O3 gate. A numerical receipt must match the
candidate, graders, compiler, and standard-library environment used for timing.

## Take it for a Spin

Historical Edition 1 invocation follows. Adapt the compiler command at chapter
entry; retain the program, byte comparison, and expected observations.

Use a built Chapter 28 compiler and its adjacent standard library. This makes no network calls and needs no credentials. From the repository root:

```sh
set -eu
: "${DOTNET:?Set DOTNET to the installed .NET 10 executable}"
COMPILER="$PWD/compiler/bin/Release/net10.0/Lyric.dll"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cat > "$work/main.ly" <<'LYRIC'
package main
func main() {
    println(to_string(0.1f32));
    println(f"{1.25:.1f}");
    println(f"{1250.0:.2e}");
    println(f"{-0.0:08.1f}");
}
LYRIC
"$DOTNET" "$COMPILER" "$work/main.ly" -o "$work/demo"
"$work/demo" > "$work/actual" 2> "$work/stderr"
printf '0.1\n1.2\n1.25e+03\n-00000.0\n' > "$work/expected"
cmp "$work/expected" "$work/actual"
test ! -s "$work/stderr"
cat "$work/actual"
```

The lines demonstrate original-width shortest conversion, ties-to-even rounding, scientific precision, and negative-zero padding. This small demonstration does not establish full numerical correctness or performance; those have separate independent checks. Human use and acceptance remain separate from our execution of these commands.
