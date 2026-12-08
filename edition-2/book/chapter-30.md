# Chapter 30 — Structural Relationship Library

Construct this increment in Lyric using the relationship contract taught earlier. Original C# source references and receipts are historical evidence, not required implementation packaging or Edition 2 verification.

```text
OneToOne                       LinkedList
P ── child ──> C               P ── first ──> C ── next ──> C ...

TailLinked                     DoublyLinkedList
P ── first/last ──> C ... C     P ── first/last ──> C ⇄ C ...
                                                    next/previous
ArrayList
P ── children buffer ──> [ C, C, C ]
                          0  1  2       dense indices
```

These are storage sketches, not five new owning container objects. Each `P`
means the class selected for the parent participant, and each `C` means the class
selected for the child participant. Every child also has the reciprocal `parent`
link; ArrayList children additionally remember their current `index`. The
`owns` or `refs` binding determines lifetime policy, not the shape of an arrow in
these sketches. Labels give each binding its own field and method namespace.

- **OneToOne** contributes one nullable child slot and one parent backlink.
- **LinkedList** contributes a head and each child's parent/next links. It has no
  tail or predecessor field.
- **TailLinked** adds a tail, allowing constant-time append. Finding a predecessor
  for removal still requires a scan.
- **DoublyLinkedList** stores both neighbors and both ends. It supports constant-time
  insertion beside a known child and removal of a known child.
- **ArrayList** owns a dense buffer of child handles. It provides indexed lookup,
  appends new memberships, and fills a removed slot with the last child. Child
  identity survives the move; index and order do not.

## TL;DR

Move the maintained-list pattern from a same-file exercise into `std.relations`,
then build four related structures with the same admission and teardown rules.
The library is ordinary Lyric. The compiler recognizes participant storage and
membership operations; it does not replace these algorithms with hidden containers.

Keep links private. Export the interfaces and operations, and provide read-only
navigation. Every add validates detached membership before mutation. Every remove
validates the exact current membership, updates both ends, and leaves release
accounting to the designated operation. An owned child's finalizer sees its
membership: do not detach it before calling its destructor.

ArrayList requires one new storage distinction. Its array owns its allocation,
but its slots are managed membership links. Ordinary array copies and borrows
cannot express that policy, so whole-buffer aliases, copies and helper arguments
are prohibited. Direct slot operations, `len`, and storage management remain
available to the trusted relationship implementation.

Sorting and member-generator traversal are not part of this chapter. Use public
navigation for read-only traversal. Do not assume that saving the next child makes
arbitrary deletion or finalizer cascades safe.

## Put the implementation in the library

Create the five `stdlib/relations-*.ly` files in package `std.relations`. Export
interfaces with `pub`. The build already assembles the standard library beside the
compiler; clients select its package using:

```lyric
alias std.relations as relations
relation relations.DoublyLinkedList<Graph:nodes, Node:graph> owns
```

The binding contributes members to `Graph` and `Node`. A call such as
`graph.nodes.append(node)` reaches the selected implementation directly. There is
no separately allocated list adapter, runtime interface dispatch, or automatic
import caused by a package name. The standard library is already loaded.

Qualified implementation heads must use the same qualified declaration resolver
as other declarations. Preserve package availability, privacy and interface-kind
validation. Do not special-case the text `std.relations`, and do not make copied
private declarations public merely by placing them in the library directory.

Private links prevent clients from stranding a backlink. The exported getters
return selected handles or scalar observations, never a writable buffer alias.

## Keep the designated child explicit

A designated operation may now have trailing placement arguments:

```lyric
pub add func insert_after(self, child:C, previous:C?) {
    prepare {
        assert(child.parent == null)
        if previous != null {
            assert(previous!.parent == self)
        }
    }
    // Splice child into this parent's chain and establish child.parent.
}
```

The child remains parameter one, immediately after `self`; `previous` is not a
second attachment. Audit the earlier at-least-two-parameters rule in semantic and IR validation, preserving checks on the receiver and designated child. Retain
and release instructions must still name parameter one. Ordinary checking applies
to trailing arguments.

Preparation must finish before managed-link mutation. Nullable unwrap of a
borrowed participant parameter does not create an owning receiver temporary in
lowering. Lifetime analysis must use the same rule: peel grouping and postfix
unwrap, recognize the existing borrowed-participant predicate, and avoid inventing
a cleanup holder. Do not suppress actual release effects merely because some
other reference might keep the object alive. Retain the existing rejection of
real cleanup that could change links during preparation.

## Implement the linked structures

All attached children identify their parent. Reject attachment when that backlink
is already present; do not silently move a child between parents. Check supplied
positions belong to the same parent before touching either chain.

For LinkedList, prepend sets the child's next link to the old head, publishes the
new head, and establishes the parent backlink. `insert_after(child, null)` also
prepends. Otherwise it splices between the selected predecessor and its old next
child. Removal scans from the head for the predecessor, reconnects the chain, and
clears the removed child's next and parent links.

TailLinked maintains the same chain plus `last`. Prepending into an empty list
sets both ends. Appending links the old tail or initializes the head, then updates
the tail. Inserting after the tail changes `last`; removing it installs its
predecessor. Empty means both head and tail are null.

DoublyLinkedList adds the reverse link. Prepending repairs the old head's previous
link; appending repairs the old tail's next link. Positional insertion updates
both neighbors and whichever endpoint changes. `insert_after(child, null)` means
prepend; `insert_before(child, null)` means append. Removal reconnects both
neighbors, updates the endpoints when needed, and clears all three child links.

The linked structures expose `get_first`, `get_parent`, `get_next`, `get_count`,
and checked `get_at`. TailLinked and DoublyLinkedList also expose `get_last`;
DoublyLinkedList exposes `get_previous`. Counting and indexed lookup walk the
chain. `get_at` asserts that the position exists; it is not a nullable search.

OneToOne is smaller but has two admission checks: both the parent slot and the
child backlink must be empty. Checking only the child can overwrite an existing
membership and strand its backlink. Removal validates both ends before clearing
them. Navigation uses `get_child` and `get_parent`.

## Make ArrayList dense

The parent stores `children:[C?]`; the nullable element permits a temporarily empty
slot while an operation updates storage. Publicly visible membership is dense.
The child stores `parent:P?` and `index:u64`. Relationship-contributed scalar
bookkeeping starts at zero/default, managed nullable links at null, and managed
buffers empty. Ordinary class-field constructor requirements do not change.
Attachment is determined by the parent link, never by index zero.

Append validates that the child is detached, records the old length, grows the
buffer by one, stores the child in that slot, and installs its parent and index.
Growth is amortized; this is not a promise of allocation-free append.

Removal validates parent identity, index bounds and the actual child at that
index before mutation. Let `last = length - 1`:

1. If the removed index differs from `last`, select the last child, write that
   handle into the gap, and update that child's index.
2. Clear the old last slot before shrinking the buffer by one.
3. Clear the removed child's parent and reset its index to zero.

The relocated child never leaves this relationship. Do not call remove and append
on it: doing so would change membership accounting and could trigger cleanup.
Removing the last child skips the swap. Removal is constant-time apart from any
cleanup caused by releasing the removed membership. Insertion only appends;
there is no public resize that creates holes. `get_length` reports membership
count, and `get_at` returns the checked child at an existing index. On the child,
`get_parent` reports membership and `get_index` reports its current slot. Index
zero alone does not mean attached; inspect the parent link.

## Separate buffer ownership from membership

Declare the shared participant-array query in Common and implement it with the
existing relationship identity. It recognizes only direct, one-dimensional arrays
of a concrete participant's handle in an actual relationship. It must not admit
unrelated handle arrays, nested arrays, or ordinary class fields as special storage.

Allocation already installs empty backing values. Constructor analysis must also
recognize the approved initialized relationship defaults; physical zeroing is not
a general replacement for source initialized-field checking.

An indexed managed slot is borrowed storage. Lowering must select the original
buffer, not first copy an ordinary array value and retain all its elements. Reads
of such slots use borrowed loads. Stores do not perform ordinary counted-element
retain/release: designated add/remove already owns that accounting. Whole buffers
still own and free their allocations after relationship teardown has emptied them.

Private fields alone do not enforce this distinction. Inside an implementation,
`let alias = self.children` would otherwise create an ordinary array borrow and
permit replacement through the alias. Reject whole-buffer assignment and validate
resolved buffer uses before lifetime analysis. Permit only direct indexing,
`len`, and direct `resize`, `reserve`, or `truncate` storage operations. Copies,
explicit or implicit borrows, returns, ordinary helper arguments and grouped
escapes reject with `LYC308`. Resolve built-ins by semantic identity, not a function
name that a user could imitate. Ordinary arrays retain their existing behavior.

This is a bounded storage contract, not a proof of arbitrary relationship code.
The implementation must still clear occupied slots before shrinking and preserve
reciprocal links. The compiler does not derive the correctness of a list algorithm
from its `add` or `remove` annotation.

## Destroy while membership is visible

An owning parent's teardown repeatedly destroys a currently attached child. The
child's finalizer runs first; its partial teardown then removes its membership.
Re-read the current head or last slot after every destruction because user cleanup
can change the structure. Do not iterate a stale snapshot of children.

A `refs` parent's teardown removes memberships rather than explicitly destroying
children. For counted children, removal releases the membership reference and can
finalize an object whose last reference has gone. For ordinary children, detachment
leaves them alive. Child teardown removes each attached role through the parent's
operation. With multiple labeled relationships, each membership remains independent.

The finalizer-visible-membership tests print an observation from inside cleanup,
not merely a finalizer count. Counted tests let local handles end before removal,
so they check that the relationship itself retained the objects and that removal
balances those references. These checks are stronger than a demonstration with
locals that accidentally keep every child alive.

## Exercises and checks

Implement the five library interfaces, qualified binding admission, borrowed
receiver scheduling, and the managed-buffer rules. Integrate the earlier signature
contract, including trailing placement arguments.
Preserve ordinary-array and existing relationship behavior. Public case sources
and comparison rules are in `graders/ch30/README.md`; every Chapter 30 case is
retained, not chapter-only.

**Historical Edition 1 invocation recipes.** Align these commands and the walkthrough with the accepted Lyric predecessor at chapter entry, preserving existing cases and comparison rules.

From the repository root, with Python 3, a C11 compiler and the installed .NET 10
SDK, run:

```sh
DOTNET=/absolute/path/to/dotnet
DOTNET_GENERATE_ASPNET_CERTIFICATE=false "$DOTNET" build compiler/Lyric.csproj \
  -c Release --no-restore --nologo --tl:off
python3 graders/ch30/relationships.py "$DOTNET" \
  "$PWD/compiler/bin/Release/net10.0/Lyric.dll"
```

Use separate positional arguments for the SDK and DLL. A candidate includes its
assembled adjacent standard library. Passing means every execution and intended
refusal passes and the grader exits zero. Execution cases require exact stdout,
empty runtime stderr and zero exit at native O0 and O2; refusals require the located
specified diagnostic and exit 1, not an arbitrary failure. Repeat with Debug for
both compiler configurations. Prior chapters' retained checks remain obligations;
the focused Chapter 30 command is not the whole-book suite.

Inspect the guards and both-direction updates as well as running tests. Fatal
assertions cannot expose the heap after failure, so observing a refusal is not
proof of rollback. No deletion-tolerant traversal or sorting feature is required.

## Take it for a Spin

This historical Edition 1 walkthrough is local, costs no provider usage, and uses no credentials. Run
from the repository root after the Release build above. Keep the absolute DLL path
because the source lives in a disposable directory.

`Node` takes its owning `Graph` in the constructor. It initializes its value,
then calls `graph.nodes.append(self)` to establish both ends of the ownership
relationship before returning. The later removal and reattachment demonstrate
explicit relationship changes, not deferred construction.

```sh
DOTNET=/absolute/path/to/dotnet
COMPILER="$PWD/compiler/bin/Release/net10.0/Lyric.dll"
WORK=$(mktemp -d)
cat > "$WORK/main.ly" <<'LYRIC'
alias std.relations as relations
class Graph { func Graph(self) {} }
class Node {
    value:i32
    func Node(self, graph:Graph, value:i32) {
        self.value = value
        graph.nodes.append(self)
    }
}
relation relations.ArrayList<Graph:nodes, Node:graph> owns
func main() {
    let graph = Graph()
    let a = Node(graph, 10)
    let b = Node(graph, 20)
    let c = Node(graph, 30)
    graph.nodes.remove(b)
    print(f"count={graph.nodes.get_length()}; last={graph.nodes.get_at(1u64).value}; index={c.graph.get_index()}\n")
    if b.graph.get_parent() == null { print("removed child is detached\n") }
    graph.nodes.append(b)
    graph.destroy()
}
LYRIC
"$DOTNET" "$COMPILER" "$WORK/main.ly" -o "$WORK/demo"
"$WORK/demo"
rm -rf "$WORK"
```

Expected output:

```text
count=2; last=30; index=1
removed child is detached
```

Removing `b` moves `c` into index one. Reattaching `b` puts it last, not back in its
original position. Parent destruction then owns cleanup of all three nodes.
Compare this with DoublyLinkedList when preserving the order of remaining children
matters. Sorting is deferred until a comparator contract is deliberately designed.
