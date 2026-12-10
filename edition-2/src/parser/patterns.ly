package compiler;
import "common";

const PATTERN_OR: [u8] = "|";
const MATCH_WORD: [u8] = "match";
const MATCH_ARROW: [u8] = "=>";
const PATTERN_MINUS: [u8] = "-";

// Pattern recursion shares the parser's resource guard. No pattern draft is
// attached to an existing tree until the complete alternative has succeeded.
func parse_pattern(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    if !parse_enter(source, ref state) {
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let start = parse_current(source, ref state).span.start;
    let result = parse_pattern_inner(source, ref state);
    state.depth = state.depth - 1u64;
    let node = result?;
    parse_finish_span(source, ref state, node, start);
    return Result<SyntaxNode>.Ok(node);
}

func parse_pattern_inner(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let token = parse_current(source, ref state);
    match token.kind {
        TokenKind.Discard => {
            state.index = state.index + 1u64;
            return Result<SyntaxNode>.Ok(parse_leaf(token, SyntaxKind.Wildcard));
        }
        _ => {}
    }
    if parse_take(source, ref state, ref PARSE_OPEN_PAREN) {
        let tuple = parse_wrapper(source, ref state, SyntaxKind.PatternTuple);
        let first = parse_pattern(source, ref state)?;
        tuple.children.append(first);
        parse_expect(source, ref state, ref PARSE_COMMA)?;
        while !parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
            let child = parse_pattern(source, ref state)?;
            tuple.children.append(child);
            if !parse_take(source, ref state, ref PARSE_COMMA) {
                break;
            }
            if parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
                break;
            }
        }
        parse_expect(source, ref state, ref PARSE_CLOSE_PAREN)?;
        return Result<SyntaxNode>.Ok(tuple);
    }
    if parse_take(source, ref state, ref PATTERN_MINUS) {
        let integer = parse_current(source, ref state);
        match integer.kind {
            TokenKind.Integer => {}
            _ => {
                parse_fail(source, ref state);
                return Result<SyntaxNode>.Err(parse_error(ref state));
            }
        }
        state.index = state.index + 1u64;
        let negative = parse_leaf(token, SyntaxKind.PatternNegative);
        negative.children.append(parse_leaf(integer, SyntaxKind.Literal));
        return Result<SyntaxNode>.Ok(negative);
    }
    var literal = false;
    match token.kind {
        TokenKind.Integer => {
            literal = true;
        }
        TokenKind.Byte => {
            literal = true;
        }
        TokenKind.Symbol => {
            literal = true;
        }
        TokenKind.String => {
            // The lexer gives raw and ordinary strings the same category.
            // Triple-quote spelling distinguishes the forbidden pattern form.
            literal = true;
            let start = token.span.start.offset;
            if token.span.byte_length >= 3u64 {
                if (source.bytes[start] == 34u8 && source.bytes[start + 1u64] == 34u8
                    && source.bytes[start + 2u64] == 34u8) {
                    literal = false;
                }
            }
        }
        _ => {}
    }
    if (parse_at(source, ref state, ref PARSE_TRUE)
        || parse_at(source, ref state, ref PARSE_FALSE)
        || parse_at(source, ref state, ref PARSE_NULL)) {
        literal = true;
    }
    if literal {
        state.index = state.index + 1u64;
        return Result<SyntaxNode>.Ok(parse_leaf(token, SyntaxKind.PatternLiteral));
    }
    let name = parse_qualified_name(source, ref state)?;
    let result = parse_wrapper(source, ref state, SyntaxKind.PatternName);
    result.children.append(name);
    let arguments_start = parse_current(source, ref state).span.start;
    if parse_take(source, ref state, ref PARSE_OPEN_PAREN) {
        let arguments = parse_wrapper(source, ref state, SyntaxKind.PatternArguments);
        if !parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
            while true {
                let argument = parse_pattern(source, ref state)?;
                arguments.children.append(argument);
                if !parse_take(source, ref state, ref PARSE_COMMA) {
                    break;
                }
                if parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
                    break;
                }
            }
        }
        parse_expect(source, ref state, ref PARSE_CLOSE_PAREN)?;
        parse_finish_span(source, ref state, arguments, arguments_start);
        result.children.append(arguments);
    }
    return Result<SyntaxNode>.Ok(result);
}

func parse_match(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let start = parse_current(source, ref state).span.start;
    state.index = state.index + 1u64;
    let result = parse_wrapper(source, ref state, SyntaxKind.Match);
    let scrutinee = parse_expression_context(source, ref state, 1u64, true)?;
    result.children.append(scrutinee);
    parse_expect(source, ref state, ref ST_OPEN)?;
    parse_skip_separators(source, ref state);
    while !parse_at(source, ref state, ref ST_CLOSE) {
        let arm = parse_wrapper(source, ref state, SyntaxKind.MatchArm);
        let alternatives = parse_wrapper(source, ref state, SyntaxKind.Patterns);
        while true {
            let pattern = parse_pattern(source, ref state)?;
            alternatives.children.append(pattern);
            if !parse_take(source, ref state, ref PATTERN_OR) {
                break;
            }
        }
        parse_finish_span(source, ref state, alternatives, alternatives.span.start);
        arm.children.append(alternatives);
        let guard_start = parse_current(source, ref state).span.start;
        if parse_take(source, ref state, ref ST_IF) {
            let condition = parse_expression(source, ref state, 1u64)?;
            let guard = parse_wrapper(source, ref state, SyntaxKind.Guard);
            guard.children.append(condition);
            parse_finish_span(source, ref state, guard, guard_start);
            arm.children.append(guard);
        }
        parse_expect(source, ref state, ref MATCH_ARROW)?;
        var body: SyntaxNode? = null;
        if parse_at(source, ref state, ref ST_OPEN) {
            body = parse_block(source, ref state)?;
        } else {
            body = parse_expression(source, ref state, 1u64)?;
        }
        arm.children.append(body!);
        parse_finish_span(source, ref state, arm, arm.span.start);
        result.children.append(arm);
        if parse_take(source, ref state, ref PARSE_COMMA) {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        parse_skip_separators(source, ref state);
    }
    parse_expect(source, ref state, ref ST_CLOSE)?;
    parse_finish_span(source, ref state, result, start);
    return Result<SyntaxNode>.Ok(result);
}
