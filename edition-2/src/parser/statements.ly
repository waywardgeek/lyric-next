package compiler;
import "common";

const ST_OPEN: [u8] = "{";
const ST_CLOSE: [u8] = "}";
const ST_LET: [u8] = "let";
const ST_VAR: [u8] = "var";
const ST_IF: [u8] = "if";
const ST_ELSE: [u8] = "else";
const ST_WHILE: [u8] = "while";
const ST_FOR: [u8] = "for";
const ST_IN: [u8] = "in";
const ST_RETURN: [u8] = "return";
const ST_YIELD: [u8] = "yield";
const ST_BREAK: [u8] = "break";
const ST_CONTINUE: [u8] = "continue";
const ST_ASSIGNMENTS: [[u8]] = ["=", "+=", "-=", "*=", "/=", "!+=", "!-=", "!*="];
const ST_DISCARD: [u8] = "_";

func parse_expect(source: SourceFile, state: ref ParseState,
    spelling: const ref [u8]) -> bool {
    if parse_take(source, ref state, ref spelling) {
        return true;
    }
    parse_fail(source, ref state);
    return false;
}

// Separator runs have one discard marker at most, anchored at their first
// semicolon. Leading separators have no preceding value to discard.
func parse_skip_separators(source: SourceFile, state: ref ParseState) {
    while (parse_take(source, ref state, ref PARSE_NEWLINE)
        || parse_take(source, ref state, ref DECL_SEMICOLON)) {
    }
}

func parse_binding_pattern(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    return parse_pattern(source, ref state);
}

func parse_binding(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let keyword = parse_current(source, ref state);
    state.index = state.index + 1u64;
    let binding = parse_leaf(keyword, SyntaxKind.Binding);
    let pattern = parse_binding_pattern(source, ref state);
    if pattern == null {
        return null;
    }
    binding.children.append(pattern!);
    if parse_take(source, ref state, ref PARSE_COLON) {
        let annotation = parse_type(source, ref state, true);
        if annotation == null {
            return null;
        }
        let wrapper = parse_wrapper(source, ref state, SyntaxKind.Annotation);
        wrapper.children.append(annotation!);
        wrapper.span = annotation!.span;
        binding.children.append(wrapper);
    }
    if parse_take(source, ref state, ref DECL_EQUAL) {
        let initializer = parse_expression(source, ref state, 1u64);
        if initializer == null {
            return null;
        }
        binding.children.append(initializer!);
    }
    parse_finish_span(source, ref state, binding, keyword.span.start);
    return binding;
}

func parse_block(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    if !parse_enter(source, ref state) {
        return null;
    }
    let result = parse_block_body(source, ref state);
    state.depth = state.depth - 1u64;
    return result;
}

func parse_block_body(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let block = parse_wrapper(source, ref state, SyntaxKind.Block);
    if !parse_expect(source, ref state, ref ST_OPEN) {
        return null;
    }
    parse_skip_separators(source, ref state);
    while !parse_at(source, ref state, ref ST_CLOSE) {
        match parse_current(source, ref state).kind {
            TokenKind.End => {
                parse_fail_message(source, ref state, ref EXPECT_BLOCK_CLOSE);
                return null;
            }
            _ => {}
        }
        let statement = parse_statement(source, ref state);
        if statement == null {
            return null;
        }
        block.children.append(statement!);
        if !parse_at(source, ref state, ref ST_CLOSE) {
            if !parse_separators(source, ref state, block) {
                parse_fail(source, ref state);
                return null;
            }
        }
    }
    if !parse_expect(source, ref state, ref ST_CLOSE) {
        return null;
    }
    parse_finish_span(source, ref state, block, block.span.start);
    return block;
}

func parse_if(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_current(source, ref state).span.start;
    if !parse_expect(source, ref state, ref ST_IF) {
        return null;
    }
    let result = parse_wrapper(source, ref state, SyntaxKind.If);
    let condition = parse_expression_context(source, ref state, 1u64, true);
    if condition == null {
        return null;
    }
    let body = parse_block(source, ref state);
    if body == null {
        return null;
    }
    result.children.append(condition!);
    result.children.append(body!);
    let before_else = parse_checkpoint(ref state);
    while parse_take(source, ref state, ref PARSE_NEWLINE) {
    }
    if parse_take(source, ref state, ref ST_ELSE) {
        var alternative: SyntaxNode? = null;
        if parse_at(source, ref state, ref ST_IF) {
            // Re-enter through expressions to bound an else-if chain as well.
            alternative = parse_expression(source, ref state, 1u64);
        } else {
            alternative = parse_block(source, ref state);
        }
        if alternative == null {
            return null;
        }
        result.children.append(alternative!);
    } else {
        parse_restore(ref state, ref before_else);
    }
    parse_finish_span(source, ref state, result, start);
    return result;
}

func parse_statement(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_current(source, ref state).span.start;
    // A brace statement prefers a block. A colon can reject that choice and
    // allow a dictionary expression, without mutating any preexisting tree.
    if parse_at(source, ref state, ref ST_OPEN) {
        let checkpoint = parse_checkpoint(ref state);
        let block = parse_block(source, ref state);
        if block != null {
            return block;
        }
        parse_restore(ref state, ref checkpoint);
        if state.code != 0u32 {
            return null;
        }
    }
    if (parse_at(source, ref state, ref ST_VAR)
        || parse_at(source, ref state, ref ST_LET)) {
        return parse_binding(source, ref state);
    }
    if parse_at(source, ref state, ref ST_IF) {
        return parse_expression(source, ref state, 1u64);
    }
    if parse_take(source, ref state, ref ST_WHILE) {
        let loop = parse_wrapper(source, ref state, SyntaxKind.While);
        let condition = parse_expression_context(source, ref state, 1u64, true);
        if condition == null {
            return null;
        }
        let body = parse_block(source, ref state);
        if body == null {
            return null;
        }
        loop.children.append(condition!);
        loop.children.append(body!);
        parse_finish_span(source, ref state, loop, start);
        return loop;
    }
    if parse_take(source, ref state, ref ST_FOR) {
        var loop = parse_wrapper(source, ref state, SyntaxKind.For);
        if parse_at(source, ref state, ref TYPE_REF) {
            loop = parse_leaf(parse_current(source, ref state), SyntaxKind.For);
            state.index = state.index + 1u64;
        }
        let pattern = parse_binding_pattern(source, ref state);
        if pattern == null {
            return null;
        }
        loop.children.append(pattern!);
        if parse_take(source, ref state, ref PARSE_COMMA) {
            if !parse_identifier(source, ref state) {
                parse_fail(source, ref state);
                return null;
            }
            loop.children.append(parse_leaf(parse_current(source, ref state),
                SyntaxKind.IterationIndex));
            state.index = state.index + 1u64;
        }
        if !parse_expect(source, ref state, ref ST_IN) {
            return null;
        }
        let value = parse_expression_context(source, ref state, 1u64, true);
        if value == null {
            return null;
        }
        let iterable = parse_wrapper(source, ref state, SyntaxKind.Iterable);
        iterable.children.append(value!);
        iterable.span = value!.span;
        let body = parse_block(source, ref state);
        if body == null {
            return null;
        }
        loop.children.append(iterable);
        loop.children.append(body!);
        parse_finish_span(source, ref state, loop, start);
        return loop;
    }
    if (parse_at(source, ref state, ref ST_RETURN)
        || parse_at(source, ref state, ref ST_YIELD)) {
        let token = parse_current(source, ref state);
        var kind = SyntaxKind.Return;
        if parse_at(source, ref state, ref ST_YIELD) {
            kind = SyntaxKind.Yield;
        }
        state.index = state.index + 1u64;
        let result = parse_wrapper(source, ref state, kind);
        if (!parse_at(source, ref state, ref DECL_SEMICOLON)
            && !parse_at(source, ref state, ref PARSE_NEWLINE)
            && !parse_at(source, ref state, ref ST_CLOSE)
            && !parse_is_end(source, ref state)) {
            let value = parse_expression(source, ref state, 1u64);
            if value == null {
                return null;
            }
            result.children.append(value!);
        }
        parse_finish_span(source, ref state, result, start);
        return result;
    }
    let token = parse_current(source, ref state);
    if parse_take(source, ref state, ref ST_BREAK) {
        let result = parse_wrapper(source, ref state, SyntaxKind.Break);
        parse_finish_span(source, ref state, result, start);
        return result;
    }
    if parse_take(source, ref state, ref ST_CONTINUE) {
        let result = parse_wrapper(source, ref state, SyntaxKind.Continue);
        parse_finish_span(source, ref state, result, start);
        return result;
    }
    let expression = parse_expression(source, ref state, 1u64);
    if expression == null {
        return null;
    }
    var index = 0u64;
    while index < len(ST_ASSIGNMENTS) {
        let operator_token = parse_current(source, ref state);
        if parse_take(source, ref state, ref ST_ASSIGNMENTS[index]) {
            let value = parse_expression(source, ref state, 1u64);
            if value == null {
                return null;
            }
            let assignment = parse_leaf(operator_token, SyntaxKind.Assignment);
            assignment.children.append(expression!);
            assignment.children.append(value!);
            parse_finish_span(source, ref state, assignment, start);
            return assignment;
        }
        index = index + 1u64;
    }
    let statement = parse_wrapper(source, ref state, SyntaxKind.ExpressionStatement);
    statement.children.append(expression!);
    statement.span = expression!.span;
    return statement;
}
