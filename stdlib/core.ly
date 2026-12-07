package std

// Structural contracts: implementations are selected statically from the
// concrete type's methods. These declarations do not introduce runtime dispatch.
pub interface Equatable<T> {
    pub func T.equals(self, other:T) -> bool;
}

pub interface Comparable<T> extends Equatable<T> {
    pub func T.less(self, other:T) -> bool;
}

// Equal values must have equal hashes; unequal values may collide.
// Implementations must also supply the inherited equality operation.
pub interface Hashable<T> extends Equatable<T> {
    pub func T.get_hash(self) -> u64;
}

pub interface Numeric<T> {
    pub func T.zero() -> T;
    pub func T.one() -> T;
    pub func T.add(self, other:T) -> T;
    pub func T.mul(self, other:T) -> T;
}
