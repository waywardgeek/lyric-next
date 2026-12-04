# Lyric coding sheet — verification record

This is documentation/recipe verification, not a compiler chapter acceptance or a new retained language grader. The student reconstruction inputs were not changed and the reference compiler was not rebuilt.

## Inputs

Read the complete 246-line PEG grammar and 3,067-line specification. Read relevant current driver and standard-library declarations, and inspected current builtin/array admission code. The sheet distinguishes intended language semantics from implemented capability and records stale examples rather than silently changing the specification.

- `lyric-grammar.peg` SHA-256: `4b48ac5e441b36a20399dd582863f1e9d8fda55eb7c1d469fdff7bab72a3f40d`.
- `lyric-language-spec.md` SHA-256: `a45ad7a270c0327d1e0cadfa621a80f092a144ff0ed6b40afc320f8533e5f913`.
- `docs/lyric-cheat-sheet.md` SHA-256: `f4d473586e4205a0a1d42bb3548b272eee852adbcb07cd1ffda7a86d23a04d71`.
- `docs/examples/lyric-cheat-sheet-smoke.ly` SHA-256: `5bd730f5fa64b6f2a87124a795a4a53341dc298b13180c2d5cc5e29316df8f02`.

Frozen reference compiler: Release DLL SHA-256 `34531f759baa93a4118138ba5c8c7619f19b48045057a036b55de50a81eb3095`, copied together with its adjacent standard library. The 14-file copy matched source hashes before and after copying. Chapter 23 reference, not yet human-accepted; no installation or publication.

## Actual checks

- Nine small semantic probes each exited 1 with empty stdout and a located compiler diagnostic: slicing, array concatenation, scalar optional, closure, generic struct, array `.len()`, `assert_eq`, integer `println`, and `for const ref`. They establish current rejection, not permanent language prohibition.
- The complete companion smoke program compiled and executed in default AoS, SoA, runtime-debug AoS, and runtime-debug SoA. Each execution exited zero, emitted exactly `lyric-cheat-sheet: OK` followed by LF, and emitted no stderr.
- This used the frozen Release compiler and native driver's normal C build, not separate Debug compiler or C O0/O2 matrices.
- Cases cover constant/nested-table borrowing and independent copies; array growth/capacity/truncation; writable aliases and array iteration; nominal structs and reference methods; counted handle sharing; tuple extraction; generic functions/enums and matchtype; direct generator consumption; arithmetic/casts/shifts/mixed comparisons; float bits/negative zero; unevaluated typeof; Status/Result propagation and code inspection; byte/bool/integer formatting; binary byte comparison including NUL, 0xFF, different lengths and empty input.
- No resource I/O, foreign adapter, concurrency, numerical Ryu conversion, performance benchmark, or exhaustive language conformance is established by this program.

## Failures that improved the sheet

1. Enum `==` in the initial smoke source failed LYC313. Replaced by the supported `is` tag test and documented the limit.
2. Byte-array `==` failed LYC313. Replaced literal expectations with string patterns and added an independently straightforward length/borrowed-element comparison helper; documented that it is not an installed API.
3. Compound assignment to a struct receiver field failed LYC306. Used explicit assignment and documented fixed-alias/local-scalar forms for compound updates.

These were documentation-example assumptions, not changes to compiler behavior. Failed attempts did not execute the program; the final complete four-layout run followed all corrections. Saved terminal receipts: initial failures jobs 5553, 5557, 5561; corrected smoke 5567; expanded binary-comparison smoke 5570. Private raw logs are not student requirements.

## Reproduce the executable recipes

From the project root, select a compatible compiler DLL and its matching adjacent stdlib. Supply your own absolute .NET runtime executable. Native compilation requires the supported C toolchain. This creates only executables in a disposable local directory and runs assertion-only programs; it makes no network calls or resource-file changes.

```sh
set -eu
: "${DOTNET:?Set an absolute dotnet executable}"
: "${COMPILER:?Set an absolute Lyric.dll path}"
work=$(mktemp -d "$PWD/cheat-sheet-check.XXXXXX")
trap 'rm -rf "$work"' EXIT
for mode in aos soa debug both; do
    case "$mode" in
        aos) set -- ;;
        soa) set -- --soa ;;
        debug) set -- --debug ;;
        both) set -- --soa --debug ;;
    esac
    "$DOTNET" "$COMPILER" docs/examples/lyric-cheat-sheet-smoke.ly \
        "$@" -o "$work/$mode"
    "$work/$mode" > "$work/$mode.out" 2> "$work/$mode.err"
    printf 'lyric-cheat-sheet: OK\n' > "$work/expected"
    cmp "$work/expected" "$work/$mode.out"
    test ! -s "$work/$mode.err"
done
```

The commands must pass as a complete block. A build success alone is not execution evidence. The exact block above was extracted and executed successfully (job 5576): all four native builds/executions passed exact stdout and empty-stderr comparisons, and the cleanup trap completed.

## Acceptance-status update before committing this sheet

Chapter 23 subsequently completed setup-assisted independent reconstruction and
Bill approved the chapter and walkthrough. The sheet's opening now reflects that
status. The source/specification hashes above identify the original inspection
snapshots, not a claim that later prose edits have identical hashes. The smoke
program and published verification command are unchanged; no new smoke execution
is claimed for this acceptance-only prose update.
