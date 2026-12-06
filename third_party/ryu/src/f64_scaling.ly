// Copyright 2018 Ulf Adams
// Apache-2.0; see ../LICENSE-APACHE and ../PROVENANCE.md.
package std.ryu

// Numerical building blocks, not the final consumer formatting API.
// Borrow only the selected static tuple; no table value copy or allocation.
pub func mul_double_inverse(m: u64, index: u32, shift: u32) -> u64 {
    assert(index < 342u32)
    let factor = const ref double_inverse_factors[index]
    return mul_shift_64(m, factor.0, factor.1, shift)
}

pub func mul_double_power(m: u64, index: u32, shift: u32) -> u64 {
    assert(index < 326u32)
    let factor = const ref double_power_factors[index]
    return mul_shift_64(m, factor.0, factor.1, shift)
}
