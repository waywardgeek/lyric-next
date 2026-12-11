package compiler
import "common"

// Locals become visible only after their initializer has been checked. Their
// symbols remain scope-owned for name bindings; leaving a block does not delete
// declarations or export block-local assignment facts into an outer join.
func semantic_binding(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, node: SyntaxNode) -> Result<unit> {
    let pattern: SyntaxNode = node.children.get_first()!
    if !(pattern.kind is SyntaxKind.PatternName) || pattern.children.get_count() != 1u64 {
        return Result<unit>.Err(semantic_unsupported(analysis, source, pattern))
    }
    let name_node: SyntaxNode = pattern.children.get_first()!
    if !(name_node.kind is SyntaxKind.Name) {
        return Result<unit>.Err(semantic_unsupported(analysis, source, pattern))
    }
    let name = semantic_name(source, name_node)
    semantic_unique(analysis, source, scope, name_node, name)?
    var next: SyntaxNode? = pattern.parent.get_next()
    var declared: SemanticType? = null
    if next != null {
        let annotation: SyntaxNode = next!
        if annotation.kind is SyntaxKind.Annotation {
            declared = semantic_read_type(analysis, source, scope,
                annotation.children.get_first()!)?
            next = annotation.parent.get_next()
        }
    }
    if next != null {
        let initializer: SyntaxNode = next!
        let fact = semantic_expression(analysis, source, scope, initializer, declared)?
        if declared != null {
            semantic_require_type(analysis, source, initializer, declared!, fact.semantic_type)?
        } else {
            declared = fact.semantic_type
        }
    }
    let symbol = SemanticSymbol(scope, node, name, SymbolKind.Local,
        declared!, semantic_text(source, node, "var"))
    symbol.definitely_assigned = next != null
    symbol.possibly_assigned = next != null
    return Result<unit>.Ok(())
}

func semantic_assignment(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, node: SyntaxNode) -> Result<unit> {
    let target: SyntaxNode = node.children.get_first()!
    if !(target.kind is SyntaxKind.Name) {
        return Result<unit>.Err(semantic_unsupported(analysis, source, node))
    }
    // Sharing numeric lowering must not enable later assignment operators.
    if (!semantic_text(source, node, "=") &&
        !semantic_operator(source, node, "+") &&
        !semantic_operator(source, node, "-") &&
        !semantic_operator(source, node, "*") &&
        !semantic_operator(source, node, "/") &&
        !semantic_operator(source, node, "!+") &&
        !semantic_operator(source, node, "!-") &&
        !semantic_operator(source, node, "!*")) {
        return Result<unit>.Err(semantic_unsupported(analysis, source, node))
    }
    let name = semantic_name(source, target)
    let found = scope_lookup(scope, name)
    if found == null {
        let spelling = name.get_name()
        return Result<unit>.Err(semantic_error(analysis, source,
            semantic_position(source, target), 301u32, f"Unknown name '{spelling}'."))
    }
    let symbol = found!
    if !((symbol.kind is SymbolKind.Local) || (symbol.kind is SymbolKind.Parameter)) {
        return Result<unit>.Err(semantic_unsupported(analysis, source, target))
    }
    if !symbol.mutable_binding && symbol.possibly_assigned {
        let spelling = name.get_name()
        return Result<unit>.Err(semantic_error(analysis, source,
            semantic_position(source, target), 308u32,
            f"Cannot assign immutable binding '{spelling}' again."))
    }
    let compound = !semantic_text(source, node, "=")
    if compound && !symbol.definitely_assigned {
        let spelling = name.get_name()
        return Result<unit>.Err(semantic_error(analysis, source,
            semantic_position(source, target), 307u32,
            f"Local '{spelling}' is not definitely assigned."))
    }
    let value: SyntaxNode = node.children.get_last()!
    let fact = semantic_expression(analysis, source, scope, value, symbol.semantic_type)?
    if compound {
        if (semantic_integer_width(symbol.semantic_type!.kind) == 0u64 ||
            semantic_integer_width(fact.semantic_type.kind) == 0u64) {
            return Result<unit>.Err(semantic_error(analysis, source,
                semantic_position(source, node), 312u32,
                "Compound arithmetic requires compatible numeric operands."))
        }
        // Reading a mutable target supplies its type, never a guessed constant.
        let previous = SemanticFact(symbol.semantic_type!, ValueCategory.Value,
            IntegerConstant { present: false, negative: false, magnitude: 0u64 })
        let result = semantic_binary_fact(analysis, source, node, previous, fact)?
        semantic_require_type(analysis, source, value, symbol.semantic_type!, result.semantic_type)?
    } else {
        semantic_require_type(analysis, source, value, symbol.semantic_type!, fact.semantic_type)?
    }
    // Resolution of a destination is not a read or a store. Publish assignment
    // only after checking RHS, so `x = x` cannot initialize an unreadable x.
    let binding = IdentifierBinding(const ref target, symbol)
    target.fact = SemanticFact(symbol.semantic_type!, ValueCategory.Place,
        IntegerConstant { present: false, negative: false, magnitude: 0u64 })
    symbol.definitely_assigned = true
    symbol.possibly_assigned = true
    return Result<unit>.Ok(())
}

func semantic_if(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, function: SemanticSymbol, node: SyntaxNode) -> Result<bool> {
    let condition: SyntaxNode = node.children.get_first()!
    let table = analysis.compilation.get_parent()!.types.get_parent()!
    let boolean = canonical_type(table, ScalarKind.Bool)
    let fact = semantic_expression(analysis, source, scope, condition, null)?
    semantic_require_type(analysis, source, condition, boolean, fact.semantic_type)?
    let then_block: SyntaxNode = condition.parent.get_next()!
    assignment_step(scope, AssignmentStep.Begin, false, false)
    // Explicit result handling is required here: ? would skip frame cleanup.
    var then_continues = false
    match semantic_block(analysis, source, scope, function, then_block) {
        Ok(value) => {
            then_continues = value
        }
        Err(error) => {
            assignment_step(scope, AssignmentStep.Finish, false, false)
            return Result<bool>.Err(error)
        }
    }
    assignment_step(scope, AssignmentStep.Else, false, false)
    var else_continues = true
    let alternative: SyntaxNode? = then_block.parent.get_next()
    if alternative != null {
        let arm: SyntaxNode = alternative!
        let result = if arm.kind is SyntaxKind.If {
            semantic_if(analysis, source, scope, function, arm)
        } else {
            semantic_block(analysis, source, scope, function, arm)
        }
        match result {
            Ok(value) => {
                else_continues = value
            }
            Err(error) => {
                assignment_step(scope, AssignmentStep.Finish, false, false)
                return Result<bool>.Err(error)
            }
        }
    }
    assignment_step(scope, AssignmentStep.Finish, then_continues, else_continues)
    return Result<bool>.Ok(then_continues || else_continues)
}

// One scope per block. The caller's scope chain is unchanged by local symbols.
// Returned continuation excludes paths terminated by return; it is not a value.
func semantic_block(analysis: SemanticAnalysis, source: SourceFile,
    parent: SemanticScope, function: SemanticSymbol, block: SyntaxNode) -> Result<bool> {
    let scope = SemanticScope(analysis, parent)
    var continues = true
    var current: SyntaxNode? = block.children.get_first()
    while current != null {
        let statement: SyntaxNode = current!
        current = statement.parent.get_next()
        if statement.kind is SyntaxKind.DiscardResult {
            continue
        }
        if !continues {
            return Result<bool>.Err(semantic_unsupported(analysis, source, statement))
        }
        match statement.kind {
            If => {
                continues = semantic_if(analysis, source, scope, function, statement)?
            }
            Binding => {
                semantic_binding(analysis, source, scope, statement)?
            }
            Assignment => {
                semantic_assignment(analysis, source, scope, statement)?
            }
            ExpressionStatement => {
                let expression: SyntaxNode = statement.children.get_first()!
                if expression.kind is SyntaxKind.If {
                    continues = semantic_if(analysis, source, scope, function, expression)?
                } else {
                    let fact = semantic_expression(analysis, source, scope, expression, null)?
                }
            }
            Return => {
                let value: SyntaxNode? = statement.children.get_first()
                if value != null {
                    let expression: SyntaxNode = value!
                    let fact = semantic_expression(analysis, source, scope,
                        expression, function.semantic_type)?
                    semantic_require_type(analysis, source, expression,
                        function.semantic_type!, fact.semantic_type)?
                } else {
                    let table = analysis.compilation.get_parent()!.types.get_parent()!
                    let unit_type = canonical_type(table, ScalarKind.Unit)
                    semantic_require_type(analysis, source, function.declaration.get_child()!,
                        function.semantic_type!, unit_type)?
                }
                continues = false
            }
            default => {
                return Result<bool>.Err(semantic_unsupported(analysis, source, statement))
            }
        }
    }
    return Result<bool>.Ok(continues)
}

func semantic_check(analysis: SemanticAnalysis, executable: bool) -> Result<unit> {
    semantic_declarations(analysis)?
    let compilation = analysis.compilation.get_parent()!
    let global = analysis.global_scope.get_child()!
    if executable {
        let main_symbol = scope_lookup(global, std.sym("main"))
        let source = compilation.source_files.get_first()!
        if main_symbol == null {
            return Result<unit>.Err(semantic_error(analysis, source,
                semantic_position(source, source.syntax_root!), 305u32,
                "Executable requires a main function."))
        }
        let entry = main_symbol!
        if entry.parameters.get_count() != 0u64 || !(entry.semantic_type!.kind is ScalarKind.Unit) {
            return Result<unit>.Err(semantic_error(analysis, source,
                semantic_position(source, entry.declaration.get_child()!), 305u32,
                "main must have no parameters and return unit."))
        }
    }
    var current_source: SourceFile? = compilation.source_files.get_first()
    while current_source != null {
        let source = current_source!
        var current: SyntaxNode? = source.syntax_root!.children.get_first()
        while current != null {
            let declaration: SyntaxNode = current!
            if declaration.kind is SyntaxKind.DiscardResult {
                current = declaration.parent.get_next()
                continue
            }
            let function = declaration.declared_symbol.get_parent()!
            var body: SyntaxNode? = declaration.children.get_first()
            while body != null {
                let child: SyntaxNode = body!
                if child.kind is SyntaxKind.Block {
                    break
                }
                body = child.parent.get_next()
            }
            if body == null {
                return Result<unit>.Err(semantic_unsupported(analysis, source, declaration))
            }
            let continues = semantic_block(analysis, source,
                function.function_scope.get_child()!, function, body!)?
            if continues && !(function.semantic_type!.kind is ScalarKind.Unit) {
                let name = function.name.get_name()
                let result_name = semantic_type_name(function.semantic_type!.kind)
                return Result<unit>.Err(semantic_error(analysis, source,
                    semantic_position(source, declaration), 309u32,
                    f"Function '{name}' may finish without returning {result_name}."))
            }
            current = declaration.parent.get_next()
        }
        current_source = source.sources.get_next()
    }
    return Result<unit>.Ok(())
}
