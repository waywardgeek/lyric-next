package compiler;
import "common";

func SemanticAnalysis.SemanticAnalysis(self, compilation: Compilation) {
    self.diagnostic = ParseResult {
        code: 0u32,
        position: Position { offset: 0u64, line: 1u64, column: 1u64 },
        message: "",
    };
    compilation.analysis.insert(self);
    // insert first validates the fresh-analysis precondition. A previous run's
    // scopes/bindings must already be destroyed, but its counted facts can still
    // live on syntax. Clear them before a new failure can leave stale results.
    var source: SourceFile? = compilation.source_files.get_first();
    while source != null {
        let root: SyntaxNode? = source!.syntax_root;
        if root != null {
            var node: SyntaxNode = root!;
            while true {
                node.fact = null;
                let child = node.children.get_first();
                if child != null {
                    node = child!;
                    continue;
                }
                while node != root! && node.parent.get_next() == null {
                    node = node.parent.get_parent()!;
                }
                if node == root! {
                    break;
                }
                node = node.parent.get_next()!;
            }
        }
        source = source!.sources.get_next();
    }
}

func SemanticScope.SemanticScope(self, analysis: SemanticAnalysis, parent: SemanticScope?) {
    analysis.scopes.prepend(self);
    if parent != null {
        parent!.nested.prepend(self);
    }
}

func SemanticSymbol.SemanticSymbol(self, scope: SemanticScope, declaration: SyntaxNode?,
    name: Sym, kind: SymbolKind, semantic_type: SemanticType?,
    mutable_binding: bool) {
    self.name = name;
    self.kind = kind;
    self.builtin = BuiltinKind.None;
    self.semantic_type = semantic_type;
    self.mutable_binding = mutable_binding;
    self.definitely_assigned = false;
    self.possibly_assigned = false;
    self.assignment_frames = [];
    self.emission_ordinal = EMISSION_UNASSIGNED;
    let inserted = scope.symbols.try_insert(self, name);
    assert(inserted);
    if declaration != null {
        self.declaration.insert(declaration!);
    }
}

func IdentifierBinding.IdentifierBinding(self, identifier: const ref SyntaxNode, symbol: SemanticSymbol) {
    // OneToOne.insert validates both empty endpoints before mutation. The new
    // binding has no symbol membership; prepend completes its second parent.
    identifier.binding.insert(self);
    symbol.uses.prepend(self);
}

pub func SemanticSymbol.get_hash(self) -> u64 {
    return self.name.get_hash();
}

pub func SemanticSymbol.key_equals(self, key: Sym) -> bool {
    return self.name.equals(key);
}

func scope_lookup(scope: SemanticScope, name: Sym) -> SemanticSymbol? {
    var current: SemanticScope? = scope;
    while current != null {
        let found = current!.symbols.get(name);
        if found != null {
            return found;
        }
        current = current!.lexical_parent.get_parent();
    }
    return null;
}

func semantic_name(source: SourceFile, node: SyntaxNode) -> Sym {
    var spelling: [u8] = [];
    spelling.reserve(node.text_length);
    var index = 0u64;
    while index < node.text_length {
        spelling.push(source.bytes[node.text_offset + index]);
        index += 1;
    }
    return std.sym(spelling);
}

func semantic_position(source: SourceFile, node: SyntaxNode) -> Position {
    // Structural wrappers have no diagnostic anchor of their own. Search in
    // child order without escaping this subtree or recursing down a long spine.
    var anchor: SyntaxNode = node;
    while !anchor.has_text {
        let child = anchor.children.get_first();
        if child != null {
            anchor = child!;
        } else {
            while anchor != node && anchor.parent.get_next() == null {
                anchor = anchor.parent.get_parent()!;
            }
            if anchor == node {
                return Position { offset: 0u64, line: 1u64, column: 1u64 };
            }
            anchor = anchor.parent.get_next()!;
        }
    }
    var position = copy anchor.span.start;
    // Decode only the prefix within this production: UTF-8 byte distance is not
    // a column count. Validated CRLF is one newline, just as in source scanning.
    while position.offset < anchor.text_offset {
        let decoded = decode(source.bytes, position.offset);
        if decoded.value == 13u32 {
            position.offset = position.offset + 2u64;
            position.line = position.line + 1u64;
            position.column = 1u64;
        } else if decoded.value == 10u32 {
            position.offset = position.offset + decoded.width;
            position.line = position.line + 1u64;
            position.column = 1u64;
        } else {
            position.offset = position.offset + decoded.width;
            position.column = position.column + 1u64;
        }
    }
    return position;
}
