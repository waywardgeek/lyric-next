// Copyright 2018 Ulf Adams
// Apache-2.0; see ../LICENSE-APACHE. Adapted from pinned Ryu d2s.c,
// revision 4c0618b0e44f7ef027ebae05d2cc7812048f7c8f.
package std.ryu

// Value-like positive decimal: significand * 10^exponent. This is the numerical
// result, not a rendering policy. Sign and special encodings are handled later.

// Finite nonzero binary64 magnitude, supplied as exact encoding fields. Returns
// the nearest shortest decimal in its round-to-nearest/ties-even interval.
// Deliberately uses single-digit removal, not the optional two-digit shortcut.
pub func shortest64(mantissa: u64, exponent_field: u32) -> Decimal64 {
    let state = decimal64_interval(mantissa, exponent_field)
    var lower = state.lower
    var central = state.central
    var upper = state.upper
    var lower_zeros = state.lower_trailing_zeros
    var central_zeros = state.central_trailing_zeros
    var last_digit = state.last_removed_digit as u64
    var removed = 0i32
    var round_up = false

    if lower_zeros || central_zeros {
        while upper / 10u64 > lower / 10u64 {
            lower_zeros = lower_zeros && lower % 10u64 == 0u64
            central_zeros = central_zeros && last_digit == 0u64
            last_digit = central % 10u64
            central = central / 10u64
            upper = upper / 10u64
            lower = lower / 10u64
            removed += 1i32
        }
        if lower_zeros {
            // An included exact lower endpoint can survive additional removal
            // even after the general open-interval quotient test stops.
            while lower % 10u64 == 0u64 {
                central_zeros = central_zeros && last_digit == 0u64
                last_digit = central % 10u64
                central = central / 10u64
                upper = upper / 10u64
                lower = lower / 10u64
                removed += 1i32
            }
        }
        if central_zeros && last_digit == 5u64 && central % 2u64 == 0u64 {
            // Exact halfway tail: an even retained significand rounds down.
            last_digit = 4u64
        }
        round_up = ((central == lower && (!state.accepts_endpoints || !lower_zeros)) || last_digit >= 5u64)
    } else {
        while upper / 10u64 > lower / 10u64 {
            last_digit = central % 10u64
            central = central / 10u64
            upper = upper / 10u64
            lower = lower / 10u64
            removed += 1i32
        }
        round_up = central == lower || last_digit >= 5u64
    }
    if round_up {
        central = central + 1u64
    }
    return Decimal64 {
        significand: central,
        exponent: state.decimal_exponent + removed,
    }
}
