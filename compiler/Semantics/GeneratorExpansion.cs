using System;
using System.Collections.Generic;

namespace Lyric;

internal sealed partial class GeneratorExpansion
{
    internal partial GeneratorExpansion(SyntaxNode site, SemanticSymbol producer)
    {
        SemanticAnalysis? analysis = producer.Scope?.Analysis;
        SyntaxNode? originalRoot = producer.Declaration;
        if (site.Destroyed || site.Kind != SyntaxKind.For || site.Expansion is not null
            || producer.Destroyed || producer.Kind != SymbolKind.Function
            || analysis is null || analysis.Destroyed || originalRoot is null
            || originalRoot.Destroyed || site.Source?.Parent != analysis.Compilation)
        {
            throw new InvalidOperationException("Invalid generator expansion parents.");
        }
        analysis.AddGeneratorExpansion(this);
        try
        {
            site.AddGeneratorExpansion(this);
            producer.AddGeneratorExpansion(this);
            SyntaxNode root = new(originalRoot.Source!, originalRoot.Kind,
                originalRoot.TextOffset, originalRoot.TextLength, expansion: this);
            Stack<(SyntaxNode Original, SyntaxNode Copy, int Next)> pending = new();
            pending.Push((originalRoot, root, 0));
            while (pending.Count != 0)
            {
                var frame = pending.Pop();
                if (frame.Next == frame.Original.ChildCount())
                {
                    continue;
                }
                SyntaxNode original = frame.Original.ChildAt(frame.Next);
                pending.Push((frame.Original, frame.Copy, frame.Next + 1));
                SyntaxNode copy = new(original.Source!, original.Kind,
                    original.TextOffset, original.TextLength, expansion: this);
                frame.Copy.AddChild(copy);
                pending.Push((original, copy, 0));
            }
        }
        catch
        {
            Destroy();
            throw;
        }
    }

    internal partial SyntaxNode Root() => Nodes[0];

    internal partial void AddSyntaxNode(SyntaxNode node, SourceFile source)
    {
        // This is construction admission, not ownership transfer. An existing
        // source member may be original parsed syntax and must never be adopted.
        if (Destroyed || Analysis is null || Analysis.Destroyed || Declaration is not null
            || source.Destroyed || source.Parent != Analysis.Compilation
            || node.Destroyed || node.Source is not null
            || node.ExpansionOwner is not null || node.Specialization is not null
            || node.MultiClass is not null
            || node.Parent is not null || node.ChildCount() != 0
            || node.Fact is not null || node.DeclaredSymbol is not null
            || node.ImplementedSymbol is not null)
        {
            throw new InvalidOperationException("Cannot attach derived syntax.");
        }
        Nodes.Add(node);
        node.ExpansionOwner = this;
    }

    internal partial void RemoveSyntaxNode(SyntaxNode node)
    {
        if (!node.Destroyed || node.ExpansionOwner != this || !Nodes.Remove(node))
        {
            throw new InvalidOperationException("Different derived syntax owner.");
        }
        node.ExpansionOwner = null;
    }

    internal partial void AddScope(SemanticScope scope)
    {
        if (Destroyed || Analysis is null || Analysis.Destroyed
            || scope.Destroyed || scope.Analysis != Analysis
            || scope.ExpansionOwner is not null || scope.Specialization is not null
            || scope.MultiClass is not null)
        {
            throw new InvalidOperationException("Cannot attach expansion scope.");
        }
        Scopes.Add(scope);
        scope.ExpansionOwner = this;
    }

    internal partial void RemoveScope(SemanticScope scope)
    {
        if (!scope.Destroyed || scope.ExpansionOwner != this || !Scopes.Remove(scope))
        {
            throw new InvalidOperationException("Different expansion scope owner.");
        }
        scope.ExpansionOwner = null;
    }

    internal partial void AddDeclaration(SemanticSymbol declaration)
    {
        if (Destroyed || Analysis is null || Analysis.Destroyed
            || Declaration is not null || declaration.Destroyed
            || declaration.Kind != Producer?.Kind || declaration.ExpansionOwner is not null
            || declaration.Specialization is not null || declaration.MultiClass is not null
            || declaration.Name != Producer?.Name
            || (declaration.Scope is not null && declaration.Scope != Producer.Scope)
            || (declaration.Declaration is not null && declaration.Declaration != Root()))
        {
            throw new InvalidOperationException("Cannot attach expansion declaration.");
        }
        Declaration = declaration;
        declaration.ExpansionOwner = this;
    }

    internal partial void RemoveDeclaration(SemanticSymbol declaration)
    {
        if (Declaration != declaration || declaration.ExpansionOwner != this || !declaration.Destroyed)
        {
            throw new InvalidOperationException("Different expansion declaration owner.");
        }
        Declaration = null;
        declaration.ExpansionOwner = null;
    }

    internal partial void Destroy()
    {
        if (Destroyed)
        {
            return;
        }
        Analysis?.ClearIr();
        Destroyed = true;
        Declaration?.Destroy();
        while (Scopes.Count != 0)
        {
            Scopes[Scopes.Count - 1].Destroy();
        }
        while (Nodes.Count != 0)
        {
            Nodes[Nodes.Count - 1].Destroy();
        }
        Producer?.RemoveGeneratorExpansion(this);
        Site?.RemoveGeneratorExpansion(this);
        Analysis?.RemoveGeneratorExpansion(this);
    }
}

internal sealed partial class SemanticAnalysis
{
    internal partial void AddGeneratorExpansion(GeneratorExpansion expansion)
    {
        if (Destroyed || expansion.Destroyed || expansion.Analysis is not null)
        {
            throw new InvalidOperationException("Cannot attach generator expansion.");
        }
        GeneratorExpansions.Add(expansion);
        expansion.Analysis = this;
    }

    internal partial void RemoveGeneratorExpansion(GeneratorExpansion expansion)
    {
        if (!expansion.Destroyed || expansion.Analysis != this || !GeneratorExpansions.Contains(expansion))
        {
            throw new InvalidOperationException("Different generator expansion parent.");
        }
        GeneratorExpansions.Remove(expansion);
        expansion.Analysis = null;
    }
}

internal sealed partial class SemanticSymbol
{
    internal partial void AddGeneratorExpansion(GeneratorExpansion expansion)
    {
        if (Destroyed || expansion.Destroyed || Scope?.Analysis != expansion.Analysis || Kind != SymbolKind.Function || expansion.Producer is not null)
        {
            throw new InvalidOperationException("Cannot attach generator expansion.");
        }
        GeneratorExpansions.Add(expansion);
        expansion.Producer = this;
    }

    internal partial void RemoveGeneratorExpansion(GeneratorExpansion expansion)
    {
        if (!expansion.Destroyed || expansion.Producer != this || !GeneratorExpansions.Contains(expansion))
        {
            throw new InvalidOperationException("Different generator expansion parent.");
        }
        GeneratorExpansions.Remove(expansion);
        expansion.Producer = null;
    }
}

internal sealed partial class SyntaxNode
{
    internal partial void AddGeneratorExpansion(GeneratorExpansion expansion)
    {
        if (Destroyed || Kind != SyntaxKind.For || Expansion is not null
            || expansion.Destroyed || expansion.Site is not null
            || Source?.Parent != expansion.Analysis?.Compilation)
        {
            throw new InvalidOperationException("Cannot attach generator consumption.");
        }
        Expansion = expansion;
        expansion.Site = this;
    }

    internal partial void RemoveGeneratorExpansion(GeneratorExpansion expansion)
    {
        if (!expansion.Destroyed || Expansion != expansion || expansion.Site != this)
        {
            throw new InvalidOperationException("Different generator consumption parent.");
        }
        Expansion = null;
        expansion.Site = null;
    }
}
