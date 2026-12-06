package std.ryu

// General notation rounds to precision significant digits, then selects fixed
// notation for -4 <= exponent < precision. Precision must be at least one.
pub func general_f32(input: f32, precision: u32) -> [u8] {
    return general_f64(input as f64, precision)
}

pub func general_f64(input: f64, precision: u32) -> [u8] {
    return general64_bits(f64_bits(input), precision)
}

pub func general64_bits(encoding: u64, precision: u32) -> [u8] {
    assert(precision >= 1)
    let scientific = scientific64_bits(encoding, precision - 1)
    let scientific_length = len(scientific)
    let field = (encoding >> 52u32) & 2_047u64
    if field == 2_047 {
        return scientific
    }
    let negative = (encoding >> 63u32) != 0
    var start: u64 = 0
    if negative {
        start = 1
    }
    // Scientific text is an internal, fully specified representation. Locate
    // its exponent without a separate general-purpose parser or float round.
    var marker = start
    while true {
        let current = const ref scientific[marker]
        if current == ascii_exponent {
            break
        }
        marker += 1
    }
    let exponent_sign = const ref scientific[marker + 1]
    var exponent: i32 = 0
    var cursor = marker + 2
    while cursor < scientific_length {
        let digit = const ref scientific[cursor]
        exponent = exponent * 10 + (digit - ascii_zero) as i32
        cursor += 1
    }
    if exponent_sign == ascii_minus {
        exponent = -exponent
    }
    var end = marker
    // Always retain the leading digit, including zero. The decimal point may
    // become the final byte after trimming, in which case trim it too.
    while end > start + 1 {
        let last = const ref scientific[end - 1]
        if last == ascii_zero || last == ascii_point {
            end -= 1
        } else {
            break
        }
    }
    var digit_count = end - start
    if digit_count > 1 {
        digit_count -= 1
    }
    var output: [u8] = []
    output.reserve(scientific_length + 6)
    if negative {
        output.push(ascii_minus)
    }
    if exponent < -4 || exponent >= precision {
        var offset = start
        while offset < end {
            let byte = const ref scientific[offset]
            output.push(byte)
            offset += 1
        }
        offset = marker
        while offset < scientific_length {
            let byte = const ref scientific[offset]
            output.push(byte)
            offset += 1
        }
        return output
    }
    let point = exponent as i64 + 1
    if point <= 0 {
        output.push(ascii_zero)
        output.push(ascii_point)
        append_decimal_zeroes(ref output, (-point) as u64)
    }
    var index: u64 = 0
    while index < digit_count {
        if point > 0 && index == point {
            output.push(ascii_point)
        }
        var source_index = start + index
        if index > 0 {
            source_index += 1
        }
        let byte = const ref scientific[source_index]
        output.push(byte)
        index += 1
    }
    if point > digit_count {
        append_decimal_zeroes(ref output, point as u64 - digit_count)
    }
    return output
}
