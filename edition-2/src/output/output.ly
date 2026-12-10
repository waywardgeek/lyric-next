package compiler;
import "common";

const hex_digits: [u8] = "0123456789ABCDEF";
const json_escape_prefix: [u8] = "\\u00";
const json_hex_digits: [u8] = "0123456789abcdef";
const offset_key: [u8] = ",\"byteOffset\":";
const line_key: [u8] = ",\"line\":";
const column_key: [u8] = ",\"column\":";

// Formatting is byte-oriented. UTF-8 source text is preserved, not re-encoded.
func append_number(target: ref [u8], value: u64) {
    var divisor = 1u64;
    while value / divisor >= 10u64 {
        divisor = divisor * 10u64;
    }
    while true {
        target.push((48u64 + (value / divisor) % 10u64) as u8);
        if divisor == 1u64 {
            break;
        }
        divisor = divisor / 10u64;
    }
}

func append_text(target: ref [u8], text: const ref [u8]) {
    for byte in text {
        target.push(byte);
    }
}

func append_json(target: ref [u8], text: [u8]) {
    append_json_span(ref target, text, 0u64, len(text));
}

// Escape a validated source slice without allocating a separate spelling array.
func append_json_span(target: ref [u8], text: [u8], start: u64, length: u64) {
    target.push(34u8);
    var index = start;
    let end = start + length;
    while index < end {
        let byte = text[index];
        if byte == 34u8 || byte == 92u8 {
            target.push(92u8);
            target.push(byte);
        } else if byte == 8u8 || byte == 9u8 || byte == 10u8 || byte == 12u8 || byte == 13u8 {
            target.push(92u8);
            var escaped = 114u8;
            if byte == 8u8 {
                escaped = 98u8;
            } else if byte == 9u8 {
                escaped = 116u8;
            } else if byte == 10u8 {
                escaped = 110u8;
            } else if byte == 12u8 {
                escaped = 102u8;
            }
            target.push(escaped);
        } else if byte < 32u8 || byte == 127u8 {
            append_text(ref target, ref json_escape_prefix);
            target.push(json_hex_digits[(byte / 16u8) as u64]);
            target.push(json_hex_digits[(byte % 16u8) as u64]);
        } else if (byte == 194u8 && index + 1u64 < len(text)
            && text[index + 1u64] >= 128u8 && text[index + 1u64] <= 159u8) {
            index = index + 1u64;
            let control = text[index];
            append_text(ref target, ref json_escape_prefix);
            target.push(json_hex_digits[(control / 16u8) as u64]);
            target.push(json_hex_digits[(control % 16u8) as u64]);
        } else {
            target.push(byte);
        }
        index = index + 1u64;
    }
    target.push(34u8);
}

// Scalar spelling uses at least four digits; larger values are not truncated.
func append_scalar(target: ref [u8], scalar: u32) {
    var divisor = 4096u32;
    while scalar / divisor >= 16u32 {
        divisor = divisor * 16u32;
    }
    while divisor != 0u32 {
        let digit = (scalar / divisor) % 16u32;
        target.push(hex_digits[digit as u64]);
        divisor = divisor / 16u32;
    }
}

ffi func write_bytes(channel: u32, bytes: [u8]) -> bool {
    return host_write(channel, bytes) == 0;
}

func append_position(target: ref [u8], offset: u64, line: u64, column: u64) {
    append_text(ref target, ref offset_key);
    append_number(ref target, offset);
    append_text(ref target, ref line_key);
    append_number(ref target, line);
    append_text(ref target, ref column_key);
    append_number(ref target, column);
}
