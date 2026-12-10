package compiler;
import "common";

// Record and dictionary members accept a comma or a statement separator.
// Separators here divide members; they do not discard expression results.
func parse_member_separator(source: SourceFile, state: ref ParseState) -> bool {
    if parse_at(source, ref state, ref PARSE_COMMA) {
        parse_take(source, ref state, ref PARSE_COMMA);
        parse_skip_separators(source, ref state);
        return true;
    }
    if (parse_at(source, ref state, ref PARSE_NEWLINE)
        || parse_at(source, ref state, ref DECL_SEMICOLON)) {
        parse_skip_separators(source, ref state);
        return true;
    }
    return false;
}

// A failed dictionary owns only newly constructed drafts. Counted locals and
// child memberships release them without an allocation ledger or arena sweep.
func parse_dictionary(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_position(source, ref state);
    let result = parse_wrapper(source, ref state, SyntaxKind.Dictionary);
    parse_take(source, ref state, ref ST_OPEN);
    parse_skip_separators(source, ref state);
    while !parse_at(source, ref state, ref ST_CLOSE) {
        let key = parse_expression(source, ref state, 1u64);
        if key == null {
            return null;
        }
        if !parse_expect(source, ref state, ref PARSE_COLON) {
            return null;
        }
        let value = parse_expression(source, ref state, 1u64);
        if value == null {
            return null;
        }
        let entry = parse_wrapper(source, ref state, SyntaxKind.Entry);
        parse_finish_span(source, ref state, entry, key!.span.start);
        entry.children.append(key!);
        entry.children.append(value!);
        result.children.append(entry);
        if !parse_member_separator(source, ref state) {
            break;
        }
    }
    if !parse_expect(source, ref state, ref ST_CLOSE) {
        return null;
    }
    parse_finish_span(source, ref state, result, start);
    return result;
}

// The caller checkpoints this entire alternative. No existing expression is
// attached until the type and all fields have been accepted.
func parse_record(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_position(source, ref state);
    let result = parse_wrapper(source, ref state, SyntaxKind.Record);
    let name = parse_named_type(source, ref state);
    if name == null {
        return null;
    }
    if !parse_expect(source, ref state, ref ST_OPEN) {
        return null;
    }
    result.children.append(name!);
    parse_skip_separators(source, ref state);
    while !parse_at(source, ref state, ref ST_CLOSE) {
        if !parse_identifier(source, ref state) {
            parse_fail(source, ref state);
            return null;
        }
        let field_token = parse_current(source, ref state);
        state.index = state.index + 1u64;
        let field = parse_leaf(field_token, SyntaxKind.FieldValue);
        if !parse_expect(source, ref state, ref PARSE_COLON) {
            return null;
        }
        let value = parse_expression(source, ref state, 1u64);
        if value == null {
            return null;
        }
        parse_finish_span(source, ref state, field, field_token.span.start);
        field.children.append(value!);
        result.children.append(field);
        if !parse_member_separator(source, ref state) {
            break;
        }
    }
    if !parse_expect(source, ref state, ref ST_CLOSE) {
        return null;
    }
    parse_finish_span(source, ref state, result, start);
    return result;
}
