package compiler;
import "common";

const INCOMPLETE_ESCAPE: [u8] = "Incomplete escape.";
const INVALID_UNICODE_ESCAPE: [u8] = "Invalid Unicode escape.";
const INVALID_BYTE_ESCAPE: [u8] = "Invalid byte escape.";
const UNKNOWN_ESCAPE: [u8] = "Unknown escape.";
const UNTERMINATED_LITERAL: [u8] = "Unterminated literal.";
const INVALID_BYTE_LITERAL: [u8] = "Byte literal must contain exactly one byte.";
const INVALID_SYMBOL: [u8] = "Invalid symbol literal.";

// EOF is outside the scalar range, so it never resembles a delimiter or digit.
func lex_scalar(source: SourceFile, state: ref LexState) -> u32 {
    if state.offset == len(source.bytes) {
        return 1114112u32;
    }
    return decode(source.bytes, state.offset).value;
}

func lex_hex(scalar: u32) -> i32 {
    if scalar >= 48u32 && scalar <= 57u32 {
        return (scalar - 48u32) as i32;
    }
    if scalar >= 97u32 && scalar <= 102u32 {
        return (scalar - 97u32 + 10u32) as i32;
    }
    if scalar >= 65u32 && scalar <= 70u32 {
        return (scalar - 65u32 + 10u32) as i32;
    }
    return -1;
}

// Copy the original encoding, not a normalized or newline-folded replacement.
func lex_literal_scalar(source: SourceFile, state: ref LexState) {
    var index = state.offset;
    lex_advance(source, ref state);
    while index < state.offset {
        state.value.push(source.bytes[index]);
        index = index + 1u64;
    }
}

// Called on a backslash. On refusal the error location is that backslash.
// Unicode escapes are forbidden in byte literals even if the result fits u8.
func lex_escape(source: SourceFile, state: ref LexState, allow_unicode: bool) {
    let start = lex_position(ref state);
    lex_advance(source, ref state);
    let escaped = lex_scalar(source, ref state);
    if escaped == 1114112u32 {
        lex_fail(ref state, 104u32, start, ref INCOMPLETE_ESCAPE);
        return;
    }
    if escaped == 117u32 && !allow_unicode {
        lex_fail(ref state, 104u32, start, ref BYTE_UNICODE_ESCAPE);
        return;
    }
    if escaped == 117u32 && allow_unicode {
        lex_advance(source, ref state);
        if lex_scalar(source, ref state) != 123u32 {
            lex_fail(ref state, 104u32, start, ref INVALID_UNICODE_ESCAPE);
            return;
        }
        lex_advance(source, ref state);
        var scalar = 0u32;
        var digits = 0u32;
        while digits < 6u32 {
            let digit = lex_hex(lex_scalar(source, ref state));
            if digit < 0 {
                break;
            }
            scalar = scalar * 16u32 + digit as u32;
            digits = digits + 1u32;
            lex_advance(source, ref state);
        }
        if (digits == 0u32 || lex_scalar(source, ref state) != 125u32 ||
            scalar > 1114111u32 || (scalar >= 55296u32 && scalar <= 57343u32)) {
            lex_fail(ref state, 104u32, start, ref INVALID_UNICODE_ESCAPE);
            return;
        }
        lex_advance(source, ref state);
        lex_utf8(ref state.value, scalar);
        return;
    }
    if escaped == 120u32 {
        lex_advance(source, ref state);
        let high = lex_hex(lex_scalar(source, ref state));
        if high < 0 {
            lex_fail(ref state, 104u32, start, ref INVALID_BYTE_ESCAPE);
            return;
        }
        lex_advance(source, ref state);
        let low = lex_hex(lex_scalar(source, ref state));
        if low < 0 {
            lex_fail(ref state, 104u32, start, ref INVALID_BYTE_ESCAPE);
            return;
        }
        lex_advance(source, ref state);
        state.value.push((high * 16 + low) as u8);
        return;
    }
    var decoded = 256u32;
    match escaped {
        110u32 => { decoded = 10u32; }
        114u32 => { decoded = 13u32; }
        116u32 => { decoded = 9u32; }
        92u32 => { decoded = 92u32; }
        39u32 => { decoded = 39u32; }
        34u32 => { decoded = 34u32; }
        48u32 => { decoded = 0u32; }
        _ => {}
    }
    if decoded == 256u32 {
        lex_fail(ref state, 104u32, start, ref UNKNOWN_ESCAPE);
        return;
    }
    lex_advance(source, ref state);
    state.value.push(decoded as u8);
}

const BYTE_UNICODE_ESCAPE: [u8] = "Unknown escape.";
const NONASCII_BYTE: [u8] = "Non-ASCII byte literal; use an escape.";
const STRING_NEWLINE: [u8] = "Newline in literal.";
const BYTE_NEWLINE: [u8] = "Newline in literal.";
const STRING_UNTERMINATED: [u8] = "Unterminated literal.";
const BYTE_UNTERMINATED: [u8] = "Unterminated literal.";
const RAW_UNTERMINATED: [u8] = "Unterminated literal.";
const SYMBOL_UNTERMINATED: [u8] = "Unterminated literal.";
const SYMBOL_NEWLINE: [u8] = "Newline in literal.";
const TRIPLE_QUOTE: [u8] = "\"\"\"";

// Ordinary strings and bytes share escape decoding, but byte literals permit
// only ASCII source characters and must finish with exactly one decoded byte.
func lex_literal(source: SourceFile, state: ref LexState) {
    let start = lex_position(ref state);
    let quote = lex_scalar(source, ref state);
    lex_advance(source, ref state);
    state.value.truncate(0u64);
    while state.offset < len(source.bytes) {
        let scalar = lex_scalar(source, ref state);
        if scalar == quote {
            break;
        }
        if scalar == 10u32 || scalar == 13u32 {
            let position = lex_position(ref state);
            if quote == 39u32 {
                lex_fail(ref state, 104u32, position, ref BYTE_NEWLINE);
            } else {
                lex_fail(ref state, 104u32, position, ref STRING_NEWLINE);
            }
            return;
        }
        if scalar == 92u32 {
            lex_escape(source, ref state, quote != 39u32);
            if state.code != 0u32 {
                return;
            }
        } else {
            lex_literal_scalar(source, ref state);
        }
    }
    if state.offset == len(source.bytes) {
        if quote == 39u32 {
            lex_fail(ref state, 104u32, start, ref BYTE_UNTERMINATED);
        } else {
            lex_fail(ref state, 104u32, start, ref STRING_UNTERMINATED);
        }
        return;
    }
    lex_advance(source, ref state);
    var kind = TokenKind.String;
    if quote == 39u32 {
        if len(state.value) != 1u64 {
            lex_fail(ref state, 104u32, start, ref INVALID_BYTE_LITERAL);
            return;
        }
        kind = TokenKind.Byte;
    }
    lex_publish(source, ref state, kind, start, true, 0u64, 0u64);
}

// Raw payload copies original bytes, including both bytes of CRLF.
func lex_raw(source: SourceFile, state: ref LexState) {
    let start = lex_position(ref state);
    lex_advance(source, ref state);
    lex_advance(source, ref state);
    lex_advance(source, ref state);
    state.value.truncate(0u64);
    while state.offset < len(source.bytes) {
        if lex_at(source, ref state, ref TRIPLE_QUOTE) {
            lex_advance(source, ref state);
            lex_advance(source, ref state);
            lex_advance(source, ref state);
            var first = 0u64;
            var last = len(state.value);
            while first < last && lex_raw_space(state.value[first]) {
                first = first + 1u64;
            }
            while last > first && lex_raw_space(state.value[last - 1u64]) {
                last = last - 1u64;
            }
            var index = first;
            while index < last {
                state.value[index - first] = state.value[index];
                index = index + 1u64;
            }
            state.value.truncate(last - first);
            lex_publish(source, ref state, TokenKind.String, start, true, 0u64, 0u64);
            return;
        }
        lex_literal_scalar(source, ref state);
    }
    lex_fail(ref state, 104u32, start, ref RAW_UNTERMINATED);
}

// Backtick symbols hold arbitrary literal bytes, not identifier spellings.
func lex_symbol(source: SourceFile, state: ref LexState) {
    let start = lex_position(ref state);
    lex_advance(source, ref state);
    state.value.truncate(0u64);
    while state.offset < len(source.bytes) {
        let scalar = lex_scalar(source, ref state);
        if scalar == 96u32 {
            lex_advance(source, ref state);
            lex_publish(source, ref state, TokenKind.Symbol, start, true, 0u64, 0u64);
            return;
        }
        if scalar == 10u32 || scalar == 13u32 {
            lex_fail(ref state, 104u32, lex_position(ref state), ref SYMBOL_NEWLINE);
            return;
        }
        lex_literal_scalar(source, ref state);
    }
    lex_fail(ref state, 104u32, start, ref SYMBOL_UNTERMINATED);
}

func lex_raw_space(value: u8) -> bool {
    return value == 32u8 || value == 9u8 || value == 10u8 || value == 13u8;
}
