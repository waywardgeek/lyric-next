namespace Lyric;

// Scalar vocabulary for the current type system. Array nesting belongs to the
// canonical SemanticType structure, not to a growing list of special enum cases.
internal enum ScalarKind
{
    Unit,
    Bool,
    U8,
    U16,
    U32,
    U64,
    I8,
    I16,
    I32,
    I64,
    F32,
    F64,
}

// Canonical forms supported by this migration. Each analysis interns its own
// identities; a type from another analysis is never interchangeable.
internal enum SemanticTypeKind
{
    Scalar,
    Array,
    Nominal,
    Tuple,
    Union,
    Nullable,
    NativePointer,
}

// Identity-bearing canonical type. The analysis strongly owns its lifetime.
// Element and Declaration are weak dependencies with reverse memberships.
// Payloads never change while live; removal clears relationships during teardown.
internal sealed partial class SemanticType
{
    // Direct participant-handle buffers own storage, not individual memberships.
    internal partial bool IsParticipantHandleArray(MultiClassInstantiation relationship);

    internal SemanticAnalysis? Analysis;
    // Native pointers also use this slot, without owning foreign resources.
    internal SemanticType? Element;
    internal SemanticSymbol? Declaration;
    // Strong builtin vocabulary owner; scope.TypeOwner is the reciprocal link.
    internal SemanticScope? MemberScope;
    internal partial void AddMemberScope(SemanticScope scope);
    internal partial void RemoveMemberScope(SemanticScope scope);
    internal readonly SemanticTypeKind Kind;
    internal readonly ScalarKind ScalarTag;
    internal readonly int Hash;
    internal bool Destroyed;
    private readonly System.Collections.Generic.List<SemanticType> Arrays = new();
    // Nullable class wrappers depend on their nonnullable identity. They do not
    // own the class, and retiring the wrapper must leave that class alive.
    private readonly System.Collections.Generic.List<SemanticType> NullableUses = new();
    // Pointee retirement invalidates these types, not any foreign allocation.
    private readonly System.Collections.Generic.List<SemanticType> NativePointerUses = new();
    internal partial void AddNullable(SemanticType nullable);
    internal partial void RemoveNullable(SemanticType nullable);
    // Attach an unpublished pointer and its pointee backlink together.
    internal partial void AddNativePointer(SemanticType pointer);
    // Detach both ends during retirement without destroying the pointee.
    internal partial void RemoveNativePointer(SemanticType pointer);
    // Component links are strongly owned. Tuples retain ordered occurrences;
    // unions retain unique alternatives in internal tag order. Reverse uses
    // invalidate the container, not its shared component types.
    private readonly System.Collections.Generic.List<SemanticTypeComponent> Components = new();
    private readonly System.Collections.Generic.List<SemanticTypeComponent> ComponentUses = new();
    internal partial SemanticType(SemanticAnalysis analysis,
        System.Collections.Generic.IReadOnlyList<SemanticType> components,
        SemanticTypeKind kind = SemanticTypeKind.Tuple);
    internal static partial int TupleHash(System.Collections.Generic.IReadOnlyList<SemanticType> components);
    internal static partial int UnionHash(System.Collections.Generic.IReadOnlyList<SemanticType> components);
    internal partial bool MatchesComponents(System.Collections.Generic.IReadOnlyList<SemanticType> components);
    internal partial bool SameKey(SemanticType other);
    internal partial int ComponentCount();
    internal partial SemanticType ComponentAt(int index);
    internal partial void AddComponent(SemanticTypeComponent link, SemanticType component);
    internal partial void RemoveComponent(SemanticTypeComponent link);

    private readonly System.Collections.Generic.List<SemanticSymbol> Symbols = new();
    private readonly System.Collections.Generic.List<SemanticFact> Facts = new();
    private readonly System.Collections.Generic.List<IrNode> IrNodes = new();

    // Called by interning after lookup. Registration refuses duplicate keys and
    // cross-analysis components, and unwinds any completed links on failure.
    internal partial SemanticType(SemanticAnalysis analysis, SemanticTypeKind kind,
        ScalarKind scalar, SemanticType? element, SemanticSymbol? declaration);
    internal partial void Destroy();
    internal partial bool IsUnlinked();
    internal static partial int KeyHash(SemanticTypeKind kind, ScalarKind scalar,
        SemanticType? element, SemanticSymbol? declaration);
    // Compatibility queries derive from canonical structure, not a second stored
    // flat descriptor. Equality itself is ordinary object identity.
    internal partial ScalarKind Scalar { get; }
    internal partial int ArrayDepth { get; }
    internal partial SemanticSymbol? Class { get; }
    // Attach only during construction; detach only during retirement. Published
    // keys cannot be edited in place without invalidating the hash-table invariant.
    internal partial void AddArray(SemanticType array);
    internal partial void RemoveArray(SemanticType array);
    internal partial void ReserveSymbol(SemanticSymbol symbol);
    internal partial void AddSymbol(SemanticSymbol symbol);
    internal partial void RemoveSymbol(SemanticSymbol symbol);
    internal partial void AddFact(SemanticFact fact);
    internal partial void RemoveFact(SemanticFact fact);
    internal partial void ReserveIrNode(IrNode node);
    internal partial void AddIrNode(IrNode node);
    internal partial void RemoveIrNode(IrNode node);
}

// Pure type operations, shared by literal checking, operators, and calls. No
// source values are inspected when deciding conversions of already-typed values.
internal static partial class SemanticTypes
{
    // Identity equality observes handles of the same nominal class, optionally
    // nullable on either side. It grants neither dereference nor ownership.
    internal static partial bool CanCompareHandleIdentity(SemanticType left, SemanticType right);
    internal static partial SemanticType ArrayOf(SemanticType element);
    // Requires an array; removes exactly one layer, never flattens nested values.
    internal static partial SemanticType ElementOf(SemanticType array);
    internal static partial string Name(SemanticType type);
    // True when copying/retiring a value requires ownership operations: backing
    // storage, counted handles, or tuple/struct components containing either. Ordinary
    // object handles do not prolong lifetime. Requires a live canonical type.
    internal static partial bool HasOwnedContents(SemanticType type);
    // Observable inert default, distinct from cleanup-safe empty storage.
    // Scalars, nullable handles and empty arrays default. Tuples and value-field
    // structs require defaultable components; enum tag zero requires a defaultable
    // active payload. Anonymous unions and nonnullable class handles do not default.
    // Field initializer expressions are construction behavior and are never run here.
    // Requires live canonical types and resolved fields; no defaultability cache.
    internal static partial bool HasDefaultValue(SemanticType type);
    // True for direct or nested stored aliases. Arrays are traversed here so
    // escape checks cannot hide borrows behind descriptors; class handles stop
    // traversal. Requires a live type and resolved struct fields. No cached state.
    internal static partial bool HasContainedBorrows(SemanticType type);
    // Requires live, resolved inline field types. False means an inline cycle;
    // arrays and class handles bound storage and do not expand their targets.
    // This checks layout only, not borrow safety or runtime ownership balance.
    internal static partial bool HasFiniteLayout(SemanticType type);
    // Recognize only the live canonical declaration exported by the admitted
    // standard library, never a user type with the same name or field shape.
    internal static partial bool IsStatus(SemanticType type);
    // Returns the success type of canonical Result<T>, or null for other types.
    // Follows the specialization's real template and binding relationships.
    internal static partial SemanticType? ResultValueType(SemanticType type);
    /// <summary>
    /// Reports whether a resolved type can cross the native C boundary by value:
    /// a fixed-width integer or a nonempty struct containing only such values.
    /// Borrowed fields, owning values, and infinite inline layouts are rejected.
    /// This derives eligibility from canonical fields; it stores no ABI registry.
    /// </summary>
    internal static partial bool IsNativePlainData(SemanticType type);

    /// <summary>Accepts plain native data or a non-owning integer/opaque pointer.
    /// Does not admit pointer fields into the plain-data struct subset.</summary>
    internal static partial bool IsNativeSignatureValue(SemanticType type);

    internal static partial bool IsInteger(SemanticType type);
    internal static partial bool IsFloat(SemanticType type);
    internal static partial bool IsSigned(SemanticType type);
    internal static partial int IntegerWidth(SemanticType type);
    // Invalid for noninteger types. BigInteger also expresses the u64 maximum
    // without depending on host signed-integer overflow or floating conversion.
    internal static partial System.Numerics.BigInteger Minimum(SemanticType type);
    internal static partial System.Numerics.BigInteger Maximum(SemanticType type);
    internal static partial bool Represents(SemanticType type, System.Numerics.BigInteger value);
    // Identity, whole-range integer inclusion, and f32->f64 only. Literal
    // contextual typing is a separate operation, not an extra narrowing rule.
    internal static partial bool CanWiden(SemanticType from, SemanticType to);
    // Bounded implicit injection: select one exact or directly nullable-compatible
    // payload, without numeric widening or chains. Null means absent or ambiguous.
    // The returned variant remains owned by its existing enum member scope.
    internal static partial SemanticSymbol? WrappingVariant(SemanticType from, SemanticType to);
    // Exact canonical alternative lookup. Returns -1 for a non-union or absent
    // alternative; the index is internal layout identity, never source ordering.
    internal static partial int UnionAlternativeIndex(SemanticType alternative, SemanticType union);
    // Checks the current union storage subset through tuple/union components and
    // struct fields. Reports an offending field when available; forward fields
    // require the completed-type audit after resolution and specialization.
    // Does not replace finite-layout validation or contained-borrow classification.
    internal static partial bool SupportsUnionStorage(SemanticType alternative,
        out SemanticSymbol? unsupportedField);
    /// <summary>Selects the unique identity or direct-nullable injection target;
    /// returns -1 for absence or ambiguity. Does not select numeric conversions.</summary>
    internal static partial int UnionInjectionIndex(SemanticType source, SemanticType union);
    // True only for unions whose source alternatives all occur exactly in the
    // destination. This is expected-type conversion, not arithmetic widening.
    internal static partial bool CanWidenUnion(SemanticType from, SemanticType to);
    // Select one existing operand type. Never invent a wider third type or let
    // an assignment destination change the width of an already-typed operation.
    internal static partial SemanticType? ArithmeticType(SemanticType left, SemanticType right);
}

// One authoritative custom hash table per analysis. Buckets are the ownership
// collection, not a second cache. Rehashing preserves objects and all user links.
internal sealed partial class SemanticAnalysis
{
    private System.Collections.Generic.List<SemanticType>[] TypeBuckets =
        new System.Collections.Generic.List<SemanticType>[16];
    private int TypeCount;
    internal partial SemanticType ScalarType(ScalarKind kind);
    internal partial SemanticType ClassType(SemanticSymbol declaration);
    // Nominal value identity; does not confer object-handle lifetime semantics.
    internal partial SemanticType StructType(SemanticSymbol declaration);
    // Canonical identity for an incomplete native pointee, never a sized value.
    internal partial SemanticType OpaqueType(SemanticSymbol declaration);
    // Nominal tagged value identity; variants belong to the declaration’s member scope.
    internal partial SemanticType EnumType(SemanticSymbol declaration);
    internal partial SemanticType ArrayType(SemanticType element);
    // Class handles only in this increment. Repeated lookup preserves identity;
    // foreign, retired, already-nullable and non-class elements are refused.
    internal partial SemanticType NullableType(SemanticType element);
    // Canonical dependency only: source admission separately restricts pointees.
    internal partial SemanticType NativePointerType(SemanticType element);
    internal partial SemanticType TupleType(System.Collections.Generic.IReadOnlyList<SemanticType> components);
    // Flatten and deduplicate canonical alternatives; singleton requests return
    // the existing alternative. Order does not affect identity.
    internal partial SemanticType UnionType(System.Collections.Generic.IReadOnlyList<SemanticType> alternatives);
    // Enumerates the authoritative canonical collection without copying it.
    // Callers must not create or retire types while enumerating.
    internal partial System.Collections.Generic.IEnumerable<SemanticType> CanonicalTypes();
    internal partial SemanticType[] PredefinedTypes();
    private partial SemanticType InternType(SemanticTypeKind kind, ScalarKind scalar,
        SemanticType? element, SemanticSymbol? declaration);
    internal partial void AddType(SemanticType type);
    internal partial void RemoveType(SemanticType type);
    private partial void DestroyTypes();
}

internal sealed partial class SemanticSymbol
{
    // The unique nominal type depends on this declaration; deleting the type
    // does not delete the declaration. Declaration retirement invalidates it.
    internal SemanticType? NominalType;
    internal partial void AddNominalType(SemanticType type);
    internal partial void RemoveNominalType(SemanticType type);
}

// One component link in a structural key, not a separate type identity. The container
// strongly owns this link; the component is a non-owning dependency. Construction
// and removal update both memberships together before returning.
internal sealed partial class SemanticTypeComponent
{
    internal SemanticType? Container;
    internal SemanticType? Component;
    internal partial SemanticTypeComponent(SemanticType container, SemanticType component);
    internal partial void Destroy();
}
