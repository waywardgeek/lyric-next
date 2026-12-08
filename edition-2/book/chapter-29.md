# Chapter 29 — Generic Classes and Structs

This chapter extends the [specialization model introduced in Chapter 11](chapter-11.md#1-give-each-concrete-function-a-stable-identity). It introduces no additional ownership relationship: the same specialization now owns a concrete struct or class declaration as well as supporting the earlier function and enum cases.

- **GenericSpecialization** identifies one template with ordered canonical type arguments. It owns the concrete declaration, copied syntax, binding occurrences, and concrete scopes through the existing two-way relationships.
- **SemanticSymbol** remains the declaration identity. A class template can have several source contributions; one concrete class must include all of them.
- **SemanticType** remains the canonical type identity. A struct specialization describes aggregate storage; a class specialization describes an object handle. Sharing specialization machinery does not make those storage models interchangeable.

## Introduction

Build this increment in Lyric, extending the existing canonical specialization model. C# source locations and execution receipts below describe the original edition, not required target-language packaging.

A generic function can operate on different concrete types, but it cannot replace a reusable data declaration. We should be able to write a box once, then ask for a box of integers or a box of booleans. The compiler must give repeated requests for the same box one identity, while keeping the two different boxes distinct.

The important work is not replacing every `T` with a type name. Fields, defaults, methods, constructors, lifetime checks, and generated object layouts must all agree on the same concrete declaration—even when the compiler first encounters it inside a function body.

## TL;DR

Use the existing specialization owner and canonical key: template identity plus ordered canonical type arguments. Do not create separate class and struct caches.

Publish a new concrete nominal identity before resolving its members. Recursive references must find that identity rather than construct another instance. Publication is not completion: finish member discovery and reject infinite inline layouts before consumers rely on the finished type.

Delay concrete member checking for unbound templates. Once bindings exist, use the same field and method admission rules as ordinary declarations. Drain defaults and function bodies to completion, including types discovered by those bodies, before lifetime convergence.

For merged class contributions, require identical type-parameter names in identical order. Copy every contribution into the same specialization. Keep the existing class ownership policy and persistent-field restrictions.

Lower and emit concrete semantic types, not merely parsed declarations. Unused ordinary classes remain ordinary concrete declarations; unbound generic templates do not become runtime objects.

## 1. Give a concrete nominal type one identity

Start with explicit applications:

```lyric
struct Box<T> { value:T }

func read(value:const ref Box<i32>)->i32 {
    return value.value
}

func main() {
    let first=Box<i32>{value:3}
    let second=Box<i32>{value:9}
    let flag=Box<bool>{value:true}
    print(f"{read(first)};{read(second)};{flag.value}")
}
```

The two integer records and the parameter annotation must resolve to the same type. The boolean record must not. Key specialization lookup by the actual template symbol and ordered canonical argument objects, not by source spelling, generated names, or the location of a use.

Extend the existing specialization admission contract to struct and class templates. Preserve its validation, parent memberships, duplicate-key refusal, and failed-construction cleanup. Function-only consumers must remain function-only: a concrete class is not a function body merely because both have specialization owners.

Resolve explicit arguments with the existing type resolver and argument-count checks. A missing or excess argument is a type-application error. This increment does not infer a class or struct's type arguments from constructor arguments or record fields.

A record expression and its preliminary type hint must use the same resolver. A generic record head is a compound syntax node, not a simple name whose text can be read and looked up independently. Otherwise hinting can either crash on the syntax shape or return a different identity from authoritative expression checking.

## 2. Publish identity before completing layout

A nominal specialization has two important moments:

1. Its concrete identity exists and recursive references can find it.
2. Its concrete members are complete and their storage can be validated.

Keep those moments distinct. After canonical lookup fails, construct the specialization and its concrete symbol, establish its canonical type, install type bindings, and then declare concrete members. A recursive request for the same key reuses the published identity. Perform canonical reuse before checking the existing discovery-depth bound; reuse at the boundary is not another level of discovery.

The private member scope may expose enclosing type bindings such as `T` through unqualified lookup. Do not use that exception to make fields and methods unqualified lexical names. Their existing receiver and qualification rules still apply.

### Recursion is a storage question

These declarations express different layouts:

```lyric
struct Tree<T> { value:T; children:[Tree<T>] }
struct Loop<T> { next:Loop<T> }
```

An array descriptor gives `Tree<i32>` finite inline size. An inline `Loop<i32>` field requires another complete `Loop<i32>` inside itself forever. The latter must produce the existing infinite-layout diagnostic, including when discovered only inside `main`.

Wait until outermost nominal discovery finishes before validating the layouts it completed. Checking a partly populated recursive declaration can mistake missing fields for a finite layout. Checking only the returned outer type is insufficient too: `Holder<T>` with an array of an invalid `Loop<T>` has a finite descriptor, but the element type is still invalid.

The demonstrated implementation checks completed canonical types at this boundary and retains the existing early and final layout checks. That traversal is a straightforward completeness measure, not a claim of optimal performance. Do not remove coverage merely because the returned outer type is finite.

## 3. Complete members through the existing checking phases

An unbound template cannot yet have concrete field types. Keep it lookup-visible, validate its generic header, and defer concrete member admission until bindings exist. Use one ordinary struct-member admission operation and one ordinary class-member admission operation for both nongeneric declarations and their specializations.

Initial member admission must tolerate discovery. For example, an ordinary class field of type `Box<i32>?` can create a generic class specialization while the initial class pass is running. Iterate a snapshot of the initial declarations, not the live list that specialization extends. The specialization completes its own members immediately; do not admit them again through the initial pass. Later storage validation still includes every completed concrete class. This distinction avoids both an invalidated collection traversal and duplicate member admission. The snapshot holds nonowning references to live declarations during append-only discovery. If admission fails and cleanup retires declarations, stop that traversal before cleanup; do not resume through saved handles or inspect a destroyed declaration.

A field-only implementation is not enough:

```lyric
struct Box<T> {
    value:T
    count:i32=7
    func get(self)->T { return self.value }
}
```

If `Box<i32>` first appears inside a function body, its default and method arrive after the initial declaration pass. Give a method its complete signature before examining its receiver or calling it. Use the existing signature-completion machinery, including cycle protection and saved checking context; merely allocating a parameter scope does not establish a valid callable contract.

Field-default checking changes the current function and definite-assignment context. Do not invoke it arbitrarily from the middle of a record expression. Drain newly discovered struct defaults between function bodies using the existing growing worklists. Defaults may themselves discover further types and functions. Continue until those worklists are exhausted, then run interprocedural lifetime checking over the complete body set.

Retain every ordinary method contract on the late path: result annotations, separate implementation results, receiver shape, required body, and borrow restrictions. A shared validator should contain the whole original operation. The ordinary struct-value regressions caught an omitted separate-result validation that the new generic examples did not exercise.

This increment covers ordinary methods using enclosing type parameters. It does not settle independently generic methods on generic types or the unresolved scope of separately defined generic methods. Nested type applications are supported; new nested type declarations are not part of this construction.

## 4. Merge class contributions before specialization

Ordinary class contributions already share a declaration identity. Preserve that rule for generic classes:

```lyric
class Box<T> { value:T }
class Box<T> {
    func Box(self,value:T) { self.value=value }
    func get(self)->T { return self.value }
}
```

Both contribution orders must work. Require all headers to agree on whether they are generic and, when generic, on every parameter name and its position. `Box<T>` and `Box<U>` conflict; `Pair<A,B>` and `Pair<B,A>` conflict. There is no positional renaming rule. Validate this agreement and the existing ownership-policy agreement before attaching the new contribution, so refusal leaves the existing class unchanged.

When specializing, copy every class contribution under the same specialization owner, preserving source provenance. Strip the enclosing generic parameter list from each concrete root, but do not strip unrelated nested syntax. Complete the owned syntax copies before attaching the concrete declaration, as required by the existing derived-syntax lifecycle.

Construct the concrete symbol with its primary root first. Only then attach the remaining class roots through the ordinary syntax/declaration relationship operation. Attaching an extra root first would accidentally make it the primary declaration. Do not add a second authoritative contribution registry to compensate.

### Preserve storage safety for late classes

A generic field does not bypass persistent-handle restrictions. An ordinary object handle without a maintained relationship cannot become a persistent field merely because its field type was spelled `T`. A counted handle retains the existing permitted storage and cleanup behavior.

Keep the early class-storage pass after relationship contributions. Reuse that complete validator after body discovery to cover late specializations. It must retain the existing traversal through aggregate storage and relationship exceptions, not reduce the rule to one direct-field countedness test. The validator traverses resolved types with a visited set; it does not instantiate further classes or mutate the discovery list.

A recursive nullable counted handle can describe a finite object layout. That does not promise collection of reference-counted cycles. The public recursion fixture initializes the link to `null` and observes ordinary finalization without manufacturing a cycle.

## 5. Carry concrete identities through lowering and retirement

Parsed syntax is no longer a complete runtime inventory. Specialized members live in copied syntax, and a concrete nominal type may have been discovered while checking a body.

Register concrete class destruction functions and concrete member callables from canonical semantic types before lowering their bodies. Do the equivalent for struct methods. Exclude unbound templates. Preserve the distinction between nominal specializations and generic function specializations when collecting callable bodies.

The C emitter must discover concrete class records from those same semantic identities. It should not invent a second specialization or derive a type from an emitted name. These are discovery changes; object layout, reference counting, and destruction continue to use their existing algorithms.

Retirement uses the established specialization lifecycle: retire dependent IR, destroy the concrete declaration, destroy owned scopes and copied syntax, detach binding occurrences, and remove template and analysis memberships. The concrete class declaration must detach from every contributed syntax root before those roots are destroyed. Shared canonical argument types are dependencies, not children to cascade-delete.

Execution tests establish observable cleanup, not every in-memory backlink. Inspect and test the relationship operations separately; successful generated C is not a substitute for lifecycle review.

## 6. Preserve the storage model after substitution

Generic structs retain the Chapter 24 and 25 aggregate rules. An ordinary local alias borrows existing storage; `copy` makes independent aggregate storage; returning an eligible whole local owner transfers ownership. A borrowed parameter cannot silently become an owning return. Class-handle leaves retain their established identity and counting rules rather than turning into recursively copied objects.

The focused storage fixture changes a struct's array through an alias, observes that an explicit copy is unchanged, and returns the copied local owner. The counted-class fixture destroys a holder while retaining a separate local child handle, then observes the child finalizer exactly once at the remaining handle's release. These check different contracts; neither should be substituted for the other.

## Exercises and verification

Implement explicit struct and class specialization through the existing model, then complete member discovery, layout validation, storage checks, lowering, and cleanup as described above. Keep the earlier generic function and enum behavior intact. Do not require a particular private helper name or source-file split.

From the repository root, with Python 3, a supported C compiler, and an already-built .NET 10 candidate, run:

**Historical Edition 1 invocation recipes.** The following commands and walkthrough use the original C# candidate. At chapter entry, align their invocation with the accepted Lyric predecessor while preserving the published checks, comparisons, and retained obligations. They are not evidence of an Edition 2 run.

```sh
DOTNET=/absolute/path/to/dotnet
CANDIDATE=/absolute/path/to/compiler/bin/Release/net10.0/Lyric.dll
python3 graders/ch29/nominal_generics.py "$DOTNET" "$CANDIDATE"
```

The candidate must retain its adjacent runtime and standard-library files. The grader accepts the compiler command positionally. All 31 cases are retained: 16 execution cases require exact stdout, empty stderr, and exit zero at native O0 and O2; 15 rejection cases require exit one, no stdout, and a located diagnostic with the designated code. Crashes, timeouts, and unrelated refusals do not pass.

The [grader contract](../graders/ch29/README.md) links the public fixtures. Run the focused retained group in both configurations from the repository root. This requires the repository's offline restore prerequisites to have been completed:

```sh
set -e
DOTNET=/absolute/path/to/dotnet
ROOT="$PWD"
for configuration in Debug Release; do
    DOTNET_GENERATE_ASPNET_CERTIFICATE=false "$DOTNET" build compiler/Lyric.csproj \
        -c "$configuration" --no-restore --nologo --tl:off
    for grader in \
        graders/ch29/nominal_generics.py \
        graders/ch11/generics.py \
        graders/ch10/structs.py \
        graders/ch10/struct_values.py \
        graders/ch13/object_fields_migration.py; do
        python3 "$grader" "$DOTNET" \
            "$ROOT/compiler/bin/$configuration/net10.0/Lyric.dll"
    done
done
```

Pass the SDK executable and DLL as separate arguments, not one shell-command string. Every build and runner must exit zero. Per configuration, these runners require respectively 31, 27, 20, 76, and 29 passing cases: 183 total. The layout runner checks admission; the execution runners retain their native O0/O2 checks. Each runner owns its temporary fixture cleanup; builds leave ordinary `bin`/`obj` outputs. No installation or performance benchmark is involved.

The original Chapter 12 object-field suite is a historical endpoint: Chapter 13 deliberately replaced its unrestricted persistent-handle expectations. Do not weaken the current safety policy to make that obsolete endpoint pass.

Also run the cumulative compiler and retained regression inventory serially from the repository root, with `DOTNET` still set to the absolute SDK executable:

```sh
set -eu
export DOTNET_GENERATE_ASPNET_CERTIFICATE=false
export npm_config_offline=true
make test DOTNET="$DOTNET"
results=$(mktemp -d "${TMPDIR:-/tmp}/lyric-ch29-retained.XXXXXX")
for suite in focused later layouts model-syntax; do
  python3 graders/fixit-copy/regressions.py \
    --candidate "$PWD" --dotnet "$DOTNET" --suite "$suite" \
    --output "$results/$suite"
done
printf 'Retained evidence: %s\n' "$results"
```

`make test` already runs Chapters 1–14 in Debug and Release and then Chapter 15 in both configurations; do not wrap it in another chapter or configuration loop. The retained `model-syntax` group also needs Node.js 22 or newer and the pinned Peggy dependencies already available in `tools/peg/node_modules`. Ordinary checks do not install them: the Makefile keeps `grammar-setup` as a separate, explicit `npm ci` operation. The offline environment setting above is a defensive restriction, not a claim that `make test` invokes npm. Missing tools or packages are setup failures, not language rejections. Do not download dependencies silently.

The four retained groups currently contain 23, 114, 112, and 39 grader invocations. Each invocation must exit zero. Each group's `results.json` must report both `complete: true` and `passed: true`, with the expected check count and zero `exit_code` for every saved check. Read the saved logs as well: process completion alone is not success. Keep the printed evidence directory through review; remove only that directory when its records are no longer needed.

## Take it for a Spin

This historical Edition 1 walkthrough needs no credentials, network access, or installation. Its candidate invocation remains to be migrated at chapter entry.
Run from the repository root with a built Release candidate, a native C compiler,
and `DOTNET` set to your SDK executable. It creates and removes one temporary
directory.

```sh
set -eu
DOTNET=/absolute/path/to/dotnet
COMPILER="$PWD/compiler/bin/Release/net10.0/Lyric.dll"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cat > "$work/main.ly" <<'LYRIC'
struct Box<T> { value:T }
func make()->Box<[i32]> {
    let owner=Box<[i32]>{value:[1,2]}
    let alias=owner
    let independent=copy owner
    alias.value[0]=8
    print(f"{owner.value[0]};{independent.value[0]};")
    return independent
}
class Cell<T> { value:T }
class Cell<T> {
    func Cell(self,value:T) { self.value=value }
    func get(self)->T { return self.value }
}
func main() {
    let result=make()
    let cell=Cell<i32>(13)
    println(f"{result.value[0]};{result.value[1]};{cell.get()}")
}
LYRIC
"$DOTNET" "$COMPILER" "$work/main.ly" -o "$work/demo"
"$work/demo" > "$work/actual" 2> "$work/stderr"
printf '8;1;1;2;13\n' > "$work/expected"
cmp "$work/expected" "$work/actual"
test ! -s "$work/stderr"
cat "$work/actual"
```

The first `8` shows that the alias writes through to its owner. The following
`1` shows that the explicit copy stayed independent. The returned record still
contains `1;2`. The split class declaration supplies both storage and a working
method, producing `13`.
