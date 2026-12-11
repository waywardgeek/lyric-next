package compiler;
import "common";

func SyntaxNode.SyntaxNode(self, kind: SyntaxKind, span: Span,
    text_offset: u64, text_length: u64, has_text: bool) {
    self.kind = kind;
    self.span = span;
    self.text_offset = text_offset;
    self.text_length = text_length;
    self.has_text = has_text;
    self.fact = null;
    self.semantic_phase = SEMANTIC_CLEAR;
    self.semantic_hint = null;
    self.semantic_expected = null;
}

// Only use this for wrappers that add no punctuation or keyword to the span.
// The maintained relationship performs both sides of attachment and retention.
func syntax_wrap_child(kind: SyntaxKind, child: SyntaxNode) -> SyntaxNode {
    let node = SyntaxNode(kind, copy child.span, 0u64, 0u64, false);
    node.children.append(child);
    return node;
}
