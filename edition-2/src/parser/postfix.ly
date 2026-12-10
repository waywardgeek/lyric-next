package compiler;
import "common";

const PARSE_LESS: [u8] = "<";
const PARSE_COMMA: [u8] = ",";
const PARSE_DOT: [u8] = ".";

// Structural wrappers have no spelling. Start with an empty span; the enclosing
// production finishes its full span once its closing syntax has been consumed.
func parse_wrapper(source: SourceFile, state: ref ParseState,
    kind: SyntaxKind) -> SyntaxNode {
    let position = parse_position(source, ref state);
    let span = Span { start: position, byte_length: 0u64 };
    return SyntaxNode(kind, span, 0u64, 0u64, false);
}

func parse_identifier(source: SourceFile, state: ref ParseState) -> bool {
    if state.half_close || state.code != 0u32 {
        return false;
    }
    let token = parse_current(source, ref state);
    match token.kind {
        TokenKind.Identifier => {
            return true;
        }
        _ => {
            return false;
        }
    }
}

// Required type arguments build a detached draft. The caller decides whether
// this draft belongs to a committed type or a speculative expression suffix.
func parse_type_arguments(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let start = parse_position(source, ref state);
    parse_expect(source, ref state, ref PARSE_LESS)?;
    let arguments = parse_wrapper(source, ref state, SyntaxKind.TypeArguments);
    while true {
        let argument = parse_binding_argument(source, ref state)?;
        arguments.children.append(argument);
        if !parse_take(source, ref state, ref PARSE_COMMA) {
            break;
        }
    }
    if !parse_type_close(source, ref state) {
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    parse_finish_span(source, ref state, arguments, start);
    return Result<SyntaxNode>.Ok(arguments);
}

func parse_named_type(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let start = parse_position(source, ref state);
    if !parse_identifier(source, ref state) {
        parse_fail_message(source, ref state, ref EXPECT_IDENTIFIER);
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let token = parse_current(source, ref state);
    state.index = state.index + 1u64;
    var result = parse_leaf(token, SyntaxKind.TypeName);
    while parse_at(source, ref state, ref PARSE_DOT) {
        var saved_member = parse_checkpoint(ref state);
        state.index = state.index + 1u64;
        if !parse_identifier(source, ref state) {
            parse_restore(ref state, ref saved_member);
            break;
        }
        let member = parse_current(source, ref state);
        state.index = state.index + 1u64;
        let qualified = parse_leaf(member, SyntaxKind.TypeMember);
        parse_finish_span(source, ref state, qualified, start);
        qualified.children.append(result);
        result = qualified;
    }
    if parse_at(source, ref state, ref PARSE_LESS) {
        var saved_arguments = parse_checkpoint(ref state);
        match parse_type_arguments(source, ref state) {
            Ok(arguments) => {
                let application = parse_wrapper(source, ref state, SyntaxKind.TypeApplication);
                parse_finish_span(source, ref state, application, start);
                application.children.append(result);
                application.children.append(arguments);
                result = application;
            }
            Err(status) => {
                if state.code == 203u32 {
                    return Result<SyntaxNode>.Err(status);
                }
                parse_restore(ref state, ref saved_arguments);
            }
        }
    }
    return Result<SyntaxNode>.Ok(result);
}

// Failed generic recognition must not attach to the existing expression.
// Restoring the value checkpoint also restores a partially consumed >> token.
// Counted locals release the detached argument draft on failure.
func parse_expression_generics(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode?> {
    var saved = parse_checkpoint(ref state);
    match parse_type_arguments(source, ref state) {
        Ok(arguments) => {
            if (parse_at(source, ref state, ref PARSE_OPEN_PAREN)
                || parse_at(source, ref state, ref PARSE_DOT)) {
                return Result<SyntaxNode?>.Ok(arguments);
            }
        }
        Err(status) => {
            if state.code == 203u32 {
                return Result<SyntaxNode?>.Err(status);
            }
        }
    }
    parse_restore(ref state, ref saved);
    return Result<SyntaxNode?>.Ok(null);
}

func parse_postfix(source: SourceFile, state: ref ParseState, header: bool) -> Result<SyntaxNode> {
    let start = parse_position(source, ref state);
    var expression = parse_primary(source, ref state, header)?;
    while state.code == 0u32 {
        if parse_at(source, ref state, ref PARSE_LESS) {
            let arguments = parse_expression_generics(source, ref state)?;
            if arguments != null {
                let generic = parse_wrapper(source, ref state, SyntaxKind.Generic);
                parse_finish_span(source, ref state, generic, start);
                generic.children.append(expression);
                generic.children.append(arguments!);
                expression = generic;
            }
        }
        if state.code != 0u32 {
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        if parse_take(source, ref state, ref PARSE_OPEN_PAREN) {
            let call = parse_wrapper(source, ref state, SyntaxKind.Call);
            call.children.append(expression);
            while !parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
                let argument = parse_expression(source, ref state, 1u64)?;
                call.children.append(argument);
                if !parse_take(source, ref state, ref PARSE_COMMA) {
                    break;
                }
            }
            parse_expect(source, ref state, ref PARSE_CLOSE_PAREN)?;
            expression = call;
        } else if parse_take(source, ref state, ref PARSE_DOT) {
            let member = parse_current(source, ref state);
            var accepted = parse_identifier(source, ref state);
            match member.kind {
                TokenKind.TupleIndex => {
                    accepted = true;
                }
                _ => {}
            }
            if !accepted {
                parse_fail(source, ref state);
                return Result<SyntaxNode>.Err(parse_error(ref state));
            }
            state.index = state.index + 1u64;
            let access = parse_leaf(member, SyntaxKind.Member);
            access.children.append(expression);
            expression = access;
        } else if (parse_at(source, ref state, ref PARSE_BANG)
            || parse_at(source, ref state, ref PARSE_QUESTION)) {
            let operation = parse_current(source, ref state);
            state.index = state.index + 1u64;
            let postfix = parse_leaf(operation, SyntaxKind.Postfix);
            postfix.children.append(expression);
            expression = postfix;
        } else if (parse_at(source, ref state, ref PARSE_AS)
            || parse_at(source, ref state, ref PARSE_WRAP_AS)) {
            let operation = parse_current(source, ref state);
            state.index = state.index + 1u64;
            let target = parse_type(source, ref state, false)?;
            let cast = parse_leaf(operation, SyntaxKind.Cast);
            cast.children.append(expression);
            cast.children.append(target);
            expression = cast;
        } else if parse_take(source, ref state, ref PARSE_OPEN_BRACKET) {
            var lower: SyntaxNode? = null;
            if !parse_at(source, ref state, ref PARSE_COLON) {
                lower = parse_expression(source, ref state, 1u64)?;
            }
            if parse_take(source, ref state, ref PARSE_COLON) {
                let slice = parse_wrapper(source, ref state, SyntaxKind.Slice);
                slice.children.append(expression);
                let low = parse_wrapper(source, ref state, SyntaxKind.LowerBound);
                if lower != null {
                    low.span = copy lower!.span;
                    low.children.append(lower!);
                }
                slice.children.append(low);
                let high = parse_wrapper(source, ref state, SyntaxKind.UpperBound);
                if !parse_at(source, ref state, ref PARSE_CLOSE_BRACKET) {
                    let upper = parse_expression(source, ref state, 1u64)?;
                    high.span = copy upper.span;
                    high.children.append(upper);
                }
                slice.children.append(high);
                expression = slice;
            } else {
                let index = parse_wrapper(source, ref state, SyntaxKind.Index);
                index.children.append(expression);
                index.children.append(lower!);
                expression = index;
            }
            parse_expect(source, ref state, ref PARSE_CLOSE_BRACKET)?;
        } else if parse_take(source, ref state, ref PARSE_IS) {
            let name = parse_qualified_name(source, ref state)?;
            let test = parse_wrapper(source, ref state, SyntaxKind.VariantTest);
            test.children.append(expression);
            test.children.append(name);
            expression = test;
        } else {
            break;
        }
        parse_finish_span(source, ref state, expression, start);
    }
    return Result<SyntaxNode>.Ok(expression);
}

const PARSE_BANG: [u8] = "!";
const PARSE_QUESTION: [u8] = "?";
const PARSE_AS: [u8] = "as";
const PARSE_WRAP_AS: [u8] = "!as";
const PARSE_OPEN_BRACKET: [u8] = "[";
const PARSE_CLOSE_BRACKET: [u8] = "]";
const PARSE_COLON: [u8] = ":";
const PARSE_IS: [u8] = "is";

// A variant's qualified name stops before a tuple selector. Leave that dot
// untouched so the enclosing postfix loop can consume it on the test result.
func parse_qualified_name(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let start = parse_position(source, ref state);
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let token = parse_current(source, ref state);
    state.index = state.index + 1u64;
    var result = parse_leaf(token, SyntaxKind.Name);
    while parse_at(source, ref state, ref PARSE_DOT) {
        var saved = parse_checkpoint(ref state);
        state.index = state.index + 1u64;
        if !parse_identifier(source, ref state) {
            parse_restore(ref state, ref saved);
            break;
        }
        let member = parse_current(source, ref state);
        state.index = state.index + 1u64;
        let access = parse_leaf(member, SyntaxKind.Member);
        parse_finish_span(source, ref state, access, start);
        access.children.append(result);
        result = access;
    }
    return Result<SyntaxNode>.Ok(result);
}
