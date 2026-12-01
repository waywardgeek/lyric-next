package example.counter

// Common declares the complete state and public contract, but no algorithms.
pub class Counter {
    value:i32;
    pub func Counter(self);
    pub func add(self, amount:i32);
    pub func read(self) -> i32;
}
