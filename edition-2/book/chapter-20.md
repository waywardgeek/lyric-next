# Chapter 20 — A synchronous C boundary and practical byte I/O

![Native-pointer type dependency](figures/ch20-native-pointer.svg)

![Native resource ownership](figures/ch20-resources.svg)

![Stored result values](figures/ch20-results.svg)

## The shared vocabulary

**`SemanticType`** remains the analysis-owned canonical description of a type.
This chapter adds the `NativePointer` kind. Its `Element` is its pointee, and the
pointee records its native-pointer dependents. Those are reciprocal semantic
links, not runtime resource ownership. Retiring a pointee invalidates dependent
pointer types; retiring a pointer type does not close a directory or free C memory.

**An opaque declaration** names an incomplete native resource type. It has nominal
identity and ordinary module visibility, but no Lyric value layout, fields, or
construction operation. `ptr<DirectoryState>` is a value; `DirectoryState` itself
is not a storable value. The existing declaration and canonical-type machinery
hold this vocabulary. There is no separate foreign-function registry.

**`SemanticSymbol`** continues to identify callables and parameters. Foreign-call
identity comes from the declaration; trusted-body authority comes from the actual
implementation body. A reference parameter's write permission is separate from
its address representation.

The practical examples introduce resource owners and value-like result records.
`File` owns a descriptor. `Directory` owns an opaque native directory state.
`WriteProgress` reports a count and a `Status`; `DirectoryEntry` contains an
independent byte name and classification flags. These are example-local APIs,
not new automatically imported standard-library declarations.

`NativeDirectory` is the adapter's allocated C state. It owns a native `DIR`
stream and temporarily borrows the latest entry name from that stream. That name
may be overwritten by advancement and is invalid after close. `Directory.next`
copies it into the independent byte array stored by `DirectoryEntry` before
returning. `DirectoryStep` stores an entry only in its Entry variant; End has no
entry. `WriteProgress` stores a count and the existing Chapter 19 `Status` value.
These results are value-like; they do not acquire parent back-pointers.

The resource figure describes external lifetime contracts, not a new Lyric
object graph inside libc. The OS descriptor and `DIR` implementation do not gain
fabricated back-pointers to their wrappers. The wrappers own the obligation to
close them, clear their own handles before the attempt, and never expose raw
ownership to ordinary callers. The native state can have no stream after a
failed open; the wrapper can have no resource after close. Hollow arrowheads
mean one slot, not that the slot is always occupied.

## Introduction

A language becomes useful when it can reach the surrounding operating system.
That does not mean every platform detail should become a language feature. We
will build a small synchronous C boundary, then use thin adapters for real byte,
file, and directory operations. Native integer widths, path termination, `errno`,
and resource protocols stay explicit at that boundary.

The development sequence matters. We first made scalar calls work, then shared
plain-data layouts, pointer transport, trusted pointer access, and borrowed byte
buffers. Only then did we build the file and directory APIs. The examples expose
why these contracts matter: a successful write can be short, null from `readdir`
can mean either error or EOF, and a copied pointer does not become a second owner.

## TL;DR

- `extern "C" func` declares a native function. An ordinary bodyless declaration
  still requires its ordinary Lyric implementation.
- `ffi func` grants the actual Lyric body authority to call foreign functions and
  access native memory. It does not turn off the rest of semantic checking.
- Start with fixed-width integers, compatible nonempty plain-data structs,
  supported typed pointers, and synchronous byte-buffer parameters. Do not export
  managed object handles or array descriptors as C values. Chapter 21 extends
  this introductory boundary with `f32`/C `float` and `f64`/C `double`
  support. The maintained bootstrap implements that extension; this chapter
  still constructs the narrower introductory subset. Variadics and callbacks remain outside scope.
- Native pointers can be transported without ownership. Dereferencing them is a
  trusted operation whose bounds, alignment, lifetime, and provenance are external
  obligations. They are not checked Lyric references.
- `const ref` explicitly borrows initialized storage without write permission.
  Ordinary aggregate parameters borrow selected storage; explicit copies are
  independent. Scalar value parameters keep their value semantics.
- A foreign byte-buffer parameter expands into adjacent data-pointer and count
  parameters. C may use the bytes only during that call and must honor constness,
  extent, and the no-retention/no-reentry contract.
- Keep checking, lifetime analysis, lowering, IR validation, and C emission in
  agreement. Admission alone does not demonstrate execution.
- A resource wrapper owns cleanup. Clear its live handle before attempting close;
  do not retry an interrupted close blindly or send a finalizing counted object
  through an ordinary receiver call.
- Preserve partial write progress. Distinguish directory EOF from error. Copy
  directory names before advancing native enumeration.

## 20.1 Make trust visible in syntax and callable identity

Use an explicit declaration rather than guessing that a missing Lyric body is a
native import:

```lyric
extern "C" func native_sum(left:i32, right:i32) -> i32

ffi func sum(left:i32, right:i32) -> i32 {
    return native_sum(left, right)
}
```

`extern` and `ffi` are contextual prefixes, not a blanket expansion of the keyword
set. Preserve the parser's existing name, parameter, result, and body child roles.
The foreign declaration has an ABI string and no body. The trusted implementation
has a normal body with explicit authority. Follow the PEG's ordered alternatives
in the handwritten parser and test both recognizers.

Derive foreign identity from the canonical callable declaration. Derive trust
from its actual implementation syntax. For a separate declaration/body pair,
putting `ffi` on the declaration alone must not authorize an unmarked body.
Neither package membership nor a field initializer grants authority.

Validate every foreign signature, including unused declarations, before exempting
it from the ordinary missing-body rule. Reject non-C ABIs, bodies, generic foreign
functions, member functions, and unsupported parameter/result types. Keep the
shared argument checker as the authority gate for foreign calls.

The native linkage name is the declared function name. Require a portable ASCII
C identifier, excluding C keywords, leading underscores, `ly_`, and `main`.
Ordinary Lyric identifiers keep their existing Unicode rules. There is no alias
syntax in this increment; use an adapter when a native name or prototype does not
fit. Platform-header conflicts remain native compilation failures, not an excuse
to guess C declarations.

Foreign functions have no Lyric body to lower. Exclude them from body lowering,
not from signature validation. Calls retain their canonical `SemanticSymbol` and
use the ordinary call instruction. Do not manufacture empty IR bodies or add a
parallel call-resolution system.

## 20.2 Share a real C contract

Begin with the eight fixed-width signed and unsigned integer types. Generated C
must assert `CHAR_BIT == 8`: `sizeof(char) == 1` would not establish eight-bit
bytes. Runtime strings remain arbitrary byte arrays, not implicitly terminated C
strings.

Admit a nominal struct at the native boundary only when it is nonempty, finite,
and recursively composed of supported fixed-width integers and compatible
structs. Arrays, references, managed handles, empty structs, and pointer-bearing
structs are not in this by-value subset. A type being legal in ordinary Lyric
storage does not make it an ABI value.

Generate a shared header from the same declarations used by C emission. Include
only native-signature-reachable compatible definitions and prototypes; do not
publish runtime array descriptors or private object layouts. Give shared structs
unambiguous stable C names derived from package and declaration identity, escaping
name bytes so distinct Lyric names cannot collide. Preserve field order and use
the generated field names in adapters.

The native build places `lyric_native.h` beside its generated C and makes that
header available to additional C sources. An adapter includes it rather than
redeclaring a merely similar struct and casting between the two. Independent
layout tests check size, alignment, offsets, and by-value calls. A matching size
alone is insufficient.

Keep the native driver shell-free: pass separate argument-list entries to the C
compiler. Preserve ordered libraries, place source/include inputs appropriately,
and treat supplied native sources as trusted code. The build produces an
executable; it does not run it automatically. On failure preserve an existing
output and clean temporary build state under the driver's established contract.

## 20.3 Canonical pointers are values, not owners

Use one family, `ptr<T>`, for supported fixed-width integer pointees, compatible
plain-data struct pointees, and declared opaque pointees. Do not infer array
extent or lifetime from that type. An opaque pointee cannot be indexed or loaded:
there is no known element size.

Intern pointer types through the existing canonical-type machinery. Validate a
live same-analysis pointee before mutation. Establish both `Element` and its
reverse native-pointer dependency before publishing the new type. Roll back a
failed construction without leaving partial membership. Retirement must cascade
through dependent types and detach reciprocal links exactly once.

Do not use pointer transport as permission to dereference. Ordinary code may
store, copy, pass, return, compare same-typed pointers for equality/inequality,
and use null. Those operations do not retain, free, or close anything. There is
no mixed-pointee equality, ordering, integer conversion, general arithmetic, or
implicit conversion to a Lyric reference. Do not promise safe equality on stale
C pointers whose resource lifetime has ended.

Native null needs its own IR operation. A counted-class null handle may use a
different debug or layout representation; reusing it for C pointers is incorrect.
Validate `NullPointer` as a zero-operand native-pointer result and emit `NULL`.
Both observable defaults and empty/moved-from pointer storage use native null.
Pointer copies have no retain/release operation. Test defaults in locals, globals,
struct fields, fresh array slots, and truncated/regrown slots in every layout.

C type discovery must find pointees from both foreign signatures and ordinary IR
storage. An internal-only pointer declaration must not rely on a foreign function
happening to root its layout. Emit opaque incomplete declarations before their
uses, but never invent opaque bodies.

## 20.4 Trusted access selects native storage once

Inside an actual `ffi` body, supported concrete pointers allow indexed reads and
writes, whole plain-data struct access, and inline field selection. Evaluate the
pointer and index once in source order. Lower the selection to an address of the
exact pointee type, then reuse ordinary typed loads and stores.

Unlike managed array selection, native indexing has no known initialized length.
The trusted wrapper must establish valid extent, alignment, and lifetime. Keep
that absence of a bound explicit; do not emit a fake managed-array check.

For `p[index].nested.field`, recursively select inline storage. Loading the struct
into a detached temporary and then modifying that copy would silently lose the
native write. Conversely, a deliberately copied struct value is detached and
follows ordinary Lyric mutation rules.

Recognize the native-storage origin through grouping and inline field projections.
Use that same query to refuse Lyric reference acquisition from native storage,
avoid imposing managed-array root mutability on native writes, and prevent the
lifetime analyzer from inventing a managed destination owner. Still traverse all
pointer, index, and right-hand-side expression effects in execution order.

Adding the selection operation requires its lowering, operand/result/arity
contract, emitter admission, and C expression. Missing any of these is an internal
compiler integration failure, not a successful source rejection. Execution tests
must observe C-visible writes and single evaluation order, not only semantic
acceptance.

## 20.5 Explicit read-only references

Declare read-only parameters with `const ref`; at a call, use `ref` to borrow
storage with the permission declared by the formal parameter:

```lyric
func inspect(bytes:const ref [u8]) -> u64 {
    return len(bytes)
}

func example() {
    let bytes:[u8] = [65, 0, 255]
    let count = inspect(ref bytes)
}
```

The complete two-token prefix is contextual; standalone `const` remains an
identifier. Named reference aliases keep a fixed target. A const alias accepts
initialized immutable or mutable storage, but cannot replace it, write through
it, resize through it, acquire a derived writable alias, or forward it to a
writable parameter. Call-site `ref` uses the declared parameter's permission:
immutable storage and read-only aliases may satisfy a `const ref` parameter,
but not a writable `ref` parameter. Explicit `const ref` arguments remain
accepted for compatibility; they are not required. Outside parameter-directed
borrowing, `let view = ref storage` still requests a writable alias;
`let view = const ref storage` creates a read-only alias. This contract must survive generic specialization and separate-body
signature matching as well as direct calls.

Reuse the address representation and existing reference lifetime model. Write
permission is not the same fact as being a reference. Thread that permission
through acquisition, roots, inline fields, indices, aliases, and argument checking,
including cached generic argument checks. Do not weaken ordinary mutation checks
when adding read-only acquisition.

Constness is not an immutable snapshot and does not freeze referenced class
objects. Another valid alias can mutate the same storage in place, and a const
view sees that change. An ordinary aggregate parameter also borrows its selected
storage; only an explicit copy provides independent aggregate storage. Include
these borrowed parameters in the existing origin and effect analysis rather than
assuming that only parameters spelled `ref` can affect caller storage.

The existing effect summaries describe storage invalidation, not all writes.
Therefore an empty summary does not prove read-only behavior. This chapter uses
explicit declarations; whole-program may-write inference and automatic copy
elision are not prerequisites. Const reference fields and borrowed-pattern syntax
are outside this increment.

## 20.6 Borrow bytes across exactly one foreign call

A foreign `[u8]` parameter is a synchronous read-only borrow. `const ref [u8]`
adds explicit read-only acquisition; `ref [u8]` requires writable acquisition.
Each expands in place into adjacent C data-pointer and `uint64_t` count parameters.
Use `const uint8_t *` unless the parameter has write permission. Other scalar and
buffer parameters preserve their source order. Never pass a Lyric descriptor to C.

Select each buffer once. For existing storage, borrow that storage; do not
introduce an implicit array copy at the native boundary. A computed read-only buffer can
be kept alive as an owned temporary for the call. Writable exposure requires
existing writable storage. Skip ordinary argument widening and ownership transfer
for buffer operands; C receives neither the descriptor nor its ownership.

Descriptor survival is not backing-storage survival. While evaluating later
arguments, retain a backing lease one depth deeper than the selected descriptor,
using the existing array observation and derived-reference machinery. Use those
leases after all arguments have been evaluated to reject intervening resize or
replacement. Keep them separate from positional saved-reference bookkeeping so
parameter indices remain correct. Computed owned temporaries stay alive until
after the call.

The IR validator must accept the intended borrowed storage forms, check exact
buffer type, and exclude these operands from ordinary ownership consumption.
Emission then derives pointer and count from the same captured selection. Test
same-storage read-only/writable aliases: a C write observed through the read-only
view demonstrates that no hidden array copy intervened. Also test later-argument
invalidation and preserve explicit independent-copy controls.

C must not retain the pointer, resize/free its storage, access the descriptor, or
reenter Lyric while the borrowed pointer is exposed. Empty buffers have count zero;
C must not dereference their pointer. These obligations are trusted contracts,
not a proof about arbitrary native code or a process sandbox.

## 20.7 Put platform adaptation at a small boundary

POSIX uses native `int`, `size_t`, `ssize_t`, flags, and `errno`. A same-sized Lyric
integer does not automatically establish a compatible C prototype. The examples
use thin C adapters including the real platform headers and generated header.
They validate ranges before conversion, capture `errno` immediately after failure,
and return normalized plain-data outcomes. Lyric constructs `Status` values
with Chapter 19's static factories, `Status.ok()` and
`Status.error(code, message)`. Inspect an existing value with `(const ref status).is_ok()`,
`(const ref status).code()`, or `(const ref status).message()`. These are ordinary struct methods, not
compiler intrinsics or native calls.

Paths are bytes. Reject embedded NUL, allocate room for a terminator with overflow
checks, copy the bytes, and append NUL only inside the adapter. Free temporary path
storage on every ordinary return. Do not expose C string ownership as a language
string feature.

`write_once` makes one attempt and returns actual progress, including a short
write. It borrows the descriptor and never closes it. Do not retry EINTR or busy
loop on would-block. A real nonblocking-pipe grader checks progress, would-block,
and broken-pipe behavior independently of a deterministic working sink.

## 20.8 Own a file, not every copied handle

A counted `File` has one private descriptor. Copied handles share that owner.
`open_file` opens read-only; `create_file` uses exclusive creation rather than
truncation. Only successful native opening constructs the owner. Exclusive
creation uses `O_CREAT | O_EXCL`, requesting `0600` subject to umask; a separate
existence check would introduce a race.

`read(ref bytes)` returns the actual count. Zero means EOF only for a nonempty
request. `write_once(ref bytes)` borrows its input and reports one attempt.
Closed-owner operations return FailedPrecondition. Explicit close is idempotent:
save the descriptor, mark the owner closed, then call the scalar close helper.
Report the first failure without restoring the descriptor or attempting another
close during finalization. Close failure and durable storage are separate issues;
this API has no fsync guarantee.

The finalizer performs best-effort cleanup and discards the returned Status
explicitly. It calls the descriptor helper, not `self.close()`: an ordinary
counted receiver call can introduce cleanup involving the finalizing object and
violates the existing finalizer rules. No fallible constructor or exception
unwinding mechanism is required.

`WriteProgress { written, status }` preserves the successful prefix on every exit
from `write_all`. Loop in Lyric, borrowing the whole buffer and giving a checked
internal offset to the adapter. Stop on the first error. A zero count while bytes
remain returns Unavailable rather than spinning. Reject an impossible count larger
than the remainder before addition. On success, `written` equals input length.
An open file accepts empty input without a native call; a closed file still fails.

An ordinary progress struct does not inherit mandatory Status/Result handling.
Callers must inspect `(const ref progress.status).is_ok()` and handle a failure. Do not resend the whole buffer after a
partial failure: the prefix already reached the destination. This example does
not yet expose a public resume-at-offset operation.

## 20.9 Copy directory entries before advancing

`Directory` owns one opaque native state. That state owns its `DIR *`, captured
error, and current native entry view. Opening uses that same state to report an
error without a global last-error slot. On failure, release it rather than publish
a live owner. Null state allocation reports ResourceExhausted.

For each `next`, invalidate the saved view before advancing. Clear `errno` before
`readdir`; on a null result, capture it immediately. Zero means EOF, nonzero means
failure. Skip dot entries. Classify with `fstatat` and no symlink following rather
than relying on `d_type`. A classification failure, including concurrent removal,
is an error, not EOF.

Return the byte-name length and classification first. Lyric allocates the exact
length and asks the adapter to copy the current name before another native read.
`DirectoryEntry` then owns independent bytes, valid after advancement or close.
`Result<DirectoryStep>` distinguishes error from `DirectoryStep.End` and
`DirectoryStep.Entry(entry)` without using a magic empty name.

Close clears the Lyric pointer before freeing native state. The counted finalizer
uses the pointer-only cleanup helper; aliases cannot cause a second close. Test
actual descriptor counts around scoped owners and error returns, while describing
the observer's bounded range rather than claiming a universal leak detector.

Recursive traversal stays in Lyric. Build child paths explicitly, never call
`chdir`, and descend only into entries classified as directories. Use an explicit
depth limit. Ordering is unspecified. Directory symlinks observed by enumeration
are not followed, but a path can change before a later open: this is not a
filesystem snapshot or adversarial-path confinement mechanism. Newline-delimited
example output is likewise not a general serialization for arbitrary byte names.

## 20.10 Keep compiler visitors in agreement

The directory example exposed a checker defect: the expression scheduler visited
binary expressions inside a record initializer, but hint discovery stopped after
learning the record's nominal type. A later dictionary lookup crashed instead of
checking the source.

Teach the repair where the visitors are built: discover record field-value hints
bottom-up even when the record's own type is already known. Use the parser's actual
field shape—its name is stored on the field node and its value is child zero.
Do not infer child indices from the surface syntax. Hint discovery does not execute
those expressions or duplicate their effects. Retain a nested-record regression
and the earlier struct/enum checks.

The same principle applies throughout this chapter: syntax, semantic permissions,
lifetimes, IR contracts, and emitted behavior must agree on one operation. A build
or a semantic admission check establishes only its own stage.

## 20.11 Exercises

Start from your accepted Chapter 19 implementation. Implement this chapter in
that candidate; do not copy the reference compiler or the example implementations.
The public grader source and fixtures are readable requirements, not hidden
answers. Do not edit their expected results to accommodate your implementation.

1. **Declare trust without replacing the call pipeline.** Add the contextual
   `extern "C"` and `ffi` forms. Keep one canonical callable identity through
   checking, lowering, and emission. Reject unsupported signatures even when
   unused. Verify separate-body authority: a trusted declaration does not make
   an ordinary implementation trusted.
2. **Publish a small ABI.** Admit fixed-width integer values and the recursive
   plain-data struct subset. Generate shared native declarations from the same
   source as emitted C. Support the documented native source/library arguments,
   preserve their ordering, and leave an existing output intact on link failure.
3. **Represent pointers honestly.** Add canonical native-pointer types and their
   complete reciprocal dependency links. Implement transport, native null,
   defaults, and same-type equality separately from trusted memory access.
   Retiring a pointer type must not retire its pointee. Retiring a pointee must
   retire its dependent types. Neither operation closes a runtime resource.
4. **Enforce permissions and storage lifetime.** Implement explicit `const ref`
   acquisition, forwarding, generic specialization, and split-body agreement.
   Preserve ordinary array value copies. Implement foreign byte buffers as
   synchronous pointer/count borrows, with backing-storage survival across later
   argument evaluation. Verify both no-copy alias observation and rejection of
   intervening invalidation; neither test replaces the other.
5. **Build the resource examples.** Implement one-attempt descriptor writes,
   counted owned files, exclusive creation, reads, explicit close, and
   progress-preserving `write_all`. Keep retries and accumulated progress in
   Lyric. Make finalization best-effort and avoid passing the finalizing object
   through ordinary counted receiver cleanup.
6. **Enumerate and traverse.** Implement a counted directory owner, copied byte
   names, explicit entry/EOF/error outcomes, no-follow classification, and
   depth-bounded recursive traversal in Lyric. Never change the process working
   directory. Preserve cleanup on ordinary errors and describe the path-replacement
   race rather than claiming filesystem confinement.
7. **Audit the compiler visitors.** Extend every relevant parser, semantic,
   lifetime, IR-validation, and emission visitor. In particular, discover hints
   inside record field initializers even when the record's nominal type is
   already known. A compiler exception is not an acceptable source rejection.

### Chapter 20 checks

Run from the candidate repository root. These commands require Python 3, a
POSIX host, a C11 compiler and archiver on PATH, and an existing .NET 10 SDK with
restored project assets. Set `DOTNET` to that SDK's executable when it is not on
PATH. Use the existing pinned Node/Peggy setup described in Chapter 0 for the PEG
check; these commands do not authorize installing or downloading dependencies.
The compiler path is absolute because several graders deliberately change their
working directory. `Lyric.dll` is case-sensitive even on a host that happens to
accept other casing.

The following .NET commands and C# source-observer paths are the historical
Edition 1 recipe, not an Edition 2 build interface. At chapter entry, adapt
invocation and observers to the accepted Lyric predecessor while preserving
published test purposes, comparisons, and retained obligations. This prose pass
does not establish a replacement invocation.

```sh
set -eu
: "${DOTNET:=dotnet}"
root=$(pwd)
for configuration in Debug Release; do
  "$DOTNET" build compiler/Lyric.csproj -c "$configuration" --no-restore --nologo --tl:off
  compiler="$root/compiler/bin/$configuration/net10.0/Lyric.dll"
  for check in foreign_admission foreign_scalar byte_width native_link \
      foreign_struct opaque_admission foreign_opaque integer_pointer \
      integer_access struct_pointer struct_access borrowed_buffers const_ref; do
    python3 "graders/ch20/$check.py" "$DOTNET" "$compiler"
  done
  for check in posix_write posix_files write_all directories directory_errors; do
    python3 "graders/ch20/$check.py" "$root" "$DOTNET" "$compiler"
  done
  python3 graders/ch20/pointer_model.py "$DOTNET" "$root" "$configuration"
done
for fixture in syntax const_ref_syntax; do
  for configuration in Debug Release; do
    python3 graders/ch03/recognition.py \
      --fixtures "graders/ch20/$fixture.json" -- \
      "$DOTNET" "$root/compiler/bin/$configuration/net10.0/Lyric.dll"
  done
  DOTNET="$DOTNET" node tools/peg/test.mjs "graders/ch20/$fixture.json"
done
```

The five example-based I/O graders take the candidate root before the compiler
command. They read wrapper and adapter source only from that supplied tree, not
from their own grader location.

Every command must finish successfully. The native graders run their documented
AoS, SoA, runtime-debug, and combined layouts internally; that does not imply
that every retained earlier check runs in all four layouts. Positive executable
cases require the specified output and successful exit, with stderr checked as
specified by each grader. Negative cases require the intended diagnostic and
exit status: a crash or unrelated rejection is not a pass. See
`graders/ch20/README.md` for individual contracts and host assumptions, including
the bounded descriptor observer and nonblocking-pipe capacity assumption.

`native_conversion_probe.py` is a development experiment, not a retained
completion gate or evidence that native header imports are implemented.
The `directory_errors.py` substitution is fault injection at the native read
boundary; keep its evidence distinct from the real-filesystem directory grader.

### Retained checks through Chapter 19

The commands in this subsection are also historical Edition 1 invocations.
Their retained obligations remain; candidate invocation and source observers
are adapted at Edition 2 chapter entry.

Chapter completion also requires the retained earlier checks and structural
review of the construction above. `make test` covers Chapters 1–15 in **both**
Debug and Release internally. Do not wrap it in another configuration loop or
assume that a `CONFIG` argument selects only one configuration.

Run this first from the repository root, using the same prerequisites:

```sh
set -eu
: "${DOTNET:=dotnet}"
make test DOTNET="$DOTNET"
```

Then run the later retained checks below. The source-observer arguments are not
interchangeable with the compiler-invocation arguments. `native_cli.py` needs the
apphost and its runtime root; set `DOTNET_ROOT` to the directory containing your
existing dotnet executable and runtime installation when it is not already set.
These checks do not install a runtime.

```sh
set -eu
: "${DOTNET:=dotnet}"
: "${DOTNET_ROOT:?Set DOTNET_ROOT to the existing .NET runtime directory}"
root=$(pwd)
for configuration in Debug Release; do
  compiler="$root/compiler/bin/$configuration/net10.0/Lyric.dll"
  for check in generators array_iteration call_admission array_codegen inline_codegen; do
    python3 "graders/ch16/$check.py" "$DOTNET" "$compiler"
  done
  for check in cli_check; do
    python3 "graders/ch17/$check.py" "$DOTNET" "$compiler"
  done
  python3 graders/ch17/native_cli.py \
    --compiler "$root/compiler/bin/$configuration/net10.0/lyric" \
    --dotnet-root "$DOTNET_ROOT"
  for check in global_declarations global_modules global_safety defaults globals; do
    python3 "graders/ch18/$check.py" "$DOTNET" "$compiler"
  done
  for check in error_construction error_static fallible_returns library_contract \
      library_loading mandatory_handling propagation propagation_admission \
      propagation_safety status_layout status_values unit_payloads; do
    python3 "graders/ch19/$check.py" "$DOTNET" "$compiler"
  done
  for chapter in 17 18; do
    python3 graders/ch03/recognition.py \
      --fixtures "graders/ch$chapter/syntax.json" -- "$DOTNET" "$compiler"
  done
done
for check in expansion_model scope_ir; do
  python3 "graders/ch16/$check.py" "$DOTNET" "$root"
done
for check in discovery package_check diagnostics module_model package_model; do
  python3 "graders/ch17/$check.py" --dotnet "$DOTNET" --candidate-root "$root"
done
python3 graders/ch18/global_ir.py --dotnet "$DOTNET" --candidate-root "$root"
for check in fallible_identity library_lifecycle; do
  python3 "graders/ch19/$check.py" --dotnet "$DOTNET" --candidate-root "$root"
done
for chapter in 17 18; do
  DOTNET="$DOTNET" node tools/peg/test.mjs "graders/ch$chapter/syntax.json"
done
```

The source observers above select their own build configuration; running them
once is not a claim of Debug/Release observer coverage.

The Chapter 16 cross-implementation comparison is optional development evidence,
not permission to expose an older target solution to a fresh student. The
chapter-only historical checks are excluded according to their published
inventories; do not silently reclassify a failing retained test. Do not treat a
passing Chapter 20 matrix as cumulative language coverage.

## 20.12 Take it for a Spin

This walkthrough builds a local executable and creates a disposable directory
with one nested file and a symlink. It needs no credentials, network access, or
installation. It does not modify existing files outside its temporary directory.
The directory example reports errors as text, so the final output comparison is
part of the walkthrough rather than an optional check of an exit code.

This is the historical Edition 1 walkthrough invocation. At Edition 2 chapter
entry, supply the actual Lyric compiler invocation and candidate-owned example
paths, retaining the same disposable setup and observations:

```sh
set -eu
: "${DOTNET:=dotnet}"
root=$(pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT HUP INT TERM
mkdir -p "$work/tree/sub"
printf 'hello\n' > "$work/tree/plain"
printf 'nested\n' > "$work/tree/sub/child"
ln -s sub "$work/tree/link"
"$DOTNET" "$root/compiler/bin/Debug/net10.0/Lyric.dll" \
  "$root/examples/ch20/directories" \
  --c-source "$root/examples/ch20/directories/adapter.c" \
  -o "$work/walk"
(cd "$work" && ./walk) > "$work/observed"
python3 - "$work/observed" <<'PY'
from pathlib import Path
import sys
actual = sorted(Path(sys.argv[1]).read_bytes().splitlines())
expected = sorted([b'tree/plain', b'tree/sub', b'tree/sub/child', b'tree/link'])
assert actual == expected, actual
print('PASS directory traversal')
PY
```

Observe that `tree/sub/child` appears once and `tree/link/child` does not appear.
The order is intentionally unspecified. The symlink itself is an entry; it is
not traversed. This controlled example does not demonstrate safety against
concurrent hostile replacement of paths.

For binary file reading and exclusive creation plus `write_all`, follow the two
walkthroughs in `examples/ch20/files/README.md`. They check exact bytes, including
NUL and `0xff`, rather than treating file contents as UTF-8 text. For borrowed
standard-output writes and partial pipe progress, see
`examples/ch20/write/README.md` and the public POSIX graders.

Human walkthrough acceptance remains distinct from automated grader success.
