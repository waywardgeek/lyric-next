package compiler;
import "common";

const TOKEN_HEAD: [u8] = "{\"kind\":";
const TOKEN_TEXT: [u8] = ",\"text\":";
const TOKEN_LENGTH: [u8] = ",\"byteLength\":";
const TOKEN_SUFFIX: [u8] = ",\"suffix\":";
const TOKEN_VALUE: [u8] = ",\"value\":";
const TOKEN_NULL: [u8] = "null";
const TOKEN_CLOSE: [u8] = "}\n";
const TOKEN_KINDS: [[u8]] = [
    "identifier", "keyword", "integer", "float", "discard", "end", "punctuation", "newline",
    "string", "byte", "symbol", "fstring-start", "string-text", "interpolation-start", "interpolation-end", "fstring-end", "tuple-index",
];

// Category indices are explicit, not enum representation assumptions.
func token_kind_index(kind: TokenKind) -> u64 {
    match kind {
        TokenKind.Identifier => { return 0u64; }
        TokenKind.Keyword => { return 1u64; }
        TokenKind.Integer => { return 2u64; }
        TokenKind.Float => { return 3u64; }
        TokenKind.Discard => { return 4u64; }
        TokenKind.End => { return 5u64; }
        TokenKind.Punctuation => { return 6u64; }
        TokenKind.Newline => { return 7u64; }
        TokenKind.String => { return 8u64; }
        TokenKind.Byte => { return 9u64; }
        TokenKind.Symbol => { return 10u64; }
        TokenKind.StringStart => { return 11u64; }
        TokenKind.StringText => { return 12u64; }
        TokenKind.InterpStart => { return 13u64; }
        TokenKind.InterpEnd => { return 14u64; }
        TokenKind.StringEnd => { return 15u64; }
        TokenKind.TupleIndex => { return 16u64; }
    }
}

ffi func inspect_tokens(source: SourceFile) -> bool {
    var output: [u8] = [];
    var index = 0u64;
    while index < source.tokens.get_length() {
        let token = source.tokens.get_at(index);
        output.truncate(0u64);
        append_text(ref output, ref TOKEN_HEAD);
        // Kind spellings are immutable; copy only their few bytes to JSON output.
        output.push(34u8);
        append_text(ref output, ref TOKEN_KINDS[token_kind_index(token.kind)]);
        output.push(34u8);
        append_position(ref output, token.span.start.offset,
            token.span.start.line, token.span.start.column);
        append_text(ref output, ref TOKEN_TEXT);
        append_json_span(ref output, source.bytes, token.span.start.offset, token.span.byte_length);
        append_text(ref output, ref TOKEN_LENGTH);
        append_number(ref output, token.span.byte_length);
        append_text(ref output, ref TOKEN_SUFFIX);
        if token.suffix_length == 0u64 {
            append_text(ref output, ref TOKEN_NULL);
        } else {
            append_json_span(ref output, source.bytes, token.suffix_offset, token.suffix_length);
        }
        append_text(ref output, ref TOKEN_VALUE);
        if token.has_value {
            output.push(91u8);
            var byte_index = 0u64;
            while byte_index < len(token.value) {
                if byte_index != 0u64 {
                    output.push(44u8);
                }
                append_number(ref output, token.value[byte_index] as u64);
                byte_index = byte_index + 1u64;
            }
            output.push(93u8);
        } else {
            append_text(ref output, ref TOKEN_NULL);
        }
        append_text(ref output, ref TOKEN_CLOSE);
        if !write_bytes(1u32, output) {
            return false;
        }
        index = index + 1u64;
    }
    return true;
}
