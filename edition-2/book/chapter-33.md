# Chapter 33 — Permanent names without counted handles

![The permanent symbol table and its indexed symbols](figures/ch33-symbols.svg)

**Sym** is a create-only identity-bearing object. It stores an independent private byte array and a cached hash. Its lifetime is permanent, but its name is immutable because the library prevents writes and returns copies—not because permanence implies immutability.

**SymTab** is the private create-only canonicalization table. Its `HashIndex` relationship has `refs` membership to symbols, not cascade ownership. The private nullable global remembers the one table; it is initialized on first use. Neither the table nor symbols have exit-time destruction.

**HashIndex** is Chapter 32's existing relationship. It resolves collisions with actual key equality and moves borrowed handles during growth. This chapter supplies permanent endpoints; it does not introduce another hashing algorithm.

## Introduction

A compiler repeatedly stores the same names in tokens, scopes, and declarations. Interning replaces repeated strings with canonical identities: equal names yield the same symbol, and unequal names remain distinct even when their hashes collide.

A table that merely promises to outlive its clients is not enough for ordinary destructible handles. A stored handle must remain safe under the language's lifetime rules. We could retain counted symbols, but then persistent copies carry counting obligations. Here we deliberately choose a different tradeoff: every interned name remains allocated until process exit. That is useful for compiler names, not a universal replacement for reclamation.

## TL;DR

- Add the general `create_only class` policy alongside ordinary and counted (`value class`) policies. Do not make Sym a compiler-only lifetime exception.
- Reject destruction, finalizers, mixed policies, inconsistent class contributions, and `owns` membership whose child is create-only.
- Permit uncounted stored handles to permanent targets. Continue checking the contents of those targets and the validity of interior borrows.
- Generate allocation but no destruction or counting helpers for permanent classes. There is no global teardown sweep.
- Implement `Sym`, private `SymTab`, and `sym(text)` in the ordinary standard library using `HashIndex ... refs`.
- Give backticks the same canonicalizer and effects as `sym(bytes)`. Keep the Symbol syntax node, with one decoded string argument, and reuse checked calls, lifetime analysis, and IR calls.

## 1. Establish the lifetime policy before building the interner

The policy belongs to the class declaration. Chapter 3 already recognizes `create_only` as an alternative to `value`, not a second combinable modifier. Put the shared `IsCreateOnlyClass()` declaration beside the existing counted-policy query and implement it from the declaration modifier. A second policy registry would duplicate an authoritative fact.

Check all contributions to a class for agreement. Preserve the existing duplicate/contribution diagnostic contract (`LYC302`); policy misuse such as destroying a permanent object or declaring its finalizer is `LYC304`. A finalizer that silently never runs is not acceptable.

Update every place that previously inferred “destructible” from “not counted.” In particular:

1. Direct destruction rejects permanent classes.
2. Relationship admission rejects a permanent child under `owns`, including the internal relationship-instance constructor guard. `owns` still means cascade destruction.
3. `refs` may link permanent children without retaining or releasing them. Complete reciprocal membership updates remain required.
4. Recursive persistent-storage validation permits handles whose **target** is permanent, including handles in arrays and aggregates. It does not excuse ordinary destructible targets hidden inside permanent objects. Enum payload admission must make the same distinction: `Result<Sym>` and nullable permanent-handle payloads are safe without counting. Keep ordinary destructible payloads rejected; do not broaden unrelated payload-shape restrictions.
5. Lowering does not construct teardown IR for permanent classes, and emission does not produce their destroy, destroy-body, retain, or release helpers.

An ordinary holder may store permanent handles safely. A permanent parent may also own ordinary children through maintained relationships: explicitly destroying such a child still detaches it. The permanent parent simply has no automatic exit-time drain. Counted fields inside a permanent object continue to count; replacing one can release its previous value.

Keep the existing allocation representation initially. Removing unused free-list or liveness machinery is a separate optimization, not part of establishing this policy. Allocation-size overflow and nonzero allocation failure remain fatal checked stops even under unsafe arithmetic, as corrected in Chapter 27. There is no recoverable allocation rollback promise here.

### Permanence is not stable interior storage

A permanent object cannot be destroyed, but its array fields can resize. SoA field backing can also grow. Existing borrow invalidation rules still apply through the last possible use. Do not turn a permanent handle into permission to retain an interior address across relocation.

This increment is single-threaded. Permanence is neither synchronization nor payload immutability. Nor is it suitable for destructor-based external-resource cleanup. Constructors currently must be infallible; this chapter does not invent partial-construction rollback for permanent objects.

## 2. Make canonical creation an ordinary library operation

Add `stdlib/sym.ly` in package `std`. Declare public create-only `Sym` with private `name:[u8]` and `hash:u64`. Its constructor is not public. It takes the table and text, copies the text, computes the cached hash, then establishes its own `refs` membership through the table's index.

Initialize the payload before publishing the relationship. Evaluate `try_insert` into a local before asserting its success: unsafe execution can erase assertions, including argument effects. The insertion must not disappear with the assertion.

Expose these public operations:

- `get_name()` returns an independent copy of the spelling.
- `get_hash()` returns the cached byte hash.
- `key_equals(text)` compares the stored bytes with the lookup key in place.
- `equals(other:Sym)` compares canonical object identity, supplying the existing `Hashable` contract together with `get_hash`.

Private construction matters as much as private bytes. If callers could create arbitrary `Sym` instances, equal spellings would no longer imply equal identities.

The private create-only `SymTab` has the existing `HashIndex<SymTab:names, Sym:table, [u8]> refs` relationship. Its `intern` operation first looks up the bytes. Return the existing handle when found; otherwise construct a new `Sym(self, text)`. Lookup and insertion use full byte equality, not hash equality alone.

Use a private nullable global for the table. `sym(text)` checks it, constructs the table on first use, then delegates to `intern`. Existing inert global initialization suffices; there is no startup interner hook, shutdown hook, second hash table, or manual reference-count API.

Names are arbitrary bytes, not necessarily UTF-8. Empty spelling is a real symbol, distinct from null. Embedded zero bytes participate in equality. Unicode normalization is not performed. Mutating the caller's input or a `get_name()` result cannot change the stored key. By design, unused names and the table's current storage remain allocated until process exit; the operating system reclaims them.

## 3. Let backticks participate in the whole call pipeline

The lexer already recognizes raw backtick tokens and stores their decoded bytes. Chapter 3 constructs `SyntaxKind.Symbol` with its String argument child, but that alone does not provide semantic support.

Use the existing Symbol node’s String child as the byte-array argument. Backticks are raw: a backslash followed by `n` remains those two bytes. Do not run ordinary quoted-string escape decoding over the spelling again.

In expression checking, resolve the actual public `std.sym` function and validate its argument through the normal argument checker. Use the selected function’s result type; the library supplies the Sym contract, rather than a separate hard-coded literal signature. Record the selected function in the existing semantic fact. Do not create a separate interner registry or a synthetic executable function.

An ordinary Call has a callee at child zero and arguments starting at one. Symbol has arguments starting at zero. Make that difference explicit in shared argument checking and lifetime analysis. In the latter, apply the offset consistently when evaluating arguments, mapping them to parameters, propagating effects, and recording uses; Symbol has no receiver.

The effect-summary pass must also recognize this implicit call. Interning can attach a symbol to a managed relationship, so backticks must not conceal mutation inside a relationship `prepare` block. Test the ordinary `sym("name")` call and its literal counterpart against the same rejection contract.

Lower Symbol through the existing IR call scheduler. Its callee is already selected, so the ordinary syntactic name/member-callee guard does not apply. Argument borrowing, call construction, temporary-owner cleanup, and result handling still do. Emit a real call to the library function, not a constant handle or a second runtime implementation.

The lesson is broader than symbols: adding an implicit call only in emission bypasses earlier passes that reason about effects and lifetime. Sharing the complete call path is the requirement, not merely obtaining the right printed value.

## 4. Verify policy, canonicalization, and ordinary-call regressions

The public graders are described in `graders/ch33/README.md`. Their stable case identifiers are retained checks, not chapter-only checks.

Policy tests exercise stored permanent handles, generic classes, counted-field replacement, `refs` detachment, ordinary owned children, and continued SoA borrow rejection. Emission tests compare permanent classes with a counted control across default, debug, SoA, and SoA-debug representations. The control prevents an incorrect helper detector from passing merely because it finds nothing.

Symbol tests exercise runtime/literal identity, independent names, empty and zero-containing strings, raw backslashes, non-normalized Unicode spellings, Dict keys, table growth, constructor/field privacy, and managed-link effects. Layout tests reuse those fixtures in all four representations; each execution runs native O0 and O2.

These checks do not prove universal memory safety, concurrency, OS reclamation, or a performance advantage. A prior full-suite pass on Chapter 32 is not a cumulative pass on this changed compiler. The development notes retain the focused receipts and setup failures. The original code and text reviews completed, and their justified corrections were incorporated. Human walkthrough acceptance remained deferred; no student reconstruction was performed. These are Edition 1 receipts, not verification of the Lyric implementation.

## Exercises

Start from Chapter 32 plus the accepted allocation-guard correction. Implement the policy, library, and literal integration described above. Preserve the earlier allocation, ownership, relationship, capability, and ordinary-call contracts. Read the public fixtures and harness; do not alter expected behavior to obtain a pass.

From the repository root, with an installed .NET 10 SDK, Python 3, Node, a C11 compiler (`CC`, default `clang`), and the repository's already-installed offline PEG dependency:

Original Edition 1 command recipe; migrate build and invocation at chapter entry without changing the program or required observations. No Edition 2 execution is claimed here.

```sh
DOTNET=${DOTNET:-dotnet}
"$DOTNET" build compiler/Lyric.csproj -c Release --no-restore --nologo --tl:off
DLL="$PWD/compiler/bin/Release/net10.0/Lyric.dll"
python3 graders/ch33/create_only.py "$DOTNET" "$DLL"
python3 graders/ch33/interning.py "$DOTNET" "$DLL"
python3 graders/ch33/create_only_emission.py "$DOTNET" "$DLL"
python3 graders/ch33/symbol_layouts.py "$DOTNET" "$DLL"
LYRIC_COMMAND="$DOTNET $DLL" node tools/peg/test.mjs graders/ch33/syntax.json
```

Every command must exit zero and every case must pass. `symbol_layouts.py` includes the default Symbol suite; `symbols.py` is also available as a faster single-layout diagnostic. The original commands supply the candidate DLL, not an installed unrelated compiler, and stage adjacent runtime and standard-library inputs. At chapter entry, migrate that invocation to the Lyric candidate while preserving selection of its actual library assets; editing `stdlib/sym.ly` without selecting the changed file does not test that change. Do not download missing prerequisites silently.

These are the new required checks, not a substitute for the applicable retained suite through Chapter 32. Cumulative execution for the changed compiler is not certified by this draft. No student or broad campaign is implied by publishing the commands.

## Take it for a Spin

This local walkthrough writes only a temporary source and executable, then removes them. It uses no credentials or network services. Interned names remain allocated for the short executable's lifetime. It does not install the compiler or alter an existing installation.

Run from the repository root after the build above:

Original Edition 1 command recipe; migrate build and invocation at chapter entry without changing the program or required observations. No Edition 2 execution is claimed here.

```sh
set -eu
DOTNET=${DOTNET:-dotnet}
DLL="$PWD/compiler/bin/Release/net10.0/Lyric.dll"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
cat > "$WORK/main.ly" <<'LYRIC'
func main() {
    var input="compiler"
    let runtime=sym(input)
    let literal=`compiler`
    input[0]=88u8
    var spelling=runtime.get_name()
    spelling[0]=89u8
    let same=runtime==literal
    let name=literal.get_name()
    let empty=sym("")
    let absent:Sym?=null
    let present=empty!=absent
    println(f"same identity: {same}")
    println(f"stored name: {name}")
    println(f"empty is present: {present}")
}
LYRIC
"$DOTNET" "$DLL" "$WORK/main.ly" -o "$WORK/demo"
"$WORK/demo"
```

Expected output:

```text
same identity: true
stored name: compiler
empty is present: true
```

The two mutations affect only independent arrays. Try replacing the program with a direct call to `Sym()` or a write to `literal.name`; both must be rejected for privacy rather than creating or changing a canonical symbol. Human use and acceptance of this walkthrough are still pending.
