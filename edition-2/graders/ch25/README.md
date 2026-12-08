# Chapter 25: local ownership transfers

All checks here are **retained**. They accept an independently supplied compiler
command and use that compiler's adjacent standard library. Public harness code
remains outside the candidate. No reference implementation fallback is provided.

## Contracts

- `returns.py`: nested arrays, owning structs/tuples, and inline structs returned
  from whole local owners.
- `transfers.py`: global replacement, explicit-copy preservation, reinitialization,
  branches, loops, aggregate shapes, qualification, and counted-leaf cleanup.
- `return_rejections.py`: borrowed/partial/global sources and contained-reference
  result restrictions.
- `global_rejections.py`: consumed reads, writes, calls and references; branch and
  backedge hazards; stale aliases; ineligible borrowed sources.
- `cleanup_rejections.py`: compile-only finalizer lifetime hazards. Never execute
  these programs.
- `return_allocations.py` and `global_allocations.py`: instrument real allocator
  calls in emitted C at `-O0` and `-O2`. Named/grouped transfer must match the fresh
  control, explicit copy must add independent storage, and cleanup must balance.
  Global cases explicitly clear their global; there is no shutdown sweep.

Execution graders use Chapter 5's harness: successful compilation and execution,
exit zero, and exact expected stdout bytes at both C optimization levels. Read
that public harness for its complete stream and timeout checks. Rejection graders
require exit 1, empty stdout, and the designated located diagnostic; a crash,
timeout, parser error, or unrelated rejection is not success. The allocation
observers check generated-translation-unit allocator calls, not process RSS,
performance, or universal leak freedom.

## Run the focused matrix

Prerequisites: Python 3, a C11 compiler (`cc`), .NET 10 SDK, restored offline build
inputs, and candidate source with its standard library. Run from the public source
root. Set `CANDIDATE` and `DOTNET` to absolute paths. No downloads are performed by
these instructions; stop if prerequisites are missing. Build and test serially.

```bash
set -euo pipefail
PUBLIC="$PWD"
CANDIDATE=/absolute/path/to/candidate
DOTNET=/absolute/path/to/dotnet
export DOTNET_GENERATE_ASPNET_CERTIFICATE=false
export PYTHONDONTWRITEBYTECODE=1

for configuration in Debug Release; do
    "$DOTNET" build "$CANDIDATE/compiler/Lyric.csproj" \
        -c "$configuration" --no-restore --nologo --tl:off
    compiler="$CANDIDATE/compiler/bin/$configuration/net10.0/Lyric.dll"
    for grader in return_rejections global_rejections cleanup_rejections; do
        python3 "$PUBLIC/graders/ch25/$grader.py" "$DOTNET" "$compiler"
    done
    for layout in default soa debug combined; do
        set --
        case "$layout" in
            soa) set -- --soa ;;
            debug) set -- --debug ;;
            combined) set -- --soa --debug ;;
        esac
        for grader in returns transfers return_allocations global_allocations; do
            python3 "$PUBLIC/graders/ch25/$grader.py" \
                "$DOTNET" "$compiler" "$@"
        done
    done
    python3 "$PUBLIC/graders/fixit-copy/owned_boundaries.py" "$DOTNET" "$compiler"
done
```

Every command must exit zero. `--debug` here selects the generated runtime layout;
it is distinct from the compiler's Debug build. This exact block passed against
the Chapter 25 reference in both compiler configurations and all four runtime
layouts. The allocation checks ran at C `-O0` and `-O2`; campaign source hashes
were unchanged. The initial macOS Bash empty-array setup failure and corrected
passing campaign are recorded in [book/notes/ch25-development.md](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch25-development.md). This evidence
does not replace running the commands against an independently supplied candidate.

## Retained earlier checks

From the public root, run `make test DOTNET="$DOTNET"` for Chapters 1–15 when the
candidate is that checkout. For a separate candidate, use the documented external
grader entry in `graders/fixit-copy/README.md`. Also run that README's four public
retained suites against the candidate: `focused`, `later`, `layouts`, and `model-syntax`.
They cover different obligations and are not interchangeable.

Chapter 25 intentionally changes two older `owned_boundaries.py` expectations:
whole local-owner return and whole local-owner global replacement now succeed.
Borrowed parameters, local aliases, and partial sources still require explicit
copy. This is a published contract change, not removal of lifetime checks.
