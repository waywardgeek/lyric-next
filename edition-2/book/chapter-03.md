# Chapter 3 — Parse the Language

<!-- common-diagram:start -->

![Syntax ownership is not tree nesting.](figures/ch03-common.svg)

![Speculative membership and deferred cleanup. Text relationships and class descriptions follow.](figures/ch03-speculation.svg)

**New data structures.**

- **SyntaxNode:** One parsed construct. Its source owns its lifetime; ordered parent/child links describe syntax without owning neighboring nodes.
- **ParseAttempt:** A temporary source-owned object for one speculative parse. Nonowning created-node membership records what that attempt may reject; active and nesting links identify its enclosing attempt.
- **SyntaxFailure:** Value-like diagnostic information for a failed parse, not a requirement for language exceptions. A value-like checkpoint preserves cursor and recoverable diagnostic state; the attempt relationships preserve node membership.

[Text relationships and source fields](figures/ch03-relationships.md).

<!-- common-diagram:end -->

## Introduction

Parsing has a crazy history. Much of the foundational work happened in the 1960s. In 1975, Stephen C. Johnson at Bell Labs published *Yacc: Yet Another Compiler-Compiler*. Even then, apparently, we had enough compiler-compilers to need a joke about it.

Yacc's LALR(1) parsers became important tools. But being able to look at a shift/reduce or reduce/reduce conflict and quickly see how to fix the grammar remained a specialized skill. I happen to be good at it. I wrote many such parsers over my career. That does not mean I think everybody else should have to acquire the same expertise before designing a useful input language.

In my experience, most software engineers have never learned to use Yacc, a newer parser generator, or an abstract syntax tree library. These tools have powered important compilers without becoming everyday skills for the typical programmer. Using a JSON library is not the same thing as knowing how to construct a parser.

So we put everything in JSON, or some variation of it. I think avoiding the cost of designing and maintaining a parser is part of that story. Sometimes JSON is exactly right. Sometimes we are making people read a data interchange format because nobody wants to own a better syntax.

LLMs have learned from enormous amounts of source code. Ask one to write a parser without insisting on a particular tool, and in my experience you get recursive descent. When I built the first Lyric compiler with Claude Opus 4.6—the one that became self-hosting in nine days—I asked it to read the PEG parser from my earlier language, [Rune](https://github.com/google/rune), and build a PEG-based parser for Lyric.

It wrote recursive descent instead. Whatever.

That experience helped change how I think about the problem. I still want a precise grammar. I do not necessarily want a parser generator to write the production parser.

I am firmly in the PEG camp. Parsing Expression Grammars, formalized by Bryan Ford in 2004, read much more like instructions for recursive descent than a set of productions you must persuade an LR machine to accept without conflicts. Try this alternative first; if it fails, restore the position and try the next. That makes sense to regular programmers. The order is part of the language definition, not a hint the implementation can ignore.

PEGs have serious theory behind them too. My objection is not to computer science. It is to making every programmer wrestle with machinery that does not resemble the program they are trying to write. A PEG gives me a specification I can read, discuss, and turn into straightforward code.

AI changes the economics. A major reason to use a parser generator was to avoid the labor of writing and maintaining recursive descent. But if an LLM can write that code quickly, explain it, and update it when the grammar changes, why force it through a generator? Spend the effort on a clear specification and convincing checks instead.

In my opinion, the era of parser generators as the default way to build the production parser is ending. The grammar is not going away. The generator gets a different job: checking the implementation rather than being the implementation.

That is the approach here. Lyric has an authoritative PEG specification. We build readable recursive-descent code and use Peggy to generate a separate recognizer from the grammar. The model compares the rules with its code; executable tests compare acceptance and rejection against the recognizer and against explicit expected outcomes. Separate tree tests check that accepted programs have the right structure. Our recognizer shares the compiler's lexer, so it is an independent syntax check, not an independent check of tokenization.

Agreement on tested inputs is not a proof that two parsers accept exactly the same language. But it gives us something much better than asking an LLM whether its parser looks correct and accepting “yes.”

Keep the specification. Automate the checking. Let the model write the boring code.

## TL;DR

Turn Chapter 2's tokens into a syntax tree for the complete current grammar. Parse hello world, arithmetic, declarations, types, interfaces, relations, patterns, and control flow. Preserve the written structure; do not resolve names, check types or lifetimes, or execute the program yet.

The implementation is a hand-written recursive-descent parser guided by the canonical [PEG grammar](../../lyric-grammar.peg). Use precedence climbing for binary expressions and restorable cursor checkpoints for ordered alternatives. Peggy supplies a separate recognizer for comparison, not the implementation under test.

The tree is shared compiler vocabulary declared in Common. Its nodes are identity-bearing objects with complete backlinks, not value-like records. The source owns every node, including unfinished nodes; tree edges describe structure without creating another destruction cascade.

Read the [tree-shape contract](../graders/ch03/tree-shapes.md) and [grader contract](../graders/ch03/README.md) alongside this chapter. They specify the public output and child meanings. They are readable requirements, not an existing solution.

## 1. What parsing adds

The lexer recognizes `func`, a name, parentheses, braces, and a string. Parsing establishes their relationships:

```lyric
func main() {
    print("Hello, world!")
}
```

The significant tree is:

```text
file
  function
    name: main
    parameters
    block
      expression-statement
        call
          name: print
          string: "Hello, world!"
```

The call's first child is its callee; subsequent children are arguments. `print` is an ordinary name. This chapter neither supplies its library definition nor prints the greeting by executing Lyric. Likewise, a very large `u8` literal is syntactically an integer even when later type checking must reject its magnitude.

We initially considered a calculator-sized parser. A full syntax boundary is more useful here: later chapters can give already-represented constructs meaning, rather than repeatedly inventing the front end. Full syntax does not mean full compiler functionality, and parsing a proposed spelling does not settle unresolved semantic policy. Consult the specification's open decisions rather than treating an accepted tree as language-design approval.

## 2. Design the shared tree before the parser

### Authoritative storage and relationships

Retain `Compilation` and `SourceFile` from the earlier chapters. The source remains the authoritative home of its bytes. Add a source-owned collection of syntax nodes and a closed `SyntaxKind` enumeration.

Each `SyntaxNode` stores:

- Its kind.
- A source backlink.
- An optional spelling anchor: byte offset and length in that source.
- A syntactic-parent backlink.
- An ordered child collection.

A structural node has no spelling anchor. An operator, name, or literal node anchors the exact original spelling. This is not a copied spelling string or a token index used as a hidden reference. Tokens are temporary parsing inputs; the parser converts the chosen token's position to a source span when constructing the node. Literal anchors retain escapes and suffixes. They are not the lexer's decoded literal values.

There are two enduring syntax relationships. The source **strongly owns** every node and the node points back. Parent/child syntax edges are **weak structural relationships**, maintained at both ends. Here weak means that removing or destroying a tree parent does not destroy its child nodes; the source still owns them. It does not mean `WeakReference<T>`.

Why use a source-owned collection instead of recursively owned trees? A parser constructs unfinished subtrees and abandons speculative alternatives. One collection gives every node an owner immediately, even before it has a tree parent. It also makes cleanup iterative. Do not replace the source backlink with a service bag or a global lookup.

### Relationship operations

Declare the enum, persistent fields, constructors, traversal operations, and relationship-changing operations in Common. Put their implementations in a syntax/model module. Parser and later semantic modules depend on this shared vocabulary, not one another's private helpers.

Construction registers a node with its live source through the source's add operation. Adding a child checks both nodes are alive, belong to the same source, and that the child has no parent. Reject self-attachment and cycles by walking the prospective parent's ancestor chain. Validate before mutation; then update the child collection and backlink together. Child-edge removal checks the actual relationship and clears both ends. Source membership has a stricter lifetime contract: register during construction and remove only during destruction. A live node cannot be detached from its source or transferred to another source, even if it has no tree parent. Its byte anchors belong to its original source; moving membership would silently change their meaning.

Expose read-only child count and traversal, not a publicly mutable list. A nonowning doubly linked child relationship preserves sibling order directly, including middle-child removal; do not save a suffix array of handles to reconstruct that order. Give the source a nonowning one-to-one accepted-root relationship and a read-only accessor. Read that link and serialize only after parsing succeeds and phase cleanup finishes. Collection position is not node identity; an empty source still has a `file` root.

Destroying a node removes its parent edge, detaches its nonowning child edges, and removes its source membership through complete relationship operations. Use Lyric’s generated relationship cleanup; a user finalizer must not duplicate it. Validate operations on live nodes before mutation so refusal leaves the graph unchanged. A destroyed Lyric node is no longer available: do not inspect a destroyed flag, reinsert it, or destroy it again. Destroying the source clears its nodes before its tokens and bytes. Drain the surviving owning relationships by fetching each next live member afresh, never retaining a successor across destruction. Linked source ownership needs no source-index recovery or ordering workaround, and weak tree edges avoid recursive subtree destruction. Re-lexing also clears any previous syntax first.

Temporary local references do not need model backlinks. A future semantic object that **retains** a node reference does introduce a persistent relationship and must maintain its reverse end. The two existing backlinks do not exempt later modules from this rule.

### Closed kinds, explicit shapes

One node class with a closed enum is sufficient for this increment. It avoids a class hierarchy for every production, but it makes the shape contract essential. A `binary` node has an operator anchor and exactly two ordered children. A `slice` has a base and distinct lower/upper wrappers, each possibly empty. A function preserves its name, modifiers, type parameters, parameters, result, constraints, body, and visibility where present.

The [tree-shape inventory](../graders/ch03/tree-shapes.md) documents the baseline kinds. Its binding fixtures must be aligned with the accepted `relation` spelling at chapter entry. Preserve the implementation type, participant arguments, and supplied name in a relationship binding; do not reduce a binding to two type names. A declaration without a body differs from an empty body; wrappers preserve such distinctions.

## 3. Build a cursor, not another lexer

Run the real lexer first. On lexical failure return its diagnostic unchanged. Otherwise keep the parser cursor local to the parse operation: a token index, a flag for a pending second closing angle, and a recursive-call budget.

Provide small operations to inspect token kind/spelling, consume a complete token, require a spelling, require an identifier, and skip separators. Never advance past the end token. The token's byte offset, line, and scalar column provide syntax-error locations.

The one special cursor state is contextual `>>`. The lexer correctly emits a shift token. When closing a type argument list, consuming the first `>` leaves the cursor at that token with the second-half flag set. Consuming the second close clears the flag and advances. Ordinary operations must not consume that half as a whole token. Do not split `>=`. An error at the pending second half is located one byte and one scalar column after the original token start.

Thus `Box<Box<i32>>` works without changing lexer output, and `a >> b` remains a shift. The PEG recognizer uses immutable token views for the same purpose. Neither implementation destructively rewrites the token list.

## 4. Translate ordered choices deliberately

A PEG's alternatives are ordered. They are not a suggestion to accept whichever interpretation later passes type checking. Follow the canonical grammar and its [review notes](../../grammar-review.md).

Represent a speculative parse with a source-owned `ParseAttempt`, not a source node count or an array of saved handles. A value-like checkpoint stores the cursor index, second-half flag, and recoverable diagnostic. The source has a nonowning active-attempt link; outer/inner links form the active nesting chain. Each attempt has a nonowning `created` relationship to its new nodes. Initialize each node, register source ownership, then register membership in the active attempt. Ownership and speculative membership are different facts; omitting the latter would defeat rollback.

Finish every attempt explicitly. An inner success transfers its created memberships into the enclosing attempt, so an outer failure can still reject those nodes. Outermost success removes created memberships without destroying nodes. Rejection transfers created nodes to the source's nonowning pending-destruction relationship and restores the checkpoint. Keep a resource-limit diagnostic sticky; never turn exhaustion into another grammar alternative. Every finish restores the enclosing active attempt and removes the completed nesting link.

Neither commit nor rejection destroys nodes or attempts during recursive parsing. Keep completed attempts source-owned until phase cleanup too. This separation is necessary because a recursive call that may destroy a `SyntaxNode` invalidates saved handles of that class under Lyric's conservative lifetime rules, even when the intended victims are only newly created nodes.

The outer parser entry finishes its root attempt on both outcomes. On success it publishes the root through the source-root relationship before cleanup. After recursion returns and no attempt remains active, drain pending nodes, then completed attempts. Fetch each member afresh through the surviving source and destroy it; generated teardown removes every membership. Do not save a successor across destruction. Afterward, reacquire the accepted root through its maintained source link, not a pre-drain local handle. Serialize that accepted tree, never the entire source-owned collection.

Deferred cleanup retains rejected nodes until phase end, and nested commits transfer memberships proportional to the nodes they commit. These are real costs, not a measured speedup. The benefit is a direct relationship model without indices standing in for identity, stale snapshots, or weakened lifetime checking.

Apply this rule to optional and repeated sequences too, not just alternatives named “generic.” In a named type, optional type arguments must roll back as a whole: `x as T < y` is a comparison whose left operand is a cast, not a malformed required type application. Conversely, `x as T<U>` keeps the completed generic type. For repeated `"." Ident` segments, consume neither token unless both match. Thus `x as T.0` leaves `.0` for tuple-member parsing, while `x as pkg.T` retains the qualified type. The same distinction applies to the variant name in `x is T.0` versus `x is pkg.T`. A two-token lookahead suffices for this short repeated unit; nested optional type arguments use the full checkpoint.

Speculative helpers must not perform lasting edits to nodes that predate their checkpoint. In particular, parse a proposed generic suffix and its required lookahead before attaching the existing base expression to a new generic node. Commit that alternative before attaching the preexisting base. Rejection can then queue only its new nodes without reconstructing earlier tree edits; no token copies or general transaction framework are needed.

The generic suffix is tried before comparison parsing and must be followed by `(` or `.`. Consequently `a < b > (c)` is generic syntax, while `a < b >> c` falls back to comparison and shift syntax after the attempted suffix fails. Restore the half-token state as well as the index. A later unknown type name does not reopen that syntactic choice.

Other ordered boundaries include function types before named types, closures before grouped expressions, records before a bare name, and blocks before expression statements where the grammar says so. Contextual `gen` can remain a name when a generator-type prefix cannot complete. Do not turn every contextual word into a hard keyword.

## 5. Construct expressions with precedence climbing

Start an expression with prefix parsing. A prefix operator recursively parses another prefix operand. Otherwise parse a primary and extend it through the postfix loop. This makes `-f()` mean `-(f())`, not `(-f)()`. For binary operators, use the precedence table from the PEG. While the next operator has precedence at least the requested minimum, consume it and parse its right operand with minimum `precedence + 1`. Join the previous left subtree and new right subtree beneath a binary node.

The increased threshold makes equal-precedence operators associate left:

```text
9 - 3 - 1       means       (9 - 3) - 1
1 + 2 * 3      means       1 + (2 * 3)
```

Prefix parsing recurses for the operand, giving right-nested unary operators. Parentheses construct an explicit group node. Postfix parsing repeatedly extends a base with calls, generic applications, member access, indexing, slices, casts, variant tests, or postfix operators according to their grammar positions. Cast target boundaries come from the type grammar, not from name lookup.

Primary parsing handles literals, unit, tuples, arrays, dictionaries, records, closures, interpolation, `if`, and `match`. F-string text and interpolation expressions remain ordered separate children. Empty function arguments differ from a single unit argument. Named wrappers distinguish an absent slice bound from a missing child.

A token kind is not always the complete grammar classification. The lexer gives ordinary and triple-quoted raw strings the same string token kind. Expressions accept both, but import paths and literal patterns require the grammar's ordinary `StringLiteral`. Check the token's original source spelling in those narrower contexts; do not broaden them merely because the token kinds match.

Header expressions require care: a bare record or dictionary can consume the brace intended to begin the body. Pass the grammar's header restriction through expression parsing. Parentheses and call arguments restore full expression parsing where the grammar allows it. Do not globally ban records just to simplify an `if` condition.

## 6. Add types, patterns, statements, and declarations

Construct types independently of whether a type name exists. Support the canonical prefix, optional, array, group/tuple, union, function, qualified-name, and generic-application forms. Keep type arguments separate from parameter declarations. Role bindings are admitted only in the grammar's binding contexts; they preserve the written role.

Patterns have their own shapes: wildcard, literals, negative integer patterns, tuples, qualified names, and optional constructor arguments. An empty constructor-argument wrapper is different from no wrapper. Match arms preserve alternative patterns, an optional guard, and the body.

For blocks, parse a statement, then its separator run. Newlines alone do not discard a value. A semicolon anywhere in that run does: retain a `discard-result` marker anchored at its first semicolon, even when a newline came first. Leading separators do not manufacture a statement. Do not implement block parsing as an indiscriminate separator skip that loses this fact.

Statements include local bindings and their permitted cleanup `else`, assignments, expressions, returns, yields, blocks, loops, breaks, and continues. A return followed by a newline has no operand. Global bindings are a different production and must not inherit local-only cleanup syntax. The parser represents `break` without deciding whether a surrounding loop exists; that is later semantic work.

At file level dispatch imports, aliases, globals, functions, structs, classes, enums, interfaces, relations, and implementations according to the PEG. Preserve declaration-only functions, visibility and other modifiers, constraints, fields, variants, adapters, abstract relations, concrete relations, and both sides of field/method/relation bindings. Require separators where the grammar does. Require end of input after the selected root; accepting only a valid prefix is not a successful parse.

A bodyless relationship binding uses `relation ImplementationType(...) name`, not `impl`. The old endpoint-style `relation` declaration is no longer a supported form. This is the accepted keyword correction recorded in the crossover: preserve the binding tree and parse its participant arguments here; Chapters 12–13 supply callable-selection and ownership semantics. Do not add a body, adapter, or a second implementation mechanism.

Teach the accepted later syntax here rather than parse obsolete forms and replace them later. Use `match` for pattern selection; `if let` and `let-else` are rejected forms, as established by Chapter 15’s match-only revision. A class declaration permits `create_only` as an alternative to `value`, not a second combinable modifier. Preserve that modifier in the declaration; Chapter 33 supplies its semantic policy.

A backtick expression is a `Symbol` node with one String child created through the existing source-owned node factory from the same token. That child carries the lexer’s decoded byte-array argument. Backticks are raw: backslash followed by `n` stays those two bytes, without quoted-string escape decoding. Chapter 33 resolves the symbol operation and implements interning; recognizing this tree does not implement those semantics.

At chapter entry, migrate the existing grammar/tree fixtures for these already accepted syntax revisions. Preserve their original recognition and shape purposes; this relocation adds no separate acceptance suite.

## 7. Fail cleanly and print deep trees safely

Use located `LYC201` syntax diagnostics in Chapter 1's format. A failed parse clears the unfinished node collection and emits no tree. Do not write success output as each subtree becomes available.

Bound active recursive parsing calls. The reference uses a budget of 128 guarded calls and reports `LYC203: Parser nesting limit exceeded.` Resource exhaustion is not evidence that the language forbids the input. Guard recursive type, expression, prefix, pattern, conditional, and block paths; a guard on parentheses alone leaves other overflow paths open.

A long left-associated expression creates a deep tree without equally deep parser recursion. Serialize iteratively through the maintained child, sibling, and parent links: open a node, descend to its first child, then close and ascend until a next sibling is available or the root is finished. No destruction occurs during serialization, and no array of node-reference frames is needed. Do not use recursive serialization or destruction after making the parser iterative enough to accept that tree. If the chosen JSON writer has an independent nesting limit, configure it to accommodate these accepted trees too. The original C# implementation needed an explicit `JsonWriterOptions.MaxDepth`; that API is not a Lyric dependency. The 4,000-term boundary check verifies the complete serialized tree, not just successful parsing. Parser recursion guards, iterative traversal, and serializer configuration address separate limits; none promises unlimited inputs.

## 8. Inspect and verify real components

Add two driver modes:

- `--inspect-syntax FILE`: parse a complete file and emit a `file` tree.
- `--inspect-expression FILE`: parse one complete expression and emit an `expression` root.

Success is exit zero, empty stderr, and one JSON tree. Every node has `kind`, `text`, and ordered `children`. Text is exact anchored source spelling or null. Errors have nonzero status, empty stdout, and the prescribed diagnostic; crashes and timeouts are not expected rejections. Preserve all earlier inspection modes.

Testing has three independent concerns. Authored accepted/rejected fixtures check recognition. Exact expected trees check associations and retained information. Direct lifecycle checks inspect ownership/refusal/cleanup; output tests alone cannot prove those relationships. Peggy recognizes the same source cases through the existing lexer, so it is independent syntax evidence, not an independent lexer or a semantic checker.

During development, 66 exact trees, 143 recognition cases, and seven boundary cases passed in both configurations alongside all retained earlier checks. A disposable right-associative mutant failed the associativity test. A mutant dropping semicolon markers failed two tests. Supplementary direct model probes passed 22 lifecycle checks and 11 source-membership checks. Code review exposed optional/repeated-sequence rollback errors and a source-transfer hole; the construction rules above and regression cases incorporate their corrections. These are bounded observations, not a proof of every production combination.

One fixture taught a useful lesson: `f<A><B>()` was incorrectly expected to pass, but the first generic suffix lacks its required following `(` or `.`. The corrected suite rejects that spelling and accepts `f<A>()<B>()`. Resolve disagreements against the grammar, not by voting between parsers.

## Exercises and completion

Starting with your accepted Chapter 2 implementation:

1. Declare and implement the shared syntax model, complete relationship operations, root/traversal access, and iterative cleanup. Document the identity/value distinction and the weak tree edges.
2. Implement the full current PEG syntax using the algorithms above and the exact public shape inventory. Preserve source anchors, contextual closing angles, ordered alternatives, separators, and all role information.
3. Add both inspection modes and the diagnostic/resource behavior. Review failure paths as carefully as successful trees.
4. Run all retained Chapter 1–3 graders with the candidate built at native `-O0` and `-O2`, replacing the historical C# Debug/Release configurations. No Chapter 3 tests are chapter-only. The [grader contract](../graders/ch03/README.md) supplies comparison rules, timeouts, and stable identifiers. You may read the supplied C# reference under the reference-assisted execution agreement; record useful assistance without mechanically porting its storage or cleanup. Do not change valid fixture expectations or substitute the reference executable for the candidate.

From the repository root, set `CANDIDATE` to the absolute native executable for the configuration being checked. Python 3 is required. Repeat this complete group for both builds:

```sh
CANDIDATE=/absolute/path/to/candidate-executable
for grader in ch01/grade.py ch02/tokens.py ch02/unicode.py ch03/recognition.py ch03/trees.py ch03/boundaries.py; do
    python3 "edition-2/graders/$grader" -- "$CANDIDATE" || exit "$?"
done
```

The separate required PEG syntax comparison uses Node 22 or newer and the supplied pinned Peggy dependency. Checking does not install dependencies or require network access. `LYRIC_CANDIDATE_ROOT` identifies the directory containing `lyric-grammar.peg`; `LYRIC_LEXER_COMMAND` is a JSON command array, executed without a shell. From the repository root:

```sh
export NODE_PATH="$PWD/tools/peg/node_modules"
export LYRIC_CANDIDATE_ROOT="$PWD"
export LYRIC_LEXER_COMMAND="$(python3 -c 'import json,sys; print(json.dumps([sys.argv[1]]))' "$CANDIDATE")"
node edition-2/tools/peg/test.mjs edition-2/graders/ch03/cases.json
```

For supplied chapter-input snapshots, use their corresponding grader, grammar, adapter, and dependency paths. No reference lexer is selected implicitly. Keep the explicit chapter corpus argument: the smaller development default is not the required 164-case comparison. The current workload checks 185 grammar rules, adapter negative controls, and all 164 authored expectations. Validate that workload, not merely `node --version` or a zero exit. Ask the orchestrator about unavailable supplied dependencies rather than installing packages or changing host configuration.

Passing means satisfying authored expectations, not merely making the PEG and handwritten parsers agree. Resource-limit cases intentionally are not PEG language-rejection fixtures. Historical `make test`, .NET, and `make release` commands describe the C# implementation, not this candidate's build.

Completion requires those checks, architecture/lifecycle review, and the practical walkthrough below. Human acceptance remains distinct from automated results. Do not begin type checking or code generation to make this syntax chapter appear more complete.

## Take it for a Spin

Set `CANDIDATE` to the absolute path of your built native compiler. These
commands inspect syntax only; they do not execute the Lyric program or require
Peggy, network access, credentials, or paid services.

```sh
CANDIDATE=/absolute/path/to/candidate/compiler
work=$(mktemp -d)
printf '%s\n' 'func main() { print("Hello, world!"); }' > "$work/hello.ly"
printf '%s\n' '1 + 2 * 3' > "$work/arithmetic.ly"
printf '%s\n' '1 +' > "$work/incomplete.ly"
"$CANDIDATE" --inspect-syntax "$work/hello.ly"
"$CANDIDATE" --inspect-expression "$work/arithmetic.ly"
"$CANDIDATE" --inspect-expression "$work/incomplete.ly"
# The preceding command is expected to reject the incomplete expression.
rm -rf "$work"
```

Look for `main`, the ordinary `print` call, and its string argument in the first
tree. In the arithmetic tree, multiplication must be beneath addition. The final
example must report a located error and return nonzero, not print a partial tree.
Use `--inspect-syntax your-file.ly` to explore a complete source file. These
inspection interfaces passed the automated chapter checks; human walkthrough
acceptance remains separate. The original C# `make spin03` recipe is historical,
not a required native-candidate build command.


## Sources for the opening

- Stephen C. Johnson, *Yacc: Yet Another Compiler-Compiler*, Bell Laboratories Computing Science Technical Report 32 (1975); [report text](https://www.cs.utexas.edu/~novak/yaccpaper.htm).
- Bryan Ford, [*Parsing Expression Grammars: A Recognition-Based Syntactic Foundation*](https://bford.info/pub/lang/peg/), POPL 2004.
- [Rune](https://github.com/google/rune), the author's earlier language. The first-Lyric development account and assessment of everyday parsing expertise are the author's experience; the prediction about parser generators is his opinion.
