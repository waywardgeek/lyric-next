package std.io

// A small POSIX file API with read-only open and exclusive creation. The native descriptor never escapes File.
struct NativeOpen {
    descriptor:i32
    error:i32
}
struct NativeRead {
    count:u64
    error:i32
}
struct NativeWrite {
    count:u64
    error:i32
}
// Value-like progress report: failure retains the prefix already written.
// Callers must inspect status; this is not the canonical Result type.
pub struct WriteProgress {
    pub written:u64
    pub status:Status
}
extern "C" func lyric_file_open(path:[u8], mode:i32)->NativeOpen;
extern "C" func lyric_file_read(descriptor:i32, bytes:ref [u8])->NativeRead;
extern "C" func lyric_file_write(descriptor:i32, bytes:const ref [u8], offset:u64)->NativeWrite;
extern "C" func lyric_file_close(descriptor:i32)->i32;

// Copies share this owner, not independently closeable copies of its descriptor.
// -1 means closed. Explicit close reports failure; finalization cannot do so.
pub value class File {
    descriptor:i32
    // Adopt the successfully opened descriptor; this owner alone closes it.
    func File(self, descriptor:i32) {
        self.descriptor = descriptor
    }

    pub ffi func read(self, bytes:ref [u8])->Result<u64> {
        if self.descriptor < 0 {
            return Result<u64>.Err(Status.error(StatusCode.FailedPrecondition, "file is closed"))
        }
        let outcome = lyric_file_read(self.descriptor, ref bytes)
        if outcome.error != 0 {
            return Result<u64>.Err(file_error(outcome.error))
        }
        return Result<u64>.Ok(outcome.count)
    }

    // One synchronous attempt: a successful count may be short. No retry policy.
    pub ffi func write_once(self, bytes:const ref [u8])->Result<u64> {
        if self.descriptor < 0 {
            return Result<u64>.Err(Status.error(StatusCode.FailedPrecondition, "file is closed"))
        }
        let outcome = lyric_file_write(self.descriptor, ref bytes, 0)
        if outcome.error != 0 {
            return Result<u64>.Err(file_error(outcome.error))
        }
        return Result<u64>.Ok(outcome.count)
    }

    // Complete the buffer or return the successful prefix and the first failure.
    pub func write_all(self, bytes:const ref [u8])->WriteProgress {
        if self.descriptor < 0 {
            return WriteProgress{written: 0, status: Status.error(
                StatusCode.FailedPrecondition, "file is closed")}
        }
        return write_all_descriptor(self.descriptor, ref bytes)
    }

    pub func close(self)->Status {
        if self.descriptor < 0 {
            return Status.ok()
        }
        let descriptor = self.descriptor
        // Consume ownership before the attempt: never retry a possibly reused fd.
        self.descriptor = -1
        return close_descriptor(descriptor)
    }

    final func finish(self) {
        // Do not pass this finalizing owner through an ordinary counted receiver.
        // The helper receives only the descriptor and makes one close attempt.
        if self.descriptor >= 0 {
            let descriptor = self.descriptor
            self.descriptor = -1
            let _ = close_descriptor(descriptor)
        }
    }
}

// Borrows the descriptor; this helper neither owns nor closes it.
// Offset selection stays inside the checked native boundary until borrowed
// array windows are implemented. The loop and recovery policy stay in Lyric.
ffi func write_all_descriptor(descriptor:i32, bytes:const ref [u8])->WriteProgress {
    var written:u64 = 0
    let total = len(bytes)
    while written < total {
        let outcome = lyric_file_write(descriptor, ref bytes, written)
        if outcome.error != 0 {
            return WriteProgress{written: written, status: file_error(outcome.error)}
        }
        if outcome.count == 0 {
            return WriteProgress{written: written, status: Status.error(
                StatusCode.Unavailable, "native write made no progress")}
        }
        // Check before addition: a broken adapter must not wrap the count.
        if outcome.count > total - written {
            return WriteProgress{written: written, status: Status.error(
                StatusCode.Internal, "native write returned an invalid count")}
        }
        written = written + outcome.count
    }
    return WriteProgress{written: written, status: Status.ok()}
}

ffi func close_descriptor(descriptor:i32)->Status {
    let error = lyric_file_close(descriptor)
    if error != 0 {
        return file_error(error)
    }
    return Status.ok()
}

pub ffi func open_file(path:const ref [u8])->Result<File> {
    let outcome = lyric_file_open(path, 0)
    if outcome.error != 0 {
        return Result<File>.Err(file_error(outcome.error))
    }
    return Result<File>.Ok(File(outcome.descriptor))
}

// Create a write-only file; an existing path is never truncated or replaced.
pub ffi func create_file(path:const ref [u8])->Result<File> {
    let outcome = lyric_file_open(path, 1)
    if outcome.error != 0 {
        return Result<File>.Err(file_error(outcome.error))
    }
    return Result<File>.Ok(File(outcome.descriptor))
}

func file_error(error:i32)->Status {
    if error == 1 {
        return Status.error(StatusCode.InvalidArgument, "invalid native file request")
    }
    if error == 2 {
        return Status.error(StatusCode.OutOfRange, "native file request exceeds supported range")
    }
    if error == 3 {
        return Status.error(StatusCode.Unavailable, "native file operation interrupted or would block")
    }
    if error == 4 {
        return Status.error(StatusCode.NotFound, "file or path component not found")
    }
    if error == 5 {
        return Status.error(StatusCode.PermissionDenied, "file access denied")
    }
    if error == 6 {
        return Status.error(StatusCode.ResourceExhausted, "native file resources exhausted")
    }
    if error == 9 {
        return Status.error(StatusCode.FailedPrecondition, "native pipe has no reader")
    }
    if error == 8 {
        return Status.error(StatusCode.AlreadyExists, "file already exists")
    }
    return Status.error(StatusCode.Unknown, "native file operation failed")
}
