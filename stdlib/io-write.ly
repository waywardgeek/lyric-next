package std.io

// The descriptor is borrowed. This operation neither owns nor closes it.
// The const reference borrows caller storage without an array-value copy.
// The inner foreign call exposes those same bytes only during the synchronous call.
// NativeWrite is shared with the owned File adapter.
extern "C" func lyric_posix_write(fd:i32, bytes:[u8])->NativeWrite;

// One operating-system write, not write-all. A successful short count is useful
// progress: the caller decides how and when to send the remaining bytes.
pub ffi func write_once(fd:i32, bytes:const ref [u8])->Result<u64> {
    let outcome = lyric_posix_write(fd, bytes)
    if outcome.error == 0 { return Result<u64>.Ok(outcome.count) }
    if outcome.error == 1 {
        return Result<u64>.Err(Status.error(StatusCode.InvalidArgument, "invalid write descriptor or request"))
    }
    if outcome.error == 2 {
        return Result<u64>.Err(Status.error(StatusCode.OutOfRange, "write count exceeds native range"))
    }
    if outcome.error == 3 {
        return Result<u64>.Err(Status.error(StatusCode.Unavailable, "write interrupted or would block"))
    }
    if outcome.error == 4 {
        return Result<u64>.Err(Status.error(StatusCode.FailedPrecondition, "write pipe has no reader"))
    }
    if outcome.error == 5 {
        return Result<u64>.Err(Status.error(StatusCode.ResourceExhausted, "write storage exhausted"))
    }
    return Result<u64>.Err(Status.error(StatusCode.Unknown, "native write failed"))
}
