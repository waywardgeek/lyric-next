// Typed formatting algorithms. Compiler-selected callers supply checked options;
// these helpers do not perform external I/O or borrow a destination writer.
package std.format

// Produce an independent owned byte string for an unsigned magnitude. Keeping
// sign handling separate lets signed minimum values use their full magnitude
// without overflowing a signed negation. This routine supports only the four
// integer presentations admitted by the formatting contract.
func integer_digits(value: u64, radix: u64, upper: bool) -> [u8] {
    assert(radix == 2u64 || radix == 8u64 || radix == 10u64 || radix == 16u64)
    var digits: [u8] = []
    var remaining = value
    while true {
        let digit = remaining % radix
        var code = 48u64 + digit
        if digit >= 10u64 {
            if upper {
                code = 65u64 + digit - 10u64
            } else {
                code = 97u64 + digit - 10u64
            }
        }
        digits.push(code as u8)
        remaining = remaining / radix
        if remaining == 0u64 {
            break
        }
    }

    // Remainders arrive least-significant first. Reverse the single owned
    // buffer; no second array, static lookup table, or native formatter is needed.
    var left = 0u64
    var right = len(digits) - 1u64
    while left < right {
        let saved = digits[left]
        digits[left] = digits[right]
        digits[right] = saved
        left = left + 1u64
        right = right - 1u64
    }
    return digits
}

// Return a sign and magnitude without ever negating the minimum signed value.
// This is ordinary owned byte data; callers may pad or copy it independently.
func signed_digits(value: i64, radix: u64, upper: bool) -> [u8] {
    if value >= 0i64 {
        return integer_digits(value as u64, radix, upper)
    }

    // Adding one before negation keeps the signed intermediate representable.
    let magnitude = ((-(value + 1i64)) as u64) + 1u64
    let digits = integer_digits(magnitude, radix, upper)
    var result: [u8] = [45u8]
    for digit in digits {
        result.push(digit)
    }
    return result
}

// Pad an already converted field. The caller selects text/numeric defaults and
// admits zero padding only for numbers; this routine neither parses nor formats.
// Width counts bytes. The borrowed input remains unchanged, and the result owns
// independent storage even when its width already meets the requested minimum.
func pad_field(value: const ref [u8], width: u32, left: bool, zero: bool) -> [u8] {
    assert(!(left && zero))
    let count = len(value)
    var size = count
    if (width as u64) > size {
        size = width as u64
    }
    let padding = size - count
    var result: [u8] = []
    result.resize(size)
    var fill: u8 = 32u8
    if zero {
        fill = 48u8
    }
    var index = 0u64
    while index < size {
        result[index] = fill
        index += 1u64
    }

    var source = 0u64
    var destination = padding
    if left {
        destination = 0u64
    }
    // A sign occupies its original first byte, ahead of inserted zeros.
    // Explicit element borrows read scalars without copying the source array.
    if zero && count > 0u64 {
        let first = const ref value[0u64]
        if first == 45u8 || first == 43u8 || first == 32u8 {
            result[0u64] = first
            source = 1u64
            destination = padding + 1u64
        }
    }
    while source < count {
        let byte = const ref value[source]
        result[destination] = byte
        source += 1u64
        destination += 1u64
    }
    return result
}

// Apply a checked numeric sign policy. Zero means the ordinary negative-only
// policy; '+' and space request a leading byte on nonnegative values as well.
func pad_number(digits: const ref [u8], sign: u8, width: u32, left: bool, zero: bool) -> [u8] {
    assert(sign == 0u8 || sign == 43u8 || sign == 32u8)
    let first = const ref digits[0u64]
    if sign == 0u8 || first == 45u8 {
        return pad_field(ref digits, width, left, zero)
    }
    var signed: [u8] = [sign]
    for digit in digits {
        signed.push(digit)
    }
    return pad_field(ref signed, width, left, zero)
}

// Typed compiler-selected entry points. Narrow integers widen losslessly before
// these calls. Options have already been validated for the original field type.
func format_signed(value: i64, radix: u64, upper: bool, sign: u8, width: u32, left: bool, zero: bool) -> [u8] {
    let digits = signed_digits(value, radix, upper)
    return pad_number(ref digits, sign, width, left, zero)
}

func format_unsigned(value: u64, radix: u64, upper: bool, sign: u8, width: u32, left: bool, zero: bool) -> [u8] {
    let digits = integer_digits(value, radix, upper)
    return pad_number(ref digits, sign, width, left, zero)
}

func format_bytes(value: const ref [u8], width: u32, left: bool) -> [u8] {
    return pad_field(ref value, width, left, false)
}

func format_bool(value: bool, width: u32, left: bool) -> [u8] {
    if value {
        let text = "true"
        return pad_field(ref text, width, left, false)
    }
    let text = "false"
    return pad_field(ref text, width, left, false)
}

// Assembly starts only after all interpolation expressions have been captured
// and converted. Own the pieces, but borrow each one during both passes: ordinary
// nested-array indexing would otherwise copy its value. One final allocation
// avoids repeatedly copying an ever-growing prefix.
func join_fields(parts: [[u8]]) -> [u8] {
    var total = 0u64
    var index = 0u64
    while index < len(parts) {
        let piece = const ref parts[index]
        total = total + len(piece)
        index = index + 1u64
    }
    var result: [u8] = []
    result.resize(total)
    var position = 0u64
    index = 0u64
    while index < len(parts) {
        let piece = const ref parts[index]
        var offset = 0u64
        while offset < len(piece) {
            let byte = const ref piece[offset]
            result[position] = byte
            position = position + 1u64
            offset = offset + 1u64
        }
        index = index + 1u64
    }
    return result
}
