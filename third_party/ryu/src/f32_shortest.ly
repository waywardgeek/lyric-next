// Copyright 2018 Ulf Adams
// Apache-2.0; see ../LICENSE-APACHE. Adapted from pinned Ryu f2s.c,
// revision 4c0618b0e44f7ef027ebae05d2cc7812048f7c8f.
package std.ryu

// Value-like positive decimal: significand * 10^exponent. This is the numerical
// result, not a rendering policy. Sign and special encodings are handled later.

// Finite nonzero binary32 magnitude, supplied as exact encoding fields. Returns
// the nearest shortest decimal in its round-to-nearest/ties-even interval.
pub func shortest32(mantissa: u32, exponent_field: u32) -> Decimal32 {
    let state = decimal32_interval(mantissa, exponent_field)
    var lower = state.lower
    var central = state.central
    var upper = state.upper
    var lower_zeros = state.lower_trailing_zeros
    var central_zeros = state.central_trailing_zeros
    var last_digit = state.last_removed_digit
    var removed = 0i32
    var round_up = false

    if lower_zeros || central_zeros {
        while upper / 10u32 > lower / 10u32 {
            lower_zeros = lower_zeros && lower % 10u32 == 0u32
            central_zeros = central_zeros && last_digit == 0u32
            last_digit = central % 10u32
            central = central / 10u32
            upper = upper / 10u32
            lower = lower / 10u32
            removed += 1i32
        }
        if lower_zeros {
            // An included exact lower endpoint can survive additional removal
            // even after the general open-interval quotient test stops.
            while lower % 10u32 == 0u32 {
                central_zeros = central_zeros && last_digit == 0u32
                last_digit = central % 10u32
                central = central / 10u32
                upper = upper / 10u32
                lower = lower / 10u32
                removed += 1i32
            }
        }
        if central_zeros && last_digit == 5u32 && central % 2u32 == 0u32 {
            // Exact halfway tail: an even retained significand rounds down.
            last_digit = 4u32
        }
        round_up = ((central == lower && (!state.accepts_endpoints || !lower_zeros)) || last_digit >= 5u32)
    } else {
        while upper / 10u32 > lower / 10u32 {
            last_digit = central % 10u32
            central = central / 10u32
            upper = upper / 10u32
            lower = lower / 10u32
            removed += 1i32
        }
        round_up = central == lower || last_digit >= 5u32
    }
    if round_up {
        central = central + 1u32
    }
    return Decimal32 {
        significand: central,
        exponent: state.decimal_exponent + removed,
    }
}
