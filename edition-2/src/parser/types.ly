package compiler;
import "common";

const TYPE_REF: [u8] = "ref";
const TYPE_CONST: [u8] = "const";
const TYPE_GEN: [u8] = "gen";
const TYPE_FN: [u8] = "fn";
const TYPE_ARROW: [u8] = "->";
const TYPE_BAR: [u8] = "|";

// The recursion guard belongs to full type entries, not named-type leaves.
// Union members use a loop; nested arrays, groups, and prefixes consume depth.
func parse_type(source: SourceFile, state: ref ParseState,
    allow_union: bool) -> Result<SyntaxNode> {
    if !parse_enter(source, ref state) {
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let result = parse_type_body(source, ref state, allow_union);
    state.depth = state.depth - 1u64;
    return result;
}

func parse_type_body(source: SourceFile, state: ref ParseState,
    allow_union: bool) -> Result<SyntaxNode> {
    let start = parse_position(source, ref state);
    var result: SyntaxNode? = null;
    if (parse_at(source, ref state, ref TYPE_REF)
        || parse_at(source, ref state, ref TYPE_CONST)
        || parse_at(source, ref state, ref TYPE_GEN)) {
        var saved = parse_checkpoint(ref state);
        let operation = parse_current(source, ref state);
        state.index = state.index + 1u64;
        match parse_type(source, ref state, false) {
            Ok(operand) => {
                let prefix = parse_leaf(operation, SyntaxKind.TypePrefix);
                parse_finish_span(source, ref state, prefix, start);
                prefix.children.append(operand);
                result = prefix;
            }
            Err(status) => {
                if state.code == 203u32 {
                    return Result<SyntaxNode>.Err(status);
                }
                parse_restore(ref state, ref saved);
            }
        }
    }
    if result == null {
        result = parse_optional_type(source, ref state)?;
    }
    if allow_union && parse_at(source, ref state, ref TYPE_BAR) {
        let union_node = parse_wrapper(source, ref state, SyntaxKind.UnionType);
        union_node.children.append(result!);
        while parse_take(source, ref state, ref TYPE_BAR) {
            let member = parse_type(source, ref state, false)?;
            union_node.children.append(member);
        }
        parse_finish_span(source, ref state, union_node, start);
        result = union_node;
    }
    return Result<SyntaxNode>.Ok(result!);
}

// A contextual fn can also be an ordinary type name. Its failed signature
// draft is released before falling back, without changing any accepted tree.
func parse_function_type(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let start = parse_position(source, ref state);
    parse_expect(source, ref state, ref TYPE_FN)?;
    parse_expect(source, ref state, ref PARSE_OPEN_PAREN)?;
    let function_type = parse_wrapper(source, ref state, SyntaxKind.FunctionType);
    if !parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
        while state.code == 0u32 {
            let parameter = parse_type(source, ref state, true)?;
            function_type.children.append(parameter);
            if !parse_take(source, ref state, ref PARSE_COMMA) {
                break;
            }
            if parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
                break;
            }
        }
    }
    parse_expect(source, ref state, ref PARSE_CLOSE_PAREN)?;
    parse_expect(source, ref state, ref TYPE_ARROW)?;
    let result_type = parse_type(source, ref state, true)?;
    let result_wrapper = parse_wrapper(source, ref state, SyntaxKind.ResultType);
    result_wrapper.span = copy result_type.span;
    result_wrapper.children.append(result_type);
    function_type.children.append(result_wrapper);
    parse_finish_span(source, ref state, function_type, start);
    return Result<SyntaxNode>.Ok(function_type);
}

func parse_optional_type(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let start = parse_position(source, ref state);
    var result: SyntaxNode? = null;
    if parse_at(source, ref state, ref TYPE_FN) {
        var saved = parse_checkpoint(ref state);
        match parse_function_type(source, ref state) {
            Ok(node) => {
                result = node;
            }
            Err(status) => {
                if state.code == 203u32 {
                    return Result<SyntaxNode>.Err(status);
                }
                parse_restore(ref state, ref saved);
            }
        }
    }
    if result == null {
        if parse_take(source, ref state, ref PARSE_OPEN_BRACKET) {
            let element = parse_type(source, ref state, true)?;
            parse_expect(source, ref state, ref PARSE_CLOSE_BRACKET)?;
            let array_type = parse_wrapper(source, ref state, SyntaxKind.ArrayType);
            array_type.children.append(element);
            result = array_type;
        } else if parse_take(source, ref state, ref PARSE_OPEN_PAREN) {
            let group = parse_wrapper(source, ref state, SyntaxKind.TypeGroup);
            let first = parse_type(source, ref state, true)?;
            group.children.append(first);
            if parse_at(source, ref state, ref PARSE_COMMA) {
                let comma_token = parse_current(source, ref state);
                state.index = state.index + 1u64;
                if parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
                    group.has_text = true;
                    group.text_offset = comma_token.span.start.offset;
                    group.text_length = comma_token.span.byte_length;
                } else {
                    while state.code == 0u32 {
                        let member = parse_type(source, ref state, true)?;
                        group.children.append(member);
                        if !parse_take(source, ref state, ref PARSE_COMMA) {
                            break;
                        }
                        if parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
                            break;
                        }
                    }
                }
            }
            parse_expect(source, ref state, ref PARSE_CLOSE_PAREN)?;
            result = group;
        } else {
            result = parse_named_type(source, ref state)?;
        }
    }
    parse_finish_span(source, ref state, result!, start);
    if parse_take(source, ref state, ref PARSE_QUESTION) {
        let optional = parse_wrapper(source, ref state, SyntaxKind.OptionalType);
        parse_finish_span(source, ref state, optional, start);
        optional.children.append(result!);
        result = optional;
    }
    return Result<SyntaxNode>.Ok(result!);
}
