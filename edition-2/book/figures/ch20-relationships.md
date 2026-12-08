# Chapter 20 relationship inventory

The compiler figure is `ch20-native-pointer.dot`, rendered as
`ch20-native-pointer.svg`. It adds one relationship, not a second canonical-type
registry. Existing analysis ownership and array/nullable dependencies remain in
the chapters that introduced them.

- `SemanticType.NativePointerUses -> SemanticType`, reverse `SemanticType.Element`:
  weak semantic dependency from a pointee to its native-pointer types. The pointer
  has one pointee; a pointee may have many dependents. Both ends change together.
  Retiring a pointee retires its dependent pointer types; retiring a pointer
  detaches it without retiring the pointee. This is compiler-model invalidation,
  never runtime destruction of the memory addressed by a foreign pointer.

Edition 1 source map (historical): `compiler/Common/SemanticTypes.cs`,
`compiler/Semantics/NativePointerTypes.cs`, and canonical construction/retirement
in `compiler/Semantics/CanonicalTypes.cs`.

## External resource ownership

`ch20-resources.dot` / `.svg` adds these distinct relationships:

- `file-descriptor`: `File` owns the open OS descriptor held by its private
  integer field. `-1` means closed. Explicit close and finalization clear that
  field before attempting native close; neither retries an ambiguous failure.
- `directory-state`: `Directory` owns the allocated `NativeDirectory` state held
  by its private pointer. Null means closed. Both close paths clear the pointer
  before the adapter closes and frees the state.
- `state-stream`: native state owns its `DIR *` after a successful open. A failed
  open can leave an allocated state with no stream, carrying the captured error.
- `stream-entry-storage`: the returned entry name belongs to the native stream's
  lifetime and may be overwritten by advancement. This edge describes the API's
  storage contract, not a claim about libc's private allocation layout.
- `state-current-name`: native state temporarily borrows `d_name`. Advancing
  clears the saved pointer before reading again; copying must occur before
  advancement or close. The adapter does not separately free this pointer.

Edition 1 source map (historical): `examples/ch20/files/files.ly` and its `adapter.c`, plus
`examples/ch20/directories/directories.ly` and its `adapter.c`. External OS/libc
objects do not receive fabricated model back-pointers. The wrappers enforce the
ownership obligations; these are not new compiler graph relationships.

## Stored values

`ch20-results.dot` / `.svg` adds these relationships:

- `progress-status`: `WriteProgress.status` stores the existing `Status` value.
  Its internal Chapter 19 relationships are not redrawn.
- `step-entry`: `DirectoryStep.Entry` stores a `DirectoryEntry` payload. The End
  variant has no entry payload.
- `entry-name`: `DirectoryEntry.name` stores an independent byte-array value,
  copied before the native stream advances. It is not the borrowed native name.

Edition 1 source map (historical): the Lyric declarations and result construction in the same file
and directory wrappers. Counts, error categories, and boolean classifications
are scalar facts, not relationship-bearing objects. Value-like results require
no holder back-pointers. No actual class inheritance is introduced here.

The Edition 1 record reports image inspection of all three rendered figures.
This is historical evidence, not a fresh Edition 2 rendering review. Final
chapter page-scale layout inspection remains pending; image inspection alone
does not establish print-page legibility.
