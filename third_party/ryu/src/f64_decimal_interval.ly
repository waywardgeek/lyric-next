// Copyright 2018 Ulf Adams
// Apache-2.0; see ../LICENSE-APACHE and ../PROVENANCE.md.
// Adapted from d2d in pinned Ryu d2s.c; integer state, not rendered text.
package std.ryu

// Value-like interval and rounding state; no references or owned buffers.

// Nonzero values only. Repeated division terminates in at most 27 factors
// for any u64, even if an enormous exponent is requested.
pub func multiple_of_power_of_5_64(input: u64, exponent: u32) -> bool {
    assert(input != 0u64)
    var remaining = input
    var removed: u32 = 0
    while removed < exponent {
        if remaining % 5u64 != 0u64 {
            return false
        }
        remaining = remaining / 5u64
        removed += 1
    }
    return true
}

pub func multiple_of_power_of_2_64(input: u64, exponent: u32) -> bool {
    assert(exponent < 64u32)
    let mask = (1u64 << exponent) - 1u64
    return (input & mask) == 0u64
}

// Positive finite nonzero magnitude fields, before decimal digit removal.
// Bounds are scaled separately for clarity; no shared-endpoint optimization.
pub func decimal64_interval(mantissa: u64, exponent_field: u32) -> Decimal64Interval {
    assert(mantissa < 4_503_599_627_370_496u64)
    assert(exponent_field < 2047u32)
    assert(mantissa != 0u64 || exponent_field != 0u32)
    var significand = mantissa
    var binary_exponent: i32 = -1076
    if exponent_field != 0u32 {
        significand += 4_503_599_627_370_496u64
        binary_exponent = (exponent_field as i32) - 1077
    }
    let accepts_endpoints = (significand & 1u64) == 0u64
    let central_binary = 4u64 * significand
    let upper_binary = central_binary + 2u64
    var lower_binary = central_binary - 1u64
    let symmetric = mantissa != 0u64 || exponent_field <= 1u32
    if symmetric {
        lower_binary -= 1u64
    }
    var lower: u64 = 0
    var central: u64 = 0
    var upper: u64 = 0
    var decimal_exponent: i32 = 0
    var lower_exact = false
    var central_exact = false
    if binary_exponent >= 0 {
        var q = log10_pow2(binary_exponent as u32)
        if binary_exponent > 3 {
            q -= 1u32
        }
        decimal_exponent = q as i32
        let scale = 125u32 + pow5_bits(q) - 1u32
        let shift = ((q as i32) - binary_exponent + (scale as i32)) as u32
        lower = mul_double_inverse(lower_binary, q, shift)
        central = mul_double_inverse(central_binary, q, shift)
        upper = mul_double_inverse(upper_binary, q, shift)
        if q <= 21u32 {
            if central_binary % 5u64 == 0u64 {
                central_exact = multiple_of_power_of_5_64(central_binary, q)
            } else {
                if accepts_endpoints {
                    lower_exact = multiple_of_power_of_5_64(lower_binary, q)
                } else {
                    if multiple_of_power_of_5_64(upper_binary, q) {
                        upper -= 1u64
                    }
                }
            }
        }
    } else {
        let magnitude = (-binary_exponent) as u32
        var q = log10_pow5(magnitude)
        if magnitude > 1u32 {
            q -= 1u32
        }
        decimal_exponent = (q as i32) + binary_exponent
        let index = magnitude - q
        let scale = (pow5_bits(index) as i32) - 125
        let shift = ((q as i32) - scale) as u32
        lower = mul_double_power(lower_binary, index, shift)
        central = mul_double_power(central_binary, index, shift)
        upper = mul_double_power(upper_binary, index, shift)
        if q <= 1u32 {
            central_exact = true
            if accepts_endpoints {
                lower_exact = symmetric
            } else {
                upper -= 1u64
            }
        } else {
            if q < 63u32 {
                central_exact = multiple_of_power_of_2_64(central_binary, q)
            }
        }
    }
    return Decimal64Interval {
        lower: lower,
        central: central,
        upper: upper,
        decimal_exponent: decimal_exponent,
        accepts_endpoints: accepts_endpoints,
        lower_trailing_zeros: lower_exact,
        central_trailing_zeros: central_exact,
        last_removed_digit: 0u32,
    }
}
