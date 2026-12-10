package compiler;
import "common";

// Ordinary delimiter bytes serve as modes. These two values are outside that
// set: expression mode suppresses newlines; text mode consumes string segments.
const INTERPOLATION: u8 = 73u8;
const STRING_TEXT: u8 = 83u8;
const INTERPOLATION_OPEN: [u8] = "{";
const LINE_COMMENT: [u8] = "//";
const STRING_OPEN: [u8] = "f\"";
const UNTERMINATED_INTERPOLATION: [u8] = "Unterminated interpolated string.";
const UNTERMINATED_EXPRESSION: [u8] = "Unterminated interpolated string.";
const NEWLINE_IN_STRING: [u8] = "Newline in interpolated string.";
const UNESCAPED_BRACE: [u8] = "Invalid interpolated string text.";
const UNEXPECTED_CHARACTER: [u8] = "Unexpected source character U+";
const PERIOD: [u8] = ".";

func lex_top(state: ref LexState) -> u8 {
    if len(state.modes) == 0u64 {
        return 0u8;
    }
    return state.modes[len(state.modes) - 1u64];
}

func lex_pop(state: ref LexState) {
    state.modes.truncate(len(state.modes) - 1u64);
}

func lex_interpolated_text(source: SourceFile, state: ref LexState) {
    let start = lex_position(ref state);
    state.value.truncate(0u64);
    while state.offset < len(source.bytes) {
        let scalar = lex_scalar(source, ref state);
        if ((scalar == 123u32 || scalar == 125u32) &&
            state.offset + 1u64 < len(source.bytes) && source.bytes[state.offset + 1u64] == scalar as u8) {
            lex_advance(source, ref state);
            lex_literal_scalar(source, ref state);
            continue;
        }
        if scalar == 34u32 || lex_at(source, ref state, ref INTERPOLATION_OPEN) {
            if state.offset != start.offset {
                lex_publish(source, ref state, TokenKind.StringText, start, true, 0u64, 0u64);
            }
            let delimiter = lex_position(ref state);
            state.value.truncate(0u64);
            lex_advance(source, ref state);
            if scalar == 34u32 {
                lex_pop(ref state);
                lex_publish(source, ref state, TokenKind.StringEnd, delimiter, false, 0u64, 0u64);
            } else {
                state.modes.push(INTERPOLATION);
                lex_publish(source, ref state, TokenKind.InterpStart, delimiter, false, 0u64, 0u64);
            }
            return;
        }
        if scalar == 10u32 || scalar == 13u32 {
            lex_fail(ref state, 104u32, lex_position(ref state), ref NEWLINE_IN_STRING);
            return;
        }
        if scalar == 125u32 {
            lex_fail(ref state, 104u32, lex_position(ref state), ref UNESCAPED_BRACE);
            return;
        }
        if scalar == 92u32 {
            lex_escape(source, ref state, true);
            if state.code != 0u32 {
                return;
            }
        } else {
            lex_literal_scalar(source, ref state);
        }
    }
    lex_fail(ref state, 104u32, lex_position(ref state), ref UNTERMINATED_INTERPOLATION);
}

// All cursor movement goes through lex_advance. Tokens never own a second copy
// of source spelling; only literal payloads have independent byte storage.
func tokenize(source: SourceFile) -> LexResult {
    clear_tokens(source);
    var state = LexState {
        offset: 0u64, line: 1u64, column: 1u64,
        modes: [], value: [], code: 0u32,
        error_position: Position {offset: 0u64, line: 1u64, column: 1u64},
        message: []
    };
    // Separate storage roots allow normalize_nfc to borrow the input while
    // mutating the other two buffers. All three are reused across identifiers.
    var scalars: [u32] = [];
    var decomposed: [u32] = [];
    var normalized: [u32] = [];
    var previous_dot = false;
    while state.offset < len(source.bytes) && state.code == 0u32 {
        state.value.truncate(0u64);
        if lex_top(ref state) == STRING_TEXT {
            lex_interpolated_text(source, ref state);
            previous_dot = false;
            continue;
        }
        let start = lex_position(ref state);
        let scalar = lex_scalar(source, ref state);
        if scalar == 32u32 || scalar == 9u32 {
            lex_advance(source, ref state);
            continue;
        }
        if scalar == 10u32 || scalar == 13u32 {
            lex_advance(source, ref state);
            let top = lex_top(ref state);
            if top != 40u8 && top != 91u8 && top != INTERPOLATION {
                lex_publish(source, ref state, TokenKind.Newline, start, false, 0u64, 0u64);
                previous_dot = false;
            }
            continue;
        }
        if lex_at(source, ref state, ref LINE_COMMENT) {
            while state.offset < len(source.bytes) {
                let next = lex_scalar(source, ref state);
                if next == 10u32 || next == 13u32 {
                    break;
                }
                lex_advance(source, ref state);
            }
            continue;
        }
        if lex_at(source, ref state, ref TRIPLE_QUOTE) {
            lex_raw(source, ref state);
        } else if lex_at(source, ref state, ref STRING_OPEN) {
            lex_advance(source, ref state);
            if lex_at(source, ref state, ref TRIPLE_QUOTE) {
                lex_fail(ref state, 104u32, start, ref TRIPLE_INTERPOLATION);
                continue;
            }
            lex_advance(source, ref state);
            state.modes.push(STRING_TEXT);
            lex_publish(source, ref state, TokenKind.StringStart, start, false, 0u64, 0u64);
        } else if scalar == 34u32 || scalar == 39u32 {
            lex_literal(source, ref state);
        } else if scalar == 96u32 {
            lex_symbol(source, ref state);
        } else if lex_identifier_start(scalar) {
            lex_word(source, ref state, ref scalars, ref decomposed, ref normalized);
        } else if scalar >= 48u32 && scalar <= 57u32 {
            let tuple_index = previous_dot;
            lex_number(source, ref state, tuple_index);
        } else if scalar == 125u32 && lex_top(ref state) == INTERPOLATION {
            lex_advance(source, ref state);
            lex_pop(ref state);
            lex_publish(source, ref state, TokenKind.InterpEnd, start, false, 0u64, 0u64);
        } else {
            var matched = false;
            var index = 0u64;
            while index < len(PUNCTUATION) {
                if lex_at(source, ref state, ref PUNCTUATION[index]) {
                    let count = len(PUNCTUATION[index]);
                    // !as must not consume the beginning of a longer identifier.
                    var boundary = true;
                    if (scalar == 33u32 && count == 3u64 && source.bytes[state.offset + 1u64] == 97u8 &&
                        state.offset + count < len(source.bytes)) {
                        boundary = !lex_identifier_continue(decode(source.bytes, state.offset + count).value);
                    }
                    if boundary {
                        var consumed = 0u64;
                        while consumed < count {
                            lex_advance(source, ref state);
                            consumed = consumed + 1u64;
                        }
                        lex_publish(source, ref state, TokenKind.Punctuation, start, false, 0u64, 0u64);
                        if scalar == 40u32 || scalar == 91u32 || scalar == 123u32 {
                            state.modes.push(scalar as u8);
                        } else if ((scalar == 41u32 && lex_top(ref state) == 40u8) ||
                            (scalar == 93u32 && lex_top(ref state) == 91u8) ||
                            (scalar == 125u32 && lex_top(ref state) == 123u8)) {
                            lex_pop(ref state);
                        }
                        previous_dot = scalar == 46u32 && count == 1u64;
                                    matched = true;
                        break;
                    }
                }
                index = index + 1u64;
            }
            if !matched {
                lex_fail(ref state, 103u32, start, ref UNEXPECTED_CHARACTER);
                append_scalar(ref state.message, scalar);
                append_text(ref state.message, ref PERIOD);
            }
            continue;
        }
        previous_dot = false;
    }
    if state.code == 0u32 && len(state.modes) != 0u64 {
        var index = len(state.modes);
        while index != 0u64 {
            index = index - 1u64;
            if state.modes[index] == INTERPOLATION {
                lex_fail(ref state, 104u32, lex_position(ref state), ref UNTERMINATED_EXPRESSION);
                break;
            }
            if state.modes[index] == STRING_TEXT {
                lex_fail(ref state, 104u32, lex_position(ref state), ref UNTERMINATED_INTERPOLATION);
                break;
            }
        }
    }
    if state.code == 0u32 {
        state.value.truncate(0u64);
        lex_publish(source, ref state, TokenKind.End, lex_position(ref state), false, 0u64, 0u64);
    }
    return LexResult {
        code: state.code,
        position: state.error_position,
        message: copy state.message
    };
}

const TRIPLE_INTERPOLATION: [u8] = "Triple interpolated strings are not supported.";
