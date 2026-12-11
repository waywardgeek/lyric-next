# Chapter 5 — Run the Program

## Introduction

By the time an LLM can autonomously build an optimizing frontend competitive with the engineering we get from Clang, I expect it will no longer need me in the loop. At that point, all bets are off. It may replace this compiler, this specification, or the language itself with something better that we cannot predict. I am not designing a speculative backend migration for that world. For as long as the human—me—is required, C is our backend.

The world believes very strongly in many things that are false. I only know what some of them are. One is the idea that a serious new programming language should target LLVM IR rather than C, and that doing so is automatically the performance-conscious choice.

That advice leaves out an enormous amount of work.

LLVM is not a magic box that turns any correct intermediate representation into the best possible machine code. The shape of the input matters. So do the facts the frontend communicates about that input. Clang has spent years learning how to express C and C++ in a form the LLVM optimizer understands. If we bypass Clang and generate LLVM IR ourselves, producing equally useful input becomes our problem.

You do not have to take my word for that. LLVM's own frontend performance guide says that “surprisingly small changes in the source IR can have a large effect on the generated code.” It also says that “the further your IR gets from what Clang might emit, the less likely it is to be effectively optimized.” Its advice includes writing a small C program and looking at what Clang generates.

At that point I have a question: why not just emit the C?

Not to sound too much like Claude Opus, but I learned this the hard way. My earlier language, [Rune](https://github.com/google/rune), followed the standard advice and targeted LLVM IR. Rune had structure-of-arrays storage, efficient object creation and destruction, and no garbage collector. Those were supposed to be performance advantages. Yet it did not win the benchmarks I ran. My diagnosis was that the LLVM IR I was generating was letting the design down. A good memory layout does not rescue optimizer input that fails to expose its advantages.

I also regretted not having a useful intermediate representation of my own when I wrote that generator. Too much work was happening at the point where I was trying to spell the backend output. That is a separate lesson, and we will use it too.

The problem is not that direct LLVM IR makes fast code impossible. Clearly it does not. The problem is that choosing LLVM IR does not give a new compiler the engineering already embodied in Clang's frontend. I do not want to spend this project rebuilding that work merely to reach the starting line.

For Lyric, we will write C.

This is not a temporary shortcut until we get around to a “real” backend. C is the backend for the useful life of this human-guided project. We deliberately accommodate its constraints, express our semantics correctly, and let an established compiler do the work it already knows how to do.

We also choose an actual compiler, not an imaginary lowest common denominator. Our initial tested toolchain is Apple Clang on ARM64. Its checked-arithmetic builtins give us a direct way to request an integer result and an overflow flag without first performing undefined signed arithmetic. GCC has comparable builtins; this is not a claim that Clang uniquely provides them or that we have measured it beating GCC. In fact, the local command named `gcc` was Apple Clang too. A different executable name is not a different compiler experiment.

Choosing C does not mean outsourcing the whole optimizer. Clang does not automatically know that a retain followed by a release represents an unnecessary temporary owner, or that an array copy can safely become a move. Those are Lyric facts. We will give them an explicit IR and optimize them before emitting C. The division of labor is deliberate: Lyric handles its ownership, value semantics, and layouts; Clang handles the established C compilation pipeline.

First, though, we need a program that runs. This chapter emits C directly from checked source. Later, Chapter 9 moves the execution and ownership decisions into our IR while preserving the behavior we establish here. We keep the working backend and its tests; we replace the scaffolding that no longer serves us.

I want Lyric to win on real programs. Generating C is not an apology for that ambition. It is part of the plan.

## TL;DR

Turn the checked Chapter 4 subset into a real executable. Add `--emit-c FILE`, which checks an executable and writes one self-contained C11 translation unit. Compile that output with a C compiler and run it. The Lyric compiler does not launch another compiler itself.

Use resolved semantic facts, not a second round of name lookup. Emit explicit temporaries in Lyric's left-to-right evaluation order. Represent the supported byte strings with length-bearing immutable storage. Generate checked integer arithmetic that rejects overflow **before** C performs an invalid operation. Report runtime failures with a source location and the active Lyric function trace.

This chapter adds execution, not class semantics or a broader expression language. The supported source language remains Chapter 4's functions, calls, parameters, locals, assignments, statement conditionals, returns, unit, booleans, byte strings, and integer literals and `+`, `-`, `*`. Preserve the already-checked floating-point signature/value paths too; floating literals and arithmetic remain unsupported. Unsupported semantics still reject. Passing syntax inspection is not permission to emit unchecked code.

## From meaning to behavior

The preceding chapter can establish that a call resolves, its arguments fit, and every read has an initialized value. It cannot print hello world. Now those facts become instructions that another compiler can execute.

C is our intended long-term performance backend, not a temporary convenience on the way to emitting LLVM IR. Our ambition is for Lyric in structure-of-arrays (SoA) mode to be the fastest language for most real projects. The compiler should make efficient layouts available to ordinary application code, rather than require programmers to handcraft specialized representations. C programmers can write SoA themselves, but that does not make it the normal way applications are built. Representative applications are the important test: winning a small benchmark with expert-tuned code is not the same as making everyday programs fast. Later chapters build the class layouts; this chapter establishes execution, not those performance results.

Direct LLVM IR bypasses Clang's C frontend; producing equally effective optimizer input then becomes our responsibility. Our choice uses the established compilation pipeline without claiming that C must outperform every direct-IR frontend. Loop unrolling, for example, is an LLVM optimization pass, not a transformation available only in Clang's frontend. This chapter does not benchmark alternative backend routes; the opening's Rune account explains the author's motivation.

C is still not Lyric's semantic authority. Its expression order, integer promotions, signed-overflow behavior, and string conventions differ from ours. A mechanical source-to-source translation would therefore be wrong even when the resulting C compiles.

Keep the boundary inspectable:

1. Read, validate, lex, parse, and check the entire Lyric executable.
2. Generate the C translation unit in a temporary text buffer.
3. Publish that buffer to stdout only after emission succeeds.
4. Compile and execute it through separate commands.

A source or semantic rejection keeps its existing diagnostic and emits no C. A supported semantic construct without a lowering reports located `LYC401: Unsupported C emission construct: KIND.` and also emits nothing. Buffering prevents a failed emitter from leaving plausible-looking partial output. It does not promise atomic recovery from an operating-system failure while writing the final buffer.

## Extend the shared vocabulary, not the ownership graph

Declare the compilation's emission operation in Common and implement it in an Emission module. The module depends on Common declarations, not the semantic checker's private helpers. It requires a successful, live executable analysis. The driver performs that prerequisite; emission does not silently recheck or repair the program.

The existing graph already supplies everything persistent:

- A syntax declaration points to its declared function or local symbol.
- An expression fact gives its checked type and optional exact integer constant.
- An identifier occurrence reaches its resolved symbol through its maintained binding; facts hold canonical types and value-only constants, not symbol handles.
- A function symbol reaches its parameters in declaration order through its ordered parameter relationship. Its parameter scope owns those same symbols through the name index.
- Traverse compilation-owned sources and pass the current source while walking its tree. Nodes retain byte coordinates, not a source owner, avoiding a source/root retaining cycle.

Keep one generated C name or ordinal as value metadata on its authoritative semantic symbol, with an explicit unassigned state. Reset this metadata through the existing analysis scopes and symbols at the start of each emission pass, including a retry after failed emission. Assign it once before first use with a pass-local counter, then reuse it. Repeated references to one symbol receive one generated name; distinct symbols receive distinct names even when their source names match in independent scopes. Store the name or the ordinal, not two independently authoritative representations. No separate name dictionary, emission-session graph, second signature table, or copied backend type model is needed. Names such as `ly_s0` also avoid C keywords and Unicode-identifier differences. Their exact spelling is not a public output contract.

Add an explicit builtin identity to the symbol vocabulary: none, print, println, or assert. The semantic pass sets it when constructing the standard declarations. The emitter dispatches on the resolved symbol's identity, not the text of a call. This preserves ordinary name resolution and keeps implementation behavior attached to its authoritative declaration.

The compilation owns `EmissionConstant` objects through a `HashIndex` keyed by permanent `Sym`. Intern the exact decoded bytes, look up before construction, and allocate one constant object only on a miss. The object's ordinal names its generated C array, not a lookup registry. Equal bytes, including embedded zeros, reuse one constant. Compilation destruction reclaims the constant objects; `Sym` identities remain permanent by design. A custom hash/equality policy could later generalize this pool to other constant arrays, but Chapter 5 does not implement that extension.

String syntax retains source coordinates rather than a token handle. Binary-search the source's ordered token collection for the exact text offset and verify that it has a decoded payload. Pass the existing decoded payload to the constant factory; do not decode escapes again or duplicate payloads on syntax nodes. Emit each unique constant's bytes once. A literal use obtains its length from `sizeof` the generated backing array minus the C terminator, without copying the `Sym` spelling again.

Generated names, scalar traversal state, and the expression-result stack contain value data, not saved syntax or symbol handles. Preparation replaces the constant pool and resets symbol ordinals before assigning new names. Emission does not destroy syntax or semantic objects or change accepted facts. Existing maintained relationships supply navigation, and the driver keeps the compilation and its analysis alive until output is complete.

The driver owns the output state. Emission fills it by reference and returns `Result<unit>`; expression emission returns `Result<u64>` naming the resulting temporary. Unsupported lowering records `LYC401` through the existing analysis diagnostic. Only a successful complete pass publishes the buffered C, so failures cannot leave partial output on stdout.

## Assemble a translation unit

Emit runtime includes and types, runtime helpers, user-function prototypes, user-function bodies, then a C `main` wrapper. Prototypes permit forward calls without changing source declaration order. Derive parameter order and types from the checked function scope, and derive the result type from the function symbol. The executable checker has already established the unique nongeneric, no-argument, unit-result Lyric `main`.

Map integers to C's exact-width `int8_t` through `int64_t` and unsigned counterparts, and booleans to `bool`. The target must provide the exact-width types. Map `f32` to C `float` and `f64` to C `double` on the verified target. These types already occur in checked function signatures, parameters, returns, and widening paths, even though floating literals and arithmetic are not supported. Emit such functions even when main does not call them; for example, `func identity(x: f32) -> f32 { return x }` still needs its signature and body. Unit needs a small real value representation, such as a struct containing one unused byte. Using C `void` everywhere would lose the distinction between no arguments and an ordinary unit argument, and would break unit-valued bindings and calls. A zero-parameter function uses C's `(void)` parameter list; a parameter of Lyric type unit uses the unit struct.

A checked integer constant must be printed without overflowing the host formatter or producing an invalid C token. Use its exact checked semantic value without narrowing through a host integer type. Arbitrary-precision storage is one choice, not a requirement or a prohibition. Positive magnitudes can use `UINT64_C`; negative values can negate a representable `INT64_C` magnitude. Spell the signed 64-bit minimum as negative maximum minus one, because its positive magnitude does not fit signed 64-bit C. The destination is the checked exact-width type; literal spelling does not choose the Lyric type anew.

Choose each arithmetic helper from the binary expression fact, not its receiving destination or an individual child type. The helper's typed parameters convert operands to that operation type. Bindings, assignments, function arguments, and returns use their declared destination types. Ordinary C conversions preserve the accepted integer values because the checker permits only whole-range widening, not value-dependent narrowing. A wider destination never rescues overflow in a narrower operation.

Generate the wrapper to invoke the resolved Lyric entry function and return zero on normal completion. It is orchestration, not ordinary call lookup. No subprocess launcher, package loader, or alternate compilation pipeline is needed.

## Byte strings are not C strings

The supported language can bind, return, pass, and print strings but cannot mutate their byte arrays yet. Emit each literal as static constant unsigned-byte storage and represent its value with a pointer and a length. Static storage remains valid when a function returns a literal value.

Write bytes using the fixed-width C literal encoding described below. C supplies a final zero even for an empty literal; that extra byte is not part of the Lyric length. Do not use `strlen`, `%s`, or a terminating zero to decide output length. `"A\0B\xFF"` must preserve all four bytes; neither embedded NUL nor invalid standalone UTF-8 is a truncation condition.

This shared immutable storage implements the currently observable operations. Chapter 7 introduces fresh owned arrays for ordinary byte-string literal evaluation, initialized from static C bytes. Ordinary exact-type aggregate bindings and parameters borrow storage; explicit `copy` creates independent array storage. Chapter 23 separately introduces permanent read-only backing for named static constants.

For diagnostic paths and function names, JSON-quote the logical text so control characters are displayed safely, then encode those UTF-8 bytes as readable C literals. On the supported ASCII-compatible C target, preserve printable ASCII except quote, backslash, and question mark. Encode quote and backslash with their ordinary C escapes; encode question mark and all other non-printable or non-ASCII bytes with exactly three octal digits. C consumes at most three octal digits, so following digits cannot extend an escape; escaping question marks prevents C11 trigraph conversion. This preserves the same bytes as split hex literals without lookahead or fragment splitting. Use the same byte spelling for program literals in explicit `uint8_t` arrays, so ordinary text remains recognizable as `"Hello, World!"`. A C initializer’s trailing zero is not part of the Lyric length; embedded zeros remain part of it. Literal program data and JSON-quoted diagnostic display strings have different contracts; repeated source filenames at diagnostic sites are not duplicate program literals.

## Evaluation order must be emitted

C does not guarantee our left-to-right argument evaluation. An observed compiler order is not a portable contract; even the machine calling convention does not determine when argument expressions execute.

Instead of emitting a direct nested C call, emit separate statements:

```c
ly_bytes first_value = first();
ly_bytes second_value = second();
ly_unit result = consume(first_value, second_value);
```

Their observable effects are sequenced before the final call, regardless of how C passes the resulting values. Apply the same rule to binary operands and nested expressions, not just top-level call arguments. Read a variable into a temporary at its evaluation point, before evaluating its later sibling.

Walk expressions in iterative postorder through their existing parent, child, and sibling relationships, stopping at the expression root rather than walking into its containing statement. Use scalar phase or child-position state to distinguish entering a node from returning after a child. Descend into the first evaluated child, then each following evaluated sibling, and complete the parent only after those children. A call's callee is a resolved symbol, not a value expression in this subset, so visit its arguments only. This bounded navigation avoids both deep emitter recursion and a work stack of destructible node handles.

Keep a separate result stack containing generated C temporary names or ordinals only. Completing a leaf emits its typed temporary and pushes its value name. Completing a parent consumes its children's result segment in source order, emits its own typed temporary, and replaces that segment with the result name. A binary operation consumes left then right; a call consumes its argument results in declaration order, not reverse stack-pop order. A group forwards its child's value. Obtain checked types through semantic facts and resolved symbols through identifier bindings or declaration backlinks, not a node-to-value lookup map. Each completed subtree leaves one result, so enclosing expressions can preserve earlier operand results while later children are evaluated. Use ordinary value storage for this stack; it does not need a new object relationship.

An exact integer constant fact may be emitted directly without visiting its arithmetic children. That is valid because the current checker assigns these constants only to effect-free expressions, not calls or a local's remembered value. Preserve that precondition when extending constant folding.

## Statements keep control flow visible

A binding first emits its initializer, then declares the generated local initialized from that temporary. An uninitialized declaration emits storage without a fabricated default; the checker already prevents invalid reads. Assignment emits the right-hand expression before storing to the resolved target. An expression statement evaluates and explicitly discards its result.

For a conditional, emit the condition's temporaries at the point where the condition executes, followed by C `if` and the corresponding body. Emit alternative statements inside the `else`. In particular, an else-if condition must be inside that alternative, not hoisted ahead of the original condition. Otherwise an untaken branch could print or fail.

Statement blocks can use recursive structure within the existing bounded parser depth; expression depth needs its own iterative traversal. These are distinct limits. Source discard-result markers are structural, not runtime operations.

Return values must be fully evaluated before returning. This matters for both side effects and the function trace described below: a failing return expression must still see the current function as active.

## Check arithmetic before doing arithmetic

The semantic checker rejects constant overflow. Runtime operands need guards too. Never perform a potentially overflowing signed C operation and then inspect the result: C's undefined behavior has already occurred, and optimization may remove the proposed check.

Generate type-specific helpers for addition, subtraction, and multiplication for all eight integer types. Let `MIN` and `MAX` be that type's bounds and `a`, `b` its operands. Refuse these conditions before the operation:

- Unsigned addition: `a > MAX - b`.
- Unsigned subtraction: `a < b`.
- Unsigned multiplication: `b != 0 && a > MAX / b`.
- Signed addition: positive `b` with `a > MAX - b`, or negative `b` with `a < MIN - b`.
- Signed subtraction: positive `b` with `a < MIN + b`, or negative `b` with `a > MAX + b`.

For signed multiplication, split by signs. With both positive, reject `a > MAX / b`. With positive `a` and negative `b`, reject `b < MIN / a`. With negative `a` and positive `b`, reject `a < MIN / b`. With both negative, reject `a < MAX / b`. A zero operand needs no multiplication-overflow rejection. Short-circuit conditions must prevent division by zero; these selected divisions also avoid signed `MIN / -1`.

Cast bounds to the operand type. A positive bound spelled with `UINT64_C` must not accidentally turn a signed comparison or division into unsigned arithmetic. C promotions of smaller integer types are safe here because each guarded result fits the original Lyric type; nevertheless, the guard must enforce that original type's bounds, not merely C `int` bounds.

Only after the guard succeeds compute and return the operation. A wider caller result or receiving local does not widen this operation. The helper receives the source file, line, and column of the operator for failure reporting.

## Fatal errors and the active call trace

Give each generated function an automatic activation record containing its display name and parent activation. A single-threaded runtime pointer identifies the current record. Link the record on entry, and restore its parent on every normal explicit return and implicit unit fallthrough. Nested conditional returns use the same function record; blocks do not manufacture activations.

Evaluate the return expression before unlinking. A later failure must not traverse a record belonging to a function that already returned. These are runtime stack relationships, not compiler semantic objects or an excuse for a permanent call-history list. The stack chain needs no heap allocation, and this chapter makes no concurrency claim.

Overflow reports `LYR001`, its source operator location, and the active function names from innermost to outermost, then exits 1. Fatal failure does not promise language cleanup or unwinding. The public grader contract gives the exact diagnostic format. Do not dump locals or raw control characters.

Printing uses length-based `fwrite`, optionally writes LF, and checks `fflush` so buffered failure cannot become successful program completion. Failure reports located `LYR002: output failure` at the print call with the same active trace, then exits 1. Diagnostic delivery is best-effort if stderr is also unavailable.

The verified target for this increment is macOS ARM64 with Apple Clang. Exact byte output on hosts with translating text streams, notably Windows CRT defaults, is not established: those targets need explicit binary-stream handling and their own verification. A C11 translation unit alone does not establish identical host I/O behavior.

There is an operating-system boundary too: on POSIX, a broken output pipe can deliver `SIGPIPE` before stdio reports failure. At executable startup, ignore that signal where it is defined, checking setup failure. This lets the checked write path deliver the diagnostic. Do not install such process-wide policy as a hidden library initialization effect. Our retained test closes the reader before starting the program; the original runtime terminated by signal 13 with no diagnostic, while the corrected runtime reported the intended failure. Checking stream return values alone was insufficient.

## Assertions make executable expectations explicit

Implement the Chapter 4 standard declaration `assert(condition: bool) -> unit`. This is a regular call resolved through its builtin symbol identity, not a parser keyword or a name-based backend shortcut. In safe mode, evaluate the condition exactly once using the ordinary left-to-right expression temporaries. Pass that saved boolean and the assertion call's source location to a runtime helper.

On true, the helper returns the ordinary unit value without output. On false, report `LYR010: assertion failed` at the call site, print the active Lyric call trace in the same format as overflow, then exit 1. Constant false is still a runtime failure. Diagnostic delivery is best-effort; fatal failure does not unwind or promise cleanup. There is no custom-message parameter in this increment.

Do not use C's `assert` macro: `NDEBUG` can erase it. Lyric assertions remain active in optimized safe builds. In unsafe mode, omit the assertion and its condition evaluation, including condition side effects. Still type-check the condition: unsafe changes runtime checking, not semantic validity. This is the established Chapter 27 rule, taught here at its first emission point. Output-failure checks remain in both modes.

For example, `assert(true); print("ok")` must succeed. `assert(false); print("unreachable")` must fail without printing the later text. A helper that prints once and returns true lets a grader establish exactly-once evaluation. Later chapters can express richer expectations directly, such as `assert(capacity(a) == 0u64)`. Graders must still check exit status, streams, and the intended diagnostic: a crash is not an assertion failure.

## Exercises and completion

Start from your Chapter 4 compiler. You may consult the supplied C# reference for requirements and algorithms; reference-assisted construction does not require reproducing its storage or lifetime mechanics. Implement the compiler in Lyric, extending Common declarations and the responsible modules following the existing architecture. C# partial-file packaging is historical, not a target-language requirement. Implement the emission boundary, builtin identity, read-only literal access, C runtime, expression sequencing, statement lowering, checked arithmetic, and trace lifetime described above. Preserve every earlier inspection mode and diagnostic contract.

Read the [Chapter 5 grader contract](../graders/ch05/README.md) and its public `run.py`. Its 80 named cases are retained; there are no chapter-only checks. The 78 executable cases compile and run emitted C at both `-O0` and `-O2`, comparing exact status and output bytes. The two rejection cases instead require the existing semantic diagnostic and no C output; they never invoke the C compiler. The graders do not require particular C formatting or generated identifiers. Source rejection must emit no C. Crashes, signals, timeouts, and unrelated nonzero exits do not count as intended runtime failure.

Run from the repository root with Python 3, a C11 compiler supporting exact-width integer types, and the existing offline Node/Peggy setup. Supply an absolute candidate executable path. Repeat this block for candidate builds at `-O0` and `-O2`; no package installation is performed:

```sh
CANDIDATE=/absolute/path/to/candidate-executable
python3 edition-2/graders/ch01/check_comparisons.py || exit 1
for grader in ch01/grade.py ch02/tokens.py ch02/unicode.py \
              ch03/recognition.py ch03/trees.py ch03/boundaries.py; do
  python3 "edition-2/graders/$grader" -- "$CANDIDATE" || exit 1
done
python3 edition-2/graders/ch04/check.py --chapter=5 "$CANDIDATE" || exit 1
python3 edition-2/graders/ch05/run.py "$CANDIDATE" || exit 1
```

The six earlier compiler runners use `--`; the semantic and emission runners accept the compiler command directly, without that separator. The Chapter 5 runner compiles emitted programs at both `-O0` and `-O2` independently of the candidate build configuration. `CC` defaults to `cc` and may include required flags. Retain the independent PEG comparison using [Chapter 3's explicit candidate lexer command](chapter-03.md#exercises); never substitute the reference compiler. These migrated instructions are not a reported Chapter 5 candidate pass.

Completion requires every applicable retained check, clean builds, and adherence to the model and architecture—not just the newest execution cases. The tests cover real generated behavior but are not exhaustive arithmetic proof. Review the sign-dependent guards and both sides of each activation link/unlink yourself. On a toolchain supporting it, the supplementary sanitizer command is:

```sh
CC='clang -fsanitize=undefined -fno-sanitize-recover=undefined' \
  python3 edition-2/graders/ch05/run.py "$CANDIDATE"
```

That is additional evidence, not a hidden requirement for every C toolchain. It must not replace ordinary configurations or be described as universal portability verification.

## Take it for a Spin

Use the candidate executable and a host C compiler (`cc`) already installed on your machine. No downloads, credentials, or installation are needed. This walkthrough creates disposable files and executes the generated programs. The former `make spin05` command builds the historical C# compiler; it is not the candidate launcher. The native commands below remain pending Chapter 5 candidate execution and human walkthrough acceptance.

Set `CANDIDATE` to an absolute path, then run this shell block:

```sh
CANDIDATE=/absolute/path/to/candidate-executable
(
  set -eu
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  cat > "$work/example.ly" <<'LYRIC'
func main() { println("Hello, Ken and Tom!") }
LYRIC
  "$CANDIDATE" --emit-c "$work/example.ly" > "$work/example.c"
  cc -std=c11 -O2 "$work/example.c" -o "$work/example"
  "$work/example"

  cat > "$work/example.ly" <<'LYRIC'
func first() -> string { print("A"); return "one" }
func second() -> string { print("B"); return "two" }
func consume(a: string, b: string) { print(a); println(b) }
func main() { consume(first(), second()) }
LYRIC
  "$CANDIDATE" --emit-c "$work/example.ly" > "$work/example.c"
  cc -std=c11 -O2 "$work/example.c" -o "$work/example"
  "$work/example"

  cat > "$work/example.ly" <<'LYRIC'
func calc(a: i8, b: i8) -> i8 { return a + b }
func main() { calc(127i8, 1i8) }
LYRIC
  "$CANDIDATE" --emit-c "$work/example.ly" > "$work/example.c"
  cc -std=c11 -O2 "$work/example.c" -o "$work/example"
  status=0
  "$work/example" || status=$?
  test "$status" -eq 1
)
```

The first program prints `Hello, Ken and Tom!`. The second prints `ABonetwo`: both argument effects happen left to right before the function consumes their values. The last program exits with status 1 and reports located `LYR001` integer overflow in i8 addition, followed by `calc` and `main` frames; it must not execute an overflowing signed C addition. Inspect that diagnostic, not merely the nonzero status. The subshell removes its temporary directory on exit. The public grader supplies the exact automated comparison; this walkthrough is practical use, not an additional acceptance gate.

The human walkthrough remains distinct from automated verification. This chapter does not authorize installation or publication.

## Sources for the opening

- LLVM, [Performance Tips for Frontend Authors](https://llvm.org/docs/Frontend/PerformanceTips.html), especially “IR Best Practices” and “Describing Language Specific Properties.” The quotations above come from that guide.
- LLVM, [Analysis and Transform Passes](https://llvm.org/docs/Passes.html#loop-unroll-unroll-loops), documenting loop unrolling as an LLVM pass.
- Clang, [Checked Arithmetic Builtins](https://clang.llvm.org/docs/LanguageExtensions.html#checked-arithmetic-builtins).
- [Rune](https://github.com/google/rune). The benchmark experience and diagnosis are the author's account, not a new controlled backend comparison performed for this chapter.
