using System;

namespace Lyric;

internal static partial class SemanticTypes
{
    internal static partial SemanticSymbol? WrappingVariant(SemanticType from, SemanticType to)
    {
        if (from.Destroyed || to.Destroyed || from == to
            || to.Kind != SemanticTypeKind.Nominal || to.Declaration?.Kind != SymbolKind.Enum)
        {
            return null;
        }
        SemanticSymbol? selected = null;
        foreach (SemanticSymbol variant in to.Declaration.Variants())
        {
            SemanticSymbol? payload = null;
            int count = 0;
            foreach (SemanticSymbol field in variant.MemberScope!.Fields())
            {
                payload = field;
                count += 1;
            }
            if (count != 1)
            {
                continue;
            }
            SemanticType payloadType = payload!.Type!;
            bool compatible = payloadType == from
                || (payloadType.Kind == SemanticTypeKind.Nullable && payloadType.Element == from);
            if (!compatible)
            {
                continue;
            }
            if (selected is not null)
            {
                return null;
            }
            selected = variant;
        }
        return selected;
    }
}

// Enum alternatives are owned by the enum's member scope. Their ordinal is a
// representation detail derived from that declaration, not a second identity.
internal sealed partial class SemanticSymbol
{
    internal partial System.Collections.Generic.IEnumerable<SemanticSymbol> Variants()
    {
        if (Destroyed || Kind != SymbolKind.Enum || Declaration is null)
        {
            throw new InvalidOperationException("A live enum declaration is required.");
        }
        for (int index = 0; index < Declaration.ChildCount(); index += 1)
        {
            SyntaxNode child = Declaration.ChildAt(index);
            if (child.Kind == SyntaxKind.Variant)
            {
                yield return child.DeclaredSymbol
                    ?? throw new InvalidOperationException("Enum variant is not registered.");
            }
        }
    }

    internal partial int VariantOrdinal()
    {
        SemanticSymbol? owner = Scope?.MemberOwner;
        if (Destroyed || Kind != SymbolKind.Variant || owner?.Kind != SymbolKind.Enum
            || owner.Destroyed || owner.Declaration is null)
        {
            throw new InvalidOperationException("Variant has no live enum owner.");
        }
        int ordinal = 0;
        for (int i = 0; i < owner.Declaration.ChildCount(); i += 1)
        {
            SyntaxNode child = owner.Declaration.ChildAt(i);
            if (child.Kind != SyntaxKind.Variant)
            {
                continue;
            }
            if (ReferenceEquals(child.DeclaredSymbol, this))
            {
                return ordinal;
            }
            ordinal += 1;
        }
        throw new InvalidOperationException("Variant is absent from its enum declaration.");
    }
}
