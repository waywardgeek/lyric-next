using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;

namespace Lyric;

// Anonymous unions use set-like keys. The retained component order is an internal
// tag layout, not part of source type identity. No synthetic enum symbols exist.
internal sealed partial class SemanticAnalysis
{
    internal partial SemanticType UnionType(IReadOnlyList<SemanticType> alternatives)
    {
        if (Destroyed || Compilation is null || alternatives.Count == 0)
        {
            throw new InvalidOperationException("A union requires a live analysis and alternatives.");
        }
        List<SemanticType> normalized = new();
        HashSet<SemanticType> seen = new();
        Stack<SemanticType> pending = new();
        for (int index = alternatives.Count - 1; index >= 0; index -= 1)
        {
            pending.Push(alternatives[index]);
        }
        while (pending.Count != 0)
        {
            SemanticType alternative = pending.Pop();
            if (alternative.Destroyed || alternative.Analysis != this)
            {
                throw new InvalidOperationException("Union alternative belongs to another or retired analysis.");
            }
            if (alternative.Kind == SemanticTypeKind.Union)
            {
                for (int index = alternative.ComponentCount() - 1; index >= 0; index -= 1)
                {
                    pending.Push(alternative.ComponentAt(index));
                }
            }
            else if (seen.Add(alternative))
            {
                normalized.Add(alternative);
            }
        }
        if (normalized.Count == 1)
        {
            return normalized[0];
        }
        int hash = SemanticType.UnionHash(normalized);
        int bucket = (int)((uint)hash % (uint)TypeBuckets.Length);
        List<SemanticType>? entries = TypeBuckets[bucket];
        if (entries is not null)
        {
            foreach (SemanticType candidate in entries)
            {
                if (candidate.Kind == SemanticTypeKind.Union
                    && candidate.MatchesComponents(normalized))
                {
                    return candidate;
                }
            }
        }
        return new SemanticType(this, normalized, SemanticTypeKind.Union);
    }
}

internal sealed partial class SemanticType
{
    internal static partial int UnionHash(IReadOnlyList<SemanticType> components)
    {
        // Addition is commutative. Collisions are harmless: bucket lookup also
        // compares exact canonical membership and cardinality before reuse.
        int identities = 0;
        foreach (SemanticType component in components)
        {
            identities = unchecked(identities + RuntimeHelpers.GetHashCode(component));
        }
        return HashCode.Combine(SemanticTypeKind.Union, components.Count, identities);
    }
}

internal static partial class SemanticTypes
{
    internal static partial bool SupportsUnionStorage(SemanticType alternative,
        out SemanticSymbol? unsupportedField)
    {
        // Tuple and struct storage is inline. Preserve the field responsible for
        // a forbidden leaf so the completed-model audit can locate its diagnostic.
        // Forward structs may still be incomplete at a type read; the checker
        // repeats this query for all canonical unions before lifetime analysis.
        // Enums retain their separate completed-declaration payload validation.
        unsupportedField = null;
        Stack<(SemanticType Type, SemanticSymbol? Field)> pending = new();
        HashSet<SemanticType> visited = new();
        pending.Push((alternative, null));
        while (pending.Count != 0)
        {
            (SemanticType current, SemanticSymbol? sourceField) = pending.Pop();
            if (!visited.Add(current))
            {
                continue;
            }
            if (current.Kind is SemanticTypeKind.Tuple or SemanticTypeKind.Union)
            {
                for (int index = 0; index < current.ComponentCount(); index += 1)
                {
                    pending.Push((current.ComponentAt(index), sourceField));
                }
                continue;
            }
            if (current.Kind == SemanticTypeKind.Nominal
                && current.Declaration?.Kind == SymbolKind.Struct)
            {
                foreach (SemanticSymbol field in current.Declaration.MemberScope!.Fields())
                {
                    if (field.IsReference)
                    {
                        unsupportedField = field;
                        return false;
                    }
                    if (field.Type is not null)
                    {
                        pending.Push((field.Type, field));
                    }
                }
                continue;
            }
            bool supported = current.Kind == SemanticTypeKind.Scalar
                || current.Kind == SemanticTypeKind.Nominal
                    && current.Declaration?.Kind == SymbolKind.Enum
                || (current.Kind is SemanticTypeKind.Nominal or SemanticTypeKind.Nullable)
                    && current.Class?.IsCountedClass() == true
                || current.ArrayDepth == 1
                    && current.Element?.Kind == SemanticTypeKind.Scalar;
            if (!supported)
            {
                unsupportedField = sourceField;
                return false;
            }
        }
        return true;
    }

    internal static partial bool CanWidenUnion(SemanticType from, SemanticType to)
    {
        if (from.Kind != SemanticTypeKind.Union || to.Kind != SemanticTypeKind.Union)
        {
            return false;
        }
        for (int index = 0; index < from.ComponentCount(); index++)
        {
            if (UnionAlternativeIndex(from.ComponentAt(index), to) < 0)
            {
                return false;
            }
        }
        return true;
    }

    internal static partial int UnionInjectionIndex(SemanticType source, SemanticType union)
    {
        if (union.Kind != SemanticTypeKind.Union)
        {
            return -1;
        }
        int selected = -1;
        for (int i = 0; i < union.ComponentCount(); i++)
        {
            SemanticType candidate = union.ComponentAt(i);
            bool compatible = candidate == source
                || (candidate.Kind == SemanticTypeKind.Nullable && candidate.Element == source);
            if (!compatible)
            {
                continue;
            }
            // Exact matches have no priority: every permitted alternative
            // participates in ambiguity, just as in nominal enum wrapping.
            if (selected >= 0)
            {
                return -1;
            }
            selected = i;
        }
        return selected;
    }

    internal static partial int UnionAlternativeIndex(SemanticType alternative, SemanticType union)
    {
        if (union.Kind != SemanticTypeKind.Union)
        {
            return -1;
        }
        for (int index = 0; index < union.ComponentCount(); index += 1)
        {
            if (union.ComponentAt(index) == alternative)
            {
                return index;
            }
        }
        return -1;
    }
}
