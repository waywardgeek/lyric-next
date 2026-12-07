using System.Collections.Generic;
using System.Numerics;

namespace Lyric;

// A compilation owns one analysis of its current source trees. Source/tree
// mutation invalidates the entire analysis, including cross-file resolutions.
internal sealed partial class Compilation
{
    private SemanticAnalysis? Analysis;

    // Construction/destruction registration updates both ends; refusal changes neither.
    internal partial void AddAnalysis(SemanticAnalysis analysis);
    internal partial void RemoveAnalysis(SemanticAnalysis analysis);
    // Idempotently retires all semantic state before changing its source inputs.
    internal partial void ClearAnalysis();
}

// Identity-bearing owner of semantic state, not a value-like snapshot. Its
// compilation backlink is established by construction and cleared by destruction.
internal sealed partial class SemanticAnalysis
{
    internal Compilation? Compilation;
    internal bool Destroyed;
    // Checked-mode policy belongs to this analysis and is consumed by emission.
    internal readonly bool Unsafe;
    // Value-like entry policy shared by checking and emission, not a second symbol identity.
    internal string? EntryPackageName;
    private readonly List<SemanticScope> Scopes = new();
    // Analysis owns package identities; packages do not own source files or scopes.
    private readonly List<SemanticPackage> Packages = new();
    /// <summary>Find the canonical package in this analysis, or return null.</summary>
    internal partial SemanticPackage? FindPackage(string name);

    /// <summary>Whether a loaded package uses this complete or leading qualifier.</summary>
    internal partial bool HasPackageQualifier(string qualifier);
    internal partial void AddPackage(SemanticPackage package);
    internal partial void RemovePackage(SemanticPackage package);

    // Analysis owns scope lifetimes. Registration updates the scope backlink.
    internal partial void AddScope(SemanticScope scope);
    internal partial void RemoveScope(SemanticScope scope);

    internal partial SemanticAnalysis(Compilation compilation, bool unsafeMode = false);
    internal partial void Destroy();
}

// Identity-bearing lexical scope. Analysis owns its lifetime; Parent/Children
// are weak structure for lookup. No scope may move to another analysis.
internal sealed partial class SemanticScope
{
    internal SemanticAnalysis? Analysis;
    internal SemanticScope? Parent;
    // Weak reciprocal link, changed only through SemanticPackage operations.
    internal SemanticPackage? Package;
    internal bool Destroyed;
    private readonly List<SemanticScope> Children = new();

    // A null parent creates a global scope. Otherwise parent must belong to the
    // supplied analysis. Failure leaves no escaped membership.
    internal partial SemanticScope(SemanticAnalysis analysis, SemanticScope? parent);
    internal partial void AddChild(SemanticScope child);
    internal partial void RemoveChild(SemanticScope child);
    // Detaches weak children without destroying them; analysis owns their lives.
    internal partial void Destroy();
}

// Value-like identity of the supported external standard operations. The checker
// assigns this at declaration creation; backend dispatch never repeats name lookup.
internal enum BuiltinKind
{
    None,
    Print,
    Println,
    Length,
    Capacity,
    ToString,
    // Original-width IEEE representation extraction, not numeric conversion.
    F32Bits,
    F64Bits,
    // Exact unsigned product, returned as (low u64, high u64).
    MulWideU64,
    PrimitiveEquals,
    ByteArrayEquals,
    ByteArrayLess,
    ByteArrayHash,
    PrimitiveLess,
    PrimitiveHash,
    PrimitiveAdd,
    PrimitiveMultiply,
    PrimitiveZero,
    PrimitiveOne,
    Assert,
}

// Value-like checked class operation. The fact's Symbol relationship identifies
// the owning class; emission must not rediscover this operation from source text.
internal enum ClassOperation
{
    None,
    Destroy,
}

// Value-like checked intrinsic array method; not a runtime method registry.
internal enum ArrayOperation
{
    None,
    Reserve,
    Resize,
    Truncate,
    Push,
}

// Closed declaration roles for the initial semantic checker.
internal enum SymbolKind
{
    Function,
    Parameter,
    Local,
    // Package-owned mutable storage with an inert default and program lifetime.
    Global,
    // Immutable module storage with a checked static initializer.
    Constant,
    Type,
    Class,
    Struct,
    // An incomplete native pointee: nominal identity, no constructible value or fields.
    Opaque,
    // A nominal tagged value and its qualified alternatives. Neither is a class handle.
    Enum,
    Variant,
    // Compile-time member placement only: no runtime value or wrapper object.
    MemberNamespace,
    Interface,
    Field,
}

internal sealed partial class SemanticScope
{
    private readonly List<SemanticSymbol> Symbols = new();

    // Lexical lookup skips qualified nominal members; siblings are never searched.
    internal partial SemanticSymbol? Lookup(string name);
    // Source lookup preserves canonical identity but limits top-level availability
    // to the referring file itself, its module, and its direct module imports.
    // Structural duplicate checks must continue to use raw Lookup.
    internal partial SemanticSymbol? LookupVisible(string name, SourceFile? source);
    // Searches only this scope, for explicitly qualified member selection.
    internal partial SemanticSymbol? LookupMember(string name);
    // Existing fields in member order, descending into contributed namespaces.
    // Callers must not mutate scopes during enumeration. No copied inventory.
    internal partial System.Collections.Generic.IEnumerable<SemanticSymbol> Fields();
    // Concrete member callables in member order, including labeled contributions.
    // Enumeration borrows the authoritative scopes; callers must not mutate them.
    internal partial System.Collections.Generic.IEnumerable<SemanticSymbol> Methods();
    // Strong membership. Nominal members share a qualified namespace; other
    // declarations refuse an already-visible lexical name before mutation.
    // Construction supplies the prospective declaration because scope attachment
    // precedes declaration attachment. Hidden fragments do not occupy source names.
    internal partial void AddSymbol(SemanticSymbol symbol, SyntaxNode? declaration);
    internal partial void RemoveSymbol(SemanticSymbol symbol);
}

// Identity-bearing declaration. Scope strongly owns it; Declaration is a weak
// syntax relationship. Builtins have no declaration node, not fabricated source.
internal sealed partial class SemanticSymbol
{
    // Unqualified access requires package identity and direct module availability.
    // This does not grant qualified cross-package access.
    internal partial bool IsLexicallyVisible(SourceFile source);

    // True only for public root-std declarations from explicitly admitted library
    // modules. Canonical symbols remain in their original package scope.
    internal partial bool IsStandardLibraryExport();

    // Member access follows the declaration contract, never the separate body.
    // Other files need its module; other packages additionally need pub metadata.
    // True only for an explicitly public source declaration; no module grant.
    internal partial bool IsPublicDeclaration();
    internal partial bool IsDeclarationAccessible(SourceFile? source);

    internal SemanticScope? Scope;
    // Weak reciprocal declaration relationships. Ordinary class contributions
    // share one symbol; other symbol kinds have at most one declaration.
    internal readonly List<SyntaxNode> Declarations = new();
    // First syntax anchor for diagnostics and single-declaration operations.
    // Class availability and member collection must consider all declarations.
    internal partial SyntaxNode? Declaration { get; }
    // Optional out-of-line body syntax; the original declaration remains the
    // callable contract. Both syntax relationships are weak and reciprocal.
    internal SyntaxNode? Implementation;
    internal partial SyntaxNode? BodySyntax();
    // Foreign identity belongs to the declaration; trusted authority belongs to
    // the actual Lyric body, including a separately supplied implementation.
    // Both queries derive from syntax rather than duplicating modifier state.
    internal partial bool IsForeignFunction();
    internal partial bool IsTrustedFfiBody();
    // A foreign byte-buffer parameter borrows array storage for one synchronous
    // call. Mutable distinguishes writable exposure from readonly exposure;
    // IsReference alone does not grant writes. Neither form transfers the
    // descriptor or owns the native pointer.
    internal partial bool IsForeignByteBuffer();

    // Returns the written yielded type for a generator declaration, or null for
    // an ordinary function. This is syntax classification, not a runtime type.
    internal partial SyntaxNode? GeneratorYieldSyntax();
    internal readonly string Name;
    internal readonly SymbolKind Kind;
    // Declaration-order tag of a live variant, derived from its actual enum owner.
    // Refuses nonvariants or a broken ownership relationship; stores no duplicate ID.
    internal partial int VariantOrdinal();
    // Enumerates actual variant declarations in source order; no copied registry.
    internal partial System.Collections.Generic.IEnumerable<SemanticSymbol> Variants();
    internal readonly BuiltinKind Builtin;
    // For functions this is the result type; for bindings it is the value type.
    // Null means inference is incomplete, or an explicitly array-shaped parameter.
    // AcceptsArray is a bounded builtin contract, not a runtime dynamic type.
    internal readonly bool AcceptsArray;
    internal SemanticType? Type;
    // A fixed nonowning storage alias. Type remains the referent's value type;
    // Mutable grants writes through the alias, never retargeting or ownership.
    internal readonly bool IsReference;
    internal readonly bool Mutable;
    internal bool Destroyed;

    // Registers scope ownership and optional syntax backlink, or cleans up both.
    internal partial SemanticSymbol(SemanticScope scope, SyntaxNode? declaration,
        string name, SymbolKind kind, SemanticType? type, bool mutable,
        BuiltinKind builtin = BuiltinKind.None, bool acceptsArray = false, bool isReference = false,
        GenericSpecialization? specialization = null, MultiClassInstantiation? multiClass = null, GeneratorExpansion? expansion = null);
    internal partial void Destroy();
    // Queries authoritative syntax/member relationships; no duplicate hook state.
    internal partial bool IsFinalHook();
    // A policy-selected teardown body is owned and checked like a function,
    // but is never an ordinary source-callable member.
    internal partial bool IsDestructorFragment();
    // Protects contributed fields containing handles against outside writes.
    // This access policy alone does not suppress ordinary counted ownership.
    internal partial bool IsManagedLink();
    // Only scalar fields with this relationship's participant view are nonowning
    // structural slots. Unrelated payloads and aggregate backing remain owners.
    internal partial bool IsManagedHandle();
    // Derives the designated operation from contributed declaration syntax.
    internal partial RelationshipOperation RelationshipOperationKind();
    // Participant value parameters of this trusted relationship are borrowed.
    // Derive the contract from endpoint identity, never concrete class equality.
    internal partial bool BorrowsParticipantParameter(SemanticSymbol? parameter);
    // Scalar participant locals borrow within this function's relationship.
    // Explicit concrete annotations drop the participant view and remain owning.
    internal partial bool BorrowsParticipantLocal(SemanticSymbol? local);
    // Lifetime policy comes from the class declaration, not copied state.
    internal partial bool IsCountedClass();

    /// <summary>True for process-lifetime objects with no destruction operation.
    /// Their handles need no counting, but their fields retain ordinary safety rules.</summary>
    internal partial bool IsCreateOnlyClass();
    // Valid checked classes have at most one hook. Returns its existing symbol.
    internal partial SemanticSymbol? FinalHook();
}

internal sealed partial class SyntaxNode
{
    internal SemanticSymbol? DeclaredSymbol;
    internal SemanticSymbol? ImplementedSymbol;
    // Attaches a distinct function body in this analysis; refusal changes neither
    // endpoint. Successful attachment/detachment retires existing executable IR.
    internal partial void AddImplementedSymbol(SemanticSymbol symbol);
    internal partial void RemoveImplementedSymbol(SemanticSymbol symbol);

    // Weak semantic relationship; its analysis must belong to this compilation.
    // Unlike syntax mutation, adding semantic information does not invalidate it.
    internal partial void AddDeclaredSymbol(SemanticSymbol symbol);
    internal partial void RemoveDeclaredSymbol(SemanticSymbol symbol);
}

internal sealed partial class SemanticAnalysis
{
    private readonly List<SemanticFact> Facts = new();
    internal partial void AddFact(SemanticFact fact);
    internal partial void RemoveFact(SemanticFact fact);
}

// Value-like immutable options: no owning or back-reference relationships.
// Null width/precision means omitted; '\0' presentation selects the type default.
internal readonly record struct FormattingOptions(
    char Alignment,
    char Sign,
    bool ZeroPadding,
    uint? Width,
    uint? Precision,
    char Presentation);

// Identity-bearing checked expression, strongly owned by its analysis. Node and
// Symbol and canonical Type are weak relationships with reverse memberships.
internal sealed partial class SemanticFact
{
    // Value-like checked decision: a boundary consumes a whole local aggregate.
    // The existing operand symbol remains its canonical storage identity.
    internal bool TransfersOwnership;

    internal SemanticAnalysis? Analysis;
    internal SyntaxNode? Node;
    internal SemanticSymbol? Symbol;
    // Weak selected implementation for polymorphic formatting; the symbol tracks its users.
    internal SemanticSymbol? Formatter;
    internal SemanticType? TypeLink;
    // Live facts always have a type; partial construction/destruction may not.
    internal partial SemanticType Type { get; }
    // Value-like exact integer result, when known from a literal expression.
    // Null means unknown, not zero. It has no model lifetime or backlinks.
    internal readonly BigInteger? IntegerConstant;
    // Value-like known floating value, rounded at each operation to its canonical
    // width. Used for cast diagnostics; only literal syntax lowers as a constant.
    // Null means unknown, not zero. This fact owns no model relationship.
    internal double? FloatingConstant;
    // Checked field options. Emission must not reinterpret the source suffix.
    internal FormattingOptions? Formatting;

    // Block/conditional reachability is checked once. A noncontinuing arm
    // contributes no value at a branch join, even when its placeholder type is unit.
    internal readonly bool CanContinue;
    // Value-like child position selected by compile-time matching, or -1 for
    // other facts. Syntax mutation invalidates this fact before positions change.
    internal readonly int SelectedArmIndex;
    internal readonly ArrayOperation ArrayOperation;
    internal readonly ClassOperation ClassOperation;
    internal bool Destroyed;

    internal partial SemanticFact(SemanticAnalysis analysis, SyntaxNode node,
        SemanticType type, SemanticSymbol? symbol, BigInteger? integerConstant = null,
        bool canContinue = true, ArrayOperation arrayOperation = ArrayOperation.None,
        ClassOperation classOperation = ClassOperation.None, int selectedArmIndex = -1);
    internal partial void Destroy();
}

internal sealed partial class SyntaxNode
{
    internal SemanticFact? Fact;
    internal partial void AddFact(SemanticFact fact);
    internal partial void RemoveFact(SemanticFact fact);
}

internal sealed partial class SemanticSymbol
{
    private readonly List<SemanticFact> Uses = new();
    private readonly List<SemanticFact> FormatterUses = new();
    internal partial void AddUse(SemanticFact fact);
    internal partial void RemoveUse(SemanticFact fact);
    // Maintain both ends of the selected formatter relationship.
    internal partial void AddFormatterUse(SemanticFact fact);
    internal partial void RemoveFormatterUse(SemanticFact fact);
}

internal sealed partial class Compilation
{
    // Checks parsed sources; executable mode additionally requires main.
    // Failure retires incomplete analysis.
    internal partial Diagnostic? Check(bool executable, bool unsafeMode = false, string? entryPackageName = null);
}

internal sealed partial class SourceFile
{
    // Value-like source location, calculated from the authoritative UTF-8 bytes.
    internal partial Diagnostic SemanticDiagnostic(SyntaxNode node, string code, string message);
}

internal sealed partial class SemanticSymbol
{
    // A struct field's default is an execution body, not a source function.
    // The field and analysis strongly own its scope; lexical lookup starts in
    // the struct's enclosing scope, so neither self nor siblings are visible.
    internal SemanticScope? InitializerScope;
    internal partial void AddInitializerScope(SemanticScope scope);
    internal partial void RemoveInitializerScope(SemanticScope scope);
}

internal sealed partial class SemanticScope
{
    // Reverse strong-owner relationship, distinct from Function and MemberOwner.
    internal SemanticSymbol? InitializerField;
}

internal sealed partial class SemanticSymbol
{
    internal SemanticScope? FunctionScope;
    // Strong function/scope membership, with complete reverse registration.
    internal partial void AddFunctionScope(SemanticScope scope);
    internal partial void RemoveFunctionScope(SemanticScope scope);
}

internal sealed partial class SemanticScope
{
    internal SemanticSymbol? Function;
    // Constructs a function- or class-owned scope with complete owner/lexical links.
    internal partial SemanticScope(SemanticSymbol function);
    // Parameter order is declaration order in Symbols, not a copied signature.
    internal partial int ParameterCount();
    internal partial SemanticSymbol ParameterAt(int index);
}

// Value-like failure used only to unwind the current check, never model state.
internal sealed partial class SemanticFailure : System.Exception
{
    internal readonly Diagnostic Diagnostic;
    internal partial SemanticFailure(Diagnostic diagnostic);
}

// A class, struct, or contributed namespace owns a qualified member scope. Its
// member scope is strongly owned here and by the analysis; each has a backlink.
internal sealed partial class SemanticSymbol
{
    internal SemanticScope? MemberScope;

    internal partial void AddMemberScope(SemanticScope scope);
    internal partial void RemoveMemberScope(SemanticScope scope);
    // Sets a binding/result type and maintains its canonical-type dependency.
    // Refusal leaves the old type and both reverse lists unchanged.
    internal partial void SetType(SemanticType? type);
}

internal sealed partial class SemanticScope
{
    // Strong nominal or namespace owner; the analysis also owns this scope.
    internal SemanticSymbol? MemberOwner;
    // Strong canonical builtin-type owner, in addition to analysis ownership.
    internal SemanticType? TypeOwner;
    // Registers both owners; failed construction leaves neither membership.
    internal partial SemanticScope(SemanticType owner);
    // Physical class through an optional namespace; never a copied owner link.
    internal partial SemanticSymbol? Class { get; }
}
