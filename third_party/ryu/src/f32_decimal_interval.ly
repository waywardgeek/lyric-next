// Copyright 2018 Ulf Adams
// Apache-2.0; see ../LICENSE-APACHE. Adapted from pinned Ryu f2s.c,
// revision 4c0618b0e44f7ef027ebae05d2cc7812048f7c8f.
package std.ryu

// Value-like digit-removal state. Trailing-zero flags are Ryu's guarded
// exactness state, not a general assertion that every false flag is inexact.

// Scale a finite nonzero magnitude using the verified static factors. The
// binary interval constructor checks encoding fields before any table lookup.
pub func decimal32_interval(mantissa: u32, exponent_field: u32) -> Decimal32Interval {
    let binary = binary32_interval(mantissa, exponent_field)
    var lower: u32
    var central: u32
    var upper: u32
    var decimal_exponent: i32
    var lower_trailing_zeros = false
    var central_trailing_zeros = false
    var last_removed_digit = 0u32

    if binary.binary_exponent >= 0i32 {
        let q = log10_pow2(binary.binary_exponent as u32)
        decimal_exponent = q as i32
        let k = 59i32 + (pow5_bits(q) as i32) - 1i32
        let shift = (-binary.binary_exponent + (q as i32) + k) as u32
        central = mul_pow5_inv_div_pow2(binary.central, q, shift)
        upper = mul_pow5_inv_div_pow2(binary.upper, q, shift)
        lower = mul_pow5_inv_div_pow2(binary.lower, q, shift)
        if q != 0u32 && (upper - 1u32) / 10u32 <= lower / 10u32 {
            // Recover the one earlier decimal digit without widening the
            // main interval to a 33-bit result.
            let previous_q = q - 1u32
            let previous_k = 59i32 + (pow5_bits(previous_q) as i32) - 1i32
            let previous_shift = (-binary.binary_exponent + (previous_q as i32) + previous_k) as u32
            last_removed_digit = mul_pow5_inv_div_pow2(binary.central, previous_q, previous_shift) % 10u32
        }
        if q <= 9u32 {
            if binary.central % 5u32 == 0u32 {
                central_trailing_zeros = multiple_of_power_of_5(binary.central, q)
            } else if binary.accepts_endpoints {
                lower_trailing_zeros = multiple_of_power_of_5(binary.lower, q)
            } else if multiple_of_power_of_5(binary.upper, q) {
                upper = upper - 1u32
            }
        }
    } else {
        let negative_exponent = (-binary.binary_exponent) as u32
        let power_q = log10_pow5(negative_exponent)
        decimal_exponent = (power_q as i32) + binary.binary_exponent
        let power_index = negative_exponent - power_q
        let power_k = (pow5_bits(power_index) as i32) - 61i32
        let power_shift = ((power_q as i32) - power_k) as u32
        central = mul_pow5_div_pow2(binary.central, power_index, power_shift)
        upper = mul_pow5_div_pow2(binary.upper, power_index, power_shift)
        lower = mul_pow5_div_pow2(binary.lower, power_index, power_shift)
        if power_q != 0u32 && (upper - 1u32) / 10u32 <= lower / 10u32 {
            // At power_index46 the guard is impossible (see the independent
            // table-bound check). Do not enlarge or clamp the table index.
            let next_index = power_index + 1u32
            let extra_shift = ((power_q as i32) - 1i32 - ((pow5_bits(next_index) as i32) - 61i32)) as u32
            last_removed_digit = mul_pow5_div_pow2(binary.central, next_index, extra_shift) % 10u32
        }
        if power_q <= 1u32 {
            central_trailing_zeros = true
            if binary.accepts_endpoints {
                lower_trailing_zeros = mantissa != 0u32 || exponent_field <= 1u32
            } else {
                upper = upper - 1u32
            }
        } else if power_q < 31u32 {
            central_trailing_zeros = multiple_of_power_of_2(binary.central, power_q - 1u32)
        }
    }
    return Decimal32Interval {
        lower: lower,
        central: central,
        upper: upper,
        decimal_exponent: decimal_exponent,
        accepts_endpoints: binary.accepts_endpoints,
        lower_trailing_zeros: lower_trailing_zeros,
        central_trailing_zeros: central_trailing_zeros,
        last_removed_digit: last_removed_digit,
    }
}
