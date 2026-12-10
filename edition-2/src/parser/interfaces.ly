package compiler;
import "common";

const INTERFACE_FIELD: [u8] = "field";
const INTERFACE_DESTRUCTOR: [u8] = "destructor";
const RELATION_OWNS: [u8] = "owns";
const RELATION_REFS: [u8] = "refs";

// Interface participants are names, not constrained type parameters. The tree
// uses the shared TypeParameters wrapper while the grammar stays distinct.
func parse_participants(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let result = parse_wrapper(source, ref state, SyntaxKind.TypeParameters);
    parse_expect(source, ref state, ref PARSE_LESS)?;
    while true {
        if !parse_identifier(source, ref state) {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        let name = parse_current(source, ref state);
        state.index = state.index + 1u64;
        result.children.append(parse_leaf(name, SyntaxKind.TypeParameter));
        if !parse_take(source, ref state, ref PARSE_COMMA) {
            break;
        }
    }
    if !parse_type_close(source, ref state) {
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    parse_finish_span(source, ref state, result, result.span.start);
    return Result<SyntaxNode>.Ok(result);
}

func parse_interface_field(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    state.index = state.index + 1u64;
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let participant = parse_current(source, ref state);
    state.index = state.index + 1u64;
    parse_expect(source, ref state, ref PARSE_DOT)?;
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let name = parse_current(source, ref state);
    state.index = state.index + 1u64;
    let result = parse_leaf(name, SyntaxKind.InterfaceField);
    result.children.append(parse_leaf(participant, SyntaxKind.Name));
    parse_expect(source, ref state, ref PARSE_COLON)?;
    let field_type = parse_type(source, ref state, true)?;
    result.children.append(field_type);
    if parse_take(source, ref state, ref DECL_EQUAL) {
        let initial = parse_expression(source, ref state, 1u64)?;
        result.children.append(initial);
    }
    return Result<SyntaxNode>.Ok(result);
}

func parse_cleanup_template(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    state.index = state.index + 1u64;
    if (!parse_at(source, ref state, ref RELATION_OWNS)
        && !parse_at(source, ref state, ref RELATION_REFS)) {
        parse_fail(source, ref state);
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let marker = parse_current(source, ref state);
    state.index = state.index + 1u64;
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let participant = parse_current(source, ref state);
    state.index = state.index + 1u64;
    let result = parse_leaf(participant, SyntaxKind.CleanupTemplate);
    result.children.append(parse_leaf(marker, SyntaxKind.RelationKind));
    let body = parse_block(source, ref state)?;
    result.children.append(body);
    return Result<SyntaxNode>.Ok(result);
}
