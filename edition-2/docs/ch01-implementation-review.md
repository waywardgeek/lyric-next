# Fresh Chapter 1 implementation: verified behavior and accepted design review

This is Cadence's new, reference-assisted implementation in `edition-2/src`, not
code reused from the retired candidate. Bill approved continuation after the comparison below and emitted-C inspection.
Chapter 2 has not begun. The scoped Chapter 1 commit follows this record.

## Reproduce

Use an explicitly selected, already-built bootstrap; `build.sh` never rebuilds it:

```sh
export DOTNET=/Users/bill/.local/share/ensemble-dotnet10/dotnet
export LYRIC_BOOTSTRAP=/Users/bill/projects/lyric-selfhost-pilot/chapter-inputs/ch07-struct-key-r1/bootstrap/Lyric.dll
OPT=0 sh edition-2/build.sh
OPT=2 sh edition-2/build.sh
python3 edition-2/graders/ch01/grade.py -- ./edition-2/build/O0/lyric
python3 edition-2/graders/ch01/grade.py -- ./edition-2/build/O2/lyric
python3 edition-2/graders/ch01/check_comparisons.py
```

The bootstrap SHA256 is
`98ea1a44bc4a3ae42d9d6b37234b40721a09fafbc1e25adf62848be17e355f08`.
Its matching `stdlib/native/files.c` is linked with the generated native header.
Reusing this approved tool input is distinct from reusing candidate implementation.
`edition-2/unicode` links to the repository's pinned Unicode inputs. Graders are
unchanged. Both native optimization levels retain safe language behavior.

## Observed results

- O0 and O2 each pass all 82 source-reader cases.
- The grader comparison self-check passes.
- Latest campaign job 3640 exited zero. Saved streams are under
  `build/ch01/final02`; its O0 build was already completed in
  `build/ch01/final/build-O0.*`. All those build/grader stderr streams are empty.
- The preceding campaign job 3634 exited 2 after the O0 build because the command
  named a nonexistent grader. It ran no grader; its failure is preserved.
- Earlier failed source/interface attempts remain under `build/ch01`. In
  particular, the initial policy incorrectly rejected Unicode whitespace and
  the initial output schema/messages were wrong. Corrections followed the actual
  reference and unchanged grader, not an altered oracle.
- These are behavioral/build results, not measured speed parity or human acceptance.

## Model and algorithm

Common declares Compilation, SourceFile, and value diagnostics/decoded scalars.
Compilation strongly owns SourceFile through a maintained list; constructor
attachment updates both ends, and generated destruction removes the relationship
and releases owned source storage. There is no source registry, set, or map.

Loading uses the bootstrap's counted File API, closes explicitly to check errors,
and appends each read chunk's bytes to the source-owned array. The source is not
modified during scanning. Strict UTF-8 decoding returns a scalar and byte width;
malformed input has width zero. Scanning tracks byte offset and scalar line/column,
folds CRLF into one newline, and applies 21 generated forbidden-property ranges.
BOM is forbidden even at byte zero. Unicode whitespace is not itself forbidden.

The first scan validates without output; the second emits JSON lines only after
success, preventing partial stdout on source rejection. The output buffer is
reused. Constant fragments and digit tables avoid repeated literal allocations.
The native adapter handles only argv, output-byte writes, and exit status; the
standard library's native implementation handles file I/O. UTF-8, source policy,
JSON, and diagnostics stay in Lyric.

## Personal comparison against original C#

Reference: `53156a38f841fb7f95254007240720f836888f2f` in this repository.
All final handwritten implementation files and corresponding Chapter 1 C# model,
scanner, rules, and driver were read. Generated ranges and their generator were
inspected; this is not a performance measurement.

The C# files contain 343 handwritten lines: Common/Model.cs 63,
Model/Model.cs 82, Source/SourceFile.cs 106, Source/SourceRules.cs 31, and
Driver/Program.cs 61. The new implementation contains 544 handwritten lines:
Common 51, source 205, output 96, driver 111, native adapter 81. Generated range
lines and build/generator scripts are excluded from these counts. Physical lines
are a size indicator, not a complexity or quality score.

The maintained relation removes C# manual add/remove/destroy machinery. Additional
handwritten code replaces .NET Rune decoding, JSON/decimal formatting, and host
argument/output facilities. The scanner has the same two linear passes and
bounded range scan. Its reusable output buffer avoids the reference's per-scalar
anonymous object and serialized string, but that is source-based allocation
analysis, not measured superiority.

Review already prompted two rewrites: use the matching standard-library file
implementation instead of duplicate native file functions; use immutable
formatting fragments instead of recreating literals per scalar. Fixed messages
and diagnostic values remain explicit; no container workaround was introduced.

**Resolved with Bill:** the loader reads 64-KiB chunks and pushes each byte into
source storage. This adds copying and append work compared with File.ReadAllBytes.
Bill accepted that bounded difference and authorized continuation through Chapter 3
after asking whether arrays were repeatedly copied. Emitted-C inspection confirmed
borrowed descriptor pointers in decoding/output and geometric capacity growth
(approximately 1.5x), not whole-array copies per read or quadratic append growth.
The filename is copied once at SourceFile construction. Speed parity remains
unmeasured; no library/language expansion or benchmark campaign is required.

The design review is satisfied within this explicitly accepted difference. The
README and Chapter 1 now describe this build and its actual results. No Chapter 34
exists in this checkout, so this record and the original teaching point retain the
lessons. Scoped Chapter 1 commit and Chapter 2 entry follow.
