package compiler;
import "common";

func semantic_text(source: SourceFile, node: SyntaxNode, text: [u8]) -> bool {
    if !node.has_text || node.text_length != len(text) {
        return false;
    }
    var index = 0u64;
    while index < len(text) {
        if source.bytes[node.text_offset + index] != text[index] {
            return false;
        }
        index += 1u64;
    }
    return true;
}

func semantic_require_type(analysis: SemanticAnalysis, source: SourceFile,
    node: SyntaxNode, expected: SemanticType, actual: SemanticType) -> Result<unit> {
    if semantic_can_widen(actual, expected) {
        return Result<unit>.Ok(());
    }
    let wanted = semantic_type_name(expected.kind);
    let found = semantic_type_name(actual.kind);
    return Result<unit>.Err(semantic_error(analysis, source,
        semantic_position(source, node), 304u32, f"Expected {wanted}, got {found}."));
}

// Only these shapes participate in the iterative arithmetic spine. Unary minus
// on an integer is a leaf: checking its positive child would reject signed minima.
func semantic_binary(source: SourceFile, node: SyntaxNode) -> bool {
    return ((node.kind is SyntaxKind.Binary) &&
        (semantic_text(source, node, "+") || semantic_text(source, node, "-") ||
        semantic_text(source, node, "*")));
}

func semantic_group(source: SourceFile, node: SyntaxNode) -> bool {
    return ((node.kind is SyntaxKind.Group) || (node.kind is SyntaxKind.Expression) ||
        ((node.kind is SyntaxKind.Unary) && semantic_text(source, node, "copy")));
}

// A read-only, bottom-up hint walk. Pending states resume after their child;
// READY marks a completed hint, including the absence of an intrinsic type.
// Names are looked up but not read or bound; calls supply only their result type.
func semantic_discover(source: SourceFile, scope: SemanticScope,
    table: CanonicalTypes, root: SyntaxNode) {
    var node: SyntaxNode = root;
    while true {
        let binary = semantic_binary(source, node);
        let group = semantic_group(source, node);
        if node.semantic_phase == SEMANTIC_CLEAR && (binary || group) {
            node.semantic_phase = SEMANTIC_HINT_LEFT_PENDING;
            node = node.children.get_first()!;
            continue;
        }
        if binary && node.semantic_phase == SEMANTIC_HINT_LEFT_PENDING {
            node.semantic_phase = SEMANTIC_HINT_RIGHT_PENDING;
            node = node.children.get_last()!;
            continue;
        }
        if binary {
            let left: SyntaxNode = node.children.get_first()!;
            let right: SyntaxNode = node.children.get_last()!;
            if left.semantic_hint == null {
                node.semantic_hint = right.semantic_hint;
            } else if right.semantic_hint == null {
                node.semantic_hint = left.semantic_hint;
            } else {
                node.semantic_hint = semantic_arithmetic_type(
                    left.semantic_hint!, right.semantic_hint!);
            }
        } else if group {
            let child: SyntaxNode = node.children.get_first()!;
            node.semantic_hint = child.semantic_hint;
        } else if node.kind is SyntaxKind.Integer {
            node.semantic_hint = semantic_integer_hint(table, source, node);
        } else if (node.kind is SyntaxKind.Unary) && semantic_text(source, node, "-") {
            let child: SyntaxNode = node.children.get_first()!;
            if child.kind is SyntaxKind.Integer {
                node.semantic_hint = semantic_integer_hint(table, source, child);
            }
        } else if node.kind is SyntaxKind.Name {
            let symbol = scope_lookup(scope, semantic_name(source, node));
            if symbol != null {
                if (symbol!.kind is SymbolKind.Local) || (symbol!.kind is SymbolKind.Parameter) {
                    node.semantic_hint = symbol!.semantic_type;
                }
            }
        } else if node.kind is SyntaxKind.Call {
            let callee: SyntaxNode = node.children.get_first()!;
            if callee.kind is SyntaxKind.Name {
                let symbol = scope_lookup(scope, semantic_name(source, callee));
                if symbol != null {
                    if symbol!.kind is SymbolKind.Function {
                        node.semantic_hint = symbol!.semantic_type;
                    }
                }
            }
        }
        node.semantic_phase = SEMANTIC_READY;
        if node == root {
            break;
        }
        node = node.parent.get_parent()!;
    }
}

// Discovery marks only this invocation's arithmetic/group traversal. Calls are
// leaves; their arguments run and clear separate invocations. Prune zero-phase
// subtrees so nested calls do not repeatedly walk already-cleared descendants.
// Cleanup never destroys nodes or accepted facts.
func semantic_clear_scratch(root: SyntaxNode) {
    var node: SyntaxNode = root;
    while true {
        if node.semantic_phase != SEMANTIC_CLEAR {
            node.semantic_phase = SEMANTIC_CLEAR;
            node.semantic_hint = null;
            node.semantic_expected = null;
            let child = node.children.get_first();
            if child != null {
                node = child!;
                continue;
            }
        }
        while node != root && node.parent.get_next() == null {
            node = node.parent.get_parent()!;
        }
        if node == root {
            break;
        }
        node = node.parent.get_next()!;
    }
}

func semantic_expression(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, root: SyntaxNode, expected: SemanticType?) -> Result<SemanticFact> {
    let compilation = analysis.compilation.get_parent()!;
    let table = compilation.types.get_parent()!;
    semantic_discover(source, scope, table, root);
    root.semantic_expected = expected;
    // Capture the Result before cleanup: ? here would leak traversal state.
    let result = semantic_evaluate(analysis, source, scope, table, root);
    semantic_clear_scratch(root);
    return result;
}

// READY enters evaluation; pending states resume after their child succeeds.
// Child expectations are fixed before entry. Publish parents only after success.
func semantic_evaluate(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, table: CanonicalTypes, root: SyntaxNode) -> Result<SemanticFact> {
    var node: SyntaxNode = root;
    while true {
        let binary = semantic_binary(source, node);
        let group = semantic_group(source, node);
        if node.semantic_phase == SEMANTIC_READY && (binary || group) {
            let left: SyntaxNode = node.children.get_first()!;
            var context: SemanticType? = node.semantic_expected;
            if binary {
                let right: SyntaxNode = node.children.get_last()!;
                if right.semantic_hint != null {
                    context = right.semantic_hint;
                }
                if left.semantic_hint != null {
                    context = left.semantic_hint;
                }
            }
            left.semantic_expected = context;
            node.semantic_phase = SEMANTIC_VALUE_LEFT_PENDING;
            node = left;
            continue;
        }
        if binary && node.semantic_phase == SEMANTIC_VALUE_LEFT_PENDING {
            let left: SyntaxNode = node.children.get_first()!;
            let right: SyntaxNode = node.children.get_last()!;
            var context: SemanticType? = node.semantic_expected;
            if left.semantic_hint != null {
                context = left.semantic_hint;
            }
            if right.semantic_hint != null {
                context = right.semantic_hint;
            }
            right.semantic_expected = context;
            node.semantic_phase = SEMANTIC_VALUE_RIGHT_PENDING;
            node = right;
            continue;
        }
        if binary {
            let left: SyntaxNode = node.children.get_first()!;
            let right: SyntaxNode = node.children.get_last()!;
            node.fact = semantic_arithmetic(analysis, source, node, left.fact!, right.fact!)?;
        } else if group {
            let child: SyntaxNode = node.children.get_first()!;
            node.fact = child.fact;
        } else {
            node.fact = semantic_leaf(analysis, source, scope, table, node, node.semantic_expected)?;
        }
        if node == root {
            break;
        }
        node = node.parent.get_parent()!;
    }
    return Result<SemanticFact>.Ok(root.fact!);
}

func semantic_leaf(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, table: CanonicalTypes, node: SyntaxNode,
    expected: SemanticType?) -> Result<SemanticFact> {
    if node.kind is SyntaxKind.Integer {
        return semantic_integer(analysis, source, node, node, false, expected);
    }
    if (node.kind is SyntaxKind.Unary) && semantic_text(source, node, "-") {
        let child: SyntaxNode = node.children.get_first()!;
        if child.kind is SyntaxKind.Integer {
            return semantic_integer(analysis, source, node, child, true, expected);
        }
    }
    let absent = IntegerConstant { present: false, negative: false, magnitude: 0u64 };
    if node.kind is SyntaxKind.String {
        return Result<SemanticFact>.Ok(SemanticFact(
            canonical_type(table, ScalarKind.ByteArray), ValueCategory.Value, absent));
    }
    if node.kind is SyntaxKind.Unit {
        return Result<SemanticFact>.Ok(SemanticFact(
            canonical_type(table, ScalarKind.Unit), ValueCategory.Value, absent));
    }
    if ((node.kind is SyntaxKind.Literal) &&
        (semantic_text(source, node, "true") || semantic_text(source, node, "false"))) {
        return Result<SemanticFact>.Ok(SemanticFact(
            canonical_type(table, ScalarKind.Bool), ValueCategory.Value, absent));
    }
    if node.kind is SyntaxKind.Name {
        let name = semantic_name(source, node);
        let symbol = scope_lookup(scope, name);
        if symbol == null {
            let spelling = name.get_name();
            return Result<SemanticFact>.Err(semantic_error(analysis, source,
                semantic_position(source, node), 301u32, f"Unknown name '{spelling}'."));
        }
        if (symbol!.kind is SymbolKind.Local) || (symbol!.kind is SymbolKind.Parameter) {
            if !symbol!.definitely_assigned {
                let spelling = name.get_name();
                return Result<SemanticFact>.Err(semantic_error(analysis, source,
                    semantic_position(source, node), 307u32,
                    f"Local '{spelling}' is not definitely assigned."));
            }
            let binding = IdentifierBinding(const ref node, symbol!);
            return Result<SemanticFact>.Ok(SemanticFact(
                symbol!.semantic_type!, ValueCategory.Place, absent));
        }
    }
    if node.kind is SyntaxKind.Call {
        return semantic_call(analysis, source, scope, node);
    }
    return Result<SemanticFact>.Err(semantic_unsupported(analysis, source, node));
}

func semantic_call(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, node: SyntaxNode) -> Result<SemanticFact> {
    let callee: SyntaxNode = node.children.get_first()!;
    if !(callee.kind is SyntaxKind.Name) {
        return Result<SemanticFact>.Err(semantic_unsupported(analysis, source, callee));
    }
    let name = semantic_name(source, callee);
    let function = scope_lookup(scope, name);
    if function == null {
        let spelling = name.get_name();
        return Result<SemanticFact>.Err(semantic_error(analysis, source,
            semantic_position(source, callee), 301u32, f"Unknown name '{spelling}'."));
    }
    if !(function!.kind is SymbolKind.Function) {
        return Result<SemanticFact>.Err(semantic_unsupported(analysis, source, callee));
    }
    let count = node.children.get_count() - 1u64;
    let required = function!.parameters.get_count();
    if count != required {
        let spelling = name.get_name();
        return Result<SemanticFact>.Err(semantic_error(analysis, source,
            semantic_position(source, callee), 303u32,
            f"Function '{spelling}' expects {required} argument(s), got {count}."));
    }
    let binding = IdentifierBinding(const ref callee, function!);
    var argument: SyntaxNode? = callee.parent.get_next();
    var parameter: SemanticSymbol? = function!.parameters.get_first();
    while argument != null {
        let value: SyntaxNode = argument!;
        let expected = parameter!.semantic_type!;
        let fact = semantic_expression(analysis, source, scope, value, expected)?;
        semantic_require_type(analysis, source, value, expected, fact.semantic_type)?;
        argument = value.parent.get_next();
        parameter = parameter!.parameter_function.get_next();
    }
    let absent = IntegerConstant { present: false, negative: false, magnitude: 0u64 };
    return Result<SemanticFact>.Ok(SemanticFact(
        function!.semantic_type!, ValueCategory.Value, absent));
}
