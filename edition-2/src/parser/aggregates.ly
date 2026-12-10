package compiler;
import "common";

const DECL_STRUCT: [u8] = "struct";
const DECL_CLASS: [u8] = "class";
const DECL_ENUM: [u8] = "enum";
const DECL_INTERFACE: [u8] = "interface";
const DECL_VALUE: [u8] = "value";
const DECL_EXTENDS: [u8] = "extends";

// An enum payload has named fields, unlike an ordinary tuple type. Keep this
// distinction in the tree so later checking need not reconstruct source syntax.
func parse_variant(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let token = parse_current(source, ref state);
    state.index = state.index + 1u64;
    let variant = parse_leaf(token, SyntaxKind.Variant);
    let fields_start = parse_current(source, ref state).span.start;
    if parse_take(source, ref state, ref PARSE_OPEN_PAREN) {
        let fields = parse_wrapper(source, ref state, SyntaxKind.VariantFields);
        while !parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
            if !parse_identifier(source, ref state) {
                parse_fail(source, ref state);
                return Result<SyntaxNode>.Err(parse_error(ref state));
            }
            let field_token = parse_current(source, ref state);
            state.index = state.index + 1u64;
            let field = parse_leaf(field_token, SyntaxKind.VariantField);
            parse_expect(source, ref state, ref PARSE_COLON)?;
            let field_type = parse_type(source, ref state, true)?;
            field.children.append(field_type);
            parse_finish_span(source, ref state, field, field_token.span.start);
            fields.children.append(field);
            if !parse_take(source, ref state, ref PARSE_COMMA) {
                break;
            }
        }
        parse_expect(source, ref state, ref PARSE_CLOSE_PAREN)?;
        parse_finish_span(source, ref state, fields, fields_start);
        variant.children.append(fields);
    }
    parse_finish_span(source, ref state, variant, token.span.start);
    return Result<SyntaxNode>.Ok(variant);
}

// The declaration draft owns only completed members. Failure releases the draft
// and its counted memberships; no published source root is changed.
func parse_aggregate(source: SourceFile, state: ref ParseState,
    kind: SyntaxKind, is_enum: bool, is_interface: bool,
    modifier: SyntaxNode?) -> Result<SyntaxNode> {
    state.index = state.index + 1u64;
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let name_token = parse_current(source, ref state);
    state.index = state.index + 1u64;
    let declaration = parse_leaf(name_token, kind);
    if modifier != null {
        declaration.children.append(modifier!);
    }
    if parse_at(source, ref state, ref PARSE_LESS) {
        var generics: SyntaxNode? = null;
        if is_interface {
            generics = parse_participants(source, ref state)?;
        } else {
            generics = parse_type_parameters(source, ref state)?;
        }
        declaration.children.append(generics!);
    }
    let bases_start = parse_current(source, ref state).span.start;
    if is_interface && parse_take(source, ref state, ref DECL_EXTENDS) {
        let bases = parse_wrapper(source, ref state, SyntaxKind.Extends);
        while true {
            let base = parse_requirement(source, ref state)?;
            bases.children.append(base);
            if !parse_take(source, ref state, ref PARSE_COMMA) {
                break;
            }
        }
        parse_finish_span(source, ref state, bases, bases_start);
        declaration.children.append(bases);
    }
    if parse_at(source, ref state, ref DECL_WHERE) {
        let requirements = parse_where(source, ref state)?;
        declaration.children.append(requirements);
    }
    parse_expect(source, ref state, ref ST_OPEN)?;
    parse_skip_separators(source, ref state);
    while !parse_at(source, ref state, ref ST_CLOSE) {
        let member_start = parse_current(source, ref state).span.start;
        var visibility: SyntaxNode? = null;
        if !is_enum && (parse_at(source, ref state, ref DECL_PUB)
            || parse_at(source, ref state, ref DECL_PRIVATE)) {
            let marker = parse_current(source, ref state);
            state.index = state.index + 1u64;
            visibility = parse_leaf(marker, SyntaxKind.Visibility);
        }
        var member: SyntaxNode? = null;
        if is_enum {
            member = parse_variant(source, ref state)?;
        } else if is_interface && parse_at(source, ref state, ref INTERFACE_FIELD) {
            member = parse_interface_field(source, ref state)?;
        } else if is_interface && parse_at(source, ref state, ref INTERFACE_DESTRUCTOR) {
            member = parse_cleanup_template(source, ref state)?;
        } else if parse_function_ahead(source, ref state) {
            if is_interface && !parse_at(source, ref state, ref FUN_WORD) {
                parse_fail(source, ref state);
                return Result<SyntaxNode>.Err(parse_error(ref state));
            }
            member = parse_function(source, ref state)?;
        } else if !is_interface && parse_identifier(source, ref state) {
            let field_token = parse_current(source, ref state);
            state.index = state.index + 1u64;
            let field = parse_leaf(field_token, SyntaxKind.Field);
            parse_expect(source, ref state, ref PARSE_COLON)?;
            let field_type = parse_type(source, ref state, true)?;
            field.children.append(field_type);
            if parse_take(source, ref state, ref DECL_EQUAL) {
                let initializer = parse_expression(source, ref state, 1u64)?;
                field.children.append(initializer);
            }
            member = field;
        } else {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        if visibility != null {
            member!.children.append(visibility!);
        }
        parse_finish_span(source, ref state, member!, member_start);
        declaration.children.append(member!);
        if is_interface {
            parse_skip_separators(source, ref state);
        } else {
            let separated = parse_member_separator(source, ref state);
            if !separated && !is_enum {
                break;
            }
        }
    }
    parse_expect(source, ref state, ref ST_CLOSE)?;
    return Result<SyntaxNode>.Ok(declaration);
}
