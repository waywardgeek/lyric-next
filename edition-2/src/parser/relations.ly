package compiler;
import "common";

const RELATION_WORD: [u8] = "relation";

// A role alias is syntax on one type argument, not a retained lookup table.
// Keep the type as its child so role spelling and type identity stay separate.
func parse_binding_argument(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let start = parse_current(source, ref state).span.start;
    var qualifier: SyntaxNode? = null;
    if (parse_at(source, ref state, ref RELATION_OWNS)
        || parse_at(source, ref state, ref RELATION_REFS)) {
        let marker = parse_current(source, ref state);
        state.index = state.index + 1u64;
        qualifier = parse_leaf(marker, SyntaxKind.TypePrefix);
    }
    let argument = parse_type(source, ref state, true)?;
    var result = argument;
    if qualifier != null {
        qualifier!.children.append(result);
        parse_finish_span(source, ref state, qualifier!, start);
        result = qualifier!;
    }
    if parse_take(source, ref state, ref PARSE_COLON) {
        if !parse_identifier(source, ref state) {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        let alias = parse_current(source, ref state);
        state.index = state.index + 1u64;
        let binding = parse_leaf(alias, SyntaxKind.RoleBinding);
        binding.children.append(result);
        result = binding;
    }
    parse_finish_span(source, ref state, result, start);
    return Result<SyntaxNode>.Ok(result);
}

func parse_relation(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    state.index = state.index + 1u64;
    let result = parse_wrapper(source, ref state, SyntaxKind.Impl);
    if parse_at(source, ref state, ref PARSE_LESS) {
        let parameters = parse_type_parameters(source, ref state)?;
        result.children.append(parameters);
    }
    let name = parse_qualified_name(source, ref state)?;
    result.children.append(name);
    let bindings_start = parse_current(source, ref state).span.start;
    parse_expect(source, ref state, ref PARSE_LESS)?;
    let bindings = parse_wrapper(source, ref state, SyntaxKind.TypeArguments);
    while true {
        let argument = parse_binding_argument(source, ref state)?;
        bindings.children.append(argument);
        if !parse_take(source, ref state, ref PARSE_COMMA) {
            break;
        }
    }
    if !parse_type_close(source, ref state) {
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    parse_finish_span(source, ref state, bindings, bindings_start);
    result.children.append(bindings);
    if (parse_at(source, ref state, ref RELATION_OWNS)
        || parse_at(source, ref state, ref RELATION_REFS)) {
        let marker = parse_current(source, ref state);
        state.index = state.index + 1u64;
        result.children.append(parse_leaf(marker, SyntaxKind.RelationKind));
    }
    return Result<SyntaxNode>.Ok(result);
}
