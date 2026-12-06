package std.ryu

// floor(m * (low + middle*2^64 + high*2^128) / 2^shift) mod 10^9.
// This is Ryu's three-product assembly followed by an exact reciprocal
// reduction expressed with portable full-width multiplication. All u64 factors and
// numerators are supported; shift is restricted to upstream's 128..180.
pub func mul_shift_mod_billion(m: u64, low: u64, middle: u64, high: u64, shift: u32) -> u32 {
    assert(shift >= 128 && shift <= 180)
    let first = multiply_wide(m, low)
    let second = multiply_wide(m, middle)
    let third = multiply_wide(m, high)
    let middle_sum = second.low !+ first.high
    var carry: u64 = 0
    if middle_sum < second.low {
        carry = 1
    }
    // The high half of a u64*u64 product is <= 2^64-2, so +carry fits.
    let upper_addend = second.high + carry
    let upper_low = third.low !+ upper_addend
    var upper_high = third.high
    if upper_low < third.low {
        upper_high += 1
    }
    let distance = shift - 128
    var shifted_low = upper_low
    var shifted_high = upper_high
    if distance != 0 {
        shifted_low = shift_wide_low(WideProduct { low: upper_low, high: upper_high }, distance)
        shifted_high = upper_high >> distance
    }
    // Reduce the assembled 128-bit value with an exact reciprocal quotient.
    // The helper below documents its full-domain proof and deliberate wrapping.
    return precision_mod_billion(shifted_low, shifted_high)
}

// Full-domain unsigned 128-bit remainder, adapted from upstream d2fixed.c's
// uint128_mod1e9/umul256 reciprocal method. This is not restricted to float
// significands: low + high*2^64 may be any unsigned 128-bit integer v.
//
// K = ceil(2^157 / 1e9) = 0x89705f4136b4a59731680a88f8953031.
// K*1e9 - 2^157 = 8432128 < 2^29. Thus the positive approximation error
// v*(K/2^157 - 1/1e9) is strictly below 1/1e9 for v < 2^128.
// Fractional parts of v/1e9 are multiples of 1/1e9, so the approximation
// cannot reach the next integer: floor(v*K/2^157) is the exact quotient.
func precision_mod_billion(low: u64, high: u64) -> u32 {
    let reciprocal_low: u64 = 3560107088838733873
    let reciprocal_high: u64 = 9903520314283042199
    let bottom = multiply_wide(low, reciprocal_low)
    let left = multiply_wide(low, reciprocal_high)
    let right = multiply_wide(high, reciprocal_low)

    // Column one contains three words. Preserve both possible carry bits
    // before forming column two, the low word of the upper 128 product bits.
    var column = bottom.high !+ left.low
    var carry: u64 = 0
    if column < bottom.high {
        carry = carry + 1
    }
    let previous = column
    column = column !+ right.low
    if column < previous {
        carry = carry + 1
    }

    var upper_low = high !* reciprocal_high
    upper_low = upper_low !+ left.high
    upper_low = upper_low !+ right.high
    upper_low = upper_low !+ carry

    // Only quotient bits 0..31 are needed. Higher product words cannot affect
    // these bits after shifting by 29. Compute the final subtraction modulo
    // 2^32; the true remainder is below 1e9, so these low bits are the answer.
    let quotient_low = ((upper_low >> 29) & 4294967295) as u32
    let input_low = (low & 4294967295) as u32
    return input_low !- (quotient_low !* 1000000000)
}
