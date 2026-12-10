package compiler;
alias std.relations as relations;

// Positions and spans are value-like coordinates in immutable source bytes.
struct Position {
    offset: u64,
    line: u64,
    column: u64,
}
struct Span {
    start: Position,
    byte_length: u64,
}

enum TokenKind {
    Identifier, Keyword, Integer, Float, Discard, End, TupleIndex, Punctuation, Newline,
    String, Byte, Symbol, StringStart, StringText, InterpStart,
    InterpEnd, StringEnd,
}

// The source strongly owns tokens in lexical order. Spelling and suffix are
// source spans, not duplicate strings. Only decoded literals own byte payloads.
class Token {
    kind: TokenKind
    span: Span
    suffix_offset: u64
    suffix_length: u64
    has_value: bool
    value: [u8]
    // Initialize all values, then append through the owner to establish both ends.
    func Token(self, source: SourceFile, kind: TokenKind, span: Span,
        suffix_offset: u64, suffix_length: u64, has_value: bool, value: [u8])
}
relation relations.ArrayList<SourceFile:tokens, Token:source> owns;

// Value-like diagnostic. Message owns its bytes; no model reference escapes.
struct LexResult {
    code: u32,
    position: Position,
    message: [u8],
}
func clear_tokens(source: SourceFile);

// Replace source-owned tokens; failures retain partial tokens for source cleanup.
func tokenize(source: SourceFile) -> LexResult;

ffi func inspect_tokens(source: SourceFile) -> bool;
