package compiler;
import "common";

const DECL_WHERE: [u8] = "where";

// Generic declarations name parameters; unlike type arguments these are not
// arbitrary types. Each optional constraint is a qualified name.
func parse_type_parameters(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let start = parse_current(source, ref state).span.start;
    parse_expect(source, ref state, ref PARSE_LESS)?;
    let parameters = parse_wrapper(source, ref state, SyntaxKind.TypeParameters);
    while true {
        if !parse_identifier(source, ref state) {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        let token = parse_current(source, ref state);
        state.index = state.index + 1u64;
        let parameter = parse_leaf(token, SyntaxKind.TypeParameter);
        if parse_take(source, ref state, ref PARSE_COLON) {
            let constraint = parse_qualified_name(source, ref state)?;
            parameter.children.append(constraint);
        }
        parse_finish_span(source, ref state, parameter, token.span.start);
        parameters.children.append(parameter);
        if !parse_take(source, ref state, ref PARSE_COMMA) {
            break;
        }
    }
    if !parse_type_close(source, ref state) {
        parse_fail(source, ref state);
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    parse_finish_span(source, ref state, parameters, start);
    return Result<SyntaxNode>.Ok(parameters);
}

// The colon alternative is speculative: restore only cursor/diagnostic values.
// No node in the already accepted tree is changed by a rejected alternative.
func parse_requirement(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let start = parse_current(source, ref state).span.start;
    let checkpoint = parse_checkpoint(ref state);
    if parse_identifier(source, ref state) {
        let token = parse_current(source, ref state);
        state.index = state.index + 1u64;
        if parse_take(source, ref state, ref PARSE_COLON) {
            match parse_qualified_name(source, ref state) {
                Ok(name) => {
                    let requirement = parse_leaf(token, SyntaxKind.Requirement);
                    requirement.children.append(name);
                    parse_finish_span(source, ref state, requirement, start);
                    return Result<SyntaxNode>.Ok(requirement);
                }
                Err(status) => {
                    if state.code == 203u32 {
                        return Result<SyntaxNode>.Err(status);
                    }
                }
            }
        }
    }
    parse_restore(ref state, ref checkpoint);
    if state.code != 0u32 {
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let name = parse_qualified_name(source, ref state)?;
    let capability = parse_wrapper(source, ref state, SyntaxKind.Capability);
    capability.children.append(name);
    if parse_at(source, ref state, ref PARSE_LESS) {
        let arguments = parse_type_arguments(source, ref state)?;
        capability.children.append(arguments);
    }
    parse_finish_span(source, ref state, capability, start);
    return Result<SyntaxNode>.Ok(capability);
}

func parse_where(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let start = parse_current(source, ref state).span.start;
    parse_expect(source, ref state, ref DECL_WHERE)?;
    let requirements = parse_wrapper(source, ref state, SyntaxKind.Where);
    while true {
        let requirement = parse_requirement(source, ref state)?;
        requirements.children.append(requirement);
        if !parse_take(source, ref state, ref PARSE_COMMA) {
            break;
        }
    }
    parse_finish_span(source, ref state, requirements, start);
    return Result<SyntaxNode>.Ok(requirements);
}
