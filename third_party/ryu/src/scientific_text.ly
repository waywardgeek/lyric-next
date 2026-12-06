package std.ryu

// Scientific precision counts digits after the leading digit. Widening f32
// preserves its exact value for precision rounding (unlike shortest selection).
pub func scientific_f32(input: f32, precision: u32) -> [u8] {
    return scientific_f64(input as f64, precision)
}

pub func scientific_f64(input: f64, precision: u32) -> [u8] {
    return scientific64_bits(f64_bits(input), precision)
}

// Count a nonzero base-billion block's natural decimal width.
func decimal_block_width(block: u32) -> u32 {
    assert(block != 0)
    var quotient = block
    var count: u32 = 1
    while quotient >= 10 {
        quotient /= 10
        count += 1
    }
    return count
}

pub func scientific64_bits(encoding: u64, precision: u32) -> [u8] {
    let negative = (encoding >> 63u32) != 0
    let fraction = encoding & 4_503_599_627_370_495u64
    let field = ((encoding >> 52u32) & 2_047u64) as u32
    if field == 2_047 {
        if fraction != 0 {
            return "nan"
        }
        if negative {
            return "-inf"
        }
        return "inf"
    }
    var significand = fraction
    var binary_exponent: i32 = -1_074
    if field != 0 {
        significand += 4_503_599_627_370_496u64
        binary_exponent = field as i32 - 1_075
    }
    let significant_count = precision as u64 + 1u64
    let guard_count = significant_count + 1u64
    var digits: [u8] = []
    // Track the collected decimal digits separately from later output padding.
    var collected: u64 = 0
    // Exact binary64 decimal expansions terminate within 1074 fractional
    // places. Do not allocate the requested zero padding in this work buffer.
    digits.resize(128)
    var decimal_exponent: i32 = 0
    if binary_exponent >= -52 && significand != 0 {
        var group: u32 = 0
        if binary_exponent > 0 {
            group = (binary_exponent as u32 + 15) / 16
        }
        let offset = const ref precision_offsets[group]
        var block_index = (log10_pow2(16u32 * group) + 25u32) / 9u32
        let shift = (16i32 * group as i32 + 128 - binary_exponent) as u32
        while block_index > 0 && collected < guard_count {
            block_index -= 1
            let factor = const ref precision_integer_factors[offset + block_index]
            let block = mul_shift_mod_billion(significand << 8u32, factor.0, factor.1, factor.2, shift)
            if collected != 0 {
                buffer_block(ref digits, ref collected, block, 9)
            } else if block != 0 {
                let width = decimal_block_width(block)
                decimal_exponent = (9u32 * block_index + width - 1) as i32
                buffer_block(ref digits, ref collected, block, width)
            }
        }
    }
    if binary_exponent < 0 && significand != 0 && collected < guard_count {
        let group = (-binary_exponent / 16) as u32
        let minimum = const ref precision_minimum_blocks[group]
        let begin = const ref precision_fraction_offsets[group]
        let end = const ref precision_fraction_offsets[group + 1]
        var block_index: u64 = 0
        if collected == 0 {
            block_index = minimum as u64
        }
        let shift = (128 - binary_exponent - 16 * group as i32) as u32
        while collected < guard_count {
            var block: u32 = 0
            if block_index >= minimum {
                let table_index = begin as u64 + block_index - minimum as u64
                if table_index >= end {
                    break
                }
                let factor = const ref precision_fraction_factors[table_index]
                block = mul_shift_mod_billion(significand << 8u32, factor.0, factor.1, factor.2, shift)
            }
            if collected != 0 {
                buffer_block(ref digits, ref collected, block, 9)
            } else if block != 0 {
                let width = decimal_block_width(block)
                decimal_exponent = -(9i32 * (block_index as i32 + 1)) + width as i32 - 1
                buffer_block(ref digits, ref collected, block, width)
            }
            block_index += 1
        }
    }
    if collected == 0 {
        digits[0] = ascii_zero
        collected = 1
    }
    // End workspace collection: rounding and final assembly use ordinary
    // array length, not the spare initialized workspace or its old cursor.
    digits.truncate(collected)
    if collected > significant_count {
        let guard_byte = const ref digits[significant_count]
        let discarded = guard_byte - ascii_zero
        digits.truncate(significant_count)
        collected = significant_count
        if discarded >= 5 {
            var tie = false
            if discarded == 5 {
                // This is the decimal position of the discarded digit. An
                // exact half requires both prime factors of its denominator.
                let decimal_scale = precision as i64 + 1i64 - decimal_exponent as i64
                let required_twos = -(binary_exponent as i64) - decimal_scale
                tie = required_twos <= 0
                if required_twos > 0 && required_twos < 60 {
                    tie = multiple_of_power_of_2_64(significand, required_twos as u32)
                }
                if tie && decimal_scale < 0 {
                    tie = multiple_of_power_of_5_64(significand, (-decimal_scale) as u32)
                }
            }
            round_decimal_bytes(ref digits, tie)
            collected = len(digits)
            if collected > significant_count {
                digits.truncate(significant_count)
                collected = significant_count
                decimal_exponent += 1
            }
        }
    }
    // Reuse the rounded digit owner. Resize before selecting element addresses,
    // then shift backwards so overlapping destinations cannot destroy input.
    var sign_width: u64 = 0
    if negative {
        sign_width = 1
    }
    var point_width: u64 = 0
    if precision != 0 {
        point_width = 1
    }
    let mantissa_length = sign_width + significant_count + point_width
    digits.resize(mantissa_length)
    // Move the tail backwards to preserve overlapping source bytes. Its
    // offset is uniform; handle the first digit separately outside the loop.
    let first_digit = digits[0]
    var remaining = collected
    let tail_offset = sign_width + point_width
    while remaining > 1 {
        remaining -= 1
        let digit = digits[remaining]
        digits[remaining + tail_offset] = digit
    }
    digits[sign_width] = first_digit
    if negative {
        digits[0] = ascii_minus
    }
    if precision != 0 {
        digits[sign_width + 1] = ascii_point
    }
    var position = collected
    while position < significant_count {
        digits[sign_width + point_width + position] = ascii_zero
        position += 1
    }
    digits.push(ascii_exponent)
    var magnitude = decimal_exponent
    if magnitude < 0 {
        digits.push(ascii_minus)
        magnitude = -magnitude
    } else {
        digits.push(ascii_plus)
    }
    var exponent_width: u32 = 2
    if magnitude >= 100 {
        exponent_width = 3
    }
    append_decimal_block(ref digits, magnitude as u32, exponent_width)
    return digits
}
