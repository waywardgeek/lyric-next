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


## Chapter 1 reference-assisted Lyric pilot

The first executable Edition 2 pilot built the source reader with one coder and
the supplied C# reference. Common holds shared declarations; directory modules
import them. Compilation owns SourceFile through a maintained LinkedList, whose
teardown is generated. Scanner references are transient borrows. The thin C
adapter handles OS arguments, files and output; decoding, Unicode validation,
positions, diagnostics and JSON remain in Lyric.

The sheet incorrectly said foreign declarations require `trusted`. The supported
spelling is module-scope `extern "C" func` and `ffi func` on calling functions;
`trusted { ... }` is not that syntax. The sheet now makes this explicit. Invented
module directives, a nonexistent formatting API and wrong struct initialization
were separate candidate mistakes, not bootstrap defects. The corrected
Common/spoke ownership probe emitted C, linked and ran without compiler changes.

A separate minimal probe exposed a bootstrap lowering abort, unresolved at the pilot boundary (the subsequent authorized correction is below):

```lyric
extern "C" func pilot_status(code: i32) -> i32
ffi func main() {
    if true {
        pilot_status(1)
    }
}
```

The compiler threw `InvalidOperationException: Checked IR widening is invalid`
with reported exit 134. Binding `let ignored = pilot_status(1)` emitted C
successfully, and the candidate uses that spelling. This is a bounded workaround,
not a language requirement, a general diagnosis, or a bootstrap fix. Both probes
and the original failure remain in the pilot evidence.

Final receipts report 82/82 behavioral cases and a passing comparison self-check;
earlier 0/82 and 75/82 attempts remain recorded. Root inspection confirmed the
final successful receipts and matching hashes for 142 original frozen input files
and 11 candidate receipt entries. The omitted shared grader README was supplied
as a separately recorded addition; grader code and expectations were unchanged.
Commands, failures and identities are recorded locally under
`/Users/bill/projects/lyric-selfhost-pilot/candidate/` in `README.md`, `logs/`,
`candidate-hashes.json`, and the pilot input manifests. These local receipts are
not published portable artifacts.

This establishes one native configuration, not the historical two-C#-configuration
recipe, a full compiler regression, blind reconstruction, or human acceptance.
The two-configuration recipe needs a deliberate Lyric migration decision. Chapter
1 also had stale no-reference and C# implementation instructions; these now match
the approved reference-assisted Lyric scope. The coder stopped at Chapter 1. No
Chapter 2 execution, bootstrap modification or post-pass rerun follows from this
result. Feedback is input to our method review, not another acceptance gate.


## Discarded expression results and floating native ABI

After the pilot, Bill authorized fixing the lowering abort and implementing the
already approved floating-point FFI extension. The passing pilot candidate and its
frozen inputs were not changed or rerun.

### Statement results: evaluate, discard, clean up

The checker assigns unit to a statement-valued `if`, but lowering passed its last
expression directly to the region's `Yield`. `End` then tried to widen an `i32`
result to unit and threw an internal exception. This was not an intended source
rejection or an FFI restriction: an ordinary value-returning call has the same
statement-result problem.

`FunctionLowering.Statement` now evaluates the expression normally and supplies a
unit node when the required region result is unit. The discarded expression remains
registered for region cleanup. It is not transferred into the unit result. This
ordering preserves call side effects and releases discarded owned results instead
of leaking them. Value-producing regions continue to yield their checked value.
The construction lesson is placed beside structured regions in Edition 2 Chapter 9.

The retained `graders/ch09/discarded_result.py` exercises ordinary discarded calls
and exact side-effect output. Its branch-final calls deliberately have no semicolon:
the first fixture used semicolons and passed the old compiler, so it did not detect
the defect. The corrected fixture reproduces the old widening abort and passes the
new compiler at O0/O2. This sensitivity check preserves the syntax that reaches the
failing path, rather than treating any nearby successful example as regression proof. The later native regression also observes a discarded
counted result finalizing exactly once before the following statement. The original
native-call reproducer is retained in the pilot evidence; binding an unused result
was a temporary workaround, not a new language rule.

### Floating-point native signatures

The C emitter already represented `f32` as `float` and `f64` as `double`. Missing
admission rules prevented using those representations in the native ABI. The shared
`SemanticTypes.IsNativePlainData` walk now admits floats as leaves alongside
integers, preserving recursive finite-record validation. The explicit scalar
`ptr<T>` admission also accepts both floating widths. No new type registry,
conversion wrapper, integer packing scheme, or variadic promotion is introduced.

The extension covers fixed-arity parameters/results, recursively plain-data fields,
and typed pointees. Existing trust, alignment, lifetime, read-only access, and
borrowed-buffer leases remain in force. Variadics, callbacks and `long double`
remain excluded. Edition 2 Chapter 20 retains its narrower introductory milestone;
Chapter 21 constructs the extension. The specification and shared cheat sheet now
state the implemented rule rather than advertising it as pending.

The public `graders/ch21/foreign_float.py` uses a real C adapter and generated header.
It checks both widths, mixed integer/float arguments, nested record results, signed
zero, minimum subnormal round trips, typed pointer reads/writes, discarded-call side
effects and counted-result cleanup. Native `-O0` and `-O2` use no fast-math. C size
and precision assertions make the local binary32/binary64 assumption explicit.
These are local ABI checks, not proof for every target or general leak freedom.

Verification completed with an offline Release build: zero warnings and errors.
Both new retained graders pass at O0 and O2. Against the preserved pre-upgrade
bootstrap, the corrected discard grader detects `Checked IR widening is invalid`,
and the floating grader detects the expected `LYC306` admission refusal. These
old-build failures establish defect sensitivity, not failures of the corrected build.

The bounded regression run passed 250/250 Chapter 6 execution cases, 92/92 ownership
IR cases, 33/33 IR C-emission cases, 45/45 float execution cases, 16/16 unsafe-float
checks, and 4/4 target checks, plus struct-access and const-reference graders. A
subsequent rebuild changed only foreign-signature diagnostic wording; both new
graders and six directly affected native suites passed against that final build:
foreign admission, integer pointers, integer access, borrowed buffers, foreign
structs, and struct pointers. The earlier control-flow/ownership/float receipts are
reused evidence for unchanged implementations, not fresh runs of that final rebuild.

The final floating fixture observes signed-zero bits in C, avoiding a prerequisite
on Chapter 23's Lyric bit intrinsics. Floating pointer loads/stores use native-owned
storage; the existing borrowed-buffer suite separately verifies its lease rules.
These checks do not establish a new typed conversion API, universal ABI portability,
or general memory safety. Root and Edition 2 grader copies agree and their exercise
references are updated. No whole-suite campaign, installation, pilot candidate rerun,
Chapter 2 execution, or Edition 2 reconstruction occurred. Human walkthrough
acceptance remains separate. The final DLL SHA-256 is
`3182de19c98437b46b3dc6e35078d0a189ed49cdafeb9f86b0c1a2891c5f59b0`. Early harness
failures are not compiler failures: the first native command used an unsupported
output option; the first adapter run omitted header generation and imposed a new
warnings-as-errors requirement on generated runtime C. The corrected harness emits
the header, checks the handwritten adapter with strict warnings, and compiles the
runtime normally. A boolean-pointee refusal still produces LYC306; its old
integer-only message expectation was migrated to the expanded diagnostic wording.
A mistakenly named nonexistent C-string script was a runner setup error, not a
failed behavioral case. Original failed receipts remain preserved.

Chapter 2 entry caught a leftover summary sentence in the cheat sheet calling floating FFI planned after its detailed ABI section had been updated. The canonical summary was corrected; the builder received the clarification without changing its frozen input snapshot. This was a documentation consistency correction, not an additional compiler change or test result.


## Chapter 2 execution exposed incomplete struct-valued class fields

The reference-assisted Edition 2 coder represented a token span as a value-like
`Span` containing two `Position` structs and stored it directly in `Token`.
The frozen bootstrap rejected `Token.span: Span` with LYC306 at the type name,
before constructor initialization could matter. Bill authorized a bounded
bootstrap repair, construction-teaching correction, and continuation with the
same candidate; the orchestrator did not edit the candidate.

Ordinary and relationship-contributed class-field declarations called the type
reader without enabling struct names. Struct-member declarations already enabled
them. Both class paths now resolve canonical struct types while retaining the
existing persistent-storage validation. A struct must not hide an unmanaged
ordinary-object reference, and field admission does not waive initialization.

Admission alone exposed two downstream assumptions. Nested aggregate selection
received an unresolved class place rather than a fixed address; lowering now
resolves that place with the existing AddressOf operation before selecting a
struct field or tuple component. Class destruction also chose only array release
or scalar counted unref. It now selects the existing recursive DropStruct or
DropTuple operation for aggregate fields, preserving user-finalizer and relationship
cleanup ordering. This is reuse of the established aggregate ownership operations,
not another cleanup system or a flattened representation of spans.

The new public `graders/ch10/class_struct_fields.py` checks independent copied
nested spans, array payload independence and counted-member destruction, rejection
of unmanaged objects hidden in structs, and preservation of definite initialization
for contributed struct fields. The execution cases use native O0 and O2 and exact
output; negative cases require the intended diagnostic rather than any failure.
The original bootstrap rejected the positive cases with LYC306. The admission-only
attempt reached IR validation failures for SelectStruct and Unref, demonstrating
why parsing/type admission was insufficient. Initial contributed-field fixtures
incorrectly expected helper-based initialization, public contributed fields, or
implicit default initialization; these invalid expectations were corrected, not
implemented as new language features. The retained contribution case is explicitly
an initialization refusal, not evidence of successful contributed-field execution.

The focused final run passed two execution cases at both optimization levels and
two refusals. The Release build had zero warnings and errors. All seven affected
stages passed: the new class-field check, structs, struct values, borrowed structs,
tuples, aggregate participants, and the corrected relationship suite (21 execution
cases and 32 refusals). The first six passes are reused unchanged-input evidence;
the relationship suite was rerun after the diagnostic-contract migration below.
The DLL hash remained unchanged throughout. This is bounded regression evidence,
not full-suite, cross-layout, reconstruction, or human acceptance.
Local receipts, including failed attempts, are retained under the external pilot's
`bootstrap-repairs/class-struct-fields/` directory.

Edition 2 Chapter 2 now explains value-like span storage and corrects another
C#-shaped suggestion: absent literal bytes are not a nullable Lyric array.
An explicit presence tag plus owned bytes distinguishes absence from a present
empty value while preserving the existing JSON null-versus-empty-array contract.
Chapter 10 teaches canonical field admission, class-place address resolution, and
recursive aggregate field cleanup at their construction points. These corrections
do not add an optional-type feature or new Chapter 2 behavioral requirements.

The existing relationship suite initially passed all 21 execution cases but rejected
our new result for its old `persistent-struct-field-unsupported` fixture. That
fixture nests an ordinary unmanaged `Node?` through a struct and tuple. With
struct fields admitted, the correct rejection is the existing persistent-storage
diagnostic `LYC304`, not the former name-resolution refusal `LYC306`. We renamed
the case `persistent-ordinary-nested-struct` and updated that diagnostic in both
public grader copies; the program must still be rejected. The original failing
receipt is preserved, and the affected suite is rerun without rebuilding the DLL.


## Chapter 3 rollback needs relationships, not saved array positions

The Edition 2 parser held a left-hand syntax node across recursive parsing of a
right-hand expression. Its count-based speculative rollback could destroy newly
created syntax nodes. Lyric's class-wide destruction effects consequently rejected
the saved handle with LYC330. In an isolated copy, removing only rollback's
destruction loop allowed C emission; the original candidate remained unchanged.
That isolated the destructive effect, not a compiler defect or a valid cleanup fix.

Cadence initially proposed retaining source-collection positions and reacquiring
nodes afterward. Bill redirected the design toward real relationships, warning
that arrays of object references should trigger a model review. Collection positions
would encode an invariant indirectly and preserve the wrong mental model. Bill
suggested speculative linked membership, deferred destruction, and a maintained
one-to-one link through a surviving owner when a node must be reacquired. The coder
and Cadence selected speculative membership plus a phase-end destruction queue;
per-recursive-local survival slots would have been more invasive.

The source remains the sole strong owner of syntax nodes and temporary
`ParseAttempt` objects. An active-attempt link and outer/inner links represent
nesting. Each attempt has nonowning created-node membership. Inner commit transfers
that membership outward, preserving the enclosing attempt's right to reject inner
successes. Rejection transfers memberships to a source pending-destruction relation
and restores cursor/diagnostic state, without destroying anything during recursion.
Completed attempts also remain alive until phase cleanup. Speculative alternatives
must delay attachment of preexisting nodes until commitment; this is not a general
undo system for arbitrary tree mutation.

The outer entry finishes its root attempt on both outcomes. It publishes the root
through a maintained nonowning source-root link on success, drains pending nodes
then completed attempts through fresh live-owner lookups, and reacquires the root
afterward. No saved successor or pre-drain node handle is reused. Generated teardown
removes memberships at both ends. Doubly linked syntax children preserve order on
removal and replace the former temporary suffix array of handles. Source ownership
is linked too; no source-index identity, counting, unsafe escape, or lifetime-check
weakening is introduced. Deferred reclamation retains rejected nodes longer, and
nested commit transfers have a cost proportional to their membership counts; no
measured speedup is claimed.

The isolated relationship probe emitted, compiled natively, and ran successfully.
It exercised inner acceptance followed by outer rejection, ordered middle-child
removal, fresh root lookup after draining, and failure cleanup. Probe syntax errors
and mutation-inside-assert mistakes were corrected before that result: unsafe mode
can erase assertions and their evaluation, so mutations must occur separately.
The integrated relationship layer then compiled without changing the bootstrap.
The coder later found and corrected a constructor omission: source ownership had
been registered but active created-node membership had not. Both registrations are
necessary. All eight identified speculative success paths needed explicit commit;
count-based rollback had previously made success look like doing nothing.

Edition 2 Chapter 3 now teaches this model at its class guide, ownership section,
ordered-choice algorithm, and serialization boundary. Its two diagrams and
relationship companion distinguish strong ownership from temporary weak links,
with each relationship drawn once. Serialization traverses maintained parent and
sibling links iteratively instead of storing an array of node-reference frames.
The original 397-file Chapter 3 input generation remains unchanged; this is recorded
assistance and canonical teaching correction, not an unassisted reconstruction claim.

Final verification: the separate Chapter 3 campaign passed at native O0 and O2:
82 source cases, 58 token cases, 99,826 NFC vectors, 1,112,064 Unicode scalar
classifications and seven malformed requests, 164 syntax recognition cases,
72 tree cases, and seven parser boundaries. The independent PEG check passed
185 rules, its adapter negative controls, and 164 fixtures using the candidate
lexer. The two builds and thirteen checks have recorded exit zero and empty stderr.
Cadence independently verified the saved summaries, 23 candidate source hashes,
build-script hash, both executable hashes, bootstrap hash, and all 397 frozen
input hashes without rerunning the passing candidate. Earlier partial baselines
and failed attempts remain preserved. This is relationship-design-assisted
construction, not blind reconstruction or general lifetime-safety proof.
Human walkthrough acceptance, promotion, and publication remain separate and
unclaimed.

## Edition 2 Chapter 4: let ownership express semantic invalidation

The coder identified that Chapter 4 required dependent facts to disappear when their symbol or type disappeared, while the teaching described weak dependencies. Generated weak detachment prevents dangling memberships but does not delete an invalid fact. Cadence initially proposed an explicit retirement operation to preserve those weak arrows. Bill corrected the model instead: if an object cannot make sense without another, the prerequisite generally should own the dependent. Reference direction is not ownership direction.

Canonical types now explicitly own their typed symbols and facts; symbols own facts that require them. Existing analysis/scope ownership remains. Multiple owning parents express multiple lifetime prerequisites, and generated destruction removes the dependent from all surviving owners. The fact never owns its shared prerequisite. This removes the proposed caller-maintained retirement checklist rather than adding another cleanup mechanism. Optional temporary hints and syntax links remain nonowning.

The lesson is absorbed into the canonical cheat sheet and Edition 2 Chapter 4 class guide, lifecycle explanation, diagram and relationship companion. The diagram was rendered and visually inspected. A separately hashed clarification supplement preserves the original 404 frozen inputs, which were verified unchanged. These are teaching/source-identity checks, not Chapter 4 implementation or behavioral verification. The same coder retains candidate ownership and the existing grader contract; no new tests or gates were added.

Subsequent Chapter 4 execution completed with the same coder and candidate: all 17 recorded stages passed (two native candidate builds, seven cumulative suites at each of `-O0` and `-O2`, and the independent PEG comparison). Both semantic runs passed 82/82, and all recorded stderr files were empty. The initial 76/82 integration failure remains preserved; it is superseded, not erased. Cadence independently checked 38 source hashes, 404 frozen-input hashes, both executable hashes, and all 221 manifest entries inside the archived endpoint. Evidence is retained under the candidate’s `logs/ch04/final/` and `evidence/ch04/`; the endpoint archive SHA256 is `bce0b16e3053077fb5359f26af3c9007ab65ef9ee583975ccb68a11a81ccd69b`. The coder submitted completion with no live jobs. This establishes automated completion and preserved identity, not human walkthrough acceptance, installation, or a general proof of compiler correctness. No passing-candidate rerun was requested.

## Edition 2 Chapter 5: emission values are not object memberships

The emitter preparation replaced a symbol-name dictionary and syntax-node work maps with generated-name value metadata on the authoritative semantic symbol, reset for each emission pass, and value-only expression results traversed through existing syntax relationships. Temporary value data does not by itself justify a separate ownership graph. This preserves evaluation order without retaining destructible syntax handles in local work arrays.

The coder reported an intermediate 35/80 emitter result after a self-authored probe incorrectly imposed a unit-only restriction on discarded expressions. The unchanged public fixtures exposed that extra restriction; correcting the candidate preserved evaluation and the existing explicit/missing-return rules. This was not a new bootstrap defect or permission to weaken the fixtures.

Chapter 5 then completed all 20 saved stages with exit zero and empty stderr, including both native candidate builds, cumulative checks, both 80/80 emitter suites, comparison self-check and independent PEG comparison. Cadence independently verified 43 source hashes, all 407 frozen inputs, both executables and all 184 archived members without rerunning the passing candidate. Evidence remains under `logs/ch05/final/` and `evidence/ch05/` in the candidate workspace; archive SHA256 is `127890eb7dc9c6b0fec7dcabd486413b4c79239836592edf5f26adc8657c0bcf`. Optional sanitizer checks and human walkthrough acceptance were not performed. These receipts establish this automated milestone, not general safety, portability or performance proof.

### Edition 2 Chapter 6 — control flow, effects, and verified completion

Compound assignment captures the old target before evaluating the RHS once.
Checking requires definite assignment before that evaluation, then reacquires the
flow membership afterward: RHS effects may already have written an immutable
binding. Emission preserves this ordering with a typed old-value temporary and
width-specific checked arithmetic or unsigned modular wrapping.

Loop nesting comes from syntax ancestry. Transfer snapshots are captured before
block-local flow cleanup. Back edges contribute possible writes, not definite
assignment after a possibly zero-iteration loop. Analysis owns loop records;
loops own flow summaries, and loops and symbols jointly own deferred write
records. Maintained memberships supply generated teardown. Conditional arms that
do not continue are excluded from result typing; a constant tail does not erase
earlier block effects.

A bootstrap crash during preview construction remains unresolved. Preserved
original source produced a missing-key exception; equivalent named index locals
and an explicit loop-exit return allowed construction to proceed. This is not a
bootstrap repair or proof of the general cause. No compiler change was made.
Focused failures also exposed an exact compound diagnostic mismatch and a missing
required `/* UNSAFE:` generated-source warning; candidate corrections preserved
the existing public expectations.

Chapter 6 subsequently passed all 24 saved campaign stages: native O0/O2 builds,
ten cumulative suites against each, PEG, and comparison. All exited zero with
empty stderr. Each executable passed semantic82/82, emission80/80,
control-flow250/250, and unsafe53/53, alongside the retained earlier checks.
Cadence independently checked individual receipts,47 source hashes, both binaries,
and all411 admitted input hashes. The campaign inventory additionally records two
Python bytecode caches generated by runner imports; they are not amended inputs.
An initial audit compared an executable record to a hash string; correcting the
audit schema resolved that failure without changing compiler bytes.

The endpoint archive has141 files, all independently verified against its manifest
without extraction; SHA-256:
`7ac4a94c05d8bd4a4b09b9dd850fed60b07af0690e41594eb8a99de1ba9bd670`.
Receipts are in the candidate's `logs/ch06/final`; archive and manifest are in
`evidence/ch06`. This verification read saved evidence, not a passing-candidate
rerun. Advisory source reading covered selected semantic/emission integration
paths, not every changed file. Human walkthrough acceptance remains unperformed.
Chapter7 preparation is next; this record does not admit implementation or expand
the agreed requirements.

## Chapter 7 bootstrap repair: concrete struct relation arguments

The Chapter 7 builder's canonical type key was a value struct, derived from the type's authoritative metadata. Naming that struct directly as the ordinary key argument to `HashIndex` produced LYC306 at the type name. This was not an array-language requirement or a reason to encode keys as bytes: the existing hash-index grader already executed a struct key when it was substituted through a generic parameter.

The frozen Chapter 7 DLL and the current DLL were byte-identical. Building the unchanged current C# source separately reproduced that DLL byte-for-byte. A standalone direct-struct-key fixture reproduced the same LYC306 before the repair. `ProcessImplementation` resolved every relation argument through `ReadType` with its default `allowStructs: false`, before distinguishing ordinary type arguments from relationship participants. Generic substitutions bypassed this concrete-name restriction, explaining the inconsistency.

Bill authorized a narrow repair. The resolver now admits structs in this argument-resolution call; the following participant check still requires a nominal class. A struct used as an ordinary value key is not thereby a parent or child object. Existing copy, borrowing, layout, structural-method and lifetime rules remain in force. No lowering, runtime, ownership, or language-feature change was needed. A value key can be derived from authoritative type metadata; it need not be persistently duplicated. Hashes filter candidates, while complete-key equality establishes identity.

The public Chapter 32 hash-index grader now includes direct struct-key insertion, growth under deliberate collisions, lookup and removal, alongside its existing generic struct-key case. A negative case checks that using a struct as a relationship participant still reports LYC304. The initial regression run established all five execution cases; its new negative expectation initially guessed LYC301, then incorrectly supplied a full message to a code-only harness. Those were grader mistakes, not compiler regressions. The corrected hash-index suite passed all 5 execution and 4 rejection cases. Existing relationship checks passed 14 execution/9 rejection cases, static capabilities 45/34, struct values 35/41, borrowed structs 20/23, and class struct fields 2/2. Each final suite exited zero with empty stderr; execution fixtures use the existing O0/O2 harness. The earlier failed setup and expectation receipts remain preserved. The repaired DLL SHA-256 is `98ea1a44bc4a3ae42d9d6b37234b40721a09fafbc1e25adf62848be17e355f08`. A separate 414-file Chapter 7 replacement generation changes only the DLL and matching PDB; the full compiler regression suite and human walkthrough were not performed for this narrow repair. The original Chapter 7 snapshot and failed candidate receipts remain preserved; candidate implementation belongs to the same builder, not to the bootstrap maintainer.


## Chapter 7 whole-chapter completion and ownership lessons

The same reference-assisted Lyric builder completed Chapter 7 in candidate commit
`0a66a0a318d34ef3d4c56acba3b71bf5dab4e3f8`. The saved `logs/ch07/final03`
campaign has 26 stages: two native builds, eleven cumulative suites for each
optimization level, PEG, and comparisons. The parent independently checked the
exact stage inventory, individual receipts, zero statuses and empty raw stderr.
Arrays passed 112/112, control flow 250/250, and unsafe checks 56/56 at both O0
and O2, with the earlier suites also passing. All 60 recorded sources, both
executables, build support, and 414 admitted input hashes matched. The campaign
inventory's two additional files were Python bytecode caches. The approved
computed-array policy supplement also matched. No passing checks were rerun for
this audit. Earlier final01/final02 failures remain preserved: uninitialized
array locals needed empty descriptors, and unsafe indexing needed to omit bounds
guards. No Chapter 7 archive is claimed; the commit and saved receipts preserve
the endpoint. Human walkthrough acceptance remains unperformed.

Bill confirmed preservation of computed-result ownership: conditional and
supported value-producing block results own storage, recursively copying selected
borrowed results and transferring fresh owners. Direct and grouped names still
borrow. This does not add standalone block-expression syntax. Retaining the
selected tail's fact lets emission choose copy versus transfer without copying
an already-owned arm result twice. Replacement stages the new payload before
releasing the destination, including self-replacement; nested push stages its
argument before reserve can relocate the source. Allocation integrity checks
remain mandatory in unsafe mode.

Compiler-object ownership and program-storage validity are separate guarantees.
Maintained prerequisites keep semantic graphs consistent; ordered acquire, use,
mutation and transfer events determine whether program borrows remain valid.
Fixed-point propagation joins possible invalidations, follows loop backedges,
and carries ordered mutation-before-use obligations across calls. Canonical type,
binding acquisition, selected-view permission and storage provenance remain
distinct. An alias pointing to an owner does not gain permission to transfer it.

At the whole-chapter boundary the parent read changed handwritten code and the
lifetime/ownership integration, rather than treating campaign results as source
review. One consolidated, nonblocking feedback set recorded strengths above and
three deferred concerns: the unused `lifetime_local_analysis` wrapper discards
its solver result (the production entry point correctly propagates failure),
dense multi-operation lines reduce teaching clarity, and `emission/text.ly` still
contains an obsolete byte-array-bridge comment. These are advisory notes, not a
new gate, requested rewrite, or reason to rerun the passing campaign. The working
walkthrough's mutation calls were corrected to the taught method syntax; that
editorial correction does not establish walkthrough execution.

Supervision also changed: answer actual builder questions and resolve demonstrated
blockers, then receive the whole chapter. Intermediate diagnostics belong to the
builder, not a parent-audited sequence of milestones. Avoiding new formal language
requirements is insufficient if supervision itself creates an expanding process.

### Chapter 8 entry: representation-sensitive allocator fixtures

Before Chapter 8 admission, reconcile the inherited summary and diagrams with
accepted stable-pointer AoS handles and reserved-zero u32 SoA indices. A class
declaration strongly owns its dependent nominal type; generated teardown removes
the dependent and its reverse memberships. Do not teach manual retirement through
a weak declaration link. The exercise follows the agreed reference-assisted run,
not the obsolete prohibition on consulting the supplied Chapter 8 implementation.

The existing allocation fixture assumed index metadata in both representations.
For 257 live single-field objects, AoS uses five 64-record chunks plus four chunk
directory growths (capacities 1, 2, 4, 8): nine allocation calls, not nineteen.
SoA reserves slot zero; its first real allocation requests two slots, so metadata
and field buffers each grow through capacities 2 to 512: eighteen calls, not
twenty. Preserve reuse and growth sensitivity; derive these expectations from
the accepted allocator rather than substituting an observed number blindly.
No compiler repair was required. The amended existing allocation preflight passed
four reuse and four growth comparisons across AoS/SoA and O0/O2 against the
approved bootstrap. Original and intermediate mismatches remain saved under
`chapter-inputs/ch08-entry-preflight` in the pilot workspace.

Entry execution initially supplied an unsupported `--` separator; all six attempts
failed before invoking the compiler. The corrected command passed all six existing
execution fixtures. Layout passed 204/204 executions, and ownership passed twelve
balance comparisons. These are bootstrap/setup results, not candidate Chapter 8
completion. Keep the failed invocation as setup evidence rather than counting it
as a compiler defect. The final static-check entry run passed all 154 cases.

### Chapter 8 review clarification: reference-count overflow

The Chapter 8 final02 campaign passed all 36 admitted stages at candidate commit `f1b6ae7a2e884bb50dfd9b0836c474e39fbfc537`. Boundary source review nevertheless found that both generated retain helpers incremented directly without the chapter's required `LYR012` overflow guard. No overflow execution was performed during that review.

Bill clarified that this is the normal safe-mode addition rule applied to reference counting, and approved updating Edition 2 only. Generated runtime C bypasses ordinary Lyric arithmetic lowering: both AoS and SoA retain helpers must explicitly guard before incrementing in safe mode, reporting `LYR012`; unsafe mode omits that guard while preserving retain/release behavior. This requires no new bootstrap language feature. Edition 1 is unchanged.

The same builder committed the narrow correction as `686d6f22565303e1b05076c3aa8efa80352df17d`; its tree was clean at collection. Parent inspection verified the two safe-only preincrement guards and independently compared all 44 saved raw stages under `logs/ch08/retain-overflow/run02`: 40 successes and four intended safe overflow failures across AoS/SoA and O0/O2. Normal executions print `sharedfinal`; valid boundary retain/release executions succeed; overflow executions emit exact `LYR012` and print `unchanged` from an exit callback verifying the count did not wrap. The harness deliberately seeds the boundary count in generated C. Unsafe guard absence was inspected; invalid unsafe overflow was not executed. The corrected source hash matches the completion record. Build02 streams are empty; its successful status is builder-reported rather than established by a separate saved status file. Original failed build/harness attempts and the unchanged final02 cumulative campaign remain preserved. Parent audit assumptions about overflow stdout and a nonexistent build status filename were corrected without rerunning the compiler or tests. No additional full cumulative campaign or human walkthrough was performed.

Chapter-boundary reading covered the Chapter 8 changed handwritten implementation and surrounding integration at `f1b6ae7`: shared declarations, phased class registration and constructor checks, lifetime graph construction/holder cleanup/state propagation, and class allocation/destruction plus array/counted emission. Clipped combined reads were followed by bounded individual reads. This is source review, not an additional execution campaign. One consolidated nonblocking feedback set was sent to the same builder. Strengths include prerequisite-owned nominal identity, object-value versus field-address invalidation, ordered final-hook effects, and a shared owner cleanup list. Deferred advice concerns dense teaching layout, an inaccurate integer-handle comment for pointer-valued AoS, effect-free receiver-preview duplication (no measured performance claim), and the inherited unused local-analysis helper that drops its result; the production analysis entry propagates failures.

The builder's language feedback was positive about maintained relationships and explicit scalar/aggregate behavior. Suggested diagnostic improvements identify receiver types, valid relationship endpoint APIs, and both conflicting declarations. Mistaken API guesses were distinguished from language defects. These suggestions are advisory, not new Chapter 8 requirements or authorization for speculative bootstrap changes. Human walkthrough remains unperformed and is not an execution advancement gate.


## Edition 2 Chapter 9 entry reconciliation

The Chapter 8 candidate endpoints remain `f1b6ae7a2e884bb50dfd9b0836c474e39fbfc537` plus the safe-only retain-overflow correction `686d6f22565303e1b05076c3aa8efa80352df17d`; Chapter 8 teaching closed at `753f4b7ea49b140ef9f402afd503a75c022d3851`. Chapter 9 admission remains a new execution boundary, not a rerun of Chapter 8.

Entry reading reconciled required IR semantic/type prerequisites with the existing destruction-dependency rule: declarations/types strongly own dependent IR functions/nodes alongside arena ownership; optional source origins remain weak. The companion and meaning diagram agree. The grader guide now distinguishes explicit deep copy, ordinary aggregate borrowing, and real ownership transfer, and labels later Chapter 13 optimization context as nonrequired here. Native invocation uses the compiler directly without a separator. Executable graders are unchanged.

Chapter 9 explicitly specifies constructor argument effects before object allocation, then body entry. The C# reference and existing IR fixture agree. Chapter 8 required allocation before constructor body use but did not fix argument-versus-allocation order; its accepted candidate allocates first. Preserve Chapter 9 ordering during this refactor rather than weakening its fixture or reopening the predecessor campaign.

Approved frozen bootstrap setup checks (not candidate conformance):
- `ir.py`: exit 0, empty stderr; saved stdout and exact command in `/Users/bill/projects/lyric-selfhost-pilot/chapter-inputs/ch09-entry-preflight-original/ir.json` and companion streams.
- `ownership.py`: exit 0, empty stderr; saved stdout and exact command in `/Users/bill/projects/lyric-selfhost-pilot/chapter-inputs/ch09-entry-preflight-original/ownership.json` and companion streams.
- `c_emission.py`: exit 0, empty stderr; saved stdout and exact command in `/Users/bill/projects/lyric-selfhost-pilot/chapter-inputs/ch09-entry-preflight-original/c_emission.json` and companion streams.
- `discarded_result.py`: exit 0, empty stderr; saved stdout and exact command in `/Users/bill/projects/lyric-selfhost-pilot/chapter-inputs/ch09-entry-preflight-original/discarded_result.json` and companion streams.

The first setup wrapper used a nonexistent assignment key and stopped before invoking any compiler; corrected invocation verified the admitted DLL hash first. Several prose-edit guards refused stale anchors. One multi-step script saved its first prose change before a later assertion failed; direct readback corrected the initial no-write claim. No compiler repair, candidate edit, additional test gate or Edition 1 change was made. Human walkthrough remains unperformed and nonblocking for execution.


### Chapter 9 admission clarification: stale guide summaries

The same coder identified residual copy-on-read/value-argument-transfer wording in the admitted grader guide after entry. The governing chapter and corrected ownership section already require ordinary aggregate borrowing and explicit copying. Cadence confirmed that contract in answer to question 2; implementation continues without a pause, new gate or rerun. The working guide now consistently distinguishes ordinary aggregate borrows, explicit reference addresses, scalar values, and counted-scalar holder transfers. The frozen `ch09` generation and its 427-entry manifest remain unchanged beneath active work. This corrects teaching contradictions, not executable grader behavior. Lesson: reconciling one ownership paragraph is insufficient if a later summary reintroduces the obsolete rule.


### Chapter 9 question 3: ownership consumers at array construction and yield

The coder reported a conflict between the ownership section and an execution-consumer summary/reference omission. The governing admitted Chapter 9 paragraph explicitly names owning array elements and yields as designated consumers. Cadence confirmed explicit Move consumption for those operands, with owning Yield consumption before checking remaining region-local pending transfers. Primitive scalar elements and Boolean loop-condition yields are not ownership consumers; counted-scalar elements remain owning consumers. Ordinary aggregate call arguments continue borrowing; counted-scalar owning arguments retain their distinct transfer contract. No RetainForStore or other new opcode is required.

Direct inspection of the current working guide found generic “a consuming operand” wording, not the reported literal RetainForStore list; the edit therefore makes the existing ownership roles explicit rather than claiming to remove that list. Reference omission is not authority to weaken the explicit chapter requirement. Frozen generation, assignment and executable graders remain unchanged; no new test or acceptance gate was requested, and the same coder continues the whole chapter. Lesson: validate consumption by operand ownership role and consume an outgoing yield before testing for abandoned transfers.

## Counted parents in maintained relationships: checker/lowering agreement

Edition 2 Chapter 4 exposed a false `LYC330` when an ordinary identifier binding
attached first to a counted syntax node and then to its ordinary symbol. The
model is a real two-parent dependency, not a reason to make symbols counted or
introduce lifetime wrapper objects.

Two lifetime-checker paths disagreed with existing lowering:

- Parameter setup registered cleanup for maintained relationship participants,
  although `BorrowsParticipantParameter` makes those handles borrowed.
- Assignment treated replacement of a structural participant handle as release
  of an owning counted field. `IsManagedHandle` distinguishes these borrowed
  links from genuine counted payload fields.

Honor those existing predicates in lifetime analysis as lowering already does.
Keep parameter storage tracking and assignment events; exclude only the invented
owned-holder/release effects. Counted payload replacement and genuine last-holder
cleanup must still propagate destruction of ordinary dependents.

The first parameter-only repair did not solve the reproduction. Diagnostic effect
tracing exposed the structural-store release as a second cause. The trace was
removed before verification. Both corrections removed destruction from `insert`'s
summary, but a by-value counted constructor parameter still caused rejection at
constructor-exit validation. That check is not removed: argument lowering may
transfer a fresh counted temporary into the callee, whose cleanup could destroy
the new dependent before it returns. The constructor instead declares its parent
as `const ref SyntaxNode`, expressing that it borrows rather than consumes the
parent. Ordinary symbol ownership and the two-parent model remain unchanged.

The original approved bootstrap rejects the minimal borrowed-parent example;
the repaired build accepts it. The retained Chapter 32 relationship-parameter
runner now includes construction plus runtime assertions that destroying the
symbol detaches the binding from its surviving counted node. It passes at O0 and
O2 (7 execution cases, 6 rejection cases). Existing Chapter 30 relationships and
Chapter 14 handles checks also pass. The actual Edition 2 Chapter 4 scope model
builds with the separate repaired DLL. Additional negative lifetime and compiler
integration checks are recorded with the final repair evidence; this paragraph
alone does not claim their completion or adoption of the new bootstrap.

Final verification of this repair: Chapter 30 execution14/rejection9, Chapter 32
execution7/rejection6 (including the new O0/O2 runtime regression), Chapter 14
handle contracts2, Chapter 8 static154 and Chapter 25 cleanup refusals2 all passed.
The actual Edition 2 O0 build and source82/recognition165/trees74/boundaries7 passed.
All saved stage statuses were zero and stderr empty. The repaired DLL is preserved
separately, not overwritten onto the original; its SHA-256 is
`1bbe3b13894cdc1b080dfb1723b061129e58f3b05d931aa437ab5461b0dd93e9`.
See `edition-2/docs/ch04-bootstrap-binding-repair.md` for exact inputs, artifact
locations, earlier failed repairs, and verification limits.

### Chapter 4: enumerate the scope's owning HashIndex

Edition 2 branch checking must save and restore assignment flags on every visible
scope-owned symbol. The HashIndex supplied name lookup but no public traversal.
Adding a parallel list would duplicate membership maintenance; reconstructing
symbols from syntax would bypass the authoritative scope relationship. Bill
authorized the narrow library API addition.

Add `P.get_first() -> C?` and `C.get_next() -> C?`, sharing a private `find_from`
slot scan. The existing child slot backlink supplies the next starting point.
Skip empty/deleted controls; return null at the end or for a detached child.
Order is unspecified, traversal costs O(capacity), and no snapshot is allocated.
Membership/key changes or participant destruction during a traversal are forbidden
caller operations; changing non-key child payloads is allowed. No mutation detector,
new object, generator facility, or compiler semantic change was added.

The expanded root `graders/ch32/hash_index.py` passes six execution cases at O0/O2
and four rejection cases against the isolated library. Its added case checks empty
and detached endpoints, collisions, growth, deletion holes, exactly-once visitation,
lookup preservation and surviving backlinks. Existing cases are retained. The
compiler DLL is byte-identical to the prior counted-participant repair; a complete
copy comparison found only `stdlib/relations-hash-index.ly` changed. Detailed input
identity and evidence are in `edition-2/docs/ch04-hash-enumeration.md`. This does
not establish Chapter 4 semantic-checker completion.

### Lifetime solver scheduling during the fresh Chapter 6 build

The fresh Edition 2 compiler exposed a bootstrap performance problem: an isolated
header invocation took about 95 seconds, of which 92.53 seconds were lifetime
analysis. Actual header/C emission took only 0.60 seconds. The build invoked the
whole compiler separately for C and its header, so the apparent header-generation
stall was mostly repeated semantic work, not output formatting.

Profiling found ten whole-program summary sweeps over 476 functions. One large
looping function, `emission_expression`, dominated: mature analyses processed
81,432 work items for a 1,545-event graph and allocated about 12.39 GB cumulatively
per call. This was allocation churn, not retained memory. The solver clones flow
state at each visit, making redundant propagation expensive.

Coalescing already-pending events alone removed only 33 visits and did not solve
the problem. Reverse-postorder scheduling of summary discovery reduced that
function to 5,539 visits and about 1.95 GB allocated per discovery pass. Instrumented
lifetime time fell from 92.53 to 34.56 seconds. These are single-workload timings,
not a general speed guarantee or a tenfold end-to-end improvement.

The correction keeps the graph, transfer functions, state merges and lifetime
rules unchanged. An iterative DFS computes reverse-postorder ranks. Discovery
processes pending events by rank and coalesces duplicate pending entries; incoming
state is merged before scheduling. Clear the pending flag before transfer so a
back-edge can schedule the current node again. The final diagnostic pass retains
its original FIFO order, including duplicates, to preserve diagnostic selection.

The clean candidate passed the existing static lifetime154, counted handles2,
cleanup refusals2, relationships14 execution/9 rejection, relationship parameters7
execution/6 rejection, and HashIndex6 execution/4 rejection suites. Applicable
execution cases were tested at both C optimization levels by their existing
runners. Instrumented header outputs matched the approved bootstrap byte-for-byte.
The fresh compiler workload and clean timing evidence are recorded separately in
`edition-2/docs/ch06-build-profile.md`. No bootstrap lifetime rule was weakened.
