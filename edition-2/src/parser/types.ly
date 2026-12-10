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
    allow_union: bool) -> SyntaxNode? {
    if !parse_enter(source, ref state) {
        return null;
    }
    let result = parse_type_body(source, ref state, allow_union);
    state.depth = state.depth - 1u64;
    return result;
}

func parse_type_body(source: SourceFile, state: ref ParseState,
    allow_union: bool) -> SyntaxNode? {
    let start = parse_position(source, ref state);
    var result: SyntaxNode? = null;
    if (parse_at(source, ref state, ref TYPE_REF)
        || parse_at(source, ref state, ref TYPE_CONST)
        || parse_at(source, ref state, ref TYPE_GEN)) {
        var saved = parse_checkpoint(ref state);
        let operation = parse_current(source, ref state);
        state.index = state.index + 1u64;
        let operand = parse_type(source, ref state, false);
        if operand != null {
            let prefix = parse_leaf(operation, SyntaxKind.TypePrefix);
            parse_finish_span(source, ref state, prefix, start);
            prefix.children.append(operand!);
            result = prefix;
        } else {
            parse_restore(ref state, ref saved);
        }
    }
    if result == null {
        result = parse_optional_type(source, ref state);
    }
    if result == null {
        return null;
    }
    if allow_union && parse_at(source, ref state, ref TYPE_BAR) {
        let union_node = parse_wrapper(source, ref state, SyntaxKind.UnionType);
        union_node.children.append(result!);
        while parse_take(source, ref state, ref TYPE_BAR) {
            let member = parse_type(source, ref state, false);
            if member == null {
                return null;
            }
            union_node.children.append(member!);
        }
        parse_finish_span(source, ref state, union_node, start);
        result = union_node;
    }
    return result;
}

// A contextual fn can also be an ordinary type name. Its failed signature
// draft is released before falling back, without changing any accepted tree.
func parse_function_type(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_position(source, ref state);
    if !parse_take(source, ref state, ref TYPE_FN) {
        parse_fail(source, ref state);
        return null;
    }
    if !parse_take(source, ref state, ref PARSE_OPEN_PAREN) {
        parse_fail(source, ref state);
        return null;
    }
    let function_type = parse_wrapper(source, ref state, SyntaxKind.FunctionType);
    if !parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
        while state.code == 0u32 {
            let parameter = parse_type(source, ref state, true);
            if parameter == null {
                return null;
            }
            function_type.children.append(parameter!);
            if !parse_take(source, ref state, ref PARSE_COMMA) {
                break;
            }
            if parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
                break;
            }
        }
    }
    if !parse_take(source, ref state, ref PARSE_CLOSE_PAREN) {
        parse_fail(source, ref state);
        return null;
    }
    if !parse_take(source, ref state, ref TYPE_ARROW) {
        parse_fail(source, ref state);
        return null;
    }
    let result_type = parse_type(source, ref state, true);
    if result_type == null {
        return null;
    }
    let result_wrapper = parse_wrapper(source, ref state, SyntaxKind.ResultType);
    result_wrapper.span = copy result_type!.span;
    result_wrapper.children.append(result_type!);
    function_type.children.append(result_wrapper);
    parse_finish_span(source, ref state, function_type, start);
    return function_type;
}

func parse_optional_type(source: SourceFile, state: ref ParseState) -> SyntaxNode? {
    let start = parse_position(source, ref state);
    var result: SyntaxNode? = null;
    if parse_at(source, ref state, ref TYPE_FN) {
        var saved = parse_checkpoint(ref state);
        result = parse_function_type(source, ref state);
        if result == null {
            parse_restore(ref state, ref saved);
        }
    }
    if result == null {
        if parse_take(source, ref state, ref PARSE_OPEN_BRACKET) {
            let element = parse_type(source, ref state, true);
            if element == null {
                return null;
            }
            if !parse_take(source, ref state, ref PARSE_CLOSE_BRACKET) {
                parse_fail(source, ref state);
                return null;
            }
            let array_type = parse_wrapper(source, ref state, SyntaxKind.ArrayType);
            array_type.children.append(element!);
            result = array_type;
        } else if parse_take(source, ref state, ref PARSE_OPEN_PAREN) {
            let group = parse_wrapper(source, ref state, SyntaxKind.TypeGroup);
            let first = parse_type(source, ref state, true);
            if first == null {
                return null;
            }
            group.children.append(first!);
            if parse_at(source, ref state, ref PARSE_COMMA) {
                let comma_token = parse_current(source, ref state);
                state.index = state.index + 1u64;
                if parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
                    group.has_text = true;
                    group.text_offset = comma_token.span.start.offset;
                    group.text_length = comma_token.span.byte_length;
                } else {
                    while state.code == 0u32 {
                        let member = parse_type(source, ref state, true);
                        if member == null {
                            return null;
                        }
                        group.children.append(member!);
                        if !parse_take(source, ref state, ref PARSE_COMMA) {
                            break;
                        }
                        if parse_at(source, ref state, ref PARSE_CLOSE_PAREN) {
                            break;
                        }
                    }
                }
            }
            if !parse_take(source, ref state, ref PARSE_CLOSE_PAREN) {
                parse_fail(source, ref state);
                return null;
            }
            result = group;
        } else {
            result = parse_named_type(source, ref state);
        }
    }
    if result == null {
        return null;
    }
    parse_finish_span(source, ref state, result!, start);
    if parse_take(source, ref state, ref PARSE_QUESTION) {
        let optional = parse_wrapper(source, ref state, SyntaxKind.OptionalType);
        parse_finish_span(source, ref state, optional, start);
        optional.children.append(result!);
        result = optional;
    }
    return result;
}
