package compiler;
import "common";

const DECL_WHERE: [u8] = "where";

// Generic declarations name parameters; unlike type arguments these are not
// arbitrary types. Each optional constraint is a qualified name.
func parse_type_parameters(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_current(source, ref state).span.start;
    if !parse_take(source, ref state, ref PARSE_LESS) {
        parse_fail(source, ref state);
        return null;
    }
    let parameters = parse_wrapper(source, ref state, SyntaxKind.TypeParameters);
    while true {
        if !parse_identifier(source, ref state) {
            parse_fail(source, ref state);
            return null;
        }
        let token = parse_current(source, ref state);
        state.index = state.index + 1u64;
        let parameter = parse_leaf(token, SyntaxKind.TypeParameter);
        if parse_take(source, ref state, ref PARSE_COLON) {
            let constraint = parse_qualified_name(source, ref state);
            if constraint == null {
                return null;
            }
            parameter.children.append(constraint!);
        }
        parse_finish_span(source, ref state, parameter, token.span.start);
        parameters.children.append(parameter);
        if !parse_take(source, ref state, ref PARSE_COMMA) {
            break;
        }
    }
    if !parse_type_close(source, ref state) {
        parse_fail(source, ref state);
        return null;
    }
    parse_finish_span(source, ref state, parameters, start);
    return parameters;
}

// The colon alternative is speculative: restore only cursor/diagnostic values.
// No node in the already accepted tree is changed by a rejected alternative.
func parse_requirement(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_current(source, ref state).span.start;
    let checkpoint = parse_checkpoint(ref state);
    if parse_identifier(source, ref state) {
        let token = parse_current(source, ref state);
        state.index = state.index + 1u64;
        if parse_take(source, ref state, ref PARSE_COLON) {
            let name = parse_qualified_name(source, ref state);
            if name != null {
                let requirement = parse_leaf(token, SyntaxKind.Requirement);
                requirement.children.append(name!);
                parse_finish_span(source, ref state, requirement, start);
                return requirement;
            }
        }
    }
    parse_restore(ref state, ref checkpoint);
    if state.code != 0u32 {
        return null;
    }
    let name = parse_qualified_name(source, ref state);
    if name == null {
        return null;
    }
    let capability = parse_wrapper(source, ref state, SyntaxKind.Capability);
    capability.children.append(name!);
    if parse_at(source, ref state, ref PARSE_LESS) {
        let arguments = parse_type_arguments(source, ref state);
        if arguments == null {
            return null;
        }
        capability.children.append(arguments!);
    }
    parse_finish_span(source, ref state, capability, start);
    return capability;
}

func parse_where(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_current(source, ref state).span.start;
    if !parse_take(source, ref state, ref DECL_WHERE) {
        parse_fail(source, ref state);
        return null;
    }
    let requirements = parse_wrapper(source, ref state, SyntaxKind.Where);
    while true {
        let requirement = parse_requirement(source, ref state);
        if requirement == null {
            return null;
        }
        requirements.children.append(requirement!);
        if !parse_take(source, ref state, ref PARSE_COMMA) {
            break;
        }
    }
    parse_finish_span(source, ref state, requirements, start);
    return requirements;
}
