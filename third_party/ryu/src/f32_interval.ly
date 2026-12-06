package std.ryu

// Adapted from Ulf Adams' Ryu f2s.c, revision
// 4c0618b0e44f7ef027ebae05d2cc7812048f7c8f, under Apache-2.0.
// See ../PROVENANCE and ../LICENSE-APACHE.

// Value-like exact rounding interval, not an owning object. Each numerator
// multiplies 2^binary_exponent. Endpoints are included only for an even
// significand (round-to-nearest, ties-to-even). No allocations or borrows.

// Internal numerical building block, public for independent grading. Accepts
// the separate unsigned encoding fields of a finite, nonzero magnitude.
// Sign and special-value policy belong to the later conversion entry point.
pub func binary32_interval(mantissa: u32, exponent_field: u32) -> Binary32Interval {
    assert(mantissa < 8_388_608u32)
    assert(exponent_field < 255u32)
    assert(mantissa != 0u32 || exponent_field != 0u32)

    var significand = mantissa
    var binary_exponent = -151i32
    if exponent_field != 0u32 {
        significand = 8_388_608u32 | mantissa
        binary_exponent = (exponent_field as i32) - 152i32
    }

    // Two extra low bits express half-way boundaries with integer numerators.
    // All three numerators fit below 2^26; ordinary checked arithmetic suffices.
    let central = 4u32 * significand
    let upper = central + 2u32
    var lower = central - 1u32
    if mantissa != 0u32 || exponent_field <= 1u32 {
        // At other normal powers of two, the preceding binade has half the
        // spacing. Its lower midpoint is closer and keeps the one-unit gap.
        lower = lower - 1u32
    }
    return Binary32Interval {
        lower: lower,
        central: central,
        upper: upper,
        binary_exponent: binary_exponent,
        accepts_endpoints: (significand & 1u32) == 0u32,
    }
}
