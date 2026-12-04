// Copyright 2018 Ulf Adams
// Licensed under Apache-2.0; see ../LICENSE-APACHE and ../PROVENANCE.md.
// Adapted from portable umul128 in pinned Ryu d2s_intrinsics.h,
// revision 4c0618b0e44f7ef027ebae05d2cc7812048f7c8f.
package ryu

// Value-like exact unsigned product, low + high * 2^64. No owned resources.

// Full-domain 64-by-64 multiplication. Every partial product and carry sum
// fits u64. Only low-limb extraction intentionally discards bits.
pub func multiply_wide(left: u64, right: u64) -> WideProduct {
    let left_low = (left !as u32) as u64
    let left_high = left >> 32u32
    let right_low = (right !as u32) as u64
    let right_high = right >> 32u32
    let bottom = left_low * right_low
    let cross_left = left_high * right_low
    let cross_right = left_low * right_high
    let top = left_high * right_high

    // Adding a 32-bit carry to a product of two 32-bit limbs cannot overflow.
    let middle_first = cross_left + (bottom >> 32u32)
    let middle_second = cross_right + ((middle_first !as u32) as u64)
    let upper = top + (middle_first >> 32u32) + (middle_second >> 32u32)
    let lower = (((middle_second !as u32) as u64) << 32u32) | ((bottom !as u32) as u64)
    return WideProduct { low: lower, high: upper }
}

// Return the LOW 64 bits after shifting the pair right by 1..63 bits.
// This is not a checked conversion of the whole remaining wide value.
// Callers that need a fitting result must establish high >> distance == 0.
pub func shift_wide_low(product: WideProduct, distance: u32) -> u64 {
    assert(distance > 0u32)
    assert(distance < 64u32)
    return (product.high << (64u32 - distance)) | (product.low >> distance)
}

// Exact floor(m * (factor_low + factor_high * 2^64) / 2^shift).
// The numerator is at most 55 bits; shift is 65..127 and the result must
// fit u64. These are checked preconditions, not silently truncated results.
pub func mul_shift_64(m: u64, factor_low: u64, factor_high: u64, shift: u32) -> u64 {
    assert(m < 36_028_797_018_963_968u64)
    assert(shift > 64u32)
    assert(shift < 128u32)
    let lower_product = multiply_wide(m, factor_low)
    let upper_product = multiply_wide(m, factor_high)
    // The omitted lowest limb cannot affect a floor after a shift over 64.
    let middle = lower_product.high !+ upper_product.low
    var highest = upper_product.high
    if middle < lower_product.high {
        highest += 1
    }
    let remaining_shift = shift - 64u32
    assert((highest >> remaining_shift) == 0u64)
    return shift_wide_low(WideProduct { low: middle, high: highest }, remaining_shift)
}
