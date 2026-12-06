package std.ryu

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

// Initialized workspace: its length is writable storage; `used`
// counts output bytes. Growth occurs before any destination address is selected.
func buffer_room(output: ref [u8], required: u64) {
    if required <= len(output) {
        return
    }
    var size = len(output)
    if size < 128 {
        size = 128
    }
    while size < required {
        if size > 9223372036854775807u64 {
            size = required
        } else {
            size *= 2
        }
    }
    output.resize(size)
}

func buffer_byte(output: ref [u8], used: ref u64, value: u8) {
    let position = used
    buffer_room(ref output, position + 1)
    output[position] = value
    used = position + 1
}

func buffer_zeroes(output: ref [u8], used: ref u64, count: u64) {
    var position = used
    let end = position + count
    buffer_room(ref output, end)
    while position < end {
        output[position] = ascii_zero
        position += 1
    }
    used = end
}

// Padded output follows upstream Ryu append_nine_digits/append_c_digits.
// The existing Apache-2.0 provenance applies to this translated structure.
func buffer_block(output: ref [u8], used: ref u64, block: u32, count: u32) {
    if count == 0 {
        return
    }
    let start = used
    let end = start + count as u64
    buffer_room(ref output, end)
    var digits = block
    if count == 9 {
        if digits == 0 {
            var position = start
            while position < end {
                output[position] = ascii_zero
                position += 1
            }
            used = end
            return
        }
        var offset: u64 = 0
        while offset < 5 {
            let quotient = digits / 10_000u32
            let group = digits - 10_000u32 * quotient
            digits = quotient
            let low = ((group % 100u32) * 2u32) as u64
            let high = ((group / 100u32) * 2u32) as u64
            let low_first = ref output[start + 7u64 - offset]
            let low_second = ref output[start + 8u64 - offset]
            let high_first = ref output[start + 5u64 - offset]
            let high_second = ref output[start + 6u64 - offset]
            low_first = decimal_pairs[low]
            low_second = decimal_pairs[low + 1]
            high_first = decimal_pairs[high]
            high_second = decimal_pairs[high + 1]
            offset += 4
        }
        output[start] = (48u32 + digits) as u8
    } else {
        var offset: u64 = 0
        let width = count as u64
        while offset < width - 1 {
            let pair = ((digits % 100u32) * 2u32) as u64
            digits /= 100u32
            let first = ref output[start + width - offset - 2]
            let second = ref output[start + width - offset - 1]
            first = decimal_pairs[pair]
            second = decimal_pairs[pair + 1]
            offset += 2
        }
        if offset < width {
            output[start + width - offset - 1] = (48u32 + digits % 10u32) as u8
        }
    }
    used = end
}

func append_decimal_block(output: ref [u8], block: u32, count: u32) {
    assert(count <= 9)
    if count == 0 {
        return
    }
    // Grow once before taking any element address. Four-digit groups use
    // two immutable pair lookups, shortening the dependent division chain.
    let start = len(output)
    var cursor = start + count as u64
    output.resize(cursor)
    var remaining = block
    var width = count
    if width >= 4 {
        let group = remaining % 10_000
        remaining /= 10_000
        let upper = (group / 100) * 2
        let lower = (group % 100) * 2
        cursor -= 4
        let first = ref output[cursor]
        let second = ref output[cursor + 1]
        let third = ref output[cursor + 2]
        let fourth = ref output[cursor + 3]
        first = decimal_pairs[upper]
        second = decimal_pairs[upper + 1]
        third = decimal_pairs[lower]
        fourth = decimal_pairs[lower + 1]
        width -= 4
    }
    if width >= 4 {
        let group = remaining % 10_000
        remaining /= 10_000
        let upper = (group / 100) * 2
        let lower = (group % 100) * 2
        cursor -= 4
        let first = ref output[cursor]
        let second = ref output[cursor + 1]
        let third = ref output[cursor + 2]
        let fourth = ref output[cursor + 3]
        first = decimal_pairs[upper]
        second = decimal_pairs[upper + 1]
        third = decimal_pairs[lower]
        fourth = decimal_pairs[lower + 1]
        width -= 4
    }
    if width >= 2 {
        let pair = (remaining % 100) * 2
        remaining /= 100
        cursor -= 2
        let first = ref output[cursor]
        let second = ref output[cursor + 1]
        first = decimal_pairs[pair]
        second = decimal_pairs[pair + 1]
        width -= 2
    }
    if width != 0 {
        output[start] = ascii_zero + remaining as u8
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
    // Start with initialized workspace, not completed output. Grow on demand
    // and truncate to the used cursor before rounding or returning.
    output.resize(128)
    var used: u64 = 0
    if negative {
        buffer_byte(ref output, ref used, ascii_minus)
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
                buffer_block(ref output, ref used, digits, 9)
            } else if digits != 0 {
                var count: u32 = 1
                var quotient = digits
                while quotient >= 10 {
                    quotient /= 10
                    count += 1
                }
                buffer_block(ref output, ref used, digits, count)
                nonzero = true
            }
        }
    }
    if !nonzero {
        buffer_byte(ref output, ref used, ascii_zero)
    }
    if precision > 0 {
        buffer_byte(ref output, ref used, ascii_point)
    }
    if binary_exponent >= 0 || significand == 0 {
        buffer_zeroes(ref output, ref used, precision as u64)
        output.truncate(used)
        return output
    }
    let group = (-binary_exponent / 16) as u32
    let minimum = const ref precision_minimum_blocks[group]
    let begin = const ref precision_fraction_offsets[group]
    let end = const ref precision_fraction_offsets[group + 1]
    let blocks = precision as u64 / 9u64 + 1u64
    var block_index: u64 = 0
    if blocks <= minimum {
        buffer_zeroes(ref output, ref used, precision as u64)
        output.truncate(used)
        return output
    }
    if minimum != 0 {
        block_index = minimum as u64
        buffer_zeroes(ref output, ref used, 9u64 * block_index)
    }
    let shift = (128 - binary_exponent - 16 * group as i32) as u32
    while block_index < blocks {
        let table_index = begin as u64 + block_index - minimum as u64
        if table_index >= end {
            buffer_zeroes(ref output, ref used, precision as u64 - 9u64 * block_index)
            break
        }
        let factor = const ref precision_fraction_factors[table_index]
        var digits = mul_shift_mod_billion(significand << 8u32, factor.0, factor.1, factor.2, shift)
        if block_index + 1 < blocks {
            buffer_block(ref output, ref used, digits, 9)
        } else {
            let retained = (precision as u64 - 9u64 * block_index) as u32
            var discarded: u32 = 0
            var removed: u32 = 0
            while removed < 9u32 - retained {
                discarded = digits % 10
                digits /= 10
                removed += 1
            }
            buffer_block(ref output, ref used, digits, retained)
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
                output.truncate(used)
                round_decimal_bytes(ref output, tie)
                used = len(output)
            }
            break
        }
        block_index += 1
    }
    output.truncate(used)
    return output
}
