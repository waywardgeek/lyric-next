package compiler;
import "common";

func Token.Token(self, source: SourceFile, kind: TokenKind, span: Span,
    suffix_offset: u64, suffix_length: u64, has_value: bool, value: [u8]) {
    self.kind = kind;
    self.span = span;
    self.suffix_offset = suffix_offset;
    self.suffix_length = suffix_length;
    self.has_value = has_value;
    self.value = copy value;
    source.tokens.append(self);
}

// Re-lexing replaces the entire sequence. Fetch from the surviving source on
// every iteration: destroying a token also removes its generated membership.
func clear_tokens(source: SourceFile) {
    // Re-lexing invalidates the accepted tree before replacing its token stream.
    source.syntax_root = null;
    while source.tokens.get_length() != 0u64 {
        let last = source.tokens.get_length() - 1u64;
        source.tokens.get_at(last).destroy();
    }
}
