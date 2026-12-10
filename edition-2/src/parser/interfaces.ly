package compiler;
import "common";

const INTERFACE_FIELD: [u8] = "field";
const INTERFACE_DESTRUCTOR: [u8] = "destructor";
const RELATION_OWNS: [u8] = "owns";
const RELATION_REFS: [u8] = "refs";

// Interface participants are names, not constrained type parameters. The tree
// uses the shared TypeParameters wrapper while the grammar stays distinct.
func parse_participants(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let result = parse_wrapper(source, ref state, SyntaxKind.TypeParameters);
    if !parse_take(source, ref state, ref PARSE_LESS) {
        parse_fail(source, ref state);
        return null;
    }
    while true {
        if !parse_identifier(source, ref state) {
            parse_fail(source, ref state);
            return null;
        }
        let name = parse_current(source, ref state);
        state.index = state.index + 1u64;
        result.children.append(parse_leaf(name, SyntaxKind.TypeParameter));
        if !parse_take(source, ref state, ref PARSE_COMMA) {
            break;
        }
    }
    if !parse_type_close(source, ref state) {
        return null;
    }
    parse_finish_span(source, ref state, result, result.span.start);
    return result;
}

func parse_interface_field(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    state.index = state.index + 1u64;
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return null;
    }
    let participant = parse_current(source, ref state);
    state.index = state.index + 1u64;
    if !parse_expect(source, ref state, ref PARSE_DOT) {
        return null;
    }
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return null;
    }
    let name = parse_current(source, ref state);
    state.index = state.index + 1u64;
    let result = parse_leaf(name, SyntaxKind.InterfaceField);
    result.children.append(parse_leaf(participant, SyntaxKind.Name));
    if !parse_expect(source, ref state, ref PARSE_COLON) {
        return null;
    }
    let field_type = parse_type(source, ref state, true);
    if field_type == null {
        return null;
    }
    result.children.append(field_type!);
    if parse_take(source, ref state, ref DECL_EQUAL) {
        let initial = parse_expression(source, ref state, 1u64);
        if initial == null {
            return null;
        }
        result.children.append(initial!);
    }
    return result;
}

func parse_cleanup_template(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    state.index = state.index + 1u64;
    if (!parse_at(source, ref state, ref RELATION_OWNS)
        && !parse_at(source, ref state, ref RELATION_REFS)) {
        parse_fail(source, ref state);
        return null;
    }
    let marker = parse_current(source, ref state);
    state.index = state.index + 1u64;
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return null;
    }
    let participant = parse_current(source, ref state);
    state.index = state.index + 1u64;
    let result = parse_leaf(participant, SyntaxKind.CleanupTemplate);
    result.children.append(parse_leaf(marker, SyntaxKind.RelationKind));
    let body = parse_block(source, ref state);
    if body == null {
        return null;
    }
    result.children.append(body!);
    return result;
}
