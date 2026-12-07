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

    // Static factories construct values; they do not allocate a Status object.
    pub func ok() -> Status {
        return Status { details: null }
    }

    pub func error(code: StatusCode, message: [u8]) -> Status {
        assert(!(code is StatusCode.Ok))
        return Status { details: ErrorDetails(code, message) }
    }

    // Queries borrow existing storage read-only, including immutable match
    // bindings. Callers acquire it explicitly: (const ref status).is_ok().
    pub func is_ok(self: const ref Status) -> bool {
        return self.details == null
    }

    pub func code(self: const ref Status) -> StatusCode {
        if self.details == null {
            return StatusCode.Ok
        }
        return self.details!.code
    }

    // Array value semantics return an independent message, not writable access
    // to shared error details. Success has an empty diagnostic message.
    pub func message(self: const ref Status) -> [u8] {
        if self.details == null {
            return []
        }
        return copy self.details!.message
    }
}

// Success comes first so its ordinary enum ordinal is zero. Canonical
// propagation and Err(OK) enforcement are compiler obligations.
pub enum Result<T> {
    Ok(value:T);
    Err(error:Status);
}
