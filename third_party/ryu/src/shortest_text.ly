package std.ryu

// Explicit ASCII bytes avoid the frozen compiler's rejected Byte literal in
// push arguments. This is a source spelling workaround, not a runtime adapter.

// Text policy is separate from Ryu's numerical interval selection. These APIs
// return independent owned bytes, never a view into shared scratch storage.
pub func shortest_f32(input: f32) -> [u8] {
    return shortest32_bits(f32_bits(input))
}

pub func shortest_f64(input: f64) -> [u8] {
    return shortest64_bits(f64_bits(input))
}

// Encoding APIs also make all IEEE categories accessible without a reverse-bit
// intrinsic. NaN payload/sign are deliberately not represented in the text.
pub func shortest32_bits(encoding: u32) -> [u8] {
    let negative = (encoding >> 31u32) != 0
    let fraction = encoding & 8_388_607u32
    let field = (encoding >> 23u32) & 255u32
    if field == 255 {
        if fraction != 0 {
            return "nan"
        }
        if negative {
            return "-inf"
        }
        return "inf"
    }
    if field == 0 && fraction == 0 {
        if negative {
            return "-0"
        }
        return "0"
    }
    let parts = shortest32(fraction, field)
    return decimal_text(parts.significand as u64, parts.exponent, negative)
}

pub func shortest64_bits(encoding: u64) -> [u8] {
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
    if field == 0 && fraction == 0 {
        if negative {
            return "-0"
        }
        return "0"
    }
    let parts = shortest64(fraction, field)
    return decimal_text(parts.significand, parts.exponent, negative)
}

// Finite nonzero decimal pair from the numerical core. At most 17 digits and
// exponent range -324..308 keep all counting arithmetic comfortably in i32.
// Compare whole spellings: scientific includes e, its sign, and >=2 digits.
func decimal_text(significand: u64, exponent: i32, negative: bool) -> [u8] {
    var count: i32 = 1
    var quotient = significand
    var leading_power: u64 = 1
    while quotient >= 10 {
        quotient /= 10
        leading_power *= 10
        count += 1
    }
    let point = count + exponent
    var fixed_length = count + 1
    if exponent >= 0 {
        fixed_length = point
    } else if point <= 0 {
        fixed_length = 2 - point + count
    }
    let scientific_exponent = point - 1
    var exponent_magnitude = scientific_exponent
    if exponent_magnitude < 0 {
        exponent_magnitude = -exponent_magnitude
    }
    var exponent_digits: i32 = 2
    if exponent_magnitude >= 100 {
        exponent_digits = 3
    }
    var scientific_length = count + 2 + exponent_digits
    if count > 1 {
        scientific_length += 1
    }
    let scientific = scientific_length < fixed_length
    var chosen_length = fixed_length
    if scientific {
        chosen_length = scientific_length
    }
    if negative {
        chosen_length += 1
    }
    var output: [u8] = []
    output.reserve(chosen_length as u64)
    if negative {
        output.push(ascii_minus)
    }
    if !scientific && point <= 0 {
        output.push(ascii_zero)
        output.push(ascii_point)
        var zero_index: i32 = 0
        while zero_index < -point {
            output.push(ascii_zero)
            zero_index += 1
        }
    }
    var remaining = significand
    var divisor = leading_power
    var digit_index: i32 = 0
    while digit_index < count {
        let digit = (remaining / divisor) as u8
        output.push(ascii_zero + digit)
        remaining = remaining % divisor
        divisor /= 10
        digit_index += 1
        if scientific {
            if digit_index == 1 && count > 1 {
                output.push(ascii_point)
            }
        } else if digit_index == point && digit_index < count {
            output.push(ascii_point)
        }
    }
    if scientific {
        output.push(ascii_exponent)
        if scientific_exponent < 0 {
            output.push(ascii_minus)
        } else {
            output.push(ascii_plus)
        }
        if exponent_digits == 3 {
            output.push(ascii_zero + (exponent_magnitude / 100) as u8)
        }
        output.push(ascii_zero + ((exponent_magnitude / 10) % 10) as u8)
        output.push(ascii_zero + (exponent_magnitude % 10) as u8)
    } else if exponent > 0 {
        var trailing_index: i32 = 0
        while trailing_index < exponent {
            output.push(ascii_zero)
            trailing_index += 1
        }
    }
    assert(len(output) == chosen_length as u64)
    return output
}
