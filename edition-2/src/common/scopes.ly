package compiler;
alias std.relations as relations;

// One semantic run belongs to the compilation, sharing a global namespace across
// its sources. Scopes and symbols expire with the run; counted expression facts
// contain no handles into this graph.
class SemanticAnalysis {
    // First located failure of this run. The source link below supplies its path;
    // propagated Result statuses do not duplicate this message.
    diagnostic: ParseResult;
    // Requires no attached analysis. Attaches this fresh run, then clears
    // accepted facts on surviving syntax; the caller destroys the old run first.
    func SemanticAnalysis(self, compilation: Compilation);
}

// Analysis owns every scope; the lexical relation is navigation, not a second
// registry or ownership chain. A function additionally owns its parameter scope.
class SemanticScope {
    func SemanticScope(self, analysis: SemanticAnalysis, parent: SemanticScope?);
}

enum SymbolKind { Type; Function; Parameter; Local; }

// Installed identity, independent of user spelling or declaration storage.
enum BuiltinKind { None; Print; Println; Assert; }

// Emission-only symbol names are invalid outside the preparation/emission pass.
const EMISSION_UNASSIGNED: u64 = 18446744073709551615u64;

// Value-only branch snapshot: no object handles or independent model lifetime.
// Each active conditional pushes one frame on every visible local.
struct AssignmentFrame {
    incoming_definite: bool;
    incoming_possible: bool;
    then_definite: bool;
    then_possible: bool;
}

enum AssignmentStep { Begin; Else; Finish; }

// Declaration identities are scope-owned, never reference-counted. The type is
// permanent. Assignment flags are the checker's temporary extension: initialized
// at declaration and meaningful only during this analysis's body traversal.
class SemanticSymbol {
    name: Sym;
    kind: SymbolKind;
    builtin: BuiltinKind;
    semantic_type: SemanticType?;
    mutable_binding: bool;
    definitely_assigned: bool;
    possibly_assigned: bool;
    // Temporary extension for nested conditional checking. Empty outside the
    // active branch chain; every success/error exit pops its own frame.
    assignment_frames: [AssignmentFrame];
    // Temporary emission extension: C declaration number, assigned by the
    // preparation pass before any body is emitted. Never used for lookup.
    emission_ordinal: u64;

    // Registers with scope and, when present, retains the declaration through
    // its maintained relationship. The caller checks duplicate names first.
    func SemanticSymbol(self, scope: SemanticScope, declaration: SyntaxNode?,
        name: Sym, kind: SymbolKind, semantic_type: SemanticType?,
        mutable_binding: bool);
    pub func get_hash(self) -> u64;
    pub func key_equals(self, key: Sym) -> bool;
}

// An identifier occurrence and its target are both prerequisites. Destroying
// either destroys the binding, detaching it from the surviving parent. A binding
// does not retain its identifier or keep its symbol/scope alive.
class IdentifierBinding {
    func IdentifierBinding(self, identifier: const ref SyntaxNode, symbol: SemanticSymbol);
}

relation relations.OneToOne<Compilation:analysis, SemanticAnalysis:compilation> owns;
relation relations.LinkedList<SemanticAnalysis:scopes, SemanticScope:analysis> owns;
// Scopes owns lifetime; this distinct role identifies the global namespace.
relation relations.OneToOne<SemanticAnalysis:global_scope, SemanticScope:global_analysis> refs;
relation relations.OneToOne<SemanticAnalysis:diagnostic_source, SourceFile:diagnostic_analysis> refs;
// The scope index owns parameter symbols. This ordered view preserves argument
// position without duplicating symbols or relying on hash iteration order.
relation relations.TailLinked<SemanticSymbol:parameters, SemanticSymbol:parameter_function> refs;
relation relations.LinkedList<SemanticScope:nested, SemanticScope:lexical_parent> refs;
relation relations.HashIndex<SemanticScope:symbols, SemanticSymbol:scope, Sym> owns;
relation relations.OneToOne<SemanticSymbol:function_scope, SemanticScope:function> owns;
relation relations.OneToOne<SemanticSymbol:declaration, SyntaxNode:declared_symbol> refs;
relation relations.OneToOne<SyntaxNode:binding, IdentifierBinding:identifier> owns;
relation relations.LinkedList<SemanticSymbol:uses, IdentifierBinding:symbol> owns;

// Search each scope's owned name index, nearest scope first. No temporary map
// or copied symbol collection is needed for lexical lookup.
func scope_lookup(scope: SemanticScope, name: Sym) -> SemanticSymbol?;
// Accepted identifiers already have NFC spelling. Intern the source span once
// at the caller's name-resolution boundary, then pass the permanent key.
func semantic_name(source: SourceFile, node: SyntaxNode) -> Sym;

// Run once on a fresh analysis after every source has an accepted syntax root.
// Collect all names before signatures; failure leaves partial scope-owned objects
// for normal analysis cleanup and records the first located diagnostic.
func semantic_declarations(analysis: SemanticAnalysis) -> Result<unit>;
func semantic_read_type(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, node: SyntaxNode) -> Result<SemanticType>;
// Reject any already-visible name before allocating or attaching a symbol.
func semantic_unique(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, node: SyntaxNode, name: Sym) -> Result<unit>;
// Record only the first failure. Status propagation carries no duplicate message.
func semantic_error(analysis: SemanticAnalysis, source: SourceFile,
    position: Position, code: u32, message: [u8]) -> Status;

// Return the first textual anchor in this subtree, or source beginning if none.
// Source validation and parser spans guarantee scalar-aligned offsets.
func semantic_position(source: SourceFile, node: SyntaxNode) -> Position;

// Walk visible local symbols without changing index membership.
// Begin pushes incoming state. Else saves then and restores incoming state.
// Finish merges continuing arms and pops; false/false restores incoming state,
// including on failure. Every Begin requires Finish even when an arm fails.
func assignment_step(scope: SemanticScope, step: AssignmentStep,
                     then_continues: bool, else_continues: bool);
