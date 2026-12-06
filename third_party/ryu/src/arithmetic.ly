// Copyright 2018 Ulf Adams
// Licensed under the Apache License, Version 2.0 (see ../LICENSE-APACHE).
// Adapted from Ryu f2s_intrinsics.h, revision
// 4c0618b0e44f7ef027ebae05d2cc7812048f7c8f.
// Lyric adaptation: bounded float-to-string domain, checked intermediates,
// explicit low-word extraction, and checked result conversion. No C backend.
package std.ryu

// Return floor(m * factor / 2^shift) without a 96-bit integer type.
// Preconditions: m < 2^26, factor < 2^61, 33 <= shift <= 63,
// and the mathematical result fits u32. Violations are programming errors.
// This scalar operation owns no storage and performs no allocation.
pub func mul_shift_32(m: u32, factor: u64, shift: u32) -> u32 {
    assert(m < (1u32 << 26))
    assert(factor < (1u64 << 61))
    assert(shift > 32u32)
    assert(shift < 64u32)

    // This narrowing deliberately extracts low bits; all other arithmetic
    // remains checked. Widen before multiplying, not after a u32 product.
    let factor_low = factor !as u32
    let factor_high = factor >> 32
    let product_low = (m as u64) * (factor_low as u64)
    let product_high = (m as u64) * factor_high

    // Discarding at least 33 low product bits makes the low 32 irrelevant.
    // Bounds above imply this sum is below 2^55 + 2^26, well within u64.
    let upper = (product_low >> 32) + product_high
    let result = upper >> (shift - 32u32)
    return result as u32
}

// Test exact divisibility without constructing a potentially overflowing power.
// Domain: value is nonzero; exponent may be any u32, including zero.
// A nonzero u32 has at most thirteen factors of five, so even a very large
// exponent returns promptly when the remaining value is no longer divisible.
pub func multiple_of_power_of_5(value: u32, exponent: u32) -> bool {
    assert(value != 0u32)
    var remaining = value
    var removed = 0u32
    while removed < exponent {
        if remaining % 5u32 != 0u32 {
            return false
        }
        remaining = remaining / 5u32
        removed = removed + 1u32
    }
    return true
}

// Zero is divisible by every supported power. Exponent zero uses mask zero.
// Reject exponent 32 or greater before shifting a u32 by its width.
pub func multiple_of_power_of_2(value: u32, exponent: u32) -> bool {
    assert(exponent < 32u32)
    let mask = (1u32 << exponent) - 1u32
    return (value & mask) == 0u32
}

// Adapted from pinned ryu/common.h. These integer approximations are exact only
// on their stated domains; never remove the assertions merely because u32 fits.
// Bit length of 5^exponent, including bit length one for exponent zero.
pub func pow5_bits(exponent: u32) -> u32 {
    assert(exponent <= 3528u32)
    return ((exponent * 1217359u32) >> 19u32) + 1u32
}

// floor(log10(2^exponent)); exponent zero returns zero.
pub func log10_pow2(exponent: u32) -> u32 {
    assert(exponent <= 1650u32)
    return (exponent * 78913u32) >> 18u32
}

// floor(log10(5^exponent)); exponent zero returns zero.
pub func log10_pow5(exponent: u32) -> u32 {
    assert(exponent <= 2620u32)
    return (exponent * 732923u32) >> 20u32
}
