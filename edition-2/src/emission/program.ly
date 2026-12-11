package compiler
import "common"

func emission_statement(state: ref EmissionState, source: SourceFile,
    node: SyntaxNode) -> Result<unit> {
    match node.kind {
        Block => {
            append_text(ref state.output, "{\n")
            var child: SyntaxNode? = node.children.get_first()
            while child != null {
                let statement: SyntaxNode = child!
                emission_statement(ref state, source, statement)?
                child = statement.parent.get_next()
            }
            append_text(ref state.output, "}\n")
        }
        Binding => {
            let symbol = node.declared_symbol.get_parent()!
            let c_type = emission_c_type(symbol.semantic_type!.kind)
            let pattern: SyntaxNode = node.children.get_first()!
            var initializer: SyntaxNode? = pattern.parent.get_next()
            if initializer != null {
                let next: SyntaxNode = initializer!
                if next.kind is SyntaxKind.Annotation {
                    initializer = next.parent.get_next()
                }
            }
            if initializer != null {
                let value = emission_expression(ref state, source, initializer!)?
                append_text(ref state.output, f"    {c_type} v{symbol.emission_ordinal} = t{value};\n")
            } else {
                append_text(ref state.output, f"    {c_type} v{symbol.emission_ordinal};\n")
            }
        }
        Assignment => {
            let target: SyntaxNode = node.children.get_first()!
            let symbol = target.binding.get_child()!.symbol.get_parent()!
            let compound = !semantic_text(source, node, "=")
            var previous = 0u64
            if compound {
                // Snapshot before RHS effects, and read the target exactly once.
                previous = state.next_temporary
                state.next_temporary = previous + 1u64
                append_text(ref state.output, emission_c_type(symbol.semantic_type!.kind))
                append_text(ref state.output, f" t{previous} = v{symbol.emission_ordinal};\n")
            }
            let operand: SyntaxNode = node.children.get_last()!
            let value = emission_expression(ref state, source, operand)?
            append_text(ref state.output, f"v{symbol.emission_ordinal} = ")
            if compound {
                emission_numeric(ref state, source, node, symbol.semantic_type!.kind,
                    operand.fact!.semantic_type.kind, previous, value, false)
            } else {
                append_text(ref state.output, f"t{value}")
            }
            append_text(ref state.output, ";\n")
        }
        ExpressionStatement => {
            let expression: SyntaxNode = node.children.get_first()!
            if expression.kind is SyntaxKind.If {
                emission_statement(ref state, source, expression)?
            } else {
                let value = emission_expression(ref state, source, expression)?
                // Preserve evaluation effects while explicitly discarding the result.
                append_text(ref state.output, f"    (void)t{value};\n")
            }
        }
        If => {
            let condition: SyntaxNode = node.children.get_first()!
            let value = emission_expression(ref state, source, condition)?
            let then_block: SyntaxNode = condition.parent.get_next()!
            append_text(ref state.output, f"    if (t{value}) ")
            emission_statement(ref state, source, then_block)?
            let alternative: SyntaxNode? = then_block.parent.get_next()
            if alternative != null {
                // An extra C block allows an else-if condition's temporaries to
                // execute only on the else path, not before the outer branch.
                append_text(ref state.output, "    else {\n")
                emission_statement(ref state, source, alternative!)?
                append_text(ref state.output, "    }\n")
            }
        }
        Return => {
            let expression: SyntaxNode? = node.children.get_first()
            if expression != null {
                let value = emission_expression(ref state, source, expression!)?
                append_text(ref state.output, f"    ly_active = frame.previous;\n    return t{value};\n")
            } else {
                append_text(ref state.output, "    ly_active = frame.previous;\n    return (ly_unit){0};\n")
            }
        }
        DiscardResult => {}
        default => {
            return Result<unit>.Err(semantic_error(source.sources.get_parent()!.analysis.get_child()!,
                source, semantic_position(source, node), 401u32, "Unsupported statement during emission."))
        }
    }
    return Result<unit>.Ok(())
}

func emission_program(compilation: Compilation, state: ref EmissionState) -> Result<unit> {
    emission_prepare(compilation)
    state.output.truncate(0u64)
    state.next_temporary = 0u64
    emission_runtime(ref state.output, compilation.unsafe_mode)
    var constant: EmissionConstant? = compilation.constants.get_first()
    while constant != null {
        let item = constant!
        let bytes = item.spelling.get_name()
        append_text(ref state.output, f"static const unsigned char c{item.ordinal}[] = ")
        emission_quote(ref state.output, bytes)
        append_text(ref state.output, ";\n")
        constant = item.compilation.get_next()
    }
    // Two passes: every signature precedes every body, including forward calls.
    let analysis = compilation.analysis.get_child()!
    let entry = scope_lookup(analysis.global_scope.get_child()!, std.sym("main"))!
    var pass = 0u64
    while pass < 2u64 {
        var current: SourceFile? = compilation.source_files.get_first()
        while current != null {
            let source = current!
            var declaration: SyntaxNode? = source.syntax_root!.children.get_first()
            while declaration != null {
                let node: SyntaxNode = declaration!
                if node.kind is SyntaxKind.DiscardResult {
                    declaration = node.parent.get_next()
                    continue
                }
                let function = node.declared_symbol.get_parent()!
                if pass == 0u64 && function == entry {
                    append_text(ref state.output, "static const ly_site ly_entry_site = ")
                    emission_site(ref state.output, source, node)
                    append_text(ref state.output, ";\n")
                }
                let c_type = emission_c_type(function.semantic_type!.kind)
                append_text(ref state.output, f"static {c_type} f{function.emission_ordinal}(")
                var parameter: SemanticSymbol? = function.parameters.get_first()
                while parameter != null {
                    let symbol = parameter!
                    let parameter_type = emission_c_type(symbol.semantic_type!.kind)
                    if parameter != function.parameters.get_first() {
                        append_text(ref state.output, ", ")
                    }
                    append_text(ref state.output, f"{parameter_type} v{symbol.emission_ordinal}")
                    parameter = symbol.parameter_function.get_next()
                }
                if function.parameters.get_first() == null {
                    append_text(ref state.output, "void")
                }
                if pass == 0u64 {
                    append_text(ref state.output, ");\n")
                } else {
                    append_text(ref state.output, ") {\n    ly_frame frame = {")
                    var quoted_name: [u8] = []
                    append_json(ref quoted_name, function.name.get_name())
                    emission_quote(ref state.output, quoted_name)
                    append_text(ref state.output, ", ly_active};\n    ly_active = &frame;\n")
                    var body: SyntaxNode? = node.children.get_first()
                    while body != null {
                        let child: SyntaxNode = body!
                        if child.kind is SyntaxKind.Block {
                            emission_statement(ref state, source, child)?
                            break
                        }
                        body = child.parent.get_next()
                    }
                    // Reached only for unit fallthrough in checked code. A typed
                    // return above already restored the frame before leaving.
                    if function.semantic_type!.kind is ScalarKind.Unit {
                        append_text(ref state.output, "    ly_active = frame.previous;\n    return (ly_unit){0};\n")
                    }
                    append_text(ref state.output, "}\n")
                }
                declaration = node.parent.get_next()
            }
            current = source.sources.get_next()
        }
        pass += 1u64
    }

    append_text(ref state.output, "int main(void) {\n    ly_init(ly_entry_site);\n")
    append_text(ref state.output, f"    f{entry.emission_ordinal}(")
    append_text(ref state.output, ");\n    return 0;\n}\n")
    return Result<unit>.Ok(())
}
