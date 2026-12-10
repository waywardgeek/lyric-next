package compiler;
import "common";

const PARSE_OPERATORS: [[u8]] = [
    "||", "&&", "==", "!=", "<", ">", "<=", ">=", "|", "^", "&",
    "<<", ">>", "+", "-", "!+", "!-", "*", "/", "%", "!*"
];
const PARSE_PRECEDENCES: [u64] = [
    1u64, 2u64, 3u64, 3u64, 4u64, 4u64, 4u64, 4u64, 5u64, 6u64,
    7u64, 8u64, 8u64, 9u64, 9u64, 9u64, 9u64, 10u64, 10u64, 10u64, 10u64
];
const PARSE_PREFIXES: [[u8]] = ["-", "!-", "!", "ref"];
const PARSE_OPEN_PAREN: [u8] = "(";
const PARSE_CLOSE_PAREN: [u8] = ")";
const PARSE_TRUE: [u8] = "true";
const PARSE_FALSE: [u8] = "false";
const PARSE_NULL: [u8] = "null";

func parse_precedence(source: SourceFile, state: ref ParseState) -> u64 {
    var index = 0u64;
    while index < len(PARSE_OPERATORS) {
        if parse_at(source, ref state, ref PARSE_OPERATORS[index]) {
            return PARSE_PRECEDENCES[index];
        }
        index = index + 1u64;
    }
    return 0u64;
}

func parse_leaf(token: Token, kind: SyntaxKind) -> SyntaxNode {
    return SyntaxNode(kind, copy token.span, token.span.start.offset,
        token.span.byte_length, true);
}

// Primary alternatives build detached counted drafts. Rejected speculative
// alternatives restore the cursor before the next grammar choice.
func parse_primary(source: SourceFile, state: ref ParseState, header: bool) -> SyntaxNode? {
    if !header && parse_at(source, ref state, ref ST_OPEN) {
        return parse_dictionary(source, ref state);
    }
    if parse_at(source, ref state, ref FUN_SELF) {
        let self_token = parse_current(source, ref state);
        state.index = state.index + 1u64;
        return parse_leaf(self_token, SyntaxKind.Name);
    }
    if parse_at(source, ref state, ref ST_IF) {
        return parse_if(source, ref state);
    }
    if parse_at(source, ref state, ref MATCH_WORD) {
        return parse_match(source, ref state);
    }
    let token = parse_current(source, ref state);
    match token.kind {
        TokenKind.StringStart => {
            return parse_interpolated_string(source, ref state);
        }
        _ => {}
    }
    if parse_at(source, ref state, ref PARSE_OPEN_PAREN) {
        let checkpoint = parse_checkpoint(ref state);
        let closure = parse_closure(source, ref state);
        if closure != null {
            return closure;
        }
        parse_restore(ref state, ref checkpoint);
        if state.code != 0u32 {
            return null;
        }
    }
    if parse_take(source, ref state, ref PARSE_OPEN_PAREN) {
        if parse_take(source, ref state, ref PARSE_CLOSE_PAREN) {
            let unit_node = parse_wrapper(source, ref state, SyntaxKind.Unit);
            parse_finish_span(source, ref state, unit_node, token.span.start);
            return unit_node;
        }
        let inner = parse_expression(source, ref state, 1u64);
        if inner == null {
            return null;
        }
        if parse_take(source, ref state, ref PARSE_COMMA) {
            let tuple = parse_wrapper(source, ref state, SyntaxKind.Tuple);
            tuple.children.append(inner!);
            while !parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
                let element = parse_expression(source, ref state, 1u64);
                if element == null {
                    return null;
                }
                tuple.children.append(element!);
                if !parse_take(source, ref state, ref PARSE_COMMA) {
                    break;
                }
            }
            if !parse_take(source, ref state, ref PARSE_CLOSE_PAREN) {
                parse_fail(source, ref state);
                return null;
            }
            parse_finish_span(source, ref state, tuple, token.span.start);
            return tuple;
        }
        if !parse_take(source, ref state, ref PARSE_CLOSE_PAREN) {
            parse_fail(source, ref state);
            return null;
        }
        let group = parse_wrapper(source, ref state, SyntaxKind.Group);
        group.children.append(inner!);
        parse_finish_span(source, ref state, group, token.span.start);
        return group;
    }
    if parse_take(source, ref state, ref PARSE_OPEN_BRACKET) {
        let array = parse_wrapper(source, ref state, SyntaxKind.Array);
        while !parse_at(source, ref state, ref PARSE_CLOSE_BRACKET) {
            let element = parse_expression(source, ref state, 1u64);
            if element == null {
                return null;
            }
            array.children.append(element!);
            if !parse_take(source, ref state, ref PARSE_COMMA) {
                break;
            }
        }
        if !parse_take(source, ref state, ref PARSE_CLOSE_BRACKET) {
            parse_fail(source, ref state);
            return null;
        }
        parse_finish_span(source, ref state, array, token.span.start);
        return array;
    }
    if !header && parse_identifier(source, ref state) {
        let checkpoint = parse_checkpoint(ref state);
        let record = parse_record(source, ref state);
        if record != null {
            return record;
        }
        parse_restore(ref state, ref checkpoint);
        if state.code != 0u32 {
            return null;
        }
    }
    var kind = SyntaxKind.Literal;
    var accepted = false;
    match token.kind {
        TokenKind.Identifier => {
            kind = SyntaxKind.Name;
            accepted = true;
        }
        TokenKind.Integer => {
            kind = SyntaxKind.Integer;
            accepted = true;
        }
        TokenKind.Float => {
            kind = SyntaxKind.Float;
            accepted = true;
        }
        TokenKind.String => {
            kind = SyntaxKind.String;
            accepted = true;
        }
        TokenKind.Byte => {
            kind = SyntaxKind.Byte;
            accepted = true;
        }
        TokenKind.Symbol => {
            kind = SyntaxKind.Symbol;
            accepted = true;
        }
        _ => {}
    }
    if (parse_at(source, ref state, ref PARSE_TRUE)
        || parse_at(source, ref state, ref PARSE_FALSE)
        || parse_at(source, ref state, ref PARSE_NULL)) {
        accepted = true;
    }
    if !accepted || state.half_close {
        parse_fail_message(source, ref state, ref EXPECT_EXPRESSION);
        return null;
    }
    state.index = state.index + 1u64;
    let node = parse_leaf(token, kind);
    match kind {
        SyntaxKind.Symbol => {
            // Keep source spelling; later constant construction decodes the child.
            node.children.append(parse_leaf(token, SyntaxKind.String));
        }
        _ => {}
    }
    return node;
}

func parse_prefix(source: SourceFile, state: ref ParseState, header: bool) -> SyntaxNode? {
    var index = 0u64;
    while index < len(PARSE_PREFIXES) {
        if parse_at(source, ref state, ref PARSE_PREFIXES[index]) {
            if !parse_enter(source, ref state) {
                return null;
            }
            let operation = parse_current(source, ref state);
            state.index = state.index + 1u64;
            let operand = parse_prefix(source, ref state, header);
            state.depth = state.depth - 1u64;
            if operand == null {
                return null;
            }
            let node = parse_leaf(operation, SyntaxKind.Unary);
            node.children.append(operand!);
            node.span.byte_length = (operand!.span.start.offset
                + operand!.span.byte_length - node.span.start.offset);
            return node;
        }
        index = index + 1u64;
    }
    return parse_postfix(source, ref state, header);
}

// Increasing the right threshold makes equal-precedence operators left
// associative. Each successful iteration replaces a counted local holder;
// the new node's membership already retains the previous left subtree.
func parse_expression(source: SourceFile, state: ref ParseState,
    minimum: u64) -> SyntaxNode? {
    return parse_expression_context(source, ref state, minimum, false);
}

// Header parsing leaves a following brace for the control-flow body.
func parse_expression_context(source: SourceFile, state: ref ParseState,
    minimum: u64, header: bool) -> SyntaxNode? {
    if !parse_enter(source, ref state) {
        return null;
    }
    var left = parse_prefix(source, ref state, header);
    while left != null && state.code == 0u32 {
        let precedence = parse_precedence(source, ref state);
        if precedence < minimum {
            break;
        }
        let operation = parse_current(source, ref state);
        state.index = state.index + 1u64;
        let right = parse_expression_context(source, ref state, precedence + 1u64, header);
        if right == null {
            left = null;
            break;
        }
        let node = parse_leaf(operation, SyntaxKind.Binary);
        node.span.start = copy left!.span.start;
        node.span.byte_length = (right!.span.start.offset
            + right!.span.byte_length - node.span.start.offset);
        node.children.append(left!);
        node.children.append(right!);
        left = node;
    }
    state.depth = state.depth - 1u64;
    return left;
}
