package main

// Practical bounded recursive traversal, not a filesystem snapshot or sandbox.
// A concurrent rename/replacement can change what a later path-based open sees.
// Directory symlinks observed by next() are printed but never descended into.
// The root itself is explicitly supplied by the caller and may be a symlink.
// Output order follows native enumeration; byte paths are not text-normalized.
func walk_directory(path: const ref [u8], remaining_depth: u64) -> Status {
    let directory = std.io.open_directory(ref path)?
    var done = false
    while !done {
        let step = directory.next()?
        match step {
            std.io.DirectoryStep.Entry(entry) => {
                // Explicit copy creates a writable independent child path.
                var child = copy path
                child.push(47)
                for byte in entry.name {
                    child.push(byte)
                }
                println(child)
                if entry.is_directory {
                    if remaining_depth == 0 {
                        return Status.error(StatusCode.OutOfRange, "Directory traversal depth limit reached")
                    }
                    walk_directory(ref child, remaining_depth - 1)?
                }
            }
            std.io.DirectoryStep.End => { done = true }
        }
    }
    return directory.close()
}
