package compiler;
alias std.relations as relations;

// Closed tree vocabulary shared by the parser, inspector, and later passes.
// Names follow the published tree-shape contract and original C# reference.
enum SyntaxKind {
    AbstractRelation,
    Adapter,
    Annotation,
    Array,
    ArrayType,
    Assignment,
    Binary,
    Binding,
    Block,
    Break,
    Byte,
    Call,
    Capability,
    Cast,
    Class,
    CleanupTemplate,
    Closure,
    ConditionBinding,
    Continue,
    Dictionary,
    DiscardResult,
    Else,
    Endpoint,
    Entry,
    Enum,
    Expression,
    ExpressionStatement,
    Extends,
    Field,
    FieldBinding,
    FieldValue,
    File,
    Float,
    For,
    Function,
    FunctionType,
    Generic,
    Global,
    Group,
    Guard,
    If,
    Impl,
    Import,
    Package,
    PackageAlias,
    Index,
    Integer,
    Interface,
    InterfaceField,
    InterpolatedString,
    Interpolation,
    Iterable,
    IterationIndex,
    Literal,
    LowerBound,
    ManyEndpoint,
    Match,
    MatchArm,
    Member,
    MethodBinding,
    Modifier,
    Name,
    OptionalType,
    Parameter,
    Parameters,
    PatternArguments,
    PatternLiteral,
    PatternName,
    PatternNegative,
    PatternTuple,
    Patterns,
    Postfix,
    Record,
    Relation,
    RelationBinding,
    RelationKind,
    RelationRoles,
    Requirement,
    ResultType,
    Return,
    Role,
    RoleBinding,
    Slice,
    String,
    StringText,
    Struct,
    Symbol,
    Tuple,
    TypeAlias,
    TypeApplication,
    TypeArguments,
    TypeGroup,
    TypeMember,
    TypeName,
    TypeParameter,
    TypeParameters,
    TypePrefix,
    Unary,
    UnionType,
    Unit,
    UpperBound,
    Variant,
    VariantField,
    VariantFields,
    VariantTest,
    Visibility,
    Where,
    While,
    Wildcard,
    Yield,
}

// Temporary semantic traversal states. A pending phase resumes after its child;
// READY separates completed discovery from evaluation. Every exit clears state.
const SEMANTIC_CLEAR: u8 = 0u8;
const SEMANTIC_HINT_LEFT_PENDING: u8 = 1u8;
const SEMANTIC_HINT_RIGHT_PENDING: u8 = 2u8;
const SEMANTIC_READY: u8 = 3u8;
const SEMANTIC_VALUE_LEFT_PENDING: u8 = 4u8;
const SEMANTIC_VALUE_RIGHT_PENDING: u8 = 5u8;

// Counted tree value: locals and direct fields retain draft or accepted nodes.
// Coordinates refer to the enclosing source's immutable bytes; no source/token
// handle is stored here. Operations resolving text receive that live source.
value class SyntaxNode {
    kind: SyntaxKind
    span: Span
    text_offset: u64
    text_length: u64
    has_text: bool
    // Counted accepted semantic result; no backlink or fact registry is needed.
    fact: SemanticFact?
    // Temporary extension for one nonoverlapping expression check. Phases mark
    // hint/evaluation traversal; hints and expectations are permanent types.
    // The entry wrapper clears these on success and error, bounded by its root.
    semantic_phase: u8
    semantic_hint: SemanticType?
    semantic_expected: SemanticType?
    // Construct a detached draft. Attaching it later retains one child membership.
    func SyntaxNode(self, kind: SyntaxKind, span: Span,
        text_offset: u64, text_length: u64, has_text: bool)
}

// Each membership retains its counted child exactly once. Parent and sibling
// backlinks are structural, not additional counted holders. Generated cleanup
// detaches/releases children; no handwritten recursive destructor is needed.
relation relations.DoublyLinkedList<SyntaxNode:children, SyntaxNode:parent> refs;

// Value diagnostic returned after parsing. A failure publishes no root.
struct ParseResult {
    code: u32,
    position: Position,
    message: [u8],
}
func parse_syntax(source: SourceFile, expression: bool) -> ParseResult;
ffi func inspect_syntax(source: SourceFile, expression: bool) -> bool;

// Construct a textless single-child wrapper whose full span equals the child's.
// The child must be unattached. Appending retains it once and establishes its
// structural parent backlink; the returned counted node owns that membership.
func syntax_wrap_child(kind: SyntaxKind, child: SyntaxNode) -> SyntaxNode;
