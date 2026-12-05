package ryu

// Fixed precision rounds the original binary value, not its shortest decimal.
// Precision counts digits after the point. Output is owned; allocation failures
// follow the language's fatal allocation policy, not an invented Result path.
pub func fixed_f64(input: f64, precision: u32) -> [u8] {
    return fixed64_bits(f64_bits(input), precision)
}

// Widening binary32 to binary64 is exact, so fixed decimal rounding is unchanged.
pub func fixed_f32(input: f32, precision: u32) -> [u8] {
    return fixed_f64(input as f64, precision)
}

// Write exactly count digits, including leading zeroes; count is at most nine.
func append_decimal_block(output: ref [u8], block: u32, count: u32) {
    assert(count <= 9)
    if count == 0 {
        return
    }
    // Grow before selecting any element address. Fill only the new suffix,
    // backwards, so constant division extracts digits and preserves leading zeroes.
    let start = len(output)
    var cursor = start + count as u64
    output.resize(cursor)
    var remaining = block
    while cursor > start {
        cursor -= 1
        output[cursor] = ascii_zero + (remaining % 10) as u8
        remaining /= 10
    }
}

func append_decimal_zeroes(output: ref [u8], count: u64) {
    var position: u64 = 0
    while position < count {
        output.push(ascii_zero)
        position += 1
    }
}

// At a half-way value, inspect the last digit before changing any byte.
// Carry through nines may add a leading digit. Shift only after all element
// borrows end, so array growth cannot invalidate a live interior reference.
func round_decimal_bytes(output: ref [u8], tie: bool) {
    var cursor = len(output)
    var first_digit: u64 = 0
    let first = const ref output[0]
    if first == ascii_minus {
        first_digit = 1
    }
    if tie {
        let last = const ref output[cursor - 1]
        if (last - ascii_zero) % 2 == 0 {
            return
        }
    }
    while cursor > first_digit {
        cursor -= 1
        let byte = ref output[cursor]
        if byte == ascii_point {
            continue
        }
        if byte != 57u8 {
            byte += 1
            return
        }
        byte = ascii_zero
    }
    let old_length = len(output)
    output.push(ascii_zero)
    var destination = old_length
    while destination > first_digit {
        let previous = const ref output[destination - 1]
        let copied = previous
        output[destination] = copied
        destination -= 1
    }
    output[first_digit] = 49u8
}

pub func fixed64_bits(encoding: u64, precision: u32) -> [u8] {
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
    var output: [u8] = []
    // At most 309 integer digits, sign, point, and a possible carry. Widen
    // before adding: u32.max precision must not wrap a sizing calculation.
    output.reserve(precision as u64 + 312u64)
    if negative {
        output.push(ascii_minus)
    }
    var nonzero = false
    if binary_exponent >= -52 && significand != 0 {
        var group: u32 = 0
        if binary_exponent > 0 {
            group = (binary_exponent as u32 + 15) / 16
        }
        let offset = const ref precision_offsets[group]
        var block_index = (log10_pow2(16u32 * group) + 25u32) / 9u32
        let shift = (16i32 * group as i32 + 128 - binary_exponent) as u32
        while block_index > 0 {
            block_index -= 1
            let factor = const ref precision_integer_factors[offset + block_index]
            let digits = mul_shift_mod_billion(significand << 8u32, factor.0, factor.1, factor.2, shift)
            if nonzero {
                append_decimal_block(ref output, digits, 9)
            } else if digits != 0 {
                var count: u32 = 1
                var quotient = digits
                while quotient >= 10 {
                    quotient /= 10
                    count += 1
                }
                append_decimal_block(ref output, digits, count)
                nonzero = true
            }
        }
    }
    if !nonzero {
        output.push(ascii_zero)
    }
    if precision > 0 {
        output.push(ascii_point)
    }
    if binary_exponent >= 0 || significand == 0 {
        append_decimal_zeroes(ref output, precision as u64)
        return output
    }
    let group = (-binary_exponent / 16) as u32
    let minimum = const ref precision_minimum_blocks[group]
    let begin = const ref precision_fraction_offsets[group]
    let end = const ref precision_fraction_offsets[group + 1]
    let blocks = precision as u64 / 9u64 + 1u64
    var block_index: u64 = 0
    if blocks <= minimum {
        append_decimal_zeroes(ref output, precision as u64)
        return output
    }
    if minimum != 0 {
        block_index = minimum as u64
        append_decimal_zeroes(ref output, 9u64 * block_index)
    }
    let shift = (128 - binary_exponent - 16 * group as i32) as u32
    while block_index < blocks {
        let table_index = begin as u64 + block_index - minimum as u64
        if table_index >= end {
            append_decimal_zeroes(ref output, precision as u64 - 9u64 * block_index)
            break
        }
        let factor = const ref precision_fraction_factors[table_index]
        var digits = mul_shift_mod_billion(significand << 8u32, factor.0, factor.1, factor.2, shift)
        if block_index + 1 < blocks {
            append_decimal_block(ref output, digits, 9)
        } else {
            let retained = (precision as u64 - 9u64 * block_index) as u32
            var discarded: u32 = 0
            var removed: u32 = 0
            while removed < 9u32 - retained {
                discarded = digits % 10
                digits /= 10
                removed += 1
            }
            append_decimal_block(ref output, digits, retained)
            var increase = discarded > 5
            var tie = false
            if discarded == 5 {
                let required_twos = -(binary_exponent as i64) - precision as i64 - 1i64
                tie = required_twos <= 0
                if required_twos > 0 && required_twos < 60 {
                    tie = multiple_of_power_of_2_64(significand, required_twos as u32)
                }
                increase = true
            }
            if increase {
                round_decimal_bytes(ref output, tie)
            }
            break
        }
        block_index += 1
    }
    return output
}
