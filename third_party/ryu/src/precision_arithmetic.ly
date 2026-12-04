package ryu

// floor(m * (low + middle*2^64 + high*2^128) / 2^shift) mod 10^9.
// This is Ryu's three-product assembly, with portable base-2^32 reduction
// replacing platform-specific reciprocal multiplication. All u64 factors and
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
    // Each step's remainder is <10^9; multiplying it by 2^32 and adding
    // a 32-bit limb fits u64. No unchecked integer arithmetic is needed.
    var remainder = (shifted_high >> 32u32) % 1_000_000_000u64
    remainder = ((remainder << 32u32) + (shifted_high & 4_294_967_295u64)) % 1_000_000_000u64
    remainder = ((remainder << 32u32) + (shifted_low >> 32u32)) % 1_000_000_000u64
    remainder = ((remainder << 32u32) + (shifted_low & 4_294_967_295u64)) % 1_000_000_000u64
    return remainder as u32
}
