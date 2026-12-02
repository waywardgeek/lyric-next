package std

// Recovery categories are closed. Messages describe failures for people;
// callers must not parse them to decide how to recover.
pub enum StatusCode {
    Ok;
    Cancelled;
    Unknown;
    InvalidArgument;
    OutOfRange;
    NotFound;
    AlreadyExists;
    PermissionDenied;
    Unauthenticated;
    ResourceExhausted;
    DeadlineExceeded;
    FailedPrecondition;
    Aborted;
    Unavailable;
    Unimplemented;
    Internal;
    DataLoss;
}

// Private counted storage shares diagnostic ownership across Status copies.
// No public operation mutates these fields after construction.
value class ErrorDetails {
    code: StatusCode
    message: [u8]

    func ErrorDetails(self, code: StatusCode, message: [u8]) {
        self.code = code
        self.message = message
    }
}

// A null details handle means success and requires no error allocation.
// The field is private: external code cannot manufacture error details.
pub struct Status {
    details: ErrorDetails?
}

pub func status_ok() -> Status {
    return Status { details: null }
}

pub func status_error(code: StatusCode, message: [u8]) -> Status {
    assert(!(code is StatusCode.Ok))
    return Status { details: ErrorDetails(code, message) }
}

pub func status_is_ok(value: Status) -> bool {
    return value.details == null
}

pub func status_code(value: Status) -> StatusCode {
    if value.details == null {
        return StatusCode.Ok
    }
    return value.details!.code
}

// Array value semantics return an independent message, not writable access
// to the shared error details. Success has an empty diagnostic message.
pub func status_message(value: Status) -> [u8] {
    if value.details == null {
        return []
    }
    return value.details!.message
}

// Success comes first so its ordinary enum ordinal is zero. Canonical
// propagation and Err(OK) enforcement are compiler obligations.
pub enum Result<T> {
    Ok(value:T);
    Err(error:Status);
}
