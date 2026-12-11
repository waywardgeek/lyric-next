package compiler
alias std.relations as relations

// Chapter 4's closed type vocabulary. ByteArray is the type of string literals;
// general array and nominal type construction belongs to later chapters.
enum ScalarKind {
    Unit; Bool; I8; I16; I32; I64; U8; U16; U32; U64; F32; F64; ByteArray
}

// Value-only lookup key, computed before allocating a permanent type. The tag
// identifies a member of ScalarKind; no syntax or symbol identity is stored here.
struct TypeKey {
    tag: u64,
    pub func get_hash(self) -> u64
}

// One permanent table is constructed by the driver and shared by compilations.
// It indexes permanent identities; neither table nor types have teardown.
create_only class CanonicalTypes {
    func CanonicalTypes(self)
}
create_only class SemanticType {
    kind: ScalarKind
    // Call canonical_type, not this constructor: lookup must precede allocation.
    func SemanticType(self, table: CanonicalTypes, kind: ScalarKind)
    pub func get_hash(self) -> u64
    pub func key_equals(self, key: TypeKey) -> bool
}
relation relations.HashIndex<CanonicalTypes:entries, SemanticType:table, TypeKey> refs
relation relations.LinkedList<CanonicalTypes:compilations, Compilation:types> owns

// Lookup compares the complete key and creates exactly once on a miss.
func canonical_type(table: CanonicalTypes, kind: ScalarKind) -> SemanticType
func semantic_type_key(kind: ScalarKind) -> TypeKey

// Value-like integer payload: absent or a sign and a full u64 magnitude. This
// represents signed minima without overflowing an intermediate signed integer.
struct IntegerConstant {
    present: bool,
    negative: bool,
    magnitude: u64,
}
enum ValueCategory { Value; Place; }

// A computed result, retained directly by checking locals and accepted syntax.
// Fields are initialized together and not mutated after publication. Permanent
// type handles need no retention. Symbol resolution is a separate binding, not
// a field that could outlive an ordinary scope-owned declaration.
value class SemanticFact {
    semantic_type: SemanticType
    category: ValueCategory
    integer: IntegerConstant
    func SemanticFact(self, semantic_type: SemanticType,
        category: ValueCategory, integer: IntegerConstant)
}

// Scalar queries derive from the canonical kind; no cached duplicate metadata.
// Width returns zero for nonintegers. Range checks reject nonintegers.
func semantic_integer_width(kind: ScalarKind) -> u64
func semantic_signed(kind: ScalarKind) -> bool
func semantic_float(kind: ScalarKind) -> bool
func semantic_represents(kind: ScalarKind, value: IntegerConstant) -> bool
// Widening is lossless for every value, not just a particular literal.
func semantic_can_widen(source: SemanticType, destination: SemanticType) -> bool
// Choose an operand type that contains the other; never invent a third type.
func semantic_arithmetic_type(left: SemanticType, right: SemanticType) -> SemanticType?

// Stable diagnostic spelling of a canonical scalar type.
func semantic_type_name(kind: ScalarKind) -> [u8]

// Check a lexer-validated integer spelling without publishing a node fact.
// location may be the enclosing minus node, so signed minima are checked whole.
// Explicit suffix wins over integer context; otherwise the default is i32.
func semantic_integer(analysis: SemanticAnalysis, source: SourceFile,
    location: SyntaxNode, literal: SyntaxNode, negative: bool,
    expected: SemanticType?) -> Result<SemanticFact>

// Recognize comparison spelling without copying source bytes.
// Short-circuit binary operators; both operands are checked as bool.
func semantic_logical(source: SourceFile, node: SyntaxNode) -> bool
func semantic_comparison(source: SourceFile, node: SyntaxNode) -> bool
// Shifts preserve the left type and independently check the integer count.
func semantic_shift(source: SourceFile, node: SyntaxNode) -> bool
// Combine checked binary operands. Arithmetic constants must fit their selected
// type; comparisons return bool without an integer constant payload.
// Checked casts reject out-of-range constants; wrapping casts retain low bits.
// The operand has already been checked independently of the target context.
func semantic_cast_fact(analysis: SemanticAnalysis, source: SourceFile,
    node: SyntaxNode, operand: SemanticFact, target: SemanticType) -> Result<SemanticFact>

// Match an arithmetic operator, excluding the final '=' on Assignment syntax.
// Reads the source span without copying spelling or changing the syntax tree.
func semantic_operator(source: SourceFile, node: SyntaxNode, text: [u8]) -> bool
func semantic_binary_fact(analysis: SemanticAnalysis, source: SourceFile,
    node: SyntaxNode, left: SemanticFact, right: SemanticFact) -> Result<SemanticFact>

// Check one expression subtree, preserving source order and clearing traversal
// scratch on every exit. Successful nodes retain their completed facts.
func semantic_expression(analysis: SemanticAnalysis, source: SourceFile,
    scope: SemanticScope, root: SyntaxNode, expected: SemanticType?) -> Result<SemanticFact>
func semantic_require_type(analysis: SemanticAnalysis, source: SourceFile,
    node: SyntaxNode, expected: SemanticType, actual: SemanticType) -> Result<unit>
// Compare a source anchor without copying its spelling.
func semantic_text(source: SourceFile, node: SyntaxNode, text: [u8]) -> bool
// Suffix-only discovery; unsuffixed integers return no hint and are not checked.
func semantic_integer_hint(table: CanonicalTypes, source: SourceFile,
    node: SyntaxNode) -> SemanticType?

// Unsupported parsed forms remain explicit errors at their first text anchor.
func semantic_unsupported(analysis: SemanticAnalysis, source: SourceFile,
    node: SyntaxNode) -> Status

// Check signatures then bodies in a fresh compilation-owned analysis. Executable
// mode additionally requires main(); library mode has no entry-point requirement.
// Failure records one located diagnostic; success emits nothing.
func semantic_check(analysis: SemanticAnalysis, executable: bool) -> Result<unit>
