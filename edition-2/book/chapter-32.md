# Chapter 32 — Hashing Relationships and a Real Dictionary

![Canonical relationship arguments and their dependencies](figures/ch32-arguments.svg)

`MultiClassArgument` binds one declaration-position argument to its canonical
`SemanticType`. The relationship instance owns the binding; the type retains a
reverse dependency so retirement cannot leave an instance using a destroyed type.
Arguments include both class participants and ordinary types such as the key.
`ParticipantBinding` remains the existing, separate endpoint model: a key type is
not an extra parent or child and must not receive relationship-private privileges.

![Dictionary entry ownership and enumeration](figures/ch32-dict.svg)

`Dict<K,V>` is an ordinary identity class. Its HashIndex membership owns actual
`DictEntry<K,V>` objects. Its second, weak ArrayList membership enumerates those
same objects for `keys()`; it does not own another copy or promise insertion order.
An entry holds a private key and public writable value. Its constructor takes the
dictionary, initializes its fields, then establishes both relationships. Entry
destruction detaches both ends of both memberships using ordinary relationship
cleanup. The diagrams use the notation introduced earlier; the dependency edge
is not ownership. The [coverage inventory](figures/ch32-relationships.md) records
the source locations and avoids repeating earlier model relationships.

## Introduction

A hash is a filter, not an identity. Two different keys may have the same hash,
and a useful table must still distinguish them. We first build a reusable index
of actual children, then make a dictionary its consumer. Symbols need not come
first: integers, bytes and user-defined value keys already exercise the design.

The implementation is deliberately bounded. It uses scalar eight-slot control
byte groups, not SIMD. It makes no benchmark or adversarial-resistance claim.
Ordered hashing is deferred until executable relationship composition can supply
one coherent API; structural inheritance alone does not combine contributed
storage and operations. Duplicating the hash algorithm is not our workaround.

## TL;DR

- Separate all type arguments from the subset that are relationship participants.
- Infer a generic implementation's complete arguments from either concrete endpoint;
  reject underdetermined endpoint patterns rather than search for combinations.
- Let public operations on explicitly bound types be usable by generic libraries
  without a reverse import of the application. Private operations stay private.
- Store nullable borrowed child links in slots and ordinary bytes in controls.
  Membership owns children; rehashing does not detach or reattach them.
- Finish a candidate group before treating an empty control byte as absence.
  Tombstones never stop lookup. Fingerprints never replace key equality.
- Validate duplicates before a marked add operation. Clear endpoints before
  membership release. Do not put insertion effects inside `assert`.
- Copy Dict keys and values into entries; update values without replacing entries.
  Key accessors copy out, and `get` returns the actual entry.

## 1. Give relationship arguments their own meaning

`HashIndex<parent P, child C, K>` has three type arguments but only two endpoints.
The parser already accepts this distinction; rejecting K as a third participant
was a semantic implementation gap, not a need for new syntax.

Resolve ordinary arguments using the normal value-type vocabulary, including
named structs. A directly named struct key must be accepted just as the same
struct substituted for a generic `K` is accepted. Apply the concrete-class
restriction only to participant positions: admitting a struct key does not make
that struct a parent or child. Structural method, layout, copying and borrow rules
still apply; do not use a blanket struct prohibition as a substitute for them.

Keep an ordered binding for every argument, including the endpoints. Canonical
argument identities participate in instance matching and lifetime dependencies.
Maintain the type's reverse dependency and the instance's owning list together,
with rollback on failed attachment. Destroying a binding retires its live instance;
instance retirement drains bindings and contributions without repeated destruction.
A depended-on type is not an unused unlinked type.

Guard type-side removal before changing either endpoint. A published binding
cannot detach while its instance is live: refusal leaves its type backlink, the
type's dependency collection, and the instance's owning collection unchanged.
Permit removal during attachment rollback before the binding has an instance,
or after both the instance and binding have entered retirement. This distinction
preserves rollback without permitting a live relationship to lose a dependency.

Do not change `ParticipantBinding.Position` into a syntax index. Translate a
compressed participant position through `ParticipantParameterIndex` when reading
a declaration parameter. Ordinary arguments cannot have endpoint labels or class
contributions and do not receive participant views. Preserve existing all-class
interfaces when no explicit roles distinguish ordinary arguments.

## 2. Discover generic implementations at concrete endpoints

A declaration such as this must work for more than one manually listed key type:

```lyric
relation<K: Hashable, V>
    std.relations.HashIndex<Dict<K,V>:index, DictEntry<K,V>:owner, K> owns
```

Validate the template first. Each endpoint pattern must expose every variable;
`Parent<K>` paired with `Child<V>` cannot determine the complete binding from
either endpoint and is rejected in this increment. Match nominal patterns by
canonical template identity and recursively match arguments. Repeated occurrences
must infer the same type. A nonmatching endpoint is not a compiler error.

Use a checker-local discovery queue, not a persistent second template registry.
Publish a canonical nominal identity before recursive discovery, finish its
ordinary members, then enqueue it. Drain earlier discoveries once declarations
are available, and enqueue later specializations too. A re-entry guard allows
binding one endpoint to discover the other without recursively duplicating the
same relationship. Resolve substitutions in a temporary declaration-parented
scope, then send the concrete arguments through the normal relationship binder.
Persistent contributed scopes belong to the admitted instance, not that temporary
scope. Destroy temporary scopes on rejection as well as success.

Repeated discovery of the same source implementation reuses its instance; a
second source implementation declaring the same relationship remains a duplicate.
Instance identity includes every canonical argument, endpoint label and policy.
If a contributed method already sees an identical ordinary type binding through
its generic endpoint, reuse it rather than constructing a duplicate symbol.
Participant bindings still establish their own relationship views.

Annotations such as `K: Hashable` use Chapter 31's structural checker before
contributions attach. `relation ... where` is not parsed here. Do not silently discard
annotations or claim general interface constraints beyond this supported path.

## 3. Resolve operations without reverse imports

The library imports no application module, yet its explicitly bound child and key
types must provide public methods. Ordinary name lookup still selects the concrete
method. Accessibility then recognizes canonical arguments of the enclosing
relationship or nominal specialization. This is permission to use public operations
on an explicit bound type, not permission to search arbitrary application types
or bypass private fields and methods.

Structural checking also needs two contexts. Requirement types resolve in the
contract's lexical scope; implementation accessibility normally uses the original
constraint use site, including through inherited requirements. An explicitly bound
relationship argument permits public implementation methods even when that use
site itself is inside a generic library. Keep that permission transient and carry
it through inherited checks. Do not add a second signature table or runtime dispatch.

## 4. Initialize storage without confusing ownership

Relationship-contributed ordinary arrays begin with valid empty descriptors,
alongside the existing initialized relationship bookkeeping. Unrelated ordinary
class arrays still require initialization. The generated allocation must actually
supply that descriptor before definite-initialization checking admits its use.

`controls: [u8]` is an ordinary owned byte array. `slots: [C?]` and
`scratch: [C?]` are approved direct participant-handle buffers. Their slots are
borrowed links: writing a slot does not establish ownership or retain membership.
The nullable element type permits clearing slots; an empty descriptor alone does
not make a non-nullable element nullable. Unwrap only an occupied slot.

The earlier restrictions on managed buffers remain: no whole-buffer copy,
replacement, escape or ordinary aggregate borrowing. Ordinary control arrays do
not acquire those restrictions; their explicit copies are independent values.

## 5. Implement the unordered index

Read `stdlib/relations-hash-index.ly` alongside this algorithm. Each child stores
its parent and current slot. The parent stores slots, scratch, control bytes and
membership length. Child methods `get_hash` and `key_equals` read the child's
stable private key without copying it out on every probe. They must agree with
K's operations; signatures alone cannot prove those laws.

The table-boundary mixer combines XOR, a rotation and explicitly wrapping
multiplication by a large odd constant. Its output is internal, not a stable hash
API. Controls encode empty as zero, deleted as one, and occupied as a high-bit tag
carrying seven mixed-hash bits. Start with eight slots and double when the next
insertion would exceed seven-eighths occupancy. Thus group count is a power of two.

Lookup chooses an initial group from the mixed hash. Visit all eight positions,
checking full key equality only for matching tags. Remember whether an empty
control was encountered, but finish the group before returning absent. A deleted
slot is not empty. If no match or stopping empty exists, advance by one group,
then two, then three, modulo group count. Triangular probing visits every group
under this power-of-two invariant. Bound the loop by group count even when
removals leave no never-used slot. Placement follows the same sequence and uses
an empty or deleted position.

`try_insert` first requires a detached child and a supplied key equal to its key.
If lookup finds an existing key it returns false before mutation. Otherwise grow
if needed and invoke a private marked add helper. That helper places the child,
sets its parent, and increments length as one relationship operation. Keep the
conditional refusal outside the marked helper; marked structural operations are
not conditional half-attachments.

Growing moves all borrowed handles into scratch and clears their old slots,
resizes the primary slots and controls, clears controls, and places the same
children again. Placement updates each child's slot. Clear scratch before
shrinking it. No add/remove operation occurs during rehash: identities, owning
memberships and reference counts do not change.

Removal validates parent and slot identity before mutation. Clear the slot, mark
the tombstone, clear the child's parent and slot, and decrement length before
membership release can finalize it. Owning teardown destroys occupied children
while attached; child cleanup removes their memberships. Reference teardown calls
remove without destroying children. No rename API is provided: keys remain stable
while attached. Explicit repositioning and ordered traversal are deferred.

## 6. Build Dict as a consumer

`stdlib/dict.ly` supplies ordinary generic classes, not compiler-recognized Dict
objects. Entry construction copies key and value before calling index insertion,
then attaches the weak enumeration membership. Store the insertion Boolean and
assert it separately: unsafe compilation may erase an assertion's condition,
so an assertion must not perform required insertion effects.

`set` looks up the key. If present, assign `copy value` to that same entry's
public value; ordinary assignment releases the old value and preserves entry
identity. Otherwise construct a new entry with its owning dictionary. `get`
returns the nullable actual entry, `has` tests membership, and `remove` destroys
the actual entry or returns false when absent. Do not manufacture copied entries.

`get_key` returns a copy of private storage. `keys()` traverses the weak dense
ArrayList and returns copied keys in unspecified order. Dense removal may reorder
that list. Byte-array inputs and returned keys are independent; mutable class
handles inside arbitrary keys are not magically frozen by copying. Require stable
hash/equality state while attached. Floats have no automatic Hashable policy.

Preserve ordinary lifetime analysis. The current class-wide conservative
invalidation can reject a later use of another object of the same nominal type
after destruction. A passing duplicate-refusal test can use one parent, detach an
old child, insert a replacement with its key, refuse reattachment, then clean up
both. Do not weaken lifetime rules just to accommodate a cross-parent fixture.

## Exercises and completion

Implement the compiler prerequisites, library and documented boundaries above.
The visible graders live outside the compiler under `graders/ch32/`. The original C#
harness imports the library beside its supplied DLL. At chapter entry, migrate
that invocation to the Lyric candidate while preserving selection of its actual
library assets, rather than an unrelated installed library.
The [grader contract](../graders/ch32/README.md) lists retained cases, comparisons,
commands and the bounded regression selection. Read it rather than treating any
nonzero exit or crash as an expected rejection.

Completion requires the applicable checks, structural code review, accurate
teaching and human use—not merely one successful dictionary demonstration.
The original Edition 1 work subsequently completed the recorded five-stage core
and 75-stage supplemental campaign, including numerical and performance checks.
The development record preserves failures, corrections, and input identities.
This is historical evidence, not an Edition 2 run; human Chapter 32 walkthrough
acceptance and student reconstruction were not recorded at that boundary.

The retained argument-dependency model check is also required. Its original
C# adapter command below is historical; migrate the adapter at chapter entry
while preserving observations of the real candidate model:

```sh
python3 graders/ch32/argument_model.py "$DOTNET" .
```

In that original command, the second argument is the candidate source root, not
the compiler DLL. Python
checks observations from the real compiler model: live dependency detachment
must refuse without changing either endpoint, and type-driven retirement must
clear the instance's argument bindings. This is a focused lifecycle check, not a
claim of general leak freedom. See the grader contract for its offline build and
comparison rules.

## Take it for a Spin

This is the original Edition 1 walkthrough recipe, using its .NET 10 SDK and
native C compiler. At chapter entry, migrate build and invocation to the Lyric
candidate while retaining the program and expected observations. It uses no
credentials or network service and does not install the compiler. Historical
commands, from the repository root:

```sh
set -eu
DOTNET=/Users/bill/.local/share/ensemble-dotnet10/dotnet
DOTNET_GENERATE_ASPNET_CERTIFICATE=false "$DOTNET" build compiler/Lyric.csproj \
  -c Release --no-restore --nologo --tl:off
work=$(mktemp -d /tmp/lyric-ch32.XXXXXX)
trap 'rm -rf "$work"' EXIT
cat > "$work/main.ly" <<'LYRIC'
package main
func main() {
    let words = std.collections.Dict<[u8], i32>()
    words.set("answer", 41)
    let original = words.get("answer")!
    words.set("answer", 42)
    let updated = words.get("answer")!
    println(f"{original == updated} {updated.value} {words.len()}")
    let independent_key = updated.get_key()
    independent_key[0] = 88u8
    let original_present = words.has("answer")
    let changed_present = words.has("Xnswer")
    println(f"{original_present} {changed_present}")
    let removed = words.remove("answer")
    println(f"{removed} {words.len()}")
    words.destroy()
}
LYRIC
"$DOTNET" compiler/bin/Release/net10.0/Lyric.dll "$work/main.ly" -o "$work/demo"
"$work/demo"
```

Expected stdout is three lines, with empty stderr and exit zero:

```text
true 42 1
true false
true 0
```

The first line demonstrates identity-preserving update, the second demonstrates
key-copy independence, and the third observes removal. The extracted program and
published shell block were executed successfully during Edition 1 construction. Expected
stdout above describes the program; the preceding SDK build also prints its build
report. Bill's human walkthrough acceptance remains pending.
