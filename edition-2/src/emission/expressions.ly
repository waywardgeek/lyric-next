package compiler;
import "common";

func emission_site(output: ref [u8], source: SourceFile, node: SyntaxNode) {
    let position = semantic_position(source, node);
    append_text(ref output, "(ly_site){");
    var quoted: [u8] = [];
    append_json(ref quoted, source.path);
    emission_quote(ref output, quoted);
    append_text(ref output, f", UINT64_C({position.line}), UINT64_C({position.column})}}");
}

func emission_expression(state: ref EmissionState, source: SourceFile,
    root: SyntaxNode) -> Result<u64> {
    // Postorder uses maintained navigation, not recursive arithmetic calls or a
    // node-result map. The value stack contains only emitted temporary numbers.
    let analysis = source.sources.get_parent()!.analysis.get_child()!;
    var values: [u64] = [];
    var node: SyntaxNode = root;
    var entering = true;
    while true {
        if node.fact == null {
            return Result<u64>.Err(semantic_error(analysis, source, semantic_position(source, node), 401u32,
                "Missing checked expression fact during emission."));
        }
        let fact = node.fact!;
        if entering && !fact.integer.present {
            var first: SyntaxNode? = node.children.get_first();
            if node.kind is SyntaxKind.Call {
                first = first!.parent.get_next();
            }
            if first != null {
                node = first!;
                continue;
            }
        }
        var count = 0u64;
        if !fact.integer.present {
            count = node.children.get_count();
            if node.kind is SyntaxKind.Call {
                count -= 1u64;
            }
        }
        if count > len(values) {
            return Result<u64>.Err(semantic_error(analysis, source, semantic_position(source, node), 401u32,
                "Missing expression operand during emission."));
        }
        let start = len(values) - count;
        let temporary = state.next_temporary;
        state.next_temporary = state.next_temporary + 1u64;
        let kind = fact.semantic_type.kind;
        let c_type = emission_c_type(kind);
        append_text(ref state.output, f"    {c_type} t{temporary} = ");
        if fact.integer.present {
            emission_integer(ref state.output, fact.integer, kind);
        } else if node.kind is SyntaxKind.Name {
            let symbol = node.binding.get_child()!.symbol.get_parent()!;
            append_text(ref state.output, f"v{symbol.emission_ordinal}");
        } else if node.kind is SyntaxKind.String {
            let constant = emission_literal(source, node);
            append_text(ref state.output,
                f"(ly_bytes){{c{constant.ordinal}, sizeof(c{constant.ordinal}) - 1}}");
        } else if node.kind is SyntaxKind.Literal {
            if semantic_text(source, node, "true") {
                append_text(ref state.output, "true");
            } else {
                append_text(ref state.output, "false");
            }
        } else if node.kind is SyntaxKind.Unit {
            append_text(ref state.output, "(ly_unit){0}");
        } else if node.kind is SyntaxKind.Binary {
            let left = values[start];
            let right = values[start + 1u64];
            let operation = if semantic_text(source, node, "+") {
                "add"
            } else if semantic_text(source, node, "-") {
                "sub"
            } else {
                "mul"
            };
            let signed = semantic_signed(kind);
            let prefix = if signed { "i" } else { "u" };
            append_text(ref state.output, f"ly_{prefix}{operation}(t{left}, t{right}, ");
            let width = semantic_integer_width(kind);
            var maximum = 18446744073709551615u64;
            if signed {
                maximum = (1u64 << (width - 1u64)) - 1u64;
                let minimum = IntegerConstant {
                    present: true, negative: true, magnitude: maximum + 1u64
                };
                emission_integer(ref state.output, minimum, kind);
                append_text(ref state.output, ", ");
            } else if width < 64u64 {
                maximum = (1u64 << width) - 1u64;
            }
            let upper = IntegerConstant {
                present: true, negative: false, magnitude: maximum
            };
            emission_integer(ref state.output, upper, kind);
            append_text(ref state.output, ", ");
            emission_quote(ref state.output, semantic_type_name(kind));
            append_text(ref state.output, ", ");
            emission_site(ref state.output, source, node);
            append_text(ref state.output, ")");
        } else if node.kind is SyntaxKind.Call {
            let callee: SyntaxNode = node.children.get_first()!;
            let function = callee.binding.get_child()!.symbol.get_parent()!;
            if !(function.builtin is BuiltinKind.None) {
                // Semantic checking has limited builtins to these signatures.
                let argument = values[start];
                if function.builtin is BuiltinKind.Assert {
                    append_text(ref state.output, f"ly_assert(t{argument}, ");
                } else {
                    let newline = if function.builtin is BuiltinKind.Println { "true" } else { "false" };
                    append_text(ref state.output, f"ly_print(t{argument}, {newline}, ");
                }
                emission_site(ref state.output, source, node);
            } else {
                append_text(ref state.output, f"f{function.emission_ordinal}(");
                var index = start;
                while index < len(values) {
                    let argument = values[index];
                    if index != start {
                        append_text(ref state.output, ", ");
                    }
                    append_text(ref state.output, f"t{argument}");
                    index += 1u64;
                }
            }
            append_text(ref state.output, ")");
        } else if ((node.kind is SyntaxKind.Expression || node.kind is SyntaxKind.Group ||
                    node.kind is SyntaxKind.Unary) && count == 1u64) {
            // Checking admits only copy as a nonconstant unary operation.
            let value = values[start];
            append_text(ref state.output, f"t{value}");
        } else {
            return Result<u64>.Err(semantic_error(analysis, source, semantic_position(source, node), 401u32,
                "Unsupported expression during emission."));
        }
        append_text(ref state.output, ";\n");
        values.truncate(start);
        values.push(temporary);
        if node == root {
            break;
        }
        let next: SyntaxNode? = node.parent.get_next();
        if next != null {
            node = next!;
            entering = true;
        } else {
            node = node.parent.get_parent()!;
            entering = false;
        }
    }
    if len(values) != 1u64 {
        return Result<u64>.Err(semantic_error(analysis, source, semantic_position(source, root), 401u32,
            "Invalid expression result during emission."));
    }
    return Result<u64>.Ok(values[0u64]);
}
