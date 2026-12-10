package compiler;
import "common";

func SyntaxNode.SyntaxNode(self, kind: SyntaxKind, span: Span,
    text_offset: u64, text_length: u64, has_text: bool) {
    self.kind = kind;
    self.span = span;
    self.text_offset = text_offset;
    self.text_length = text_length;
    self.has_text = has_text;
}
