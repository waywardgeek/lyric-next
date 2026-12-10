package compiler;
import "common";

const nfc_prefix: [u8] = "{\"nfc\":[";
const start_prefix: [u8] = "],\"start\":[";
const continuation_prefix: [u8] = "],\"continuation\":[";
const unicode_suffix: [u8] = "]}\n";
const comma: [u8] = ",";
const true_text: [u8] = "true";
const false_text: [u8] = "false";

func json_space(byte: u8) -> bool {
    return byte == 32u8 || byte == 9u8 || byte == 13u8;
}

// Parse precisely the inspection protocol's JSON integer array. No generic
// JSON object graph is needed. Limit arithmetic before multiplying, so hostile
// decimal input cannot overflow even though the accepted bound is small.
func parse_unicode_line(bytes: [u8], begin: u64, end: u64, values: ref [u32]) -> bool {
    values.truncate(0);
    var cursor = begin;
    while cursor < end && json_space(bytes[cursor]) {
        cursor += 1;
    }
    if cursor == end || bytes[cursor] != 91u8 {
        return false;
    }
    cursor += 1;
    var first = true;
    while true {
        while cursor < end && json_space(bytes[cursor]) {
            cursor += 1;
        }
        if cursor == end {
            return false;
        }
        if bytes[cursor] == 93u8 {
            cursor += 1;
            break;
        }
        if !first {
            if bytes[cursor] != 44u8 {
                return false;
            }
            cursor += 1;
            while cursor < end && json_space(bytes[cursor]) {
                cursor += 1;
            }
        }
        if cursor == end || bytes[cursor] < 48u8 || bytes[cursor] > 57u8 {
            return false;
        }
        let initial = cursor;
        var scalar = 0u32;
        while cursor < end && bytes[cursor] >= 48u8 && bytes[cursor] <= 57u8 {
            if scalar > 111411u32 {
                return false;
            }
            scalar = scalar * 10u32 + (bytes[cursor] as u32) - 48u32;
            cursor += 1;
        }
        if cursor - initial > 1 && bytes[initial] == 48u8 {
            return false;
        }
        if scalar > 1114111u32 || (scalar >= 55296u32 && scalar <= 57343u32) {
            return false;
        }
        values.push(scalar);
        first = false;
    }
    while cursor < end && json_space(bytes[cursor]) {
        cursor += 1;
    }
    return cursor == end;
}

func append_boolean(output: ref [u8], value: bool) {
    if value {
        append_text(ref output, ref true_text);
    } else {
        append_text(ref output, ref false_text);
    }
}

func SourceFile.inspect_unicode(self, emit: bool) -> bool {
    var values: [u32] = [];
    var decomposed: [u32] = [];
    var normalized: [u32] = [];
    var output: [u8] = [];
    var cursor = 0u64;
    while cursor < len(self.bytes) {
        let begin = cursor;
        while cursor < len(self.bytes) && self.bytes[cursor] != 10u8 {
            cursor += 1;
        }
        if !parse_unicode_line(self.bytes, begin, cursor, ref values) {
            return false;
        }
        if cursor < len(self.bytes) {
            cursor += 1;
        }
        if emit {
            normalize_nfc(ref values, ref decomposed, ref normalized);
            output.truncate(0);
            append_text(ref output, ref nfc_prefix);
            var index = 0u64;
            while index < len(normalized) {
                if index != 0 {
                    append_text(ref output, ref comma);
                }
                append_number(ref output, normalized[index] as u64);
                index += 1;
            }
            append_text(ref output, ref start_prefix);
            index = 0;
            while index < len(values) {
                if index != 0 {
                    append_text(ref output, ref comma);
                }
                append_boolean(ref output, values[index] == 95u32 || xid_start(values[index]));
                index += 1;
            }
            append_text(ref output, ref continuation_prefix);
            index = 0;
            while index < len(values) {
                if index != 0 {
                    append_text(ref output, ref comma);
                }
                append_boolean(ref output, values[index] == 95u32 || xid_continue(values[index]));
                index += 1;
            }
            append_text(ref output, ref unicode_suffix);
            if !write_bytes(1u32, output) {
                return false;
            }
        }
    }
    return true;
}
