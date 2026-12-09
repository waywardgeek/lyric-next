# Chapter 7 — Arrays, Ownership, and Stable References

<!-- common-diagram:start -->

![Canonical array identities depend on their element identities; Chapter 7.](figures/ch07-common.svg)

**New data structures.**

- **SemanticType:** An analysis-owned canonical identity. This chapter extends the earlier scalar and byte-array cases to arrays of any supported element type. Chapter 8 adds nominal class identity.

`SemanticSymbol` and `SemanticFact` continue to reference canonical types. Array identity is determined by the canonical element type, using the same analysis-owned registry introduced in Chapter 4.

[Text relationships and source fields](figures/ch07-relationships.md).

<!-- common-diagram:end -->

<!-- canonical-forward-link -->
[Chapter 10](chapter-10.md) extends these canonical identities with tuple positions and extends scopes and body identities.


## TL;DR

Extend your Chapter 6 Lyric compiler with dynamic arrays of integers, booleans, and nested arrays. Treat `string` as `[u8]`, not as a separate runtime type. Ordinary exact-type array bindings and parameters borrow storage; explicit `copy` creates recursive independence. Fresh results own storage, and eligible whole owning locals can transfer that storage on return. Add checked indexing, `len` returning `u64`, and writable `push`, `reserve`, `resize`, and `truncate` methods.

Then add explicit reference parameters and fixed local aliases. A reference selects existing storage; it does not own that storage. Prove that selected storage remains valid through its last possible use, including uses after branches, loop back edges, and helper calls. References are not exclusive: overlapping scalar writes are allowed. Relocating an array and then using an old element reference is not.

Keep the existing compiler architecture. Common declares the shared type vocabulary, checked operation facts, and symbol storage mode. Semantics checks programs and derives temporary borrow summaries. Emission consumes those checked facts and produces ordinary C allocation, copying, cleanup, and pointer operations. The driver still does not invoke the C compiler.

Start from your Chapter 6 solution. The [public grader contract](../graders/ch07/README.md) and its fixtures are readable requirements. This increment does not implement classes, floating expressions, borrowed ranges, reference returns, escaping closures, or a general ownership system for future language features. Unsupported constructs must still reject explicitly.

## An array value is not its allocation

Consider a program that builds numbers, explicitly copies them, and changes the copy. The copy must have independent storage: changing it must not change the original. An ordinary borrowed binding is different: it selects existing storage rather than requesting an independent snapshot.

The explicit-copy rule applies at every nested level. Copying `[[1], [2]]` must produce independent outer slots and inner arrays; copying only the outer descriptor buffer is insufficient. Ordinary exact-type array parameters borrow caller storage. Explicit reference parameters retain their acquisition syntax, but neither borrowed parameter form owns the selected payload.

Use one generated C descriptor for all supported arrays:

- a pointer to allocated element storage;
- a `uint64_t` live length;
- a `uint64_t` capacity.

Maintain `0 <= length <= capacity`. Only slots below length contain initialized live values. Spare capacity is raw storage, not a collection of default elements. Index checks use length, never capacity. The descriptor can stay in one stack slot while its payload moves during growth.

The empty descriptor has a null pointer and zero length and capacity. It is safe to release and to move from. An empty array may also retain previously allocated capacity after shrinking. Neither case permits indexing element zero.

This storage policy is for ordinary dynamic arrays. Later class storage uses indexed object handles: class backing growth may move field descriptors, while separately allocated array payload has its own lifetime. A stable descriptor does not make its backing allocation stable, and a stable object handle does not make its field addresses stable.

## Extend canonical identity to arrays

Provide canonical interning for general arrays. If the predecessor represents only scalar identities and has no registry lookup yet, construct that lookup here using the hash buckets and complete-key comparison described below; otherwise extend its existing registry. An array key contains the canonical element identity, so `[[bool]]` refers to `[bool]`, which refers to `bool`. Selecting an element follows that link and requires an array type. Validate that the element belongs to the same live analysis before publishing a new array identity. Maintain the dependency in both directions. The analysis owns both identities; the element identity also owns dependent array identities that cease to make sense without it, following Chapter 4’s prerequisite-to-dependent rule. An array type does not own its shared element type. Generated cascades destroy dependents and detach surviving memberships without deleting independently shared components; do not add a caller-managed retirement sequence. These are the array cases of Chapter 10’s existing canonical-type rules.

Extend checking and emission consistently for the canonical array form, including switches, constant patterns, helper enumeration, and default-value assumptions. A successful declaration change does not establish that every consumer understands arrays. Keep the canonical type authoritative rather than maintaining a second kind/depth classification beside it.

Use the canonical registry’s hash buckets and complete-key comparison: hashing locates candidates, while the full element identity determines equality. `string` and `[u8]` share one identity. Common retains the shared declarations, and Semantics implements their operations. Keep the analysis ownership and dependent links described above; do not add a second structural type representation.

Numeric predicates must require a scalar type before examining its kind. Otherwise an array of signed integers could accidentally satisfy an integer operation. Integer width and range operations continue to reject noninteger types. Arrays convert only to the identical canonical array type; do not silently introduce recursive element conversion for an already existing array value.

Read array type syntax recursively. Preserve ordinary lexical type lookup at its leaves. The parser already supplies array literals with their element expressions as children, and index expressions with container and index children. Extend the existing expression traversal and hint discovery rather than building a second expression checker.

An expected array type supplies its element type as context to each literal element. A contextual empty literal is valid. An empty literal without an array context is rejected. For the bounded uncontextualized construction here, the first element supplies the candidate element type, and every later element must safely convert to it. Use homogeneous or explicitly contextualized examples; this implementation strategy is not a settled general mixed-literal inference policy for the full language.

An index must have an integer type, signed or unsigned. Its result type is the container’s element type. A writable indexed destination must select initialized writable storage. A borrowed `let` binding fixes its selection, not the mutability of its referent; read-only storage cannot acquire writes through an alias.

## Resolve length and mutations once

Register `len` in the standard scope as an ordinary resolved function symbol with result `u64`. Its one parameter has an explicit bounded contract accepting any array. Do not invent a concrete `unit` or `[u8]` parameter as a placeholder, and do not interpret any function spelled `len` specially in the backend. This bounded builtin contract does not implement general user-defined generics. Existing no-shadowing rules still apply.

Record each accepted array method as a checked operation on its call fact. The backend consumes that operation; it does not redo method-name resolution. All four methods require writable array storage and return unit:

- `a.push(value)` adds one element, safely converting the supplied value to the element type.
- `a.reserve(n)` accepts a `u64` size and ensures at least that capacity without changing length or shrinking.
- `a.resize(n)` accepts a `u64` size, releases removed elements when shrinking, and initializes new elements when growing.
- `a.truncate(n)` accepts a `u64` size and only shrinks. If `n` is at least the current length, it does nothing.

Integer defaults are zero, boolean defaults are false, and nested arrays, including strings, default to empty arrays. Emit initialization of the selected C type, not a blanket byte-clearing assumption. Floats and object-reference defaultability belong to later implementation work; do not infer permission to create invalid non-null references from this chapter's resize helper.

The receiver is selected before the argument is evaluated. This is observable when the argument has effects. A nested receiver can itself live in a parent's relocatable backing, so saving its address already creates a temporary borrow. Named reference variables are not the first place where invalidation matters.

### Observe capacity without copying

Declare the ordinary standard builtin `capacity(array) -> u64` with the same any-array parameter contract as `len`. Resolve its builtin identity through the semantic symbol, not its source spelling. It accepts immutable arrays too: observing capacity does not grant writes.

Explicit array copies allocate exactly the live length, recursively for nested arrays. They do not preserve spare reservation. After `a.reserve(100u64); let b = copy a`, `capacity(b)` equals `len(b)`, while `capacity(a)` still reports its reservation. An ordinary borrowed binding observes the original descriptor and capacity. Copy-elision must preserve these distinctions.

A capacity query observes selected storage without copying it. For names and field selections, read the selected descriptor; unwrap groups without copying. For indexing, select the containing descriptor, evaluate the index once, bounds-check against length, and observe the selected child descriptor. For computed arrays, evaluate the expression normally once and observe its resulting descriptor. Snapshot each indexed descriptor selection before evaluating a later nested index. Record these selections in the existing temporary-borrow graph: a later index may call a helper that invalidates the earlier selection. Computed arrays remain owned temporaries. Save the capacity in a u64 temporary immediately, preserving left-to-right evaluation. Do not retain a new borrow or introduce another owner just to inspect metadata.

Use the retained capacity fixtures to distinguish reserve at length zero, explicit tight copies, nested descriptors, borrowed aliases and parameters, truncate retaining storage, and resize(0) releasing it. Assertions from Chapter 5 express these expectations. Migrate obsolete implicit-copy expectations at chapter entry without discarding these purposes.

## Allocate without arithmetic surprises

`u64` is the language's length type, not a promise that every such length fits the target address space. Before allocating, require the requested count to fit `SIZE_MAX / element_stride`. Only then convert and multiply to obtain a `size_t` byte count. Distinguish allocation-size overflow (`LYR007`) from allocator refusal (`LYR008`). Both are fatal, located failures with the existing best-effort Lyric call trace and nonzero process exit. Fatal termination promises no normal cleanup or finalization.

Do not treat a zero-sized allocation returning null as out-of-memory. The initial helper can avoid allocating for zero elements entirely. Failure reporting must not require a new application heap allocation to construct its message.

For growth, use a simple geometric preference: current capacity plus half its capacity, with an increment of at least one, and at least the requested count. Check the legal allocation limit first and clamp the preferred extra capacity to it. A legal request should not fail just because optional spare capacity would overflow. The growth ratio is an implementation choice, not an observable language guarantee.

Store `realloc`'s result in a temporary. On failure, the original pointer still describes the old allocation until fatal termination. Update the descriptor only after success. Never overwrite the original pointer with an unchecked null result.

For push, check length-plus-one before addition, reserve sufficient storage, install the evaluated element, and only then increment length. For shrinking, decrement length and release each removed nested child. Nonzero resize and truncate retain capacity. For resize(0), then release the backing block and reset the entire descriptor, even if its length was already zero but capacity was reserved. Regrowth initializes new live slots afresh; old contents beyond length are never resurrected.

## Copy, move, and release have different jobs

Use a recursive copy helper parameterized by the checked nesting depth and scalar size. At depth one, allocate enough storage for the live scalar elements and copy their bytes. At greater depth, allocate child descriptor slots and recursively copy each child. Advance the destination's live length only after installing each child.

Release traverses only live children, recursively drops them, frees the outer allocation, and resets the descriptor to empty. Spare slots own nothing and must not be traversed. Copying preserves values; releasing ends ownership; moving transfers an already independent value without copying it again.

Array-valued ordinary reads borrow selected storage; explicit `copy` invokes the recursive copy helper. Array literals create owned storage and install their elements according to the checked ownership roles, transferring owned nested results and emptying their holders. Ordinary byte-string literals create fresh owned arrays initialized from static C bytes. Keep those initializer bytes readable and retain an explicit Lyric length excluding C’s terminator. The static initializer is not freed; the fresh array follows ordinary owner cleanup. Chapter 23 separately introduces permanent read-only backing for named static constants.

An ordinary call evaluates arguments left to right. Borrowed array parameters select existing storage and own no payload. Fresh owned argument temporaries remain caller-owned through the call and are cleaned afterward; register any owned returned result before that cleanup. Explicit reference arguments select their exact storage without transfer. Printing borrows its evaluated text while the caller retains responsibility for any owned temporary.

Do not implement borrowing as an implicit copy optimization: it is the storage contract. Explicit copying must retain recursive independence. Copy-elision optimization remains deferred unless it preserves the established lifetime, evaluation order, and independence guarantees.

### Put cleanup on every exit

Maintain temporary emitter bookkeeping: a stack of emitted scopes, each listing its owned array descriptors. This is compiler work, not another persistent semantic ownership model. Register actual owners: fresh results, explicit copies, and their owning holders. Do not register borrowed parameters, borrowed bindings, or explicit reference bindings as owners of their referents.

A normal scope exit releases registered owners in reverse order. Transferred descriptors remain on the cleanup list but are empty. Select an assignment destination before evaluating its RHS, then recheck that selection after RHS effects before replacing the old value. An independent snapshot comes from explicit copy, not an assumed copy on ordinary read.

Returning an eligible whole owning array local transfers its value: save the result and empty its holder before scope cleanup. Fresh owned results transfer directly. Borrowed bindings and projected elements require explicit `copy` for an owned return. Clean the remaining owners, unlink the activation frame, and return the result. Track availability separately from empty cleanup state: an emptied holder cannot be read as an initialized value. Reference returns remain unsupported.

A value-producing conditional or block owns its array result. When its selected result borrows existing storage, recursively copy that storage into the result owner; when it supplies a fresh owned result, transfer that owner without copying it again. Only the chosen conditional branch executes, so even when both arms borrow, copy only the selected arm. This computed-result boundary is distinct from an ordinary read: `let b = a` and `let b = (a)` borrow, whereas `let b = if condition { a } else { [2] }` owns an independent result, copying `a` only when that arm is selected. This block-result rule applies in supported value-producing contexts, such as conditional arms; it does not introduce standalone block-expression syntax.

Keep a conditional's result owner outside the C branches. Obtain its owned result before cleaning up the chosen branch or block; cleanup must not release transferred storage. Carry the same acquisition and transfer decisions into lifetime events, rather than treating possible-origin flags as proof of ownership. A short-circuit RHS has its own cleanup scope inside the conditional C block; skipped branches must never mention uncreated temporary storage.

A while loop needs an emitted scope for each iteration's condition temporaries as well as its body scope. False-condition exit, break, and continue release every scope being left, but not enclosing owners. Return releases the whole function. Keep the existing nearest-loop control targets.

Ownership bookkeeping must follow emitted evaluation, not assume every syntax child produced a temporary. Constant-folded scalar groups skip child emission. Only array-valued groups require ownership transfer from their child; an unconditional lookup of a nonexistent scalar child temporary is a compiler bug.

## Select storage without copying it

Separate C declaration names from accesses to stored values. A reference parameter or local is declared as a pointer to its referent's C type. Reading or assigning the binding dereferences that pointer. The symbol's value type remains the referent type; an explicit immutable storage-mode flag distinguishes reference bindings from owners.

Accept a local alias such as:

```lyric
var count = 1
let slot = ref count
slot += 1
```

Direct indexed assignment supports `=` in this increment. The retained compound operators still target named scalar storage, including fixed aliases: use `let slot = ref a[0]` followed by `slot += 1`. Direct `a[0] += 1` remains unsupported; writable indexing does not silently expand the Chapter 6 compound-target contract.

The `let` fixes the selected storage identity. Assignment through `slot` changes `count`; it does not retarget `slot`. Require `let`, a reference initializer, and an exact referent type for an explicit reference annotation. A `var` alias is not a second spelling for a rebindable reference.

Type preview inside value-producing blocks must preserve the referent's read type for both annotated and inferred aliases. Unwrap a `ref T` annotation, and traverse an inferred `ref storage` initializer to obtain the selected storage's type, including indexed storage. Do not default an unresolved reference initializer to i32. This preview acquires no storage and creates no semantic facts; the real checker still enforces acquisition and permissions. A redundant annotation must not change arithmetic width: a conditional tail reading an inferred alias to u8 remains u8 just like an explicitly annotated alias. Adding one to 255u8 must overflow before its result could widen to an i64 or u16 destination. Otherwise preview has changed language semantics, not merely missed an optimization.

Reference parameters require explicit `ref` at each call. An existing alias forwarded with `ref slot` selects the same storage, not a reference-to-reference. There is no widening conversion when selecting existing storage: `ref i32` cannot stand in for `ref i64`. Require initialized writable storage and reject addresses of value temporaries.

Provide a storage-selection path separate from ordinary value-expression emission. For a name, obtain its actual local storage or dereferenced alias. For indexing, select the containing storage, evaluate the index once, check bounds, and materialize the selected element pointer. Continue left to right through nested indexing. Ordinary aggregate reads borrow selected storage; explicit copies create different storage. Selection must not accidentally target an implicit temporary copy.

For signed indices, reject negative values before comparing their unsigned magnitude with the `u64` length. Perform this check before pointer arithmetic or dereference. Clang cannot infer Lyric's initialized length from a raw allocation pointer, and allocation capacity is not the correct bound. Emit explicit checks and leave proven redundancy elimination to later optimization. A sanitizer is useful evidence about the implementation, not a replacement for language bounds checks.

## Stable through the last possible use

A reference to an array descriptor differs from a reference into its backing:

```lyric
var a = [1]
let descriptor = ref a
let element = ref a[0]
element = 7
descriptor.push(2)
```

The descriptor storage remains valid across its payload growth. The old element pointer may not. The program above can be accepted because `element` has no later use. Adding a later write through `element` must reject. Acquiring a fresh element reference after growth is valid; recreating an index or allocation never revives the old reference.

Keep definite-assignment checking and borrow invalidation analysis separate. The former asks whether storage was initialized; the latter asks whether selected storage may have ceased to be valid before a use. Both consume the same resolved symbols and checked syntax.

Build a temporary control-flow graph with events for acquisition, use, and backing invalidation, plus control joins and call obligations. A selected path consists of its authoritative root symbol and nesting depth. A root descriptor is depth zero; each indexing step increases depth. Aliases resolve to the original selected path, not to a new owning root.

Preserve the earlier expression-depth guarantees in this new pass too. Walk long
expression spines, including nested short-circuit operators, with staged explicit
work stacks rather than adding recursive traversal hidden inside the graph builder. Persistent pending work and saved syntax or analysis-object references must use maintained relationships, not arrays of ordinary handles. Value-only flags, ordinals, and storage-place descriptions need no invented ownership graph; distinguish the program storage being analyzed from the compiler objects representing it.
Parsing and ordinary checking can both succeed while a later recursive pass still
overflows. Executing a few pointer examples successfully also does not establish
borrow safety: rejection and control-flow checks must exercise invalidation paths.

This first abstraction deliberately does not distinguish sibling indices. Paths at the same root and depth may overlap. It can reject safe operations on distinct nested children. State that precision limit honestly rather than turn it into a language-level ban or claim complete acceptance of all safe programs.

### Propagate invalidation, not lexical expiration

Give each acquired borrow a handle. The dataflow state records pairs of a borrow handle and a possible invalidation cause. A mutation at depth `d` invalidates selected backing beneath that depth, not the descriptor at depth `d` itself. Scalar writes do not invalidate storage. This implementation conservatively treats the growth and shrink methods as possible backing invalidations, independent of current spare capacity or runtime no-op arguments.

Array-valued assignment also emits a backing-invalidation event: select the destination, evaluate the RHS, use the selected destination, then invalidate backing below that destination depth as its old value is released and replaced. This applies to an owning binding, an array reference alias, and a nested array slot. For example, after `let element = ref a[0][0]`, replacing `a[0]` invalidates a later use of `element`. A descriptor alias to `a[0]` itself survives replacement because its slot stays in place. Scalar assignment does not invalidate storage. Replacement mutations enter helper summaries exactly as growth-method mutations do.

At an acquisition, clear only that handle's previous invalidation history. At a use, test its possible causes. Deriving a new alias first uses the old alias, so it cannot launder invalid storage. A mutation with no subsequent use does not itself produce a stale-use error; this is how last-use behavior is obtained without forcing aliases to remain live until lexical scope exit.

Branch joins union possible invalidations from continuing paths. A returning branch has no successor. Short-circuit evaluation includes both the skipped path and the evaluated-RHS path. Create and register loop header and exit targets before traversing the condition, not merely before the body: a value-producing condition can itself contain `break`. Loop edges return to the condition, and break and continue target the correct nearest loop exit or header. A worklist propagates states until no edge adds information. An outer alias can therefore become invalid on the next iteration, while a loop-local acquisition clears its own history each time it is executed.

Include temporary selections. Indexed assignment selects its destination before RHS effects and uses it afterward. A nested method selects its receiver before its argument. A call selects each reference argument in order and must keep earlier selections valid while later arguments run. The earlier direct nested-selection guard can conservatively reject root mutation during that interval; the graph also covers invalidation arriving through helper effects.

## Helpers need ordering, not just a mutation flag

These two bodies have the same set of operations but different safety when their arguments overlap:

- write through an element reference, then grow its containing array;
- grow the array, then write through the old element reference.

Do not summarize both as merely “may resize.” Collect every function signature, check all bodies to produce authoritative facts, and only then derive interprocedural summaries. Initialize all borrowed formals as acquired aliases at function entry, including ordinary aggregate parameters as well as explicit reference parameters; otherwise later reads through them would be invisible to the graph.

For each function retain two temporary summary sets:

1. Possible backing mutations, expressed as borrowed-formal roots and relative depths.
2. Ordered obligations saying a mutation through one formal may precede a use through another already selected formal.

Inside a body, distinct borrowed formals might overlap at a caller. Preserve the mutation cause rather than prematurely treating different names as independent owners. If a later use has a different formal root, export an obligation. If paths already share a root and the used path lies deeper than the mutation, the use is unsafe.

At a call, map borrowed formals to the actual selected paths in parameter order. Substitute roots and add relative depths. Check the callee's ordered obligations using those actual paths. Then propagate its possible mutations into the caller's state for later caller uses. Do not invent a use of every argument after every mutation: that would incorrectly reject a valid write-before-grow helper.

If substitution still leaves two distinct caller formals, propagate the obligation to that caller's summary. If it establishes overlapping storage, report the call as unsafe. Independent local owners do not acquire artificial overlap merely because they have the same array type. Writes through borrowed aggregate parameters affect caller storage and must enter the summary; a local binding alone does not make that storage private. An explicit independent copy can have private mutations.

Iterate mutation and obligation sets monotonically across all functions until no summary changes. The supported type nesting bounds the paths, and the summaries add facts rather than retract them. This handles forward calls, forwarding helpers, and recursive call groups. After convergence, run the diagnostic pass with the complete summaries. Do not accept a body using only whatever effects happened to be known when its declaration was visited.

These are synchronous, nonescaping references in the current subset. They do not establish safety for classes, destruction effects, threads, foreign calls, reference returns, or captured escaping storage. Extend the contracts before accepting those features.

## Diagnostics and evidence

Preserve the existing silent-success and empty-stdout-on-rejection contracts. Bounds failures use `LYR006`; allocation-size overflow uses `LYR007`; allocator refusal uses `LYR008`. Continue the established quoted filename, source location, and quoted function trace format. Index diagnostics use the existing first anchored child location, not a newly guessed bracket span.

The public negative fixtures distinguish invalid index types, immutable destinations, bad method arguments, malformed reference bindings, missing explicit `ref`, and invalidated borrows. `LYC326: Borrowed storage may have been invalidated.` identifies a later unsafe use, or the call where actual overlap establishes a helper violation. An unrelated unsupported-feature rejection does not satisfy a lifetime fixture. `LYC324` remains the earlier temporary nested-selection rejection.

Testing successful output alone cannot establish ownership. During development, real-allocator probes checked allocation balance and sanitizer behavior for the initial value and growth slices; a bounded injected `realloc` refusal checked fatal OOM handling without exhausting the host. The earlier 90-case suite also passed AddressSanitizer and UndefinedBehaviorSanitizer at both optimization levels, before the twelve alias-preview regressions were added. The historical 102-case suite passed ordinary cumulative checks in Debug and Release; those twelve cases were not rerun under sanitizers. Those results predate the current 112-case contract and are not Edition 2 candidate evidence. The earlier sanitizer run was not a fresh allocation-balance proof. Verified host behavior is Apple Clang on ARM64 macOS, not a general portability or complete memory-safety proof.

## Exercises and completion

Starting from your Chapter 6 implementation, construct this increment in the order taught: type vocabulary and checking, independent owned storage and cleanup, growth operations, scalar storage aliases, local array invalidation, and parameter-specific helper effects. Preserve the real lexer, parser, facts, scopes, symbols, diagnostics, and emission pipeline. No fixture-shaped alternate implementation or bypass of earlier checks is acceptable.

Use your own Chapter 6 implementation and the public chapters, contracts, graders, and fixtures. You may consult the supplied C# reference for requirements and useful algorithms, adapting them to Lyric ownership rather than mechanically translating C# containers or cleanup. Private author repair history is not a construction input; public graders remain readable but not student-editable. The grader files are read-only requirements. Diagnostic tests you write for your own understanding do not replace or silently become retained requirements.

Implement this increment in Lyric, retaining Common declarations and the existing functional-module responsibilities. Run from the repository root with Python 3, the existing offline Node/Peggy setup, and a C compiler with exact-width types, `__has_builtin`, and all three checked-arithmetic builtins. Apple Clang 21 was verified in the historical C# execution; that is not a cross-platform guarantee. `CC` selects the compiler and optional flags. No command below installs tools or downloads packages.

Supply an absolute candidate executable path and repeat this block for candidate builds at `-O0` and `-O2`:

```sh
CANDIDATE=/absolute/path/to/candidate-executable
python3 edition-2/graders/ch01/check_comparisons.py || exit 1
for grader in ch01/grade.py ch02/tokens.py ch02/unicode.py \
              ch03/recognition.py ch03/trees.py ch03/boundaries.py; do
  python3 "edition-2/graders/$grader" -- "$CANDIDATE" || exit 1
done
python3 edition-2/graders/ch04/check.py --chapter=7 "$CANDIDATE" || exit 1
python3 edition-2/graders/ch05/run.py "$CANDIDATE" || exit 1
python3 edition-2/graders/ch06/run.py "$CANDIDATE" || exit 1
python3 edition-2/graders/ch06/unsafe.py --chapter=7 "$CANDIDATE" || exit 1
python3 edition-2/graders/ch07/run.py "$CANDIDATE" || exit 1
```

The six earlier compiler runners use `--`; the semantic, emission, control-flow and unsafe runners accept the compiler command directly, without that separator. Emission runners independently compile generated programs at both `-O0` and `-O2`. Retain the separate required PEG comparison using [Chapter 3's explicit candidate lexer command](chapter-03.md#exercises); never substitute the reference compiler. These commands are not a reported Chapter 7 candidate pass.

The semantic selector retains the Chapter 6 value-if transition. The unsafe selector now includes bounds/borrow checks; it does not execute invalid arithmetic as a success test. Preserve all earlier retained suites, not just the new array cases.

All 112 named Chapter 7 cases are retained; there are no Chapter 7-only cases. Successful emission requires exit 0, nonempty C, and empty stderr. Executables compile and run at both `-O0` and `-O2` with exact output bytes and exit status. Negative cases require their specified diagnostics, locations, and traces. A crash, timeout, or arbitrary nonzero exit is not an expected rejection. Each subprocess has the shared harness's 20-second limit. Generated C formatting and temporary identifier spelling are not grading requirements.

An optional supporting-toolchain diagnostic run is:

```sh
CC='cc -fsanitize=address,undefined -fno-sanitize-recover=all' \
  python3 edition-2/graders/ch07/run.py "$CANDIDATE"
```

Completion requires the cumulative checks, separate PEG comparison, and structural adherence. Read your declarations and principal execution paths as a new student: where is each authoritative fact, which values own allocations, when does ownership transfer, and which control edges release storage? Passing examples do not substitute for those answers. Human use remains a separate acceptance step.

## Take it for a Spin

Use a disposable directory and an already-built native candidate. This emits C and runs a local program; it uses no network or credentials and does not install the compiler.

```sh
CANDIDATE=/absolute/path/to/candidate-executable
work=$(mktemp -d) || exit 1
cat > "$work/main.ly" <<'LY'
func main() -> i32 {
    var numbers: [i32] = [3, 5];
    let original_length = len(numbers);
    numbers.push(8);
    var independent = copy numbers;
    independent.resize(5);
    independent[0] = 13;
    numbers.truncate(1);
    assert original_length == 2u64;
    assert len(numbers) == 1u64;
    assert len(independent) == 5u64;
    assert numbers[0] == 3;
    assert independent[0] == 13;
    assert independent[3] == 0;
    return 0;
}
LY
"$CANDIDATE" --emit-c "$work/main.ly" > "$work/main.c" || exit 1
cc -std=c11 -O0 "$work/main.c" -o "$work/demo" || exit 1
"$work/demo" || exit 1
rm -r "$work"
```

Expected: no output and exit zero. The explicit copy owns independent backing;
resizing and changing it do not change `numbers`. Default growth creates zero
integer elements. For a bounds demonstration, replace the final return with
`return numbers[2];`, repeat emission/compilation, and expect exit 1 with
`LYR006: array index out of bounds` and a Lyric call trace. Do not run that negative
case under `--unsafe`. Remove the disposable directory after inspecting failures.
This migrated walkthrough has not yet been performed against the Chapter 7 candidate;
human use and acceptance remain separate from automated graders.
