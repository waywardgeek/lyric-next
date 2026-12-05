using System;

namespace Lyric;

// Shared semantic facts used by declaration checking and lifetime analysis.
internal sealed partial class Compilation
{
    private static partial SyntaxNode GeneratorBody(SemanticSymbol producer)
    {
        SyntaxNode declaration = producer.BodySyntax()!;
        for (int index = 0; index < declaration.ChildCount(); index += 1)
        {
            if (declaration.ChildAt(index).Kind == SyntaxKind.Block)
            {
                return declaration.ChildAt(index);
            }
        }
        Fail(declaration, "LYC306", "A generator requires a body.");
        throw new InvalidOperationException("Unreachable.");
    }

    private static partial bool AggregateStorage(SemanticType type)
    {
        return type.ArrayDepth != 0 || type.Kind == SemanticTypeKind.Tuple
            || type.Declaration?.Kind == SymbolKind.Struct;
    }

    private static partial string Text(SyntaxNode node)
    {
        return node.Source!.SourceText(node.TextOffset, node.TextLength);
    }

    private static partial void Fail(SyntaxNode node, string code, string message)
    {
        throw new SemanticFailure(node.Source!.SemanticDiagnostic(node, code, message));
    }

    private static partial SyntaxNode? NativeStorageIndex(SyntaxNode node)
    {
        while (node.Kind == SyntaxKind.Group
            || (node.Kind == SyntaxKind.Member
                && node.ChildAt(0).Fact?.Type.Declaration?.Kind == SymbolKind.Struct))
        {
            node = node.ChildAt(0);
        }
        return node.Kind == SyntaxKind.Index
            && node.ChildAt(0).Fact?.Type.Kind == SemanticTypeKind.NativePointer
            ? node : null;
    }
}
