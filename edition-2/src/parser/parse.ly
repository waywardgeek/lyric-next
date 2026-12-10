package compiler;
import "common";

const PARSE_NEWLINE: [u8] = "\n";

// Publish only a complete successful tree. The source remains live throughout
// parsing and all byte-span resolution; nodes do not retain source storage.
func parse_syntax(source: SourceFile, expression: bool) -> ParseResult {
    source.syntax_root = null;
    let position = Position { offset: 0u64, line: 1u64, column: 1u64 };
    var state = ParseState {
        index: 0u64,
        half_close: false,
        depth: 0u64,
        code: 0u32,
        error_position: copy position,
        message: [],
    };
    var root: SyntaxNode? = null;
    while parse_take(source, ref state, ref PARSE_NEWLINE) {
    }
    if expression {
        match parse_expression(source, ref state, 1u64) {
            Ok(node) => {
                root = node;
            }
            Err(status) => {}
        }
    } else {
        match parse_file(source, ref state) {
            Ok(node) => {
                root = node;
            }
            Err(status) => {}
        }
    }
    while parse_take(source, ref state, ref PARSE_NEWLINE) {
    }
    var at_end = false;
    let token = parse_current(source, ref state);
    match token.kind {
        TokenKind.End => {
            at_end = !state.half_close;
        }
        _ => {}
    }
    if !at_end {
        parse_fail(source, ref state);
    }
    if state.code == 0u32 && root != null {
        if expression {
            let wrapper = SyntaxNode(SyntaxKind.Expression, copy root!.span,
                0u64, 0u64, false);
            wrapper.children.append(root!);
            source.syntax_root = wrapper;
        } else {
            source.syntax_root = root;
        }
    }
    return ParseResult {
        code: state.code,
        position: copy state.error_position,
        message: copy state.message,
    };
}
