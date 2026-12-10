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
func parse_type_arguments(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_position(source, ref state);
    if !parse_take(source, ref state, ref PARSE_LESS) {
        parse_fail(source, ref state);
        return null;
    }
    let arguments = parse_wrapper(source, ref state, SyntaxKind.TypeArguments);
    while true {
        let argument = parse_binding_argument(source, ref state);
        if argument == null {
            return null;
        }
        arguments.children.append(argument!);
        if !parse_take(source, ref state, ref PARSE_COMMA) {
            break;
        }
    }
    if !parse_type_close(source, ref state) {
        return null;
    }
    parse_finish_span(source, ref state, arguments, start);
    return arguments;
}

func parse_named_type(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_position(source, ref state);
    if !parse_identifier(source, ref state) {
        parse_fail_message(source, ref state, ref EXPECT_IDENTIFIER);
        return null;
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
        let arguments = parse_type_arguments(source, ref state);
        if arguments != null {
            let application = parse_wrapper(source, ref state, SyntaxKind.TypeApplication);
            parse_finish_span(source, ref state, application, start);
            application.children.append(result);
            application.children.append(arguments!);
            result = application;
        } else {
            parse_restore(ref state, ref saved_arguments);
        }
    }
    return result;
}

// Failed generic recognition must not attach to the existing expression.
// Restoring the value checkpoint also restores a partially consumed >> token.
// Counted locals release the detached argument draft on failure.
func parse_expression_generics(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    var saved = parse_checkpoint(ref state);
    let arguments = parse_type_arguments(source, ref state);
    if (arguments != null
        && (parse_at(source, ref state, ref PARSE_OPEN_PAREN)
            || parse_at(source, ref state, ref PARSE_DOT))) {
        return arguments;
    }
    parse_restore(ref state, ref saved);
    return null;
}

func parse_postfix(source: SourceFile, state: ref ParseState, header: bool) -> SyntaxNode? {
    let start = parse_position(source, ref state);
    var expression = parse_primary(source, ref state, header);
    if expression == null {
        return null;
    }
    while state.code == 0u32 {
        if parse_at(source, ref state, ref PARSE_LESS) {
            let arguments = parse_expression_generics(source, ref state);
            if arguments != null {
                let generic = parse_wrapper(source, ref state, SyntaxKind.Generic);
                parse_finish_span(source, ref state, generic, start);
                generic.children.append(expression!);
                generic.children.append(arguments!);
                expression = generic;
            }
        }
        if state.code != 0u32 {
            return null;
        }
        if parse_take(source, ref state, ref PARSE_OPEN_PAREN) {
            let call = parse_wrapper(source, ref state, SyntaxKind.Call);
            call.children.append(expression!);
            while !parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
                let argument = parse_expression(source, ref state, 1u64);
                if argument == null {
                    return null;
                }
                call.children.append(argument!);
                if !parse_take(source, ref state, ref PARSE_COMMA) {
                    break;
                }
            }
            if !parse_take(source, ref state, ref PARSE_CLOSE_PAREN) {
                parse_fail(source, ref state);
                return null;
            }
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
                return null;
            }
            state.index = state.index + 1u64;
            let access = parse_leaf(member, SyntaxKind.Member);
            access.children.append(expression!);
            expression = access;
        } else if (parse_at(source, ref state, ref PARSE_BANG)
            || parse_at(source, ref state, ref PARSE_QUESTION)) {
            let operation = parse_current(source, ref state);
            state.index = state.index + 1u64;
            let postfix = parse_leaf(operation, SyntaxKind.Postfix);
            postfix.children.append(expression!);
            expression = postfix;
        } else if (parse_at(source, ref state, ref PARSE_AS)
            || parse_at(source, ref state, ref PARSE_WRAP_AS)) {
            let operation = parse_current(source, ref state);
            state.index = state.index + 1u64;
            let target = parse_type(source, ref state, false);
            if target == null {
                return null;
            }
            let cast = parse_leaf(operation, SyntaxKind.Cast);
            cast.children.append(expression!);
            cast.children.append(target!);
            expression = cast;
        } else if parse_take(source, ref state, ref PARSE_OPEN_BRACKET) {
            var lower: SyntaxNode? = null;
            if !parse_at(source, ref state, ref PARSE_COLON) {
                lower = parse_expression(source, ref state, 1u64);
                if lower == null {
                    return null;
                }
            }
            if parse_take(source, ref state, ref PARSE_COLON) {
                let slice = parse_wrapper(source, ref state, SyntaxKind.Slice);
                slice.children.append(expression!);
                let low = parse_wrapper(source, ref state, SyntaxKind.LowerBound);
                if lower != null {
                    low.span = copy lower!.span;
                    low.children.append(lower!);
                }
                slice.children.append(low);
                let high = parse_wrapper(source, ref state, SyntaxKind.UpperBound);
                if !parse_at(source, ref state, ref PARSE_CLOSE_BRACKET) {
                    let upper = parse_expression(source, ref state, 1u64);
                    if upper == null {
                        return null;
                    }
                    high.span = copy upper!.span;
                    high.children.append(upper!);
                }
                slice.children.append(high);
                expression = slice;
            } else {
                let index = parse_wrapper(source, ref state, SyntaxKind.Index);
                index.children.append(expression!);
                index.children.append(lower!);
                expression = index;
            }
            if !parse_take(source, ref state, ref PARSE_CLOSE_BRACKET) {
                parse_fail(source, ref state);
                return null;
            }
        } else if parse_take(source, ref state, ref PARSE_IS) {
            let name = parse_qualified_name(source, ref state);
            if name == null {
                return null;
            }
            let test = parse_wrapper(source, ref state, SyntaxKind.VariantTest);
            test.children.append(expression!);
            test.children.append(name!);
            expression = test;
        } else {
            break;
        }
        parse_finish_span(source, ref state, expression!, start);
    }
    return expression;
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
func parse_qualified_name(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_position(source, ref state);
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return null;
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
    return result;
}
