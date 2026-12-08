# Chapter 22 — Typed byte-string formatting

![A call fact selects a library formatter through a semantic dependency.](figures/ch22-formatter.svg)

This view shows one relationship in both reading directions, not two independent
links. A call fact optionally selects one formatter symbol; that symbol tracks
all facts selecting it. The link is non-owning during normal use, but retiring
the symbol invalidates those dependent facts.

## The shared vocabulary

**`FormattingOptions`** is immutable, value-like checked metadata: alignment,
sign policy, zero padding, optional width and precision, and presentation. Omitted
options remain distinct from explicit zero precision. It has no object lifetime
or holder back-pointers.

**`SemanticFact`** remains relationship-bearing analysis state. Its existing type,
syntax, symbol, and analysis relationships still apply. An interpolation field
uses its ordinary symbol link for its selected library function. A `to_string`
call instead retains its builtin identity in that link and records its selected
function in the new optional `Formatter` link.

**`SemanticSymbol`** gains the reciprocal formatter-use collection and complete
add/remove operations. This is a dependency, not ownership of a library function
by each call. Destroying a fact detaches its use; destroying the function destroys
its dependent facts before the symbol leaves the analysis.

The result remains an ordinary **byte array**. There is no new runtime string
object, interpolation frame, writer interface, or formatting IR instruction.
`File`, `Directory`, and the I/O result records retain Chapter 20's lifetimes.
Moving them into `std.io` changes packaging and visibility, not resource ownership.

## Introduction

Formatting should not make output errors disappear. Nor should a file destination
change the meaning of an expression. We therefore separate two operations:
construct an independent byte string, then pass it to an output operation.

That choice costs a temporary array. It also gives us one evaluation rule, normal
value semantics, and ordinary cleanup. A later measured need for streaming would
justify an explicit streaming API, not a hidden change when an f-string happens
to appear inside a write call.

This chapter implements bytes, bool, and all integer widths. Floating-point
formatting is deliberately unavailable: valid float fields and `to_string` calls
receive a capability diagnostic. Chapter 21's floating-point arithmetic remains
available. Correct decimal conversion needs further foundations; plausible host
formatting is not a substitute for the specified numerical contract.

## TL;DR

- Promote the demonstrated I/O wrappers and adapters into installed `std.io`.
  Chapter 20's examples become clients, not duplicate libraries.
- Parse literal options separately from the field expression, then validate
  options against its actual type. Keep checked options in semantic metadata.
- Bind canonical library functions during checking and validate the signatures
  that lowering will call. Never search for functions by name in the emitter.
- Evaluate and capture every field once, left to right, before any outer
  conversion or assembly. Array captures are independent values.
- Convert captures using ordinary Lyric functions; join owned pieces into a
  fresh byte array. Reuse the existing call, array, transfer, and cleanup IR.
- `to_string` selects those same conversion functions with default options.
- Writing remains separate and fallible. Inspect both fields of `WriteProgress`.

## Install the I/O library before formatting

Begin from Chapter 21, including its Chapter 20 example implementations. Move the
reusable descriptor, file, and directory wrappers into library sources in package
`std.io`. Keep native result records and raw handles private. Expose the resource
classes, factories, result variants, and fields callers actually need. In
particular, a public `WriteProgress` whose fields remain private is not usable
across the package boundary.

Use `stdlib/io-files.ly`, `stdlib/io-write.ly`, and
`stdlib/io-directories.ly` for the promoted declarations, with adapters under
`stdlib/native/` named `files.c`, `write.c`, and
`directories.c`. Consolidate the identical native-write result declaration
rather than admitting two declarations with one native identity. Adapt generated
record names in the C sources from the former `main` package to `std.io`
(`ly_native_std_2eio__...`). They still include `lyric_native.h`; do not cast
between independently declared look-alike records.

Arrange the Lyric compiler's packaged assets so both `.ly` files and
`stdlib/native/**/*.c` retain their relative paths beside the compiler executable.
The original C# project used `Content` copy rules; that build-system mechanism is
historical, not a requirement on the Lyric implementation. Within the executable
driver's existing filesystem/link-error boundary, resolve the compiler-adjacent
library and enumerate its `native/*.c` files. Sort them ordinally and supply them
before explicit user C inputs and ordered libraries. Preserve the generated-header
include path, argument-list invocation, error reporting, and publish-after-success
behavior. A missing native directory contributes no adapters and remains valid
for a minimal alternate library.

Do not add a manifest, global registry, working-directory fallback, or semantic
adapter state. The driver owns executable construction. Plain `--emit-c` remains
C emission; external harnesses explicitly choose their native sources. This also
lets tests replace one boundary operation without linking a second real adapter.

Convert the four practical examples to `std.io` clients and delete their duplicate
wrappers and adapters. Preserve recursive walking as application policy. Preserve
all existing close, partial-write, error-versus-EOF, and symlink behavior. Test a
copied compiler installation from an unrelated working directory: a normal build
in the source checkout cannot prove relocation or candidate isolation.

## Parse options without breaking expressions

An interpolation field retains its original expression child. Store the suffix
as a source region, not another owned options string. Literal segments remain
`StringText`, with the lexer's decoded byte payload.

The lexer tracks nested delimiters. A colon at the field's outer level starts the
literal options; a colon inside a nested record expression does not. Publish one
options token and retain the existing field-end token. Extend both the handwritten
parser and PEG adapter rather than replacing the interpolation expression grammar.

Lexical shape and semantic meaning are different checks. An empty suffix is not
an option. Precision permits `0` or a nonzero-leading decimal, not `.00` or `.03`.
Bounds and applicability are semantic: a syntactically valid width may exceed
`u32`, and a valid presentation letter may be wrong for the field's type.

Read an optional source region only when it is present. An omitted suffix has a
sentinel offset; treating that as an ordinary empty readable span caused a real
checker failure during development.

## Check types, then select a real function

Check field expressions in source order. Reject explicit `ref` and `const ref`
acquisition as formatted values, including grouped acquisitions. Reading through
an existing alias is different: it reads a value and is permitted.

Direct fields are exact byte arrays, bool, or integers. Test the complete bool
type, not only its leaf scalar kind; an array of bools is not a bool. Unsupported
aggregates require an explicit application conversion returning bytes.

Width is a minimum number of bytes. Text and bool default left; numbers default
right. Text may align but cannot truncate. Integers support decimal, hexadecimal
in either letter case, octal, and binary; no integer precision. A requested sign
is inserted only when no minus sign already exists. Zero padding requires a width,
cannot combine with explicit alignment, and goes after the numeric sign.

Preserve specific option diagnostics before reporting unavailable float conversion.
Do not admit a float and silently supply placeholder text.

Select the appropriate private function in `std.format`: bytes, bool, signed
integer, or unsigned integer. Bind `join_fields` on the enclosing interpolation.
For `to_string`, retain a canonical builtin with one specially checked argument;
its selected formatter is the separate tracked dependency described above.

Lookup is not enough. Resolve each selected signature and check its exact canonical
result and ordered parameter types, argument modes, and byte-borrow permission.
The result is bytes. Bytes take a read-only reference; bool and integer inputs are
values. Integers use signed or unsigned 64-bit input plus radix and presentation
options. Reject foreign substitutions and incompatible helpers with a controlled
semantic diagnostic before lowering. Parameter names are not part of this internal
calling contract. A well-typed helper body still needs behavioral tests.

The formatter-use parent methods validate same-analysis membership and absence of
an existing link before mutation. Add updates the collection and fact pointer;
remove clears both. Analysis removal must refuse a still-linked fact. Teardown
uses those operations rather than clearing one endpoint independently.

## Build formatting in ordinary Lyric

Unsigned digit generation needs no native conversion routine. Repeatedly take
remainder and quotient by the selected radix, append the corresponding ASCII byte,
then reverse the collected bytes. Zero must execute one iteration. Validate the
supported radices; uppercase changes only hexadecimal letter selection.

For negative signed input, do not negate the minimum signed integer. Compute
`-(value + 1)` in signed arithmetic, convert that representable value to `u64`,
then add one. Prefix the resulting magnitude with a minus. The same unsigned
routine therefore covers every signed endpoint without unsafe arithmetic.

Keep sign policy separate from digit production. Preserve a minus already present;
otherwise add the requested plus or space. Padding receives bytes, a minimum width,
an alignment choice, and a zero-padding choice. Allocate the final length once.
For numeric zeros, copy a leading sign first, fill zeros next, then copy the digits.
For ordinary padding, fill spaces and place bytes at the selected edge. Even when
no padding is needed, the result is independent storage.

Bool conversion chooses the literal bytes `true` or `false`, then uses the same
text padding routine. These are byte operations, not Unicode column calculations
or NUL-terminated C string operations.

`join_fields` borrows the caller-owned array of byte-array pieces. First count
all lengths with checked arithmetic; then resize one owned result and copy each
piece into it. Ordinary aggregate aliases in these loops borrow existing storage;
they do not create independent payload owners. The caller keeps every captured
piece alive through the join, registers the returned owner, and then cleans up
its temporary pieces. The join does not destroy its borrowed input. Its result
owns independent bytes, so it survives that cleanup.

Use an ordinary index-controlled loop and acquire each selected piece with
`let piece = const ref parts[index]`. Acquire selected bytes with the same
local `const ref` form when copying them. This is the existing Chapter 20
read-only acquisition syntax, not a new loop construct. `for ref` requests
writable access and therefore cannot iterate by reference over this immutable
parameter. Do not copy the whole parameter into a mutable local merely to use
that loop. The caller keeps the borrowed parameter storage alive through the call; these
local aliases remain nonowning and subject to the existing last-use lifetime rules.

### Grader-facing private helper contracts

The public library-core grader calls the following private helpers through a
disposable standard-library forwarding adapter. Keep these signatures so it can
test the actual digit and padding algorithms independently of compiler lowering:

```lyric
func integer_digits(value: u64, radix: u64, upper: bool) -> [u8]
func signed_digits(value: i64, radix: u64, upper: bool) -> [u8]
func pad_field(value: const ref [u8], width: u32,
    left: bool, zero: bool) -> [u8]
```

These are body-required interface sketches, not additional public APIs or
compiler-selected symbols. Parameter names are descriptive rather than a matching
requirement. All three return fresh owned bytes. The digit helpers and padding
policy are the algorithms described above; the adapter must not implement an
alternative formatter.

### The compiler-selected library contract

Keep the following functions private in `std.format`. Their signatures are an
internal contract between semantic checking, lowering, and the shipped library;
they are not new public application APIs. All return a fresh owned `[u8]`:

```lyric
func format_bytes(value: const ref [u8], width: u32,
    left: bool) -> [u8]
func format_bool(value: bool, width: u32, left: bool) -> [u8]
func format_signed(value: i64, radix: u64, uppercase: bool,
    sign: u8, width: u32, left: bool, zero: bool) -> [u8]
func format_unsigned(value: u64, radix: u64, uppercase: bool,
    sign: u8, width: u32, left: bool, zero: bool) -> [u8]
func join_fields(parts: [[u8]]) -> [u8]
```

These are interface sketches; implement their bodies rather than add separate
bodyless declarations. `width == 0` means no minimum width. `left` selects left
alignment; text and bool default left, numbers default right. Integer presentation
selects radix 2, 8, 10, or 16, and only `X` selects uppercase digits. `sign` is zero
when omitted, otherwise the byte for `+` or space. `zero` requests numeric zero
padding after the sign. The checker has already rejected incompatible options.
`to_string` supplies these same defaults; it does not own another conversion
algorithm. Narrow signed and unsigned integers widen to `i64` and `u64`
respectively without changing their values.

Resolve the admitted library function and check its signature before storing its
selection on a fact. Require the exact parameter count and canonical types, an
owned byte-array result, and an ordinary nonforeign function. Only the first
parameter of `format_bytes` has an explicit reference annotation, and it must be
read-only. The ordinary aggregate parameter of `join_fields` still borrows its
selected storage under the existing aggregate parameter rule. Missing
helpers and incompatible signatures are located semantic errors, not deferred C
compiler failures. A function with the correct name alone is insufficient.

## Capture first, assemble second

Use the existing expression work stack. Lower a field, save its resulting IR
value, and schedule the next field. Do not call a formatter as soon as its field
finishes. After every field succeeds, walk the original segment order and produce
literal or formatted pieces.

Explicit byte-array copies provide the owned interpolation snapshots. Ordinary
aggregate reads borrow storage and cannot provide this guarantee. A later field
may mutate the original storage without changing an earlier captured copy. A
later `?` takes the ordinary return path before assembly; already registered
temporary owners participate in that path's cleanup. Do not invent an
interpolation cleanup stack.

A shared `FormatCaptured` lowering helper supplies the selected function's typed
arguments. Widen signed and unsigned inputs through normal conversion operations.
For bytes, create an anonymous local address and store the captured snapshot into
it using the existing ownership transfer. Borrow that stable holder for the
synchronous call. Scalar options come from checked metadata, not reparsed text.
Each formatter call returns an ordinarily tracked owned byte array.

Transfer all pieces before constructing the nested array that consumes them.
Keep that array in a caller-owned temporary and borrow it for the join call.
Register the returned array owner before cleaning up the input temporary and its
pieces. Preserve producer-before-consumer execution order: creating a consumer
first and adding its ownership-transfer operands afterward is invalid even if
the ownership intent is correct. Validation caught this ordering mistake before
C execution during the original development.

No new emitter formatting algorithm is necessary. Calls retain canonical targets,
literal segments reuse byte-payload array construction, and normal ownership
operations release or transfer values. `to_string` invokes the same lowering helper
with omitted/default options after evaluating its one argument.

## Exercises

The command recipes below are historical Edition 1 invocations. At chapter entry, adapt their invocation to the accepted Lyric predecessor while preserving the existing checks and comparison contracts.

Start from the accepted Chapter 21 implementation. Build the standard-library
promotion as part of this chapter: the prerequisite still contains the Chapter 20
example implementations. Implement the packaging, syntax, semantic binding,
formatter relationships, Lyric algorithms, and capture-before-assembly lowering
taught above. Do not copy a completed Chapter 22 library or compiler into the
candidate. Keep public graders outside the candidate, readable but not editable.

Run commands from the public book/grader checkout root. `CANDIDATE_ROOT` is the
absolute candidate implementation root, not that public checkout. Supply an
installed .NET 10 SDK through `DOTNET`; Python 3 and the existing C11 toolchain
are required. PEG checks additionally require the already-provisioned local
Node/Peggy dependencies. These commands do not authorize downloads.

```sh
set -eu
DOTNET=${DOTNET:-dotnet}
: "${CANDIDATE_ROOT:?set the absolute implementation root}"
export CANDIDATE_ROOT
for configuration in Debug Release; do
    "$DOTNET" build "$CANDIDATE_ROOT/compiler/Lyric.csproj" \
        -c "$configuration" --no-restore --nologo --tl:off
    output="$CANDIDATE_ROOT/compiler/bin/$configuration/net10.0"
    compiler="$output/Lyric.dll"
    for test in stdlib_io syntax semantics \
        library_boundary formatted_file; do
        python3 "graders/ch22/$test.py" "$DOTNET" "$compiler"
    done
    for test in integer_digits formatting; do
        python3 "graders/ch22/$test.py" "$DOTNET" "$compiler"
        python3 "graders/ch22/$test.py" --soa \
            "$DOTNET" "$compiler"
        python3 "graders/ch22/$test.py" --debug \
            "$DOTNET" "$compiler"
        python3 "graders/ch22/$test.py" --soa --debug \
            "$DOTNET" "$compiler"
    done
    python3 graders/ch22/formatter_model.py \
        "$DOTNET" "$CANDIDATE_ROOT" "$configuration"
done
```

The model observer builds candidate source; run these commands sequentially,
not concurrently with another build campaign. The relocation and file graders
cover all four layouts internally. The execution graders check exact bytes at
both C optimization levels. A negative case passes only with its specified exit,
location, and diagnostic—not a crash or unrelated failure. See the
[public comparison contracts and test inventory](../graders/ch22/README.md).

Completion also requires the retained suite, not just these focused checks:

1. Run `make test` in the candidate root, supplying `DOTNET` and an absolute
   `GRADERS` path to the public grader directory. This covers Chapters 1–15 in
   both configurations, not later chapters or PEG.
2. Run both complete shell blocks in [Chapter 20's exercises](chapter-20.md#2011-exercises):
   its focused native/I/O matrix and its retained Chapters 16–19 block. Export
   `CANDIDATE_ROOT` as above so I/O checks use candidate-owned library/adapters.
   Source observers choose their documented configurations; do not run them
   concurrently against the same build tree.
3. Run the focused shell block in [Chapter 21's exercises](chapter-21.md#exercises),
   including its four float layouts, target checks, and unsafe-conversion checks
   in each build. Do not execute undefined unsafe inputs.
4. Run the four inherited PEG fixture sets listed in Chapter 20's exercise block, then
   the Chapter 22 syntax suite below. The PEG harness locates the Release
   compiler relative to its own module, not through `CANDIDATE_ROOT`. For a
   separate candidate, use an authorized staging tree containing the unchanged
   public harness and frozen candidate Release artifacts at those relative
   paths; record that accommodation rather than testing the reference binary.

```sh
DOTNET="$DOTNET" node tools/peg/test.mjs \
  graders/ch22/syntax.json
```

All applicable checks must pass. The four valid-float capability rejections in
this chapter are explicitly chapter-only; the later float-formatting integration
chapter replaces them with real conversion successes. Chapter 23 supplies static
data and bit extraction, not float formatting. Invalid-option, capture, ownership, packaging, binary
output, and I/O checks remain retained. Automated checks do not establish
exhaustive allocation reclamation, all platforms, or human acceptance. Complete
the practical walkthrough below and report any human-only check still pending.

## Take it for a Spin

The following walkthrough records the Edition 1 command interface and expected behavior. Its Lyric invocation remains to be established at chapter entry; it has not been run for this edition.

Run from the candidate project root after an offline Release build. Set `DOTNET`
to your .NET 10 host. Python 3 and a native C compiler must be available. This
creates a temporary directory and one binary file, then removes both, including
on failure. It uses no network or credentials. Compilation does not run the client.

```sh
(
  set -eu
  compiler="$PWD/compiler/bin/Release/net10.0/Lyric.dll"
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  cat > "$work/main.ly" <<'LYRIC'
func write_report() -> Status {
    let path = "report.bin"
    let file = std.io.create_file(ref path)?
    let b = [65u8, 0u8, 255u8]
    let n = 42
    let report = f"bytes={b}; count={n:05d}; ready={true}\n"
    let progress = file.write_all(ref report)
    progress.status?
    assert(progress.written == len(report))
    file.close()?
    println("report written")
}
func main() {
    let status = write_report()
    assert((const ref status).is_ok())
}
LYRIC
  "$DOTNET" "$compiler" "$work/main.ly" -o "$work/report"
  test ! -e "$work/report.bin"
  (cd "$work" && ./report)
  python3 - "$work/report.bin" <<'PYTHON'
import pathlib
import sys
actual = pathlib.Path(sys.argv[1]).read_bytes()
expected = b"bytes=A\x00\xff; count=00042; ready=true\n"
assert actual == expected, (actual, expected)
print("exact binary report verified")
PYTHON
)
```

Expect `report written` followed by `exact binary report verified`. The bytes after
`bytes=` include NUL and `0xFF`: this is neither a C string nor validated UTF-8.
Formatting constructs an independent byte array first. The subsequent write can
fail or make partial progress; checking its status is essential.

This block passed verbatim against the Release compiler, including the exact binary
comparison and normal shell cleanup. Human walkthrough acceptance remains separate.
