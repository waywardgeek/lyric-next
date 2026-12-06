// Adapted from Ulf Adams' Ryu f2s_intrinsics.h, pinned revision
// 4c0618b0e44f7ef027ebae05d2cc7812048f7c8f. Apache-2.0; see ../LICENSE.
package std.ryu

// Scale using the upward-rounded inverse factor. The caller selects the
// exponent and shift from the conversion interval; mul_shift_32 checks bounds.
pub func mul_pow5_inv_div_pow2(m: u32, exponent: u32, shift: u32) -> u32 {
    assert(exponent < 55u32)
    let factor = const ref float_pow5_inv_split[exponent]
    return mul_shift_32(m, factor, shift)
}

// Scale using the truncated power factor. Borrow just one static element:
// ordinary value indexing would unnecessarily copy the table first.
pub func mul_pow5_div_pow2(m: u32, exponent: u32, shift: u32) -> u32 {
    assert(exponent < 47u32)
    let factor = const ref float_pow5_split[exponent]
    return mul_shift_32(m, factor, shift)
}
