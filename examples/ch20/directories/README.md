# POSIX directory reading and recursive traversal

`std.io` owns directory streams; its installed native adapter handles POSIX.
`walk.ly` remains an application-level bounded recursive traversal. No operation
changes working directory internally. Requires POSIX `opendir`, `readdir`,
`closedir`, and `fstatat` with `AT_SYMLINK_NOFOLLOW`.

Native builds automatically link compiler-adjacent standard-library adapters;
these examples no longer carry duplicate implementations.

## Ownership and results

- `open_directory(ref path) -> Result<Directory>` rejects embedded NUL,
  copies and terminates the path only for the native call, and publishes an owner
  only after opening succeeds. The adapter captures the error in its opaque state;
  there is no global last-error variable or resource registry.
- A counted `Directory` owns one native state and stream. Copies share the cursor
  and closed state. `next() -> Result<DirectoryStep>` yields `Entry(entry)`, `End`,
  or an error. It skips `.` and `..`; order is unspecified.
- Each value-like `DirectoryEntry` owns independent `name` bytes and reports
  `is_directory` and `is_symlink`. C retains the current `readdir` name only until
  Lyric allocates a buffer and copies it, before another read can occur. Returned
  entries survive later reads and closure. Names are bytes, not normalized text.
- `readdir` returning null is not enough to identify EOF: the adapter clears errno
  before the call and captures it immediately afterward. Classification uses
  `fstatat`, not optional or unknown `d_type`. A classification failure is an error,
  including disappearance during enumeration; it is not silently skipped.
- `close() -> Status` clears the owned pointer before closing and freeing native
  state. Repeated close succeeds; reading a closed owner fails with
  FailedPrecondition. Last-handle finalization performs best-effort cleanup and
  cannot report close failure. No blind close retry is attempted.

`walk_directory(ref path, remaining_depth) -> Status` prints each child path
and recursively visits directories. The root is not printed. A depth of zero
allows enumeration but returns OutOfRange when descent would be necessary; it does
not silently omit a subtree. Output already produced remains on failure. Each
recursive call owns its stream, so propagation releases all active owners. Normal
completion explicitly closes and reports close failure.

Observed symlinks are printed but never descended into, including dangling links.
The explicitly supplied root may itself be a symlink. This traversal is **not a
snapshot or security confinement mechanism**: between classification and a later
path-based open, a concurrent actor can replace a directory with a symlink. No
claim is made that this example prevents that race. It also keeps one stream per
active depth; choose a reasonable depth bound. Printed paths containing newlines
are not a machine-readable serialization.

## Take it for a Spin

From the repository root, with the Debug compiler built and a C compiler available,
run this block. It creates only a disposable directory, files and a symlink;
compilation does not install anything. The shell's `cd` affects only the demonstration
subshell, not the implementation. The trap removes all demonstration artifacts.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/tree/sub"
printf 'hello\n' > "$work/tree/plain"
printf 'nested\n' > "$work/tree/sub/child"
ln -s sub "$work/tree/link"
"$repo/compiler/bin/Debug/net10.0/lyric" \
  "$repo/examples/ch20/directories" \
  -o "$work/walk"
(cd "$work" && ./walk) > "$work/actual"
printf '%s\n' tree/plain tree/sub tree/sub/child tree/link | LC_ALL=C sort > "$work/expected"
LC_ALL=C sort "$work/actual" > "$work/sorted"
cmp "$work/expected" "$work/sorted"
cat "$work/sorted"
```

Expect exactly those four paths, with `tree/sub/child` once and no `tree/link/child`.
Native order is deliberately not required.

## Independent grader

From the repository root:

```sh
: "${DOTNET:=dotnet}"
python3 graders/ch20/directories.py "$PWD" "$DOTNET" "$PWD/compiler/bin/Debug/net10.0/Lyric.dll"
```

The grader accepts an independently supplied compiler, compiles the public example
and fixtures, and requires exact outputs and zero exits with empty stderr. It checks
all four runtime layouts, copied names after close, EOF, missing/NUL paths, shared
closure, empty-directory finalization, full recursive path sets, no observed-symlink
descent, and depth-limit cleanup. Its native descriptor observer is bounded to
0–255, not a general leak detector. The current tests do not induce a native
`readdir`/`closedir` failure, exhaust memory, or simulate concurrent replacement.
