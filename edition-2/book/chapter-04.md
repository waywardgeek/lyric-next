# Chapter 4 — Give the Program Meaning

<!-- common-diagram:start -->

![Scopes, declarations and checked expressions. Text relationships and class descriptions follow.](figures/ch04-common.svg)

![Chapter 4 temporary analysis relationships](figures/ch04-temporary.svg)

**New data structures.**

- **CanonicalTypes:** One create-only canonical type table per compiler process, explicitly passed into compilations. It finds the complete key before constructing a permanent type.
- **SemanticType:** A create-only canonical identity. Chapter 4 uses scalar kinds and one byte-array identity shared by `string` and `[u8]`.
- **SemanticAnalysis:** The compilation-owned analysis of all source trees. It owns scopes, identifies the global scope, and records the first located diagnostic.
- **SemanticScope:** A lexical namespace owning symbols through a `HashIndex` keyed by permanent `Sym` names. Analysis owns every scope; a function also owns its function scope. Lexical parent/child links are nonowning.
- **SemanticSymbol:** An ordinary scope-owned declaration identity, not a counted value. It retains its declaration through a maintained syntax relationship. Function symbols retain parameter order through a separate nonowning list of the same parameter symbols.
- **SemanticFact:** A counted value class held directly by syntax and checking locals. It contains a permanent type, value/place category, and optional exact integer value—not an ordinary symbol handle.
- **IdentifierBinding:** An ordinary dependent owned by both the identifier occurrence and its resolved symbol. Destroying either removes the binding from the survivor; a use does not keep a symbol alive.
- **Temporary algorithm fields:** Arithmetic discovery state belongs directly on syntax nodes; assignment state belongs on local symbols. Until dynamic extensions are implemented, label these as resident temporary-extension fields. Nested branch saves contain plain boolean values, not sets, maps, membership objects, or per-expression work-entry graphs.

[Text relationships and source fields](figures/ch04-relationships.md).

<!-- common-diagram:end -->

<!-- canonical-forward-link -->
Chapter 7 extends the canonical type model with array dependencies; [Chapter 10](chapter-10.md) adds tuple positions and extends scopes and body identities.


## TL;DR

A syntax tree tells us how source is structured. It does not tell us whether a name exists, whether a call supplies the right arguments, or whether a local has a value when we read it. Add a semantic analysis that answers those questions and retains its answers for later compilation.

Build the shared model first: compilation-owned analysis, lexical scopes, declaration symbols, and checked expression facts. Maintain every relationship in both directions. Then collect function declarations, construct signatures, and check bodies. Resolve standard functions through the same symbols as user functions. Check a bounded set of types, calls, local bindings, integer arithmetic, returns, and statement conditionals. Reject parsed but unsupported constructs explicitly.

This chapter checks hello world; it does not run it or emit C. A successful check is silent. The useful result inside the compiler is a graph of resolved declarations and typed expressions, not another printed tree.

## From grammatical to meaningful

Chapter 3 can parse this:

```lyric
func main() {
    println("Hello, world!")
}
```

The parser recognizes a function containing a call. The checker must establish that `println` names a function, that its one argument has type `string`, and that `main` is a valid executable entry point. Changing the call to `missing()` remains grammatical but must fail name resolution. Passing `true` to `println` must fail type checking.

Our first semantic increment supports nongeneric top-level functions; explicit parameter types; unit, boolean, integer, floating-point, and byte-array type identities; string, boolean, unit, and decimal integer expressions; direct calls; local bindings and assignment; checked integer `+`, `-`, and `*`; explicit returns; and statement-position `if`/`else`/`else if`. Floating-point type identities are useful in signatures, but floating literals and operations are not implemented here.

Classes, interfaces, generic checking, loops, references, value-producing conditionals, other operators, and many other parsed forms remain unsupported. Do not ignore those nodes. Produce the explicit unsupported diagnostic. Parsing the full grammar was not permission to accept unchecked programs.

The [language specification](../lyric-language-spec.md) remains the language contract. This chapter defines a bounded implementation milestone, not a smaller replacement language. In particular, rejecting statements after an unconditional return is a temporary checker boundary, not a new Lyric prohibition on unreachable code.

## Build the semantic model before traversing bodies

Keep shared declarations and persistent state in Common, with matching implementations in the semantics module. The parser and model invoke operations declared in Common; they do not reach into semantic implementation helpers. The driver connects parsing and checking.

### One analysis belongs to the compilation

An analysis belongs to `Compilation`, not to one `SourceFile`. Function declarations can eventually span multiple files, and a compilation needs one global namespace. Attaching an analysis to each source would duplicate standard declarations and make cross-file references awkward.

A compilation owns at most one `SemanticAnalysis`. The analysis owns all semantic scopes. Counted expression facts are held directly by syntax nodes and checking locals; they are not registered in an analysis-owned fact collection. The current command-line interface reads one file, but that does not change the correct owner of the model.

A lexical scope has a weak parent relationship and a collection of weak lexical children. These edges describe lookup, not recursive ownership. The analysis owns even a scope whose construction or checking has not finished. This makes cleanup possible without requiring a completed lexical tree.

A scope strongly owns its declaration symbols. A function symbol additionally owns its function scope; that scope also remains registered with the analysis. Preserve both relationships and their reverse links. Multiple real owners are permitted: destruction must remove each membership, not pretend the graph is a tree.

Each supported function-body or conditional-arm block gets a distinct scope below the function scope. Sibling blocks may use the same local name. A nested block may not shadow a name visible through its parent chain.

### Symbols identify declarations

A symbol records its name, declaration role, type, mutability, owning scope, and optional syntax declaration. Start with the roles Function, Parameter, Local, and Type. A function symbol's type is its result type; a local or parameter symbol's type is its value type. An unfinished type is not a dynamic type.

A user symbol has a maintained `refs` link to its counted syntax declaration, retaining that node once and providing its reverse declared-symbol link. Standard declarations have no source node. Do not invent source positions for them.

Function signatures have one authoritative representation: the function's ordered parameter symbols in its function scope, plus the function symbol's result type. Parameter count and indexed parameter access traverse those symbols. Do not copy the types into a second signature array that can drift out of sync.

Acquire diagnostic spellings only in error branches. `Sym.get_name()` returns an independent byte copy; successful name reads and calls need the identity, not a copied spelling. Source-to-Sym conversion still has its own cost, distinct from index lookup.

Lookup searches the current scope’s owning `HashIndex` by permanent `Sym`, then lexical parents, never siblings. The symbol reuses the cached spelling hash and compares `Sym` identities; scope lookup does not repeatedly hash or compare source bytes. Adding a symbol refuses an already-visible name before changing either membership. This enforces no-shadowing through the actual scope structure. Collection order matters too: register all top-level names before introducing parameters or locals, so later top-level declarations cannot evade a no-shadowing check performed earlier.

### Facts identify checked expressions

A `SemanticFact` records a checked permanent type, expression category, and an optional exact integer constant. It is a counted value class: syntax holds the accepted fact directly, and checking locals can hold unpublished results. There is no fact registry, syntax backlink, or counted symbol hidden inside the fact. Publish a complete result after successful checking rather than mutating one shared fact into different branch states.

Name resolution is a separate maintained relationship. An `IdentifierBinding` joins the identifier occurrence and its ordinary symbol, and both prerequisites strongly own it. The identifier reaches its resolution through this binding; the symbol can enumerate uses. A call resolves through its callee identifier and stores its result type on the call fact. A bare function name is not a value of its result type. The binding constructor explicitly borrows its counted syntax parent (`const ref SyntaxNode`); it must not release a last by-value parent holder at constructor exit.

Construct the canonical type table once in the driver and reach it through the compilation. Both table and type identities are create-only. The factory searches the complete key before constructing a type: allocating a duplicate permanent candidate and then discovering a match would leak that candidate permanently. Hash equality is not key equality. Scalar kind is the complete Chapter 4 key; `string` and `[u8]` return the same identity. Permanent storage grows with distinct encountered types and is not reclaimed when analysis ends. Later composite and nominal keys need their own complete-key and referent-lifetime design; permanence does not make an ordinary referenced declaration immortal.

An exact integer constant is value-like: a present flag, sign, and unsigned magnitude represent all supported integer boundaries without overflowing a signed host intermediate. Missing means unknown, not zero. Such values need no holder backlinks.

### Invalidate and destroy deliberately

Source or syntax mutation can invalidate resolutions across the compilation. Retire analysis before removing or changing referenced input structure. Adding a source clears analysis after its successful attachment. Validate relationship changes first: refusing an invalid insertion must not destroy an otherwise valid analysis. Adding semantic annotations is not a syntax mutation and must not invalidate the analysis being built.

Constructors establish memberships through the maintained relationship methods. Validate duplicate names before constructing a symbol. The scope index owns symbols; the ordered parameter list only supplies call order. Both directions of each relationship are generated and maintained, including removal from every surviving parent during destruction.

Destroying analysis destroys its scopes and symbols. Symbol destruction destroys identifier bindings and clears their links on surviving syntax nodes. Declaration memberships release their counted syntax references. Function scopes may have both analysis and function owners; generated cleanup removes both memberships without a second manual destruction pass. Never inspect a saved handle after a cascade could have destroyed it.

Counted facts contain no ordinary analysis or symbol handles, so their storage can safely survive analysis teardown. Nevertheless, a previous fact is not evidence that changed syntax has been rechecked: clear accepted annotations when starting a new run or invalidating syntax. Type identities survive independently for the process lifetime. Generated cleanup owns relationship detachment and counted releases; do not duplicate it in finalizers or invent a retirement graph.

## Resolve declarations before checking uses

Start each check by retiring the previous analysis and constructing a fresh analysis and global scope. Register supported standard types and the ordinary function declarations:

```text
print(text: string) -> unit
println(text: string) -> unit
assert(condition: bool) -> unit
```

All three have real parameter symbols and function scopes. Call checking must not contain a special branch for those spellings. The language makes public standard exports automatically visible in the global namespace; this increment implements the supported declarations, not the entire standard library. Printing eventually writes bytes, with `println` adding LF. This chapter establishes signatures only, not output execution or I/O-failure behavior.

These string-only signatures are the output primitives, not the whole long-term convenience interface. Callers should not have to manually convert and concatenate every value. The planned everyday interface is string interpolation, for example `println(f"Count: {count}, total: {total}")`. Formatting produces a string independently of output, so that same text can be sent to a file, diagnostic, or test; plain printing never interprets formatting directives in its input. Interpolation is not supported by this chapter’s semantic increment. A later increment must establish formatting rules for numbers and user-defined values before implementing it. Direct generic printing such as `println(count)` remains a possible convenience, not a requirement here. For this chapter, passing a non-string argument still correctly fails type checking.

`assert` is an ordinary standard function, not new statement grammar. Require exactly one `bool` argument and a unit result through the same call checker. Both `assert(true)` and `assert(false)` are semantically valid: the false case is a runtime assertion failure, not a constant-expression rejection. No implicit integer-to-bool conversion or optional message is provided. The next chapter implements its execution. Optimization preserves safe-mode assertions. Under the accepted Chapter 27 unsafe policy, the assertion and evaluation of its condition are omitted entirely; typing and lifetime checking still apply.

Use three passes over user functions:

1. Collect every top-level function name, refusing duplicates and unsupported declaration forms.
2. Construct every function scope and parameter list, and resolve its result annotation. An omitted result is unit. Refuse unsupported generic or other signature constructs.
3. Check every function body against its completed signature.

A call to a later function now works without a special forward-reference mechanism. Parameters are immutable and begin initialized. Locals are different: introduce them in statement order, not in the collection pass.

Executable checking requires exactly one nongeneric top-level `main`, with no parameters and unit result. Duplicate-name checking prevents multiple declarations. Library checking performs the same semantic work without requiring an entry point. Neither mode executes a function.

## Type values, not their convenient current contents

For an unsigned integer of width `w`, the range is zero through `2^w - 1`. For a signed integer it is `-2^(w-1)` through `2^(w-1) - 1`. Define range membership using exact integers.

Implicit conversion permits identity, whole-range integer widening, and `f32` to `f64`. Integer widening is a range-inclusion question, not a signedness shortcut: `u32` fits `i64`; `i32` does not fit `u32`. Do not inspect the current value of an already-typed variable to permit narrowing.

For arithmetic, select an existing operand type that contains the other operand's entire range. If neither can contain the other, reject; do not invent a third type. The destination does not alter an already-typed operation's width.

### Give unsuffixed literals their context

The lexer recognized the spelling but deliberately did not convert it to a machine integer. Accumulate decimal digits into an exact magnitude, skipping already-validated underscores. Then choose the type and check its range.

An explicit suffix fixes the literal type. Otherwise, use an expected integer type when available, or default to `i32`. For a directly negated integer token, apply the sign before checking range: `-128i8` is valid even though positive `128i8` is not. General unary negation is outside this increment.

For a binary operation, an already-typed neighboring operand supplies literal context first. When neither operand supplies a type, use the surrounding return, binding, assignment, or parameter expectation. Propagate that context through groups and literal-only arithmetic. Without any such context, use `i32`.

```lyric
func increment(x: u8) -> u8 {
    return x + 1
}

func seven() -> u8 {
    return 1 + 2 * 3
}
```

The first calculation uses the neighbor's `u8` type. The second obtains `u8` from the return contract. By contrast, a wider return type does not rescue `127i8 + 1i8`: the operation itself overflows `i8`.

Implement a read-only type-hint walk over suffixes, resolved names, direct-call result types, groups, and supported arithmetic shapes. An unsuffixed literal alone supplies no hint. Combining typed hints uses the same operand-type selection rule. This walk neither evaluates operands nor creates semantic facts. Actual expression checking still visits left before right and creates each fact once. Discovering the right operand's declared type is not permission to evaluate it early.

Do not implement those walks with unbounded recursion. Precedence climbing builds a long left-associated chain with shallow parser recursion, but its tree still has a deep left spine. Repeatedly scanning each left subtree for hints also makes a chain quadratic. The parser's recursion guard cannot protect this later pass.

For each expression entry, use the syntax tree's maintained parent, ordered
child, and sibling links for bounded iterative postorder. Remember the entry
root as the boundary; do not ascend into the enclosing expression. A small
phase value distinguishes first arrival from completion. Do not replace a
recursive stack with an array of ordinary node handles: that would make an
informal graph whose entries do not detach when their targets are destroyed.

Keep discovery fields directly on syntax nodes as explicitly labeled temporary extensions: a computed flag, optional permanent type hint, expected type, and traversal phase as needed by the algorithm. A completed absent hint differs from an unvisited node. These fields are discovery state, not accepted `SemanticFact`s. Combine completed child hints on postorder completion; names, suffixes, and direct-call result types supply leaves. Call arguments are checked against their own parameter expectations. Each discovery node is visited a bounded number of times. The cleanup walk uses the same phase invariant: a zero-phase subtree was not entered by this invocation, or has already been cleared by a nested argument invocation. Skip its descendants rather than repeatedly scanning nested calls. Capture the checking result, clear scratch, and only then return success or propagate failure.

Actual checking traverses the same bounded tree in source order. Supply each arithmetic child's expectation from its sibling's hint, falling back to the incoming expectation; complete the left child before the right. Groups pass expectations inward. On completion, read child facts and construct the parent fact once. Direct signed literals remain one check so their positive magnitude is not separately rejected. Parser-bounded nested calls may invoke checking on their argument subtrees without recursively traversing an unbounded arithmetic spine.

Name the six traversal states: clear, hint-left pending, hint-right pending, ready, value-left pending, and value-right pending. A pending state resumes after that child; ready separates completed discovery from evaluation. Initialize temporary fields clear, define their valid interval, and restore them on success and error. Nested expression checks must not reset an outer traversal's active fields; use the entered subtree as the boundary. A cleanup traversal of existing syntax relationships is sufficient unless measurement or a concrete algorithm need justifies a nonowning visited-cleanup relationship. Do not allocate per-node work objects, retained entries, or a delayed-destruction graph merely to hold fields on nodes already in hand. Permanent hinted types need no cleanup relationship; counted accepted facts remain separate from this scratch state.

The retained `long-context` and `long-neighbor` cases each contain 4,000 terms. They require silent success, not a timing threshold; existing negative arithmetic cases still require each intermediate overflow to be diagnosed.

After checking the operands of `+`, `-`, or `*`, determine the operation type. If both facts have exact integer constants, calculate the result exactly and reject it if outside that type's range. Check at every operation: a later subtraction or wider destination cannot conceal an overflowing intermediate. Do not propagate a local's initializer constant as though it changed the local's declared range. Dynamic arithmetic is typed here; runtime overflow enforcement belongs to later executable lowering.

## Bindings, assignments, and reads are different events

A binding contains a name pattern, optional type annotation, and optional initializer. This increment supports only simple names. Resolve the annotation and check the initializer before registering the new local. That prevents accidental forward or self-reference. Infer an omitted type from the initializer; a declaration without an initializer needs its annotation under the syntax contract.

Maintain two temporary-extension booleans directly on each local or parameter symbol while checking a function:

- **Definitely assigned:** initialized on every path that reaches this point. Reading requires this flag.
- **Possibly assigned:** initialized on at least one reaching path. Assigning immutable storage requires this flag to be false.

An initialized binding sets both; an uninitialized binding clears both. Successful assignment sets both. Parameters start with both true and are immutable. Thus an uninitialized `let` may receive its value once, whereas a `var` may be reassigned.

An assignment target is not a read. Resolve its symbol, check mutability and the right-hand expression against its declared type, then record a target fact and mark assignment. This permits first initialization without allowing `x = x` to read an uninitialized value. Only simple-name `=` assignment is supported here.

For nested branches, each symbol carries a stack of small value-only frames: incoming definite/possible and then-arm definite/possible. These are plain booleans, not symbol handles, copied sets, membership objects, or local maps. At branch entry enumerate visible Local symbols through the existing scope relationships and push their incoming state. Stop before the global scope: scanning unrelated function/type declarations adds work without contributing assignment state. Parameters are immutable and assigned on entry in this chapter, so they need no branch frames. Select by stable symbol kind, never by current assignment flags; every stage must visit the same locals even when an arm changes those flags. After the then arm save its outgoing values, restore incoming values before checking else, and merge according to continuation. Pop the frame on every exit, including errors. Nested branches use separate frames; a single unversioned `Assigned` flag would still be incorrect.

Only symbols visible at branch entry participate in that branch's merge. Arm-local symbols belong to the arm's lexical scope and do not escape. Walking visible scopes costs work proportional to their local symbols at each branch; this is not a claim of constant-time joins or measured speed parity with the C# set-copying implementation. No second identity registry is needed for symbols already reachable from their scopes.

## Join only paths that reach the next statement

Have block checking return a boolean meaning **control can continue past this block**. This is more useful than remembering that some return appeared somewhere.

For a return, check its expression against the function result type, or use unit when absent, then mark the path noncontinuing. A nonunit function is valid only when its complete body cannot continue to the end. Merely ending a nonunit body with an expression is not an explicit return.

For statement-position `if`:

1. Check that the condition is boolean.
2. Save the incoming definite and possible values on visible symbols.
3. Check the then-block in its own lexical scope and save its outgoing values and continuation result.
4. Restore the same incoming state before checking the alternative. An absent else is an unchanged continuing path. An else-if recursively uses the same procedure.
5. If both paths continue, intersect definite assignment and union possible assignment.
6. If exactly one continues, use only its state. If neither continues, there is no outgoing execution path.

Do not prune alternatives just because the condition is a literal. This increment checks both branches conservatively.

```lyric
func show(flag: bool) {
    let text: string
    if flag {
        return
    } else {
        text = "ready"
    }
    println(text)
}
```

Every path reaching the call initialized `text`; the returning path does not weaken that conclusion. Conversely, assigning an uninitialized `let` in only one continuing arm does not permit a read afterward, and it prevents a second assignment afterward: that assignment could occur twice on one path. This is why intersection alone is insufficient; possible assignment needs union.

On block exit, retain the block-owned symbols for later passes. Their assignment flags do not participate in an enclosing branch join because those symbols were not visible at branch entry. Identifier bindings retain navigation, not symbol lifetime; facts contain no symbol handles. Outer symbols retain their outgoing flags for the join.

Semicolon discard markers are structural and can be skipped, including after return. Other following statements currently receive the unsupported diagnostic rather than being silently left unchecked. Standalone block statements and value-producing `if` remain explicitly unsupported; do not treat a statement conditional's unit fact as an implementation of branch-result typing.

## Diagnostics and the command-line boundary

Add `--check FILE` and `--check-library FILE` to the real driver. Both read, validate, lex, and parse before semantic checking. On success, exit zero with empty stdout and stderr. Do not print a success banner from the compiler. On semantic failure, retire incomplete analysis, preserve the diagnostic as a value, and return it to the driver. The driver's ordinary cleanup destroys the compilation.

Use the existing filename-safe diagnostic format, zero-based byte offsets, one-based scalar columns, and CRLF handling. Syntax nodes retain source-byte anchors. A structural node may have no anchor: search its descendants in source order for one, falling back to the source beginning when none exists. A bare return has no value child to locate; the missing-return-value diagnostic deliberately uses its function declaration rather than inventing a span.

The [Chapter 4 grader contract](../graders/ch04/README.md) publishes exact diagnostics and comparison rules. Codes LYC301–LYC312 distinguish unknown names, duplicate names, call arity, incompatible types, entry-point errors, unsupported constructs, unassigned reads, repeated immutable assignment, missing returns, literal range, constant overflow, and incompatible arithmetic. The public fixtures specify exact messages and anchors. Equivalent JSON filename escaping is allowed; arbitrary diagnostic text or an unrelated failure is not.

Keep all earlier inspection modes and their contracts. Source inspection may still accept text that fails parsing, and syntax inspection may still accept a program that fails checking. Those are intentional pipeline boundaries, not inconsistent answers.

## Exercises and completion

Start from your accepted Chapter 3 implementation. This is reference-assisted construction: you may consult the supplied C# reference to understand algorithms and challenge your design, but implement the candidate in idiomatic Lyric with its actual ownership and relationship rules. Private construction notes are not inputs. You may read all public chapters, language contracts, graders, and fixtures. Keep graders read-only; your own diagnostic tests do not replace them.

1. Declare and implement the semantic graph and complete relationship operations. Exercise refusal without partial attachment, analysis invalidation, and cleanup from both owning directions through surviving objects. Review declarations and destruction as well as behavior.
2. Add range-based type operations and one byte-array identity. Implement ordinary builtin signatures, top-level collection, signature construction, entry checks, and direct-call resolution.
3. Add source-ordered locals, assignment facts, initialized-read checking, and typed returns. Add contextual integer literals and checked constant `+`, `-`, and `*` without changing evaluation order.
4. Add block scopes and statement conditionals using continuing-path joins. Reject unsupported nodes explicitly. Preserve semantic facts for later compilation and retire them before source mutation.
5. Connect both checking modes, then run the cumulative suite below at native `-O0` and `-O2`. Every required case must pass; a timeout, crash, or arbitrary nonzero exit is not the expected rejection.

Use Python 3.10+ and the native candidate’s documented build command. Build
both `-O0` and `-O2` configurations and run this complete group against each
resulting executable from the repository root:

```sh
CANDIDATE=/absolute/path/to/candidate-executable
for grader in ch01/grade.py ch02/tokens.py ch02/unicode.py ch03/recognition.py ch03/trees.py ch03/boundaries.py; do
    python3 "edition-2/graders/$grader" -- "$CANDIDATE" || exit "$?"
done
python3 edition-2/graders/ch04/check.py --chapter=4 "$CANDIDATE"
```

For supplied frozen inputs, replace `edition-2/graders` with their absolute
grader directory. Unlike the earlier graders, Chapter 4 takes the compiler
command directly, without a `--` separator. Each semantic case has a 15-second
limit. Require `82/82 semantic cases passed` and exit zero. Keep `--chapter=4`:
later selections intentionally revise milestone-only unsupported-feature cases.
The public grader inventory classifies those transitions; do not weaken an
expectation merely because a later reference compiler implements more features.

The retained earlier checks require 82 source cases, 58 token cases, 99,826 NFC
vectors, XID classification across all 1,112,064 scalars, seven malformed Unicode
requests, 74 exact syntax trees, 165 recognition cases, and seven parser boundary
cases in each configuration. Historical C# `make test`, Debug/Release, and SDK
recipes are not candidate build instructions.

Also run the separate required [Chapter 3 PEG comparison](chapter-03.md#exercises-and-completion)
against the current native candidate lexer, using the explicit command array,
Node 22+, and the supplied offline Peggy dependency. Require exit zero, all 185
grammar rules, adapter negative controls, and all 165 authored expectations.
No download, credentials, or installation is needed. Previous Chapter 3 success
does not substitute for checking the current implementation. This recognizer
shares the lexer and independently checks syntax; it is not a semantic oracle.

Passing source graders does not prove every ownership invariant or every possible program. Your structural self-review and focused lifecycle tests matter too. The human walkthrough below is a separate acceptance activity, not an automated result you can claim on the human's behalf.

## Take it for a Spin

After the Chapter 4 candidate passes, use its native executable to try semantic
checking directly. These commands do not emit or run compiled Lyric programs,
use credentials, or access the network. Set `compiler` to an absolute path to
your built candidate (the placeholder below must be replaced).

```sh
compiler=/absolute/path/to/your/candidate-O0
work=$(mktemp -d)
printf '%s\n' 'func value() -> u8 { return 1 + 2 * 3 }' 'func main() {}' > "$work/good.ly"
printf '%s\n' 'func value() -> string {}' 'func main() {}' > "$work/missing-return.ly"
printf '%s\n' 'func main() { let message: string; println(message) }' > "$work/unassigned.ly"
"$compiler" --check "$work/good.ly"
"$compiler" --check "$work/missing-return.ly"
"$compiler" --check "$work/unassigned.ly"
rm -r "$work"
```

The first command should exit zero with no output. The next two intentionally
exit one: expect `LYC309` for the missing return and `LYC307` for the unassigned
local, with source coordinates. Run the lines individually so those expected
failures do not prevent cleanup in a shell configured to stop on errors. The
examples come from the existing public cases; this native walkthrough awaits
execution with the Chapter 4 candidate and human use is separate from grading.
