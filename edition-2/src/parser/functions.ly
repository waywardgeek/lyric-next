package compiler;
import "common";

const FUN_WORD: [u8] = "func";
const FUN_SAFE: [u8] = "safe";
const FUN_FINAL: [u8] = "final";
const FUN_SELF: [u8] = "self";

// Signature children follow source grammar order. The function draft retains
// its completed signature and body; only the file root publishes it afterward.
func parse_function(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_position(source, ref state);
    let function = parse_wrapper(source, ref state, SyntaxKind.Function);
    var modifier: SyntaxNode? = null;
    let safe_function = parse_at(source, ref state, ref FUN_SAFE);
    if (parse_at(source, ref state, ref FUN_SAFE)
        || parse_at(source, ref state, ref FUN_FINAL)) {
        let token = parse_current(source, ref state);
        modifier = parse_leaf(token, SyntaxKind.Modifier);
        state.index = state.index + 1u64;
    }
    if !parse_expect(source, ref state, ref FUN_WORD) {
        return null;
    }
    let name = parse_qualified_name(source, ref state);
    if name == null {
        return null;
    }
    function.children.append(name!);
    if modifier != null {
        function.children.append(modifier!);
    }
    if parse_at(source, ref state, ref PARSE_LESS) {
        let generics = parse_type_parameters(source, ref state);
        if generics == null {
            return null;
        }
        function.children.append(generics!);
    }
    let parameters_start = parse_position(source, ref state);
    if !parse_expect(source, ref state, ref PARSE_OPEN_PAREN) {
        return null;
    }
    let parameters = parse_wrapper(source, ref state, SyntaxKind.Parameters);
    while !parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
        let token = parse_current(source, ref state);
        let self_parameter = parse_at(source, ref state, ref FUN_SELF);
        if !self_parameter && !parse_identifier(source, ref state) {
            parse_fail(source, ref state);
            return null;
        }
        state.index = state.index + 1u64;
        let parameter = parse_leaf(token, SyntaxKind.Parameter);
        if !self_parameter || parse_at(source, ref state, ref PARSE_COLON) {
            if !parse_expect(source, ref state, ref PARSE_COLON) {
                return null;
            }
            let annotation = parse_type(source, ref state, true);
            if annotation == null {
                return null;
            }
            parameter.children.append(annotation!);
        }
        parse_finish_span(source, ref state, parameter, parameter.span.start);
        parameters.children.append(parameter);
        if !parse_take(source, ref state, ref PARSE_COMMA) {
            break;
        }
    }
    if !parse_expect(source, ref state, ref PARSE_CLOSE_PAREN) {
        return null;
    }
    parse_finish_span(source, ref state, parameters, parameters_start);
    function.children.append(parameters);
    if parse_take(source, ref state, ref TYPE_ARROW) {
        if safe_function && parse_at(source, ref state, ref TYPE_GEN) {
            parse_fail(source, ref state);
            return null;
        }
        let result = parse_wrapper(source, ref state, SyntaxKind.ResultType);
        let annotation = parse_type(source, ref state, true);
        if annotation == null {
            return null;
        }
        result.span = copy annotation!.span;
        result.children.append(annotation!);
        function.children.append(result);
    }
    if parse_at(source, ref state, ref DECL_WHERE) {
        let requirements = parse_where(source, ref state);
        if requirements == null {
            return null;
        }
        function.children.append(requirements!);
    }
    if parse_at(source, ref state, ref ST_OPEN) {
        let body = parse_block(source, ref state);
        if body == null {
            return null;
        }
        function.children.append(body!);
    }
    parse_finish_span(source, ref state, function, start);
    return function;
}

// A closure is an ordered-choice alternative before grouped expressions.
// The caller restores cursor/diagnostics if this complete signature fails.
func parse_closure(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_position(source, ref state);
    let closure = parse_wrapper(source, ref state, SyntaxKind.Closure);
    if !parse_expect(source, ref state, ref PARSE_OPEN_PAREN) {
        return null;
    }
    let parameters = parse_wrapper(source, ref state, SyntaxKind.Parameters);
    while !parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
        if !parse_identifier(source, ref state) {
            parse_fail(source, ref state);
            return null;
        }
        let parameter = parse_leaf(parse_current(source, ref state), SyntaxKind.Parameter);
        state.index = state.index + 1u64;
        if !parse_expect(source, ref state, ref PARSE_COLON) {
            return null;
        }
        let parameter_type = parse_type(source, ref state, true);
        if parameter_type == null {
            return null;
        }
        parameter.children.append(parameter_type!);
        parse_finish_span(source, ref state, parameter, parameter.span.start);
        parameters.children.append(parameter);
        if !parse_take(source, ref state, ref PARSE_COMMA) {
            break;
        }
    }
    if !parse_expect(source, ref state, ref PARSE_CLOSE_PAREN) {
        return null;
    }
    parse_finish_span(source, ref state, parameters, start);
    if !parse_expect(source, ref state, ref TYPE_ARROW) {
        return null;
    }
    let result_type = parse_type(source, ref state, true);
    if result_type == null {
        return null;
    }
    let result = parse_wrapper(source, ref state, SyntaxKind.ResultType);
    result.span = copy result_type!.span;
    result.children.append(result_type!);
    let body = parse_block(source, ref state);
    if body == null {
        return null;
    }
    closure.children.append(parameters);
    closure.children.append(result);
    closure.children.append(body!);
    parse_finish_span(source, ref state, closure, start);
    return closure;
}

// Contextual modifiers remain field names unless followed by the hard keyword.
func parse_function_ahead(source: SourceFile, state: ref ParseState) -> bool {
    if parse_at(source, ref state, ref FUN_WORD) {
        return true;
    }
    if (!parse_at(source, ref state, ref FUN_SAFE)
        && !parse_at(source, ref state, ref FUN_FINAL)) {
        return false;
    }
    let saved = parse_checkpoint(ref state);
    state.index = state.index + 1u64;
    let found = parse_at(source, ref state, ref FUN_WORD);
    parse_restore(ref state, ref saved);
    return found;
}
