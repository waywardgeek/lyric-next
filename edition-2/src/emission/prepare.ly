package compiler;
import "common";

func emission_literal(source: SourceFile, node: SyntaxNode) -> EmissionConstant {
    // Tokens stay ordered and unchanged after parsing. Lower-bound search avoids
    // a full token scan for every literal, without storing another node payload.
    var low = 0u64;
    var high = source.tokens.get_length();
    while low < high {
        let middle = low + (high - low) / 2u64;
        let token = source.tokens.get_at(middle);
        if token.span.start.offset < node.text_offset {
            low = middle + 1u64;
        } else {
            high = middle;
        }
    }
    assert(low < source.tokens.get_length());
    let token = source.tokens.get_at(low);
    assert(token.span.start.offset == node.text_offset);
    assert(token.has_value);
    return emission_constant(source.sources.get_parent()!, token.value);
}

func emission_prepare(compilation: Compilation) {
    // Re-emission replaces the pool and symbol names; no stale ordinal is valid.
    while compilation.constants.get_first() != null {
        compilation.constants.get_first()!.destroy();
    }
    let analysis = compilation.analysis.get_child()!;
    var scope_cursor = analysis.scopes.get_first();
    while scope_cursor != null {
        let scope: SemanticScope = scope_cursor!;
        var symbol_cursor = scope.symbols.get_first();
        while symbol_cursor != null {
            let symbol: SemanticSymbol = symbol_cursor!;
            symbol.emission_ordinal = EMISSION_UNASSIGNED;
            symbol_cursor = symbol.scope.get_next();
        }
        scope_cursor = scope.analysis.get_next();
    }
    var ordinal = 0u64;
    var source: SourceFile? = compilation.source_files.get_first();
    while source != null {
        let current: SourceFile = source!;
        let root: SyntaxNode = current.syntax_root!;
        var node: SyntaxNode = root;
        while true {
            let symbol = node.declared_symbol.get_parent();
            if symbol != null {
                symbol!.emission_ordinal = ordinal;
                ordinal += 1u64;
            }
            if node.kind is SyntaxKind.String {
                let constant = emission_literal(current, node);
            }
            let child = node.children.get_first();
            if child != null {
                node = child!;
                continue;
            }
            while node != root && node.parent.get_next() == null {
                node = node.parent.get_parent()!;
            }
            if node == root {
                break;
            }
            node = node.parent.get_next()!;
        }
        source = current.sources.get_next();
    }
}
