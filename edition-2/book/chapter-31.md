# Chapter 31 — Static capabilities

![A canonical type owns its builtin member scope](figures/ch31-capabilities.svg)

**`SemanticType`** is the canonical identity of a type within an analysis. Primitive capability operations belong to a member scope attached to that identity. This does not create a runtime interface object or a second type registry.

**`SemanticScope`** owns the symbols declared in it. A primitive member scope has a `TypeOwner` back-reference and is strongly owned by both that type and the analysis. Analysis ownership and scope-to-symbol ownership were introduced in Chapter 4; the figure shows only the new type-to-scope relationship. See [the relationship record](figures/ch31-relationships.md) for its lifecycle.

**`SemanticSymbol`** remains the authoritative callable signature: parameters, result type, reference modes, and selected builtin operation. Existing function symbols represent primitive methods too. A builtin does not need invented source syntax or an executable wrapper function.

## Introduction

A generic function should be able to say what it needs without prescribing how its caller's type is implemented. A function that compares two keys needs equality. It does not necessarily need a relationship implementation, additional storage, or runtime dispatch.

Chapter 29 supplied canonical generic specialization. Chapter 30 used interfaces to contribute relationship members and maintain ownership. This chapter adds a different use of interface declarations: inspect the methods a concrete type already has and reject a specialization when those methods do not satisfy its requirements.

## TL;DR

- Function constraints are checked at specialization, after concrete type bindings and the function signature exist.
- `T: Contract` on a function type parameter and `where T: Contract` impose the same structural obligation. Multiple obligations accumulate.
- Satisfaction uses existing accessible methods. It does not inject members, attach relationship roles, or introduce runtime dispatch.
- Match canonical parameter and result types, reference modes, and receiver identity. Similar spelling or arity alone is not sufficient.
- Primitive operations are ordinary selected builtin symbols in canonical type-owned scopes. Checking, lifetime analysis, lowering, and emission must agree about their receivers.
- Ship the standard contracts as ordinary declarations in `stdlib/core.ly`, not magic compiler-recognized names.

## 1. Describe a requirement, not an implementation

Start with a small contract:

```lyric
interface HasCode<T> {
    class T {
        func code(self) -> u64;
    }
}

func read_code<T>(value:T) -> u64 where T: HasCode {
    return value.code()
}
```

The participant name `T` in the interface is bound to the concrete type being checked. The requirement has no body. A concrete type satisfies it when it already exposes an accessible method with the required signature. No `relation` binding is needed solely to certify that fact.

A qualified direct declaration is another supported spelling:

```lyric
interface HasCode<T> {
    func T.code(self) -> u64;
}
```

Both spellings feed the same matching operation. Reject duplicate requirement names, including duplicates spread across these two forms. Reject a direct declaration naming a participant other than the declared one.

This is intentionally a bounded structural slice: one participant per contract, bodyless ordinary method requirements, and ordinary concrete implementations. Do not silently accept storage contributions, independently generic required methods, generators, or relationship-role binding as structural requirements. Those need their own semantics, not an approximate match.

## 2. Check constraints through the specialization

Keep the generic template authoritative. Concrete syntax clones may omit parameter annotations, so read annotation requirements through the specialization's template relationship rather than copying them into another registry.

First establish the concrete function signature. Then validate annotations and `where` requirements under the active signature-check guard. This ordering makes concrete types available without recursively restarting the same signature check.

The two forms can be combined:

```lyric
func inspect<T: HasCode>(value:T) -> u64 where T: AnotherContract {
    return value.code()
}
```

Every obligation must hold. Repeated `where` requirements use commas, such as `where T: HasCode, T: AnotherContract`; do not invent a `+` conjunction syntax. An unknown contract is a diagnostic, not an empty set of requirements.

Resolve unqualified contract names with visible lexical lookup. Resolve qualified names through the existing qualified-declaration path. Both must preserve package accessibility. A qualified-only resolver is insufficient: it can reject valid bare names while making negative tests appear to pass for the wrong reason.

Function type-parameter annotations are supported here. Nominal class and enum annotations remain outside this increment; reject them rather than dropping their constraints during cloning.

## 3. Resolve requirements without injecting members

For each contract, create a temporary scope under the contract's declaration scope. Bind its participant name to the concrete canonical type there. This gives requirement types their declaration-site meaning and access rules.

Do not use a relationship `MultiClassInstantiation` for this work. That object owns contributed members and endpoints; structural satisfaction must not acquire those effects. Likewise, do not create a synthetic executable function merely to reuse signature checking: doing so can attach state and schedule a body.

Resolve each required parameter and result in the temporary substitution scope. Look up the actual method in the concrete declaration's member scope, or in the canonical primitive type's own member scope. Require a function and check its accessibility from the requirement's source context. Check ordinary source signatures on demand; compiler-built symbols already have their complete signatures.

Compare:

- Parameter count and canonical parameter type identity.
- Reference versus value mode, and write permission for references.
- The canonical result type, including unit when no result is declared.
- Whether parameter zero is a `self` receiver rather than an ordinary static parameter.
- Whether that receiver is plain `self` or explicitly annotated. Check this declaration fact separately from canonical type/reference modes; builtin instance receivers use implicit acquisition.

The two receiver checks matter even when types and reference modes match. A static function whose first parameter happens to have the owner's type is not an instance method. Plain borrowing struct `self` and an explicitly annotated receiver also have distinct call contracts; preserve that distinction instead of inferring everything from canonical types.

Array, tuple, and value-struct parameters follow ordinary aggregate borrowing rules. Scalar values do not become writable borrows simply because their function is spelled as a method. Classes retain their handle semantics.

Destroy the temporary scope on both successful and rejected checks. The original C# implementation used `finally`; the Lyric implementation must preserve the cleanup responsibility, not that language-specific mechanism. Its lexical parent must not accidentally make it owned by the caller's live specialization: destroying a specialization-owned scope can retire more than this temporary check.

## 4. Check inherited obligations in place

A contract may extend another single-participant contract. Resolve the base argument in the current substitution scope, resolve the base contract with ordinary visibility rules, and recursively check it before the derived requirements.

Use a path-local active-contract set to reject cycles. Remove each entry when leaving its check. Do not flatten inherited members into copied declarations or cache an independent satisfaction graph. Empty derived contracts still inherit their base obligations.

This implementation diagnoses an inheritance cycle when the contract is used for satisfaction. It is not a whole-program audit of unused interface inheritance graphs. Malformed base applications and unsupported arities must still be rejected, not ignored.

## 5. Give canonical primitives ordinary member symbols

Canonical scalar types and the canonical byte-array type own member scopes containing their supplied operations. Register each signature once. The analysis also owns these scopes, as it owns other semantic scopes.

`SemanticScope(SemanticType owner)` takes the owning type, registers with analysis, and attaches through the type's add operation. If attachment fails, destroy the partially constructed scope. The type's add/remove methods update both `MemberScope` and `TypeOwner`. Scope destruction detaches from the type; type destruction destroys its member scope. Analysis-first destruction must clear the backlink too, preventing a later type teardown from retaining or destroying an already detached scope.

This is source-reviewed lifecycle behavior. The focused execution suite does not measure compiler allocation leaks or independently prove every destruction order.

Treat static operations separately from instance receivers. `T.zero()` and `i32.one()` select a member through a type namespace and insert no receiver. `value.add(other)` inserts the selected signature's `self`. Calling an instance operation through a type must remain an error.

Carry the same selected symbol through checking, lifetime analysis, lowering, and emission. In particular, lifetime argument indexing must account for the implicit receiver. Adding semantic lookup without updating that indexing caused a real out-of-range failure during development.

For arrays, admit a canonical member only when that scope actually contains the selected name. Otherwise continue through the existing array-operation checker. An overbroad member-scope branch intercepted `resize` even though it was not a newly registered capability operation.

## 6. Implement the primitive operations

The shipped declarations are ordinary public interfaces in `std`:

- `Equatable<T>` requires `equals(self, other:T) -> bool`.
- `Comparable<T>` extends equality and requires `less(self, other:T) -> bool`.
- `Hashable<T>` extends equality and requires `get_hash(self) -> u64`.
- `Numeric<T>` requires receiverless `T.zero()` and `T.one()`, plus `add(self, other:T)` and `mul(self, other:T)`, each returning `T`.

Integers provide all four contracts. Boolean provides equality, ordering, and hashing, with `false` before `true`, but not numeric operations. Floating types provide equality and numeric operations, not implicit ordering or hashing. IEEE equality remains intact: signed zeros compare equal, and NaN does not equal itself.

Use existing arithmetic emission for numeric methods. Integer `add` and `mul` must retain ordinary safe overflow checks and unsafe policy; do not bypass those rules with unchecked C expressions. The implementation shares the arithmetic-selection tail with operator emission. Its operands are already evaluated and captured. Integer ordering uses `<`, not subtraction that can overflow. Zero and one emit constants of the selected concrete type.

Strings are byte arrays. Their methods borrow descriptors; they do not copy or own either buffer. Equality first compares lengths and then compares exactly those bytes. Skip `memcmp` for empty buffers. Ordering compares the common prefix as unsigned bytes, then uses length when the prefixes are equal. Embedded zero bytes are data, not terminators; no UTF-8 decoding, normalization, or locale participates.

Byte hashing walks the exact bytes with an allocation-free FNV-1a implementation. Integer hashing converts to an unsigned representation; Boolean hashes to zero or one. These are implementation choices, not promises of particular numeric hashes, strong distribution, cryptographic security, or collision resistance. Equal values must hash equally; unequal values may collide. Hash-table consumers must still resolve collisions with equality.

The compiler verifies signatures, not algebraic laws in arbitrary user methods. A method named `equals` can still be incorrectly implemented. In particular, a mutable key's stability policy belongs to its future collection contract, not to this structural checker.

## Exercises and retained checks

Implement this slice on the Chapter 30 endpoint. Preserve earlier documented behavior, including ordinary array operations and the explicit-versus-implicit struct receiver distinction. The reference also includes the approved plain-struct-`self` borrowing correction taught in Chapters 10 and 19; it is not a special exception for capability calls.

Run from the repository root with an existing .NET 10 SDK, Python 3, and the native C toolchain used by earlier graders. No dependency download or installed compiler replacement is required:

The following build and grader commands record the original C# execution. They are not an Edition 2 execution receipt; invocation migration remains chapter-entry work.

```sh
DOTNET=/path/to/dotnet
DOTNET_GENERATE_ASPNET_CERTIFICATE=false "$DOTNET" build compiler/Lyric.csproj \
    -c Release --no-restore --nologo --tl:off
python3 graders/ch31/static_capabilities.py "$DOTNET" compiler/bin/Release/net10.0/Lyric.dll
python3 graders/ch31/visibility.py "$DOTNET" compiler/bin/Release/net10.0/Lyric.dll
python3 graders/ch31/arithmetic.py "$DOTNET" compiler/bin/Release/net10.0/Lyric.dll
```

These are historical Edition 1 commands: the SDK and implementation DLL were separate arguments. At chapter entry, adapt the invocation to the accepted Lyric predecessor while preserving the existing checks. Build before running: source changes alone do not update the compiler or its adjacent standard-library assets.

All named cases in these three public graders are retained; there are no Chapter-31-only cases. Their stable names identify the requirements. Read the fixtures and imported runners: successful cases require the specified stdout and successful exit; refusals require their intended diagnostic, not an arbitrary exception or nonzero exit. The arithmetic runner checks exact safe-overflow diagnostics and stack locations at native O0 and O2. It deliberately does not execute undefined unsafe overflow.

The verified focused baseline is 45 execution cases and 34 compile refusals in `static_capabilities.py`, two executions and two refusals in `visibility.py`, and three cases in `arithmetic.py`. Execution cases run at native O0 and O2. This baseline is not a claim that the full earlier retained suite ran against this increment. Full cumulative acceptance, independent review, and student reconstruction must be recorded separately; none is established merely by these counts.

## Take it for a Spin

This is the historical Edition 1 walkthrough recipe. At chapter entry, use the reconciled invocation and built Lyric compiler from the exercises. This example is local and requires no credentials or network access. It specializes the same ordinary `std.Numeric` contract for integers and floats:

```sh
work=$(mktemp -d "${TMPDIR:-/tmp}/lyric-ch31.XXXXXX")
cat > "$work/main.ly" <<'LYRIC'
func next<T: std.Numeric>(value:T) -> T {
    let one = T.one()
    return value.add(one)
}
func main() {
    let integer = next(6)
    let floating = next(6.0)
    println(f"{integer} {floating.equals(7.0)}")
}
LYRIC
"$DOTNET" compiler/bin/Release/net10.0/Lyric.dll "$work/main.ly" -o "$work/demo"
"$work/demo"
```

Expected output:

```text
7 true
```

Try `next(true)` and observe a compile-time refusal: Boolean is not numeric. Then restore the program. A contract is a requirement checked before execution, not a branch that tries an operation at runtime.

Remove only the disposable directory you created:

```sh
rm -r "$work"
```

In Edition 1, the shell walkthrough was executed with the local SDK substitution: the program printed exactly `7 true`, and the Boolean experiment produced the intended `LYC303` refusal. Bill subsequently accepted the chapter and walkthrough. Student reconstruction and broader cumulative regression remain unperformed.
