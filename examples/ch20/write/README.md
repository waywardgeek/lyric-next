# One real POSIX write

This Chapter 20 increment uses a thin C adapter, not a C-header importer.
`write.ly` defines the shared native result and a Lyric `write_once` wrapper.
`adapter.c` includes the compiler-generated header, calls real `write(2)`, captures
`errno` immediately, and returns a normalized category. The generated shared
struct has `item0` (count) and `item1` (category); there is no duplicated C layout.

## Contract and ownership

- `write_once(fd, bytes) -> Result<u64>` attempts **one** write. Success returns
  the actual byte count; a short count is not failure or completion.
- The descriptor is borrowed, never closed. The caller owns its lifetime.
- The public parameter is `bytes: const ref [u8]`: call it with `ref bytes`
  after naming the initialized storage. The wrapper and inner foreign call borrow
  those same bytes without a Lyric array-value copy. This is not a claim that the
  operating system performs a zero-copy write. Ordinary value parameters still copy.
- C receives `const uint8_t *` followed by `uint64_t`; it does not receive the
  array descriptor and must not retain the pointer or reenter Lyric.
- Counts outside the native `size_t`/`ssize_t` envelope are rejected before the
  cast or call. This adapter supports native widths no larger than 64 bits.
- An empty request uses a valid dummy address. It still calls the OS: an invalid
  descriptor is not made successful merely because its requested count is zero.
- `EBADF`/`EINVAL` map to InvalidArgument, oversized count to OutOfRange,
  `EINTR`/`EAGAIN`/`EWOULDBLOCK` to Unavailable, `EPIPE` to FailedPrecondition,
  `ENOSPC` to ResourceExhausted, and other failures to Unknown. These are deliberately
  coarse categories, not preservation of every platform errno.
- No automatic retries, polling, descriptor ownership class, or write-all policy
  is implemented here. In particular, retrying would-block in a tight loop is wrong.
- Generated executables already ignore SIGPIPE where supported, permitting EPIPE
  to reach this wrapper. This is not a promise about independently embedded code.

## Take it for a Spin

From the repository root, with the Debug compiler already built, a .NET 10 runtime
and the host C compiler available:

```sh
set -eu
: "${DOTNET:=dotnet}"
work=$(mktemp -d)
"$DOTNET" compiler/bin/Debug/net10.0/Lyric.dll examples/ch20/write \
  --c-source examples/ch20/write/adapter.c -o "$work/write-example"
"$work/write-example" > "$work/bytes"
python3 - "$work/bytes" <<'PY'
from pathlib import Path
import sys
assert Path(sys.argv[1]).read_bytes() == b'A\0\xff'
print('PASS: three exact binary bytes; invalid descriptor handled internally')
PY
rm -rf "$work"
```

Substitute your dotnet path. The executable writes three binary bytes to its
stdout and deliberately attempts an invalid descriptor. Redirecting stdout avoids
sending those binary bytes to the terminal. Only the disposable directory is
created and removed; no network or persistent user file is touched.

## Independent retained checks

From the repository root:

```sh
: "${DOTNET:=dotnet}"
python3 graders/ch20/posix_write.py "$PWD" "$DOTNET" \
  "$PWD/compiler/bin/Debug/net10.0/Lyric.dll"
```

Repeat with Release in the compiler path. The grader accepts an independently
supplied candidate root followed by its compiler command. Requires POSIX nonblocking pipes with capacity below
one MiB, Python 3, the C compiler, and the adjacent standard library.

Stable retained cases: `write-binary`, `write-bad-descriptor`, `write-short`,
`write-would-block`, and `write-broken-pipe`. Each runs in the four runtime layouts.
Compiler exit/output must be clean; executables must exit zero with empty stderr.
Binary output is compared exactly, with no text normalization. The pipe case
requires positive progress below one MiB and only zero-valued bytes, followed by
Unavailable when the pipe is full. Broken pipe requires FailedPrecondition, not a
signal death. Temporary pipes and files are cleaned up.

Debug and Release passed these checks on the current host. EINTR, ENOSPC,
oversized count, every other errno, and other platforms are not exercised by this
campaign. This is not a cumulative language-suite or complete Chapter 20 result.
