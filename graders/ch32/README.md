# Chapter 32 public grader contract

All cases in these five Python files are **retained**. Their literal case names
are stable identifiers; there are no chapter-only checks. Python is outside the
C# compiler and Lyric implementation languages. Cases and expected results are
public. Do not modify graders to accommodate an implementation defect.

- `relationship_parameters.py`: ordinary arguments separated from participants,
  argument positions, concrete generic endpoints, labels, arity and duplicate
  declaration refusals.
- `generic_implementations.py`: inference from either endpoint, separate canonical
  instances, destruction, same-name substitutions, child key calls, capability
  annotations, underdetermined patterns and malformed declarations.
- `array_defaults.py`: empty relationship ordinary arrays and independent copying;
  unrelated class arrays still require initialization (`LYC328`).
- `hash_index.py`: growth/removal, actual constant-hash collisions with both
  generic-substituted and directly named struct keys, byte keys, duplicate refusal
  with complete cleanup, private implementation methods, private unchecked
  attachment refusal, and refusal of a struct in a class-participant position.
- `dict.py`: entry identity, public value writes, independent key/value storage,
  copied key enumeration, constant-hash keys, normal finalizer effects, private
  key and private capability method refusals, unsupported float keys.

Run from the repository root. Use the existing .NET 10 SDK and native C compiler (`clang` by default, or `CC`); do not
install or download dependencies silently. The SDK and implementation DLL are
**two separate positional arguments**. A supplied compiler must have its runtime
and standard library beside it in the normal CLI layout. To test this reference,
build locally first so library sources are copied beside the DLL:

```sh
set -eu
DOTNET=/Users/bill/.local/share/ensemble-dotnet10/dotnet
DOTNET_GENERATE_ASPNET_CERTIFICATE=false "$DOTNET" build compiler/Lyric.csproj \
  -c Release --no-restore --nologo --tl:off
DLL=compiler/bin/Release/net10.0/Lyric.dll
for grader in relationship_parameters generic_implementations array_defaults hash_index dict; do
    python3 "graders/ch32/$grader.py" "$DOTNET" "$DLL"
done
```

The shared `graders/ch10/tuples.py` harness writes each supplied source unchanged
into isolated temporary paths; it does not inject a package declaration. For each
positive case it invokes the Lyric compiler with `--emit-c`, requiring exit zero
and empty stderr. It compiles the emitted C at native O0 and O2 using `CC` when
set, otherwise `clang`, requiring native compiler exit zero (native compiler
stderr is not asserted empty). Each executable must exit zero with exact expected
stdout bytes and empty stderr. There is no output normalization.

A refusal also uses `--emit-c`: exit exactly one, empty stdout, and stderr matching
`:<digits>:<digits>: error <specified LYC code>:`. The full diagnostic sentence is
not compared. Crashes, timeouts, unrelated codes or arbitrary nonzero exits do not
satisfy that contract. Every subprocess—Lyric compilation, native compilation,
and execution—has a 30-second timeout. No paid services, credentials or network
calls are used.

## Earlier regressions and evidence limits

The cross-module inheritance privacy correction also extends retained
`graders/ch31/visibility.py`; run it with the same SDK and DLL arguments. During
construction, selected Chapter 30 ArrayList/OneToOne/list executions and Chapter
31 structural/inherited/annotation executions were replayed. These selections
are bounded evidence, not a replacement for the full retained suite.

Construction used focused checks under the then-current no-long-tests boundary.
The subsequently authorized full regression campaign is separate evidence: its
launch does not establish a cumulative pass. Neither focused checks nor a full
regression pass establish student reconstruction, leak freedom or human walkthrough
acceptance. Performance certification requires its own published gate. Do not
reinterpret a focused pass as whole-language completion. `book/notes/ch32-development.md`
records the actual runs and failures separately from this public contract.

## Retained argument-dependency model check

`argument_model.py` additionally checks two real compiler-model observations:
refusing type-side detachment from a live instance without mutation, and retiring
the instance when its canonical type dependency is destroyed. These are separate
from the 24 program execution cases and 20 compile refusals above.

Run from the candidate repository root:

```sh
python3 graders/ch32/argument_model.py "$DOTNET" .
```

Unlike the program graders, its second argument is a **candidate source root**, not
a DLL. It compiles those compiler sources with a small test-only C# observation
adapter; Python parses stdout as JSON and compares the resulting object to the
expected two-key Boolean map. JSON whitespace and key order are not compared;
extra keys or non-JSON output fail. Build and observer must exit
zero; observer stderr must be empty and both named observations must be true.
Package sources are cleared for the temporary offline build (180-second bound);
the observer has a 60-second bound. The adapter reads actual private model state
through partial members, without replacing construction or destruction. It does
not establish general leak freedom or experimentally cover construction rollback.

## Chapter 34 spelling migration

Current fixtures use `relation` for bodyless participant bindings. Historical
case IDs and internal syntax-tree labels may retain `impl`; neither admits the
old source spelling. The retired endpoint and abstract-relation forms are
negative fixtures in `graders/ch03/cases.json`. Earlier chapter prose and old
receipts remain historical; apply the Chapter 34 migration for the current compiler.
