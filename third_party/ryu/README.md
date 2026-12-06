# Ryu in ordinary Lyric

An Apache-2.0 adaptation of Ulf Adams's Ryu at revision
`4c0618b0e44f7ef027ebae05d2cc7812048f7c8f`, with an executable construction
[codebook](book/chapter-00.md), independent Python graders, and pinned table imports.
The production library is ordinary Lyric: it does not call native Ryu.

**Pre-integration verification (Chapter 27 follow-up):** the initialized-workspace implementation is adopted. Fresh
Debug and Release numerical campaigns each passed all 53 checks with unchanged
inputs. The public unsafe/O3 performance gate passed all four workloads: elapsed
time relative to native was 0.835× for binary32 shortest core, 0.970× for binary64
shortest core, 1.081× for owned fixed formatting, and 0.990× for owned scientific
formatting. These are nine-sample medians on the measured host, not universal
performance guarantees. Chapter 6 defines the reproducible within-10% protocol.
Earlier reviews and reconstruction do not certify these changes; no new student
trial has been run. Broader compiler regression and human acceptance are separate.

**Historical verification:** reference verification, one code review, one text review, and one fresh
independent reconstruction are complete. The reconstruction passed the published
contract but was substantially less efficient than the reference. Human acceptance
of the library walkthrough remains separate. This is not a published release,
compiler integration, or a performance win. See
[provenance](PROVENANCE.md) for actual checks and failed attempts, and
[evidence closeout](evidence/verification-closeout.json) for pinned verification records.

## Use

The Chapter 28 compiler ships these authoritative sources as `std.ryu` in its
adjacent standard library. Use a package alias, not a directory import. No native
adapter, network access, runtime table initialization, or separate library copy is
required. Independent graders replace this bundled package with the supplied
candidate in a disposable compiler environment; they never modify the installation.

```lyric
alias std.ryu as ryu

func main() {
    println(ryu.shortest_f32(0.1f32))
    println(ryu.fixed_f64(1.25f64, 1))
    println(ryu.scientific_f64(1250.0f64, 2))
    println(ryu.general_f64(1250.0f64, 3))
}
```

Expected lines are `0.1`, `1.2`, `1.25e+03`, and `1.25e+03`.
All results are independent owned byte arrays, without a trailing NUL. Cleanup uses
ordinary Lyric value lifetimes. The library neither prints nor writes files.

## Consumer API

- `shortest_f32(value: f32) -> [u8]` and `shortest_f64(value: f64) -> [u8]`:
  original-width shortest round-trip decimal, nearest candidate, ties to even.
  Choose the shorter complete fixed/scientific spelling; fixed wins equal lengths.
- `fixed_f32/fixed_f64(value, precision: u32) -> [u8]`: exactly `precision`
  fractional digits, rounded directly from the binary value, ties to even.
- `scientific_f32/scientific_f64(value, precision: u32) -> [u8]`: one leading
  digit and exactly `precision` fractional digits, rounded directly from binary.
- `general_f32/general_f64(value, precision: u32) -> [u8]`: at least one
  significant digit of requested precision; zero precision is an assertion failure.
  After rounding, scientific notation is used when the decimal exponent is below
  -4 or at least precision. Insignificant trailing fractional zeros are removed.

Scientific exponents use lowercase `e`, explicit sign, and at least two digits.
Negative zero retains its sign. Infinity is `inf`/`-inf`; NaN is `nan`, regardless
of its sign or payload. There is no locale dependency, width/padding option, parser,
rounding-mode parameter in this numerical API. Standard `to_string` and interpolation
use these conversions through `std.format`, which owns sign options and padding.

Encoding entry points `shortest32_bits(u32)`, `shortest64_bits(u64)`,
`fixed64_bits(u64,u32)`, `scientific64_bits(u64,u32)`, and
`general64_bits(u64,u32)` accept IEEE encodings, including specials. They are useful
when the caller already has bits. Arithmetic and interval functions are public for
independent construction grading, but are **not stable consumer APIs**; their
preconditions are documented in `common.ly` and the relevant chapter.

Precision is not an allocation budget. Very large requests can exhaust memory;
safe-mode allocation failure is fatal; unsafe execution requires allocation success. The port does not promise
recoverable OOM, bounded latency for arbitrary precision, or a streaming writer.
Binary32 widens exactly for precision formatting; shortest binary32 must not widen.

## Supported baseline and verification

Current source requires the Chapter 28 compiler and its adjacent stdlib.
The original historical development used the Chapter-23 compiler, frozen Release DLL SHA-256
`34531f759baa93a4118138ba5c8c7619f19b48045057a036b55de50a81eb3095`, with its matching
stdlib, .NET 10, Python 3, and a C11 compiler. Tested on the recorded macOS/ARM64
host; no universal target or exhaustive IEEE-input claim is made. Safe generated
code is the default. The four runtime layouts are not four different .NET builds.

From the repository root, set absolute paths and use a fresh receipts directory:

```sh
: "${DOTNET:?Set DOTNET to the .NET executable}"
: "${COMPILER:?Set COMPILER to lyric.dll with adjacent stdlib}"
: "${RECEIPTS:?Set RECEIPTS to a new directory}"
python3 third_party/ryu/graders/run_all.py \
  --candidate third_party/ryu/src --dotnet "$DOTNET" \
  --compiler "$COMPILER" --receipts "$RECEIPTS"
```

This runs 53 retained checks: the table-bound proof and thirteen suites in four
layouts. Each suite has strict output/diagnostic requirements and its own log and
exit receipt. Completion requires the final success message, `complete: true`, all
zero exit receipts, and unchanged recorded input hashes—not intermediate PASS lines.
See [Chapter 0](book/chapter-00.md) for reconstruction rules and
[Chapter 6](book/chapter-06.md) for measurements and a disposable walkthrough.

## Current adoption and acceptance

The current ordinary-Lyric implementation requires the Chapter 28 compiler and installed standard-library layout, including Chapter 27's full-width multiplication, exact reciprocal reduction, initialized workspaces, and padded paired-digit writing. The construction sequence is in Chapters 3 and 5. Chapter 6 requires fresh numerical verification followed by `graders/performance.py`: each of the two shortest numerical cores and two owned precision formatters must take at most 1.10× matched upstream time under unsafe/O3. The gate retains raw evidence and refuses stale numerical receipts. New production adoption is being verified; an isolated candidate measurement is not a production acceptance receipt.

## Historical frozen reference measurement

Measured safe numerical core medians were approximately 1.96× native Ryu time for
binary32 and 2.43× for binary64. The longer owned-text sample measured fixed at
2.89× native owned time and scientific at 3.71×. These are ratios of time, not speed
improvements. Native Ryu uses its available optimized arithmetic; the port uses
portable limbs and simpler digit removal. Full samples, checksums, toolchain and
source hashes are in `evidence/*benchmark*.json`.

The tested numerical core makes zero generated allocation calls. Owned rendering
allocates and releases memory; it is not a zero-copy API. Instrumentation found and
eliminated repeated array copies in scientific construction. It does not establish
whole-process leak freedom. See Chapter 6 for scope and reproduction.

## Provenance and maintenance

Read [PROVENANCE.md](PROVENANCE.md) and [LICENSE-APACHE](LICENSE-APACHE).
Pinned import scripts in `tools/` validate source hashes and exact factor formulas.
Imported fixtures preserve upstream line references and expected strings. Do not
replace upstream inputs silently, import unrelated third-party code, or publish a
new release solely because a table hash changed. Recheck contracts, arithmetic,
public vectors, independent oracles, allocation behavior, and performance; update
construction teaching with the reasons for each change.
