# Owned POSIX files: first increment

`files.ly` and `adapter.c` demonstrate read-only open, exclusive creation, borrowed-buffer read/write, and
owned descriptor cleanup. This is a Chapter 20 development example, not an
installed standard-library API. Requires POSIX, a C compiler, and the built Lyric
Debug apphost plus its .NET runtime. No network or credentials are used.

`open_file(ref path)` returns `Result<File>`. Path bytes may be non-UTF-8,
but embedded NUL is rejected; C makes a temporary terminated copy. Open is
read-only and does not create or truncate anything. Each successful open creates
one counted `File` owner. Copies of its handle share that owner and its closed
state; they do not duplicate the operating-system descriptor.

`create_file(ref path)` returns a write-only `File` for a new empty file.
It uses atomic exclusive creation: an existing path returns AlreadyExists and
is never truncated or replaced. Initial permissions are owner read/write (`0600`),
further restricted by the process umask. No parent directories are created.

`file.read(ref bytes)` borrows writable initialized storage synchronously and
returns the actual byte count. It does not resize the array. A short read changes
only that many initial bytes. Zero means EOF only when the request was nonempty;
a zero-length request cannot establish EOF. No retry is automatic, including
interruption and would-block. This API does not promise a complete buffer fill.

`file.write_once(ref bytes)` borrows the original byte storage and returns
the actual count from one synchronous native attempt. Success can be short; it
does not mean the entire buffer was written. Empty writes return zero on the
tested regular file. No retry or durability guarantee is implied. Writing through
a read-only open reports InvalidArgument under this coarse error mapping.

`file.close()` returns a Status and marks the shared owner closed before attempting
the native close. Repeated close succeeds without another native call. Reads and writes after
close return FailedPrecondition. Finalization makes one best-effort close attempt
if still open, discarding its status. Use explicit close when the result matters.
Close does not promise durable storage. In particular, EINTR close semantics vary
between POSIX systems: this wrapper never retries a possibly reused descriptor,
but does not claim that policy prevents every possible platform-specific leak.

The adapter normalizes a small set of errors, not every errno. No descriptor
accessor is provided. Standard input/output/error remain borrowed descriptors in
the separate write example; they are not wrapped as owned files here. Seeking and directory traversal are not implemented by this example.

## Take it for a Spin

Run from the repository root. The commands create and remove only a temporary
workspace. The program expects the six bytes created below and prints `hello`
followed by a newline. Set `DOTNET` to your existing .NET 10 executable if it is
not on PATH. No install or download is performed. Build the Debug compiler first.

```sh
set -eu
: "${DOTNET:=dotnet}"
root="$PWD"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
printf 'hello\n' > "$work/sample.dat"
"$DOTNET" "$root/compiler/bin/Debug/net10.0/Lyric.dll" "$root/examples/ch20/files" \
  --c-source "$root/examples/ch20/files/adapter.c" -o "$work/read-file"
(cd "$work" && ./read-file)
```

The independent development grader additionally checks binary bytes, short reads,
EOF, empty requests, missing/NUL paths, shared closure, and actual finalization
using a bounded native descriptor observer. It also verifies exclusive creation,
owner-only permissions, preservation of existing bytes, binary writes, empty
writes, and rejection of writes through read-only or closed owners. Run from the repository root:

```sh
: "${DOTNET:=dotnet}"
python3 graders/ch20/posix_files.py \
  "$DOTNET" \
  "$PWD/compiler/bin/Debug/net10.0/Lyric.dll"
```

All four layouts must compile cleanly and exit zero with exact expected output
and no stderr. The observer checks descriptors 0–255 and requires a low-descriptor
process; it is not a universal leak detector. Error injection, EINTR, allocation
failure, and multi-platform validation remain outside this evidence.

## Write all while preserving progress

`file.write_all(ref bytes)` returns the value-like `WriteProgress`:
`written:u64` is the successfully written prefix and `status:Status` says why
operation stopped. OK means the entire buffer was written. Every native attempt
borrows the same original buffer, selecting the suffix at `written` inside the
checked C adapter; no array slice or copy is required.

The loop stops at the first error, including interruption or would-block. It
never retries those errors automatically. A nonempty attempt returning zero
produces Unavailable instead of spinning. Empty input succeeds without a native
call on an open owner; a closed owner still returns FailedPrecondition. An
impossible native count larger than the remaining input returns Internal before
addition. Success is not a durability guarantee.

**Inspect `progress.status` explicitly.** An ordinary struct containing Status
does not receive the compiler's mandatory Status/Result handling checks. If an
error follows progress, retain `progress.written`; restarting the entire buffer
could duplicate the prefix. This increment does not yet expose a public
resume-at-offset operation. The internal descriptor helper borrows, never owns
or closes, its descriptor.

### Take it for a spin: binary write-all

From the repository root on the current POSIX development host, with the Debug
compiler already built. This creates a new file only inside a temporary directory,
compiles trusted local C, verifies the binary bytes, and removes all outputs:

```sh
set -eu
repo="$PWD"
: "${DOTNET:=dotnet}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/source"
cp examples/ch20/files/files.ly "$work/source/files.ly"
cp examples/ch20/write-all/main.ly "$work/source/main.ly"
"$DOTNET" "$repo/compiler/bin/Debug/net10.0/Lyric.dll" "$work/source" --c-source "$repo/examples/ch20/files/adapter.c" -o "$work/write-all"
(cd "$work" && ./write-all)
python3 - "$work/written.dat" <<'PY_BYTES'
from pathlib import Path
import sys
assert Path(sys.argv[1]).read_bytes() == b"A\0\xffBC"
print("PASS binary write-all")
PY_BYTES
```

Expected stdout is `wrote binary file` followed by `PASS binary write-all`, each
on its own line, and no stderr. Substitute your installed .NET path as needed.
The walkthrough is automated here; human walkthrough acceptance remains separate.
