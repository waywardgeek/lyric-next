package compiler;
import "common";

// Publish one located diagnostic; propagated statuses carry no second message.
func semantic_error(analysis: SemanticAnalysis, source: SourceFile,
    position: Position, code: u32, message: [u8]) -> Status {
    if analysis.diagnostic.code == 0 {
        analysis.diagnostic = ParseResult {
            code: code,
            position: position,
            message: copy message,
        };
        analysis.diagnostic_source.insert(source);
    }
    return Status.error(StatusCode.InvalidArgument, "");
}

func semantic_unique(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, node: SyntaxNode, name: Sym) -> Result<unit> {
    if scope_lookup(scope, name) != null {
        let spelling = name.get_name();
        return Result<unit>.Err(semantic_error(analysis, source, node.span.start,
            302u32, f"Name '{spelling}' is already visible."));
    }
    return Result<unit>.Ok(());
}

// Only the scalar vocabulary and its byte-string spelling belong to Chapter 4.
func semantic_read_type(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, node: SyntaxNode) -> Result<SemanticType> {
    if (node.kind is SyntaxKind.TypeName) {
        let name = semantic_name(source, node);
        let symbol = scope_lookup(scope, name);
        if symbol != null {
            if (symbol!.kind is SymbolKind.Type) {
                return Result<SemanticType>.Ok(symbol!.semantic_type!);
            }
        }
        let spelling = name.get_name();
        return Result<SemanticType>.Err(semantic_error(analysis, source,
            node.span.start, 301u32, f"Unknown type '{spelling}'."));
    }
    if (node.kind is SyntaxKind.ArrayType) {
        let element = semantic_read_type(analysis, source, scope,
            node.children.get_first()!)?;
        if (element.kind is ScalarKind.U8) {
            let compilation = analysis.compilation.get_parent()!;
            let table = compilation.types.get_parent()!;
            return Result<SemanticType>.Ok(canonical_type(table, ScalarKind.ByteArray));
        }
    }
    return Result<SemanticType>.Err(semantic_error(analysis, source,
        node.span.start, 306u32, "Unsupported semantic type."));
}

func semantic_builtin_type(scope: SemanticScope, table: CanonicalTypes,
    name: Sym, kind: ScalarKind) {
    let semantic_type = canonical_type(table, kind);
    let symbol = SemanticSymbol(scope, null, name, SymbolKind.Type, semantic_type, false);
}

func semantic_builtin_function(analysis: SemanticAnalysis, scope: SemanticScope,
    table: CanonicalTypes, name: Sym, parameter_type: ScalarKind, builtin: BuiltinKind) {
    let function = SemanticSymbol(scope, null, name, SymbolKind.Function,
        canonical_type(table, ScalarKind.Unit), false);
    function.builtin = builtin;
    let parameters = SemanticScope(analysis, scope);
    function.function_scope.insert(parameters);
    let parameter = SemanticSymbol(parameters, null, `value`, SymbolKind.Parameter,
        canonical_type(table, parameter_type), false);
    parameter.definitely_assigned = true;
    parameter.possibly_assigned = true;
    function.parameters.append(parameter);
}

// The global namespace exists before any user declaration. Builtins use exactly
// the same scope/signature objects as user functions, not a second call checker.
func semantic_builtins(analysis: SemanticAnalysis) {
    let compilation = analysis.compilation.get_parent()!;
    let table = compilation.types.get_parent()!;
    let scope = SemanticScope(analysis, null);
    analysis.global_scope.insert(scope);
    semantic_builtin_type(scope, table, `unit`, ScalarKind.Unit);
    semantic_builtin_type(scope, table, `bool`, ScalarKind.Bool);
    semantic_builtin_type(scope, table, `i8`, ScalarKind.I8);
    semantic_builtin_type(scope, table, `i16`, ScalarKind.I16);
    semantic_builtin_type(scope, table, `i32`, ScalarKind.I32);
    semantic_builtin_type(scope, table, `i64`, ScalarKind.I64);
    semantic_builtin_type(scope, table, `u8`, ScalarKind.U8);
    semantic_builtin_type(scope, table, `u16`, ScalarKind.U16);
    semantic_builtin_type(scope, table, `u32`, ScalarKind.U32);
    semantic_builtin_type(scope, table, `u64`, ScalarKind.U64);
    semantic_builtin_type(scope, table, `usize`, ScalarKind.U64);
    semantic_builtin_type(scope, table, `f32`, ScalarKind.F32);
    semantic_builtin_type(scope, table, `f64`, ScalarKind.F64);
    semantic_builtin_type(scope, table, `string`, ScalarKind.ByteArray);
    semantic_builtin_function(analysis, scope, table, `print`, ScalarKind.ByteArray, BuiltinKind.Print);
    semantic_builtin_function(analysis, scope, table, `println`, ScalarKind.ByteArray, BuiltinKind.Println);
    semantic_builtin_function(analysis, scope, table, `assert`, ScalarKind.Bool, BuiltinKind.Assert);
}

// All function names are collected before this pass: even a later function name
// is visible when rejecting a shadowing parameter. Parameters are indexed by name
// in their scope and linked in call order on their function, without duplication.
func semantic_signature(analysis: SemanticAnalysis, source: SourceFile,
    declaration: SyntaxNode) -> Result<unit> {
    let function = declaration.declared_symbol.get_parent()!;
    let scope = SemanticScope(analysis, function.scope.get_parent()!);
    function.function_scope.insert(scope);
    let name_node: SyntaxNode = declaration.children.get_first()!;
    var child: SyntaxNode? = name_node.parent.get_next();
    while child != null {
        let part: SyntaxNode = child!;
        if (part.kind is SyntaxKind.Parameters) {
            var parameter_node: SyntaxNode? = part.children.get_first();
            while parameter_node != null {
                let node: SyntaxNode = parameter_node!;
                let name = semantic_name(source, node);
                semantic_unique(analysis, source, scope, node, name)?;
                if node.children.get_count() != 1 {
                    return Result<unit>.Err(semantic_error(analysis, source,
                        node.span.start, 306u32, "Unsupported semantic construct: Parameter."));
                }
                let parameter_type = semantic_read_type(analysis, source, scope,
                    node.children.get_first()!)?;
                let parameter = SemanticSymbol(scope, node, name, SymbolKind.Parameter,
                    parameter_type, false);
                parameter.definitely_assigned = true;
                parameter.possibly_assigned = true;
                function.parameters.append(parameter);
                parameter_node = node.parent.get_next();
            }
        } else if (part.kind is SyntaxKind.ResultType) {
            function.semantic_type = semantic_read_type(analysis, source, scope,
                part.children.get_first()!)?;
        } else if !(part.kind is SyntaxKind.Block) && !(part.kind is SyntaxKind.Visibility) {
            return Result<unit>.Err(semantic_error(analysis, source,
                part.span.start, 306u32, "Unsupported function signature."));
        }
        child = part.parent.get_next();
    }
    return Result<unit>.Ok(());
}

func semantic_declarations(analysis: SemanticAnalysis) -> Result<unit> {
    semantic_builtins(analysis);
    let compilation = analysis.compilation.get_parent()!;
    let global = analysis.global_scope.get_child()!;
    let table = compilation.types.get_parent()!;
    var source: SourceFile? = compilation.source_files.get_first();
    while source != null {
        let file = source!;
        var declaration: SyntaxNode? = file.syntax_root!.children.get_first();
        while declaration != null {
            let node: SyntaxNode = declaration!;
            if node.kind is SyntaxKind.DiscardResult {
                declaration = node.parent.get_next();
                continue;
            }
            if !(node.kind is SyntaxKind.Function) {
                var message: [u8] = "Unsupported top-level semantic construct.";
                if (node.kind is SyntaxKind.Class) {
                    message = "Unsupported semantic construct: Class.";
                }
                return Result<unit>.Err(semantic_error(analysis, file,
                    semantic_position(file, node), 306u32, message));
            }
            let name_node = node.children.get_first()!;
            if !(name_node.kind is SyntaxKind.Name) {
                return Result<unit>.Err(semantic_error(analysis, file,
                    name_node.span.start, 306u32, "Unsupported function name."));
            }
            let name = semantic_name(file, name_node);
            semantic_unique(analysis, file, global, name_node, name)?;
            let function = SemanticSymbol(global, node, name, SymbolKind.Function,
                canonical_type(table, ScalarKind.Unit), false);
            declaration = node.parent.get_next();
        }
        source = file.sources.get_next();
    }
    source = compilation.source_files.get_first();
    while source != null {
        let file = source!;
        var declaration: SyntaxNode? = file.syntax_root!.children.get_first();
        while declaration != null {
            let node: SyntaxNode = declaration!;
            if !(node.kind is SyntaxKind.DiscardResult) {
                semantic_signature(analysis, file, node)?;
            }
            declaration = node.parent.get_next();
        }
        source = file.sources.get_next();
    }
    return Result<unit>.Ok(());
}
