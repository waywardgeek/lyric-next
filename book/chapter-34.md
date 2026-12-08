# Chapter 34 — Crossover: call relationship bindings `relation`

## Introduction

Preparing a maintainable self-hosted compiler exposed a vocabulary mismatch.
`impl` suggested an interface implementation or adapter body, but the working
construct selects a multi-class interface and binds its concrete participants.
We renamed that declaration `relation` and retired the older endpoint-style
relation concept. One demonstrated mechanism is clearer than two competing
syntaxes. Future algorithm mapping remains a separate design topic.

## TL;DR

- Write `relation I<A:role, B:role> owns`, `refs`, or no policy where permitted.
- Keep declarations bodyless; neither `{}` nor an adapter body is accepted.
- Generic parameters, qualified names, labels, constraints, contribution identity,
  ownership and destruction behavior are unchanged.
- Reject `impl I<...>`, endpoint-style `relation Hint A:role owns [B:role]`, and
  abstract endpoint declarations inside interfaces. `impl` remains reserved.

## Construction

Route the `relation` token to the established participant-binding parser. Preserve
its generic parameters, selected interface name, ordered arguments, labels and
optional policy. Remove the old endpoint parser and interface-member admission.
The internal syntax node can retain its historical `Impl` name: a public rename
does not require an unrelated semantic-model rewrite. Checking, specialization,
lifetime analysis and lowering continue to consume the same binding node.

Update the token-adapted PEG in agreement with the handwritten parser. Remove
obsolete endpoint productions rather than accepting a second spelling. Migrate
current library and example declarations. When updating JSON fixtures, decode the
JSON before replacing source tokens: escaped newlines are not word boundaries in
the serialized file. Preserve stable test identifiers and internal tree assertions.

Earlier Edition 1 chapters preserve construction history. Apply this correction at
this late boundary; Edition 2 will teach the accepted spelling from first use.

## Exercises and checks

Migration and focused evidence are in progress. Retain positive coverage for
qualified and generic bindings, participant labels, ownership policies and
bodyless termination. Require syntax rejection of the old introducer, endpoint
notation, abstract endpoint declarations and relation bodies. Preserve the exact
internal binding-tree checks and real library behavior tests. Lexical acceptance
alone is not functioning relationship support.

The public commands and bounded example evidence are recorded below. Historical
cumulative passes do not certify this change.

## Verification so far

The offline Release compiler builds without warnings. The PEG passed 164/164
recognition fixtures; the handwritten parser passed 72/72 exact tree checks.
Sym passed four execution cases at native O0/O2 and four intended refusals,
including managed-link effects and name/constructor privacy. These are focused
checks, not full cumulative regression, reconstruction or human acceptance.

## Take it for a Spin

The current-library example and commands appear in the walkthrough below.
No human walkthrough acceptance is claimed.

## Exercises and retained checks

From the repository root, use an installed .NET 10 SDK and the offline-restored
compiler project. Set `DOTNET` to its executable; no dependency download is required
or authorized by these commands. The grader implementation is outside the compiler.

```sh
export DOTNET=/absolute/path/to/dotnet
export DLL="$PWD/compiler/bin/Release/net10.0/Lyric.dll"
"$DOTNET" build compiler/Lyric.csproj -c Release --no-restore --nologo --tl:off
node tools/peg/test.mjs graders/ch03/cases.json
python3 graders/ch03/recognition.py -- "$DOTNET" "$DLL"
python3 graders/ch03/trees.py -- "$DOTNET" "$DLL"
python3 graders/ch32/generic_implementations.py "$DOTNET" "$DLL"
python3 graders/ch33/symbols.py "$DOTNET" "$DLL"
```

Implement the spelling migration without changing checked binding identities,
contributions, specialization, ownership, or cleanup. Remove admission of the old
endpoint and abstract-endpoint forms, including inside interfaces. Preserve the
bodyless restriction. The three named `retired-*` recognition fixtures must reject;
existing positive bindings must retain their tree and execution results. All listed
checks are required and retained. A parser rejection is not a runtime failure.
These tests remain inspectable; changing valid expected results to get a pass is
not implementation. Their passing receipts do not replace the broader regression
suite required at a future reconstruction boundary.

## Take it for a Spin

Use the SDK and `DLL` variables above, a local C compiler, and a disposable directory.
This has no network, credentials, or external-service costs. It demonstrates a
policy-free member contribution; ownership-bearing bindings use the same spelling.

```sh
set -eu
work=$(mktemp -d)
cat > "$work/main.ly" <<'LYRIC'
interface Tagged<T> {
    class T {
        pub func get_tag(self) -> i32 { return 7 }
    }
}
class Node {
    func Node(self) {}
}
relation Tagged<Node:tagged>
func main() {
    let node = Node()
    println(f"{node.tagged.get_tag()}")
    node.destroy()
}
LYRIC
"$DOTNET" "$DLL" --emit-c "$work/main.ly" > "$work/main.c"
cc -std=c11 -O0 "$work/main.c" -o "$work/main"
"$work/main"
rm -rf "$work"
```

Expected stdout is exactly `7` followed by a newline, with no diagnostics. Stop on
a failed command rather than compiling partial C output. The inspection compiler
writes C to stdout; it does not accept the launcher's `-o` convention.

The author ran the program and commands above with the installed SDK. Earlier
setup attempts used an unsupported output option, then an unsupported example
field declaration. They failed before execution and are not passing evidence.
The corrected method-only example isolates the declaration spelling.


## Edition 2 execution feedback agreement

The project-local `lyric-spec-execution`, `lyric-coding`, and
`lyric-visible-reasoning` skills preserve the execution discipline and adapt its
architecture guidance to Lyric. Before coding, builders read the full current
`docs/lyric-cheat-sheet.md`, and reread after relevant revisions. One canonical
sheet serves human readers and agents.

After each chapter, builders briefly report actual language friction and reference
gaps. Feedback is input for judgment, not a new acceptance gate or automatic feature
requirement. Builders own candidate edits; Bill and the maintainer decide bootstrap
changes, grader migration and teaching corrections. Improvements can happen as real
needs appear during execution, rather than anticipating every possible gap.

For each accepted bootstrap fix, record the observed problem, cause or uncertainty,
correction, reason and actual verification here. Return updated public requirements
to the builder, not candidate solution patches. Floating-point FFI remains approved
but pending bootstrap implementation; this agreement is not implementation evidence.

The shared sheet's obsolete aggregate-copy, static-constant and generic-class
claims were corrected against later teaching. Its old smoke receipt remains
historical. This is documentation and skill preparation: no compiler builds,
example executions, skill installation or reconstruction were performed.


## Cheat-sheet trial: starship rescue

A small [starship rescue example](../examples/starship-rescue/README.md) tested the
shortened reference in actual programming. Fleet owns ships through a maintained
list; ships navigate back through that relationship, copy their name bytes, and
refuse unaffordable missions without changing either endpoint's state. There are
no counted classes or hand-written graph destructors.

The initial program exposed incorrect cheat-sheet assumptions: the tested bootstrap
requires unit-returning `main`, recognizes `[u8]` rather than `str`, requires explicit
class constructors, and rejects class field initializers in favor of constructor
assignment. The reference and example were corrected. An early coding mistake put
mission calls inside assertions; moving them before assertions preserves execution
when unsafe mode erases assertions. A harness attempt used `--runtime-debug`; the
actual option is `--debug`. These failures are retained, not counted as passing runs.
No compiler fix was made.

The public example runner completed nine native executions: four layouts at O0/O2
and one valid unsafe O2 control. All matched exact stdout, empty stderr and exit zero.
Two corrected introductory/relationship sheet snippets also passed semantic checking.
This is focused example evidence, not whole-sheet certification, a full regression
campaign, or proof of general leak freedom. Compiler and library identities stayed
unchanged. Tested DLL SHA256: `5d54eadc810e0b3a7a2efd699fb59d35225e7245a2e78b79f72bd563018fbb09`.

The full sheet and local skills were read, but host activation of
`lyric-spec-execution` was refused because it was not offered. Reading those files
was guidance, not successful persistent skill activation. No reconstruction, host
reconfiguration, installation or compiler rebuild occurred.
