package compiler
import "common"

func emission_site(output: ref [u8], source: SourceFile, node: SyntaxNode) {
    let position = semantic_position(source, node)
    append_text(ref output, "(ly_site){")
    var quoted: [u8] = []
    append_json(ref quoted, source.path)
    emission_quote(ref output, quoted)
    append_text(ref output, f", UINT64_C({position.line}), UINT64_C({position.column})}}")
}

func emission_expression(state: ref EmissionState, source: SourceFile,
    root: SyntaxNode) -> Result<u64> {
    // Postorder uses maintained navigation, not recursive arithmetic calls or a
    // node-result map. The value stack contains only emitted temporary numbers.
    let analysis = source.sources.get_parent()!.analysis.get_child()!
    var values: [u64] = []
    var node: SyntaxNode = root
    var entering = true
    while true {
        if node.fact == null {
            return Result<u64>.Err(semantic_error(analysis, source, semantic_position(source, node), 401u32,
                "Missing checked expression fact during emission."))
        }
        let fact = node.fact!
        // Erasure precedes traversal: an assertion argument is checked, but none
        // of its runtime effects or temporaries are emitted in unsafe mode.
        var erased_assertion = false
        if (node.kind is SyntaxKind.Call) && source.sources.get_parent()!.unsafe_mode {
            let callee = node.children.get_first()!
            let symbol = callee.binding.get_child()!.symbol.get_parent()!
            erased_assertion = symbol.builtin is BuiltinKind.Assert
        }
        if entering && !fact.integer.present && !erased_assertion {
            var first: SyntaxNode? = node.children.get_first()
            if node.kind is SyntaxKind.Call {
                first = first!.parent.get_next()
            }
            if first != null {
                node = first!
                continue
            }
        }
        var count = 0u64
        if !fact.integer.present && !erased_assertion {
            count = node.children.get_count()
            if node.kind is SyntaxKind.Cast {
                count = 1u64
            }
            if node.kind is SyntaxKind.Call {
                count -= 1u64
            }
        }
        if count > len(values) {
            return Result<u64>.Err(semantic_error(analysis, source, semantic_position(source, node), 401u32,
                "Missing expression operand during emission."))
        }
        let start = len(values) - count
        let temporary = state.next_temporary
        state.next_temporary = state.next_temporary + 1u64
        let kind = fact.semantic_type.kind
        let c_type = emission_c_type(kind)
        if semantic_logical(source, node) {
            // The right temporary is local to the conditional block. Assign the
            // surviving left temporary before closing that block.
            let left = values[start]
            let right = values[start + 1u64]
            append_text(ref state.output, f"    t{left} = t{right};\n    }}\n")
        }
        append_text(ref state.output, f"    {c_type} t{temporary} = ")
        if erased_assertion {
            append_text(ref state.output, "(ly_unit){0}")
        } else if semantic_logical(source, node) {
            let left = values[start]
            append_text(ref state.output, f"t{left}")
        } else if (node.kind is SyntaxKind.Unary) && semantic_text(source, node, "!") {
            let operand = values[start]
            append_text(ref state.output, f"!t{operand}")
        } else if fact.integer.present {
            emission_integer(ref state.output, fact.integer, kind)
        } else if node.kind is SyntaxKind.Name {
            let symbol = node.binding.get_child()!.symbol.get_parent()!
            append_text(ref state.output, f"v{symbol.emission_ordinal}")
        } else if node.kind is SyntaxKind.String {
            let constant = emission_literal(source, node)
            append_text(ref state.output,
                f"(ly_bytes){{c{constant.ordinal}, sizeof(c{constant.ordinal}) - 1}}")
        } else if node.kind is SyntaxKind.Literal {
            if semantic_text(source, node, "true") {
                append_text(ref state.output, "true")
            } else {
                append_text(ref state.output, "false")
            }
        } else if node.kind is SyntaxKind.Unit {
            append_text(ref state.output, "(ly_unit){0}")
        } else if node.kind is SyntaxKind.Cast {
            let operand = node.children.get_first()!
            let value = values[start]
            let width = semantic_integer_width(kind)
            let target_signed = semantic_signed(kind)
            let source_signed = semantic_signed(operand.fact!.semantic_type.kind)
            let checked = !semantic_text(source, node, "!as")
            if target_signed {
                append_text(ref state.output, "ly_signed_bits(")
            }
            append_text(ref state.output, f"ly_convert((uint64_t)t{value}, ")
            if source_signed {
                append_text(ref state.output, f"t{value} < 0")
            } else {
                append_text(ref state.output, "false")
            }
            append_text(ref state.output, f", {width}, ")
            append_text(ref state.output, if target_signed { "true" } else { "false" })
            append_text(ref state.output, ", ")
            append_text(ref state.output, if checked { "true" } else { "false" })
            append_text(ref state.output, ", ")
            emission_quote(ref state.output, semantic_type_name(kind))
            append_text(ref state.output, ", ")
            emission_site(ref state.output, source, node)
            append_text(ref state.output, ")")
            if target_signed {
                append_text(ref state.output, f", {width})")
            }
        } else if ((node.kind is SyntaxKind.Binary) ||
                   ((node.kind is SyntaxKind.Unary) &&
                    (semantic_text(source, node, "-") || semantic_text(source, node, "!-")))) {
            let unary = node.kind is SyntaxKind.Unary
            let left = values[start]
            let right = if unary { left } else { values[start + 1u64] }
            if semantic_comparison(source, node) {
                let left_node: SyntaxNode = node.children.get_first()!
                let right_node: SyntaxNode = node.children.get_last()!
                let left_kind = left_node.fact!.semantic_type.kind
                let right_kind = right_node.fact!.semantic_type.kind
                if left_kind is ScalarKind.Bool {
                    append_text(ref state.output, f"t{left}")
                } else {
                    // Defined unsigned conversion preserves ordering within a
                    // sign group. The helper compares sign groups first.
                    append_text(ref state.output, "ly_compare_integer(")
                    if semantic_signed(left_kind) {
                        append_text(ref state.output, f"t{left} < 0")
                    } else {
                        append_text(ref state.output, "0")
                    }
                    append_text(ref state.output, f", (uint64_t)t{left}, ")
                    if semantic_signed(right_kind) {
                        append_text(ref state.output, f"t{right} < 0")
                    } else {
                        append_text(ref state.output, "0")
                    }
                    append_text(ref state.output, f", (uint64_t)t{right})")
                }
                append_text(ref state.output, " ")
                var index = node.text_offset
                while index < node.text_offset + node.text_length {
                    state.output.push(source.bytes[index])
                    index += 1u64
                }
                if left_kind is ScalarKind.Bool {
                    append_text(ref state.output, f" t{right}")
                } else {
                    append_text(ref state.output, " 0")
                }
            } else {
                emission_numeric(ref state, source, node, kind,
                    node.children.get_last()!.fact!.semantic_type.kind, left, right, unary)
            }
        } else if node.kind is SyntaxKind.Call {
            let callee: SyntaxNode = node.children.get_first()!
            let function = callee.binding.get_child()!.symbol.get_parent()!
            if !(function.builtin is BuiltinKind.None) {
                // Semantic checking has limited builtins to these signatures.
                let argument = values[start]
                if function.builtin is BuiltinKind.Assert {
                    append_text(ref state.output, f"ly_assert(t{argument}, ")
                } else {
                    let newline = if function.builtin is BuiltinKind.Println { "true" } else { "false" }
                    append_text(ref state.output, f"ly_print(t{argument}, {newline}, ")
                }
                emission_site(ref state.output, source, node)
            } else {
                append_text(ref state.output, f"f{function.emission_ordinal}(")
                var index = start
                while index < len(values) {
                    let argument = values[index]
                    if index != start {
                        append_text(ref state.output, ", ")
                    }
                    append_text(ref state.output, f"t{argument}")
                    index += 1u64
                }
            }
            append_text(ref state.output, ")")
        } else if ((node.kind is SyntaxKind.Expression || node.kind is SyntaxKind.Group ||
                    node.kind is SyntaxKind.Unary) && count == 1u64) {
            // Computed negation was handled above; the remaining unary wrapper is copy.
            let value = values[start]
            append_text(ref state.output, f"t{value}")
        } else {
            return Result<u64>.Err(semantic_error(analysis, source, semantic_position(source, node), 401u32,
                "Unsupported expression during emission."))
        }
        append_text(ref state.output, ";\n")
        values.truncate(start)
        values.push(temporary)
        if node == root {
            break
        }
        let parent = node.parent.get_parent()!
        let next: SyntaxNode? = node.parent.get_next()
        // A cast's second child is type syntax, never a runtime operand.
        if next != null && !(parent.kind is SyntaxKind.Cast) {
            if semantic_logical(source, parent) {
                // This is the completed left operand. Its unique temporary
                // remains in the enclosing C scope and on the value stack.
                append_text(ref state.output, "    if (")
                if semantic_text(source, parent, "||") {
                    append_text(ref state.output, "!")
                }
                append_text(ref state.output, f"t{temporary}) {{\n")
            }
            node = next!
            entering = true
        } else {
            node = node.parent.get_parent()!
            entering = false
        }
    }
    if len(values) != 1u64 {
        return Result<u64>.Err(semantic_error(analysis, source, semantic_position(source, root), 401u32,
            "Invalid expression result during emission."))
    }
    return Result<u64>.Ok(values[0u64])
}

// Append one numeric C expression. Operands already name evaluated temporaries;
// callers own the declaration and trailing semicolon. Shared with compound stores.
func emission_numeric(state: ref EmissionState, source: SourceFile,
    node: SyntaxNode, kind: ScalarKind, right_kind: ScalarKind,
    left: u64, right: u64, unary: bool) {
    if semantic_shift(source, node) {
        let width = semantic_integer_width(kind)
        if semantic_signed(kind) {
            append_text(ref state.output, "ly_signed_bits(")
        }
        append_text(ref state.output, f"ly_shift((uint64_t)t{left}, (uint64_t)t{right}, ")
        if semantic_signed(right_kind) {
            append_text(ref state.output, f"t{right} < 0")
        } else {
            append_text(ref state.output, "0")
        }
        let is_right = if semantic_operator(source, node, ">>") { 1 } else { 0 }
        let is_signed = if semantic_signed(kind) { 1 } else { 0 }
        append_text(ref state.output, f", {width}, {is_right}, {is_signed}, ")
        emission_site(ref state.output, source, node)
        append_text(ref state.output, ")")
        if semantic_signed(kind) {
            append_text(ref state.output, f", {width})")
        }
    } else if (semantic_operator(source, node, "!+") || semantic_operator(source, node, "!-") ||
               semantic_operator(source, node, "!*") || semantic_operator(source, node, "&") ||
               semantic_operator(source, node, "|") || semantic_operator(source, node, "^")) {
        let width = semantic_integer_width(kind)
        var mask = 18446744073709551615u64
        if width < 64u64 {
            mask = (1u64 << width) - 1u64
        }
        // Convert before operating: unsigned arithmetic defines modulo
        // 2^64; masking then selects the actual Lyric operand width.
        if semantic_signed(kind) {
            append_text(ref state.output, "ly_signed_bits(")
        }
        append_text(ref state.output, "((")
        if unary {
            append_text(ref state.output, "UINT64_C(0)")
        } else {
            append_text(ref state.output, f"(uint64_t)t{left}")
        }
        append_text(ref state.output, " ")
        let operator_offset = if source.bytes[node.text_offset] == 33u8 {
            node.text_offset + 1u64
        } else {
            node.text_offset
        }
        state.output.push(source.bytes[operator_offset])
        append_text(ref state.output, f" (uint64_t)t{right}) & UINT64_C({mask}))")
        if semantic_signed(kind) {
            append_text(ref state.output, f", {width})")
        }
    } else {
        let operation = if semantic_operator(source, node, "+") {
            "add"
        } else if semantic_operator(source, node, "-") {
            "sub"
        } else if semantic_operator(source, node, "/") {
            "div"
        } else if semantic_operator(source, node, "%") {
            "rem"
        } else {
            "mul"
        }
        let division = semantic_operator(source, node, "/") || semantic_operator(source, node, "%")
        let signed = semantic_signed(kind)
        let name = semantic_type_name(kind)
        if division {
            let prefix = if signed { "i" } else { "u" }
            append_text(ref state.output, f"ly_{prefix}{operation}(")
        } else {
            append_text(ref state.output, f"ly_{name}_{operation}(")
        }
        if unary {
            append_text(ref state.output, "0")
        } else {
            append_text(ref state.output, f"t{left}")
        }
        append_text(ref state.output, f", t{right}, ")
        if division {
            let width = semantic_integer_width(kind)
            var maximum = 18446744073709551615u64
            if signed {
                maximum = (1u64 << (width - 1u64)) - 1u64
                let minimum = IntegerConstant {
                    present: true, negative: true, magnitude: maximum + 1u64
                }
                emission_integer(ref state.output, minimum, kind)
                append_text(ref state.output, ", ")
            } else if width < 64u64 {
                maximum = (1u64 << width) - 1u64
            }
            let upper = IntegerConstant {
                present: true, negative: false, magnitude: maximum
            }
            emission_integer(ref state.output, upper, kind)
            append_text(ref state.output, ", ")
            emission_quote(ref state.output, name)
            append_text(ref state.output, ", ")
        }
        emission_site(ref state.output, source, node)
        append_text(ref state.output, ")")
    }
}
