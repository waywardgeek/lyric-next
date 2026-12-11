# HashIndex traversal for Chapter 4

Bill authorized the library addition after inspection established that the owning
scope index exposed no child enumeration. Preserve the scope-to-symbol HashIndex;
do not add a parallel membership list or reconstruct declarations from syntax.

## API and algorithm

- Parent `get_first()` scans occupied controls beginning at slot zero.
- Child `get_next()` uses its existing slot backlink and scans from slot + 1.
- A private `find_from` holds the shared scanning algorithm; it changes no state.
- Empty/end/detached results are null. No snapshot or extra membership is created.
- Enumeration is unordered and O(table capacity) for a complete walk. No timing
  parity is claimed. Parent and child lifetimes and membership must remain fixed;
  keys must not change. Non-key payload updates are permitted. These preconditions
  are documented, not enforced by a new mutation counter or iterator object.

## Inputs and verification

Original approved input remains unchanged at
`/Users/bill/projects/lyric-selfhost-pilot/bootstrap-repairs/ch04-counted-participants/after`.
New input is
`/Users/bill/projects/lyric-selfhost-pilot/bootstrap-repairs/ch04-hash-enumeration/after`.
Use its `Lyric.dll` via `LYRIC_BOOTSTRAP` for subsequent Edition 2 builds.
The DLL SHA256 remains
`1bbe3b13894cdc1b080dfb1723b061129e58f3b05d931aa437ab5461b0dd93e9`.
A complete file inventory comparison found exactly one changed path:
`stdlib/relations-hash-index.ly`; the sibling `after-sha256.json` records all hashes.

Command (repository root):

```sh
python3 graders/ch32/hash_index.py \
  /Users/bill/.local/share/ensemble-dotnet10/dotnet \
  /Users/bill/projects/lyric-selfhost-pilot/bootstrap-repairs/ch04-hash-enumeration/after/Lyric.dll
```

Job 5155 exited zero: six execution cases, each at O0 and O2, and four
rejection cases passed. Saved stderr is empty. Receipts live in the new input's
sibling `evidence/hash-index.{stdout,stderr,status}`. Existing cases are unchanged;
the added regression forces collisions/growth and removes two entries before
checking each survivor's visit flag, count, sum, backlink and lookup. It does not
mutate membership during enumeration. The reused runner prints "tuple" in its
summary; that inherited label is unchanged. An attempted local wording replacement
had no matching text and changed nothing; the reported counts above describe the
actual hash-index cases.

Chapter 4 body checking, branch joins and public semantic verification remain
unfinished. This result verifies the library increment, not those consumers.
