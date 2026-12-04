package std.io

// Native state owns one DIR stream and captures errors before any Lyric work.
extern "C" opaque NativeDirectory
struct NativeDirectoryStep {
    tag: i32
    category: i32
    length: u64
    kind: i32
}
extern "C" func lyric_directory_open(path: [u8]) -> ptr<NativeDirectory>
extern "C" func lyric_directory_error(state: ptr<NativeDirectory>) -> i32
extern "C" func lyric_directory_next(state: ptr<NativeDirectory>) -> NativeDirectoryStep
extern "C" func lyric_directory_copy(state: ptr<NativeDirectory>, bytes: ref [u8]) -> i32
extern "C" func lyric_directory_close(state: ptr<NativeDirectory>) -> i32

func directory_error(category: i32) -> Status {
    if category == 1 { return Status.error(StatusCode.InvalidArgument, "Invalid directory path or request") }
    if category == 2 { return Status.error(StatusCode.NotFound, "Directory entry not found") }
    if category == 3 { return Status.error(StatusCode.PermissionDenied, "Directory permission denied") }
    if category == 4 { return Status.error(StatusCode.ResourceExhausted, "Directory resources exhausted") }
    return Status.error(StatusCode.Unknown, "Native directory operation failed")
}

// Value-like snapshot: name bytes are independent of the stream's next read.
// Symlinks are never classified by following their target.
pub struct DirectoryEntry {
    pub name: [u8]
    pub is_directory: bool
    pub is_symlink: bool
}
pub enum DirectoryStep {
    Entry(entry: DirectoryEntry);
    End;
}

ffi func close_directory_state(state: ptr<NativeDirectory>) -> Status {
    let category = lyric_directory_close(state)
    if category != 0 { return directory_error(category) }
    return Status.ok()
}

// Copies share one stream cursor and closed state, not independent cursors.
pub value class Directory {
    state: ptr<NativeDirectory>

    func Directory(self, state: ptr<NativeDirectory>) {
        self.state = state
    }

    // Skips dot entries. Copies the native name before any subsequent read.
    // Ordering is unspecified. End is distinct from an error and from closed.
    pub ffi func next(self) -> Result<DirectoryStep> {
        if self.state == null {
            return Status.error(StatusCode.FailedPrecondition, "Directory is closed")
        }
        let native = lyric_directory_next(self.state)
        if native.category != 0 { return directory_error(native.category) }
        if native.tag == 0 { return DirectoryStep.End }
        var bytes: [u8] = []
        bytes.resize(native.length)
        let copied = lyric_directory_copy(self.state, ref bytes)
        if copied != 0 { return directory_error(copied) }
        return DirectoryStep.Entry(DirectoryEntry {
            name: bytes,
            is_directory: native.kind == 1,
            is_symlink: native.kind == 2
        })
    }

    // Clears ownership before closing; no retry or second close after errors.
    pub func close(self) -> Status {
        if self.state == null { return Status.ok() }
        let resource = self.state
        self.state = null
        return close_directory_state(resource)
    }

    final func finish(self) {
        if self.state != null {
            let resource = self.state
            self.state = null
            let _ = close_directory_state(resource)
        }
    }
}

// Embedded NUL is rejected. A failed native open is freed, never published.
pub ffi func open_directory(path: const ref [u8]) -> Result<Directory> {
    let resource = lyric_directory_open(path)
    if resource == null {
        return Status.error(StatusCode.ResourceExhausted, "Directory state allocation failed")
    }
    let category = lyric_directory_error(resource)
    if category != 0 {
        let _ = lyric_directory_close(resource)
        return directory_error(category)
    }
    return Directory(resource)
}
