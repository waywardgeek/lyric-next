using System.Collections.Generic;

namespace Lyric;

// One consumption site owns a fresh semantic producer instance, never a runtime
// iterator object. Analysis co-owns its lifetime. The original producer records
// dependent uses: retiring it invalidates expansions, not the converse.
internal sealed partial class GeneratorExpansion
{
    internal SemanticAnalysis? Analysis;
    internal SyntaxNode? Site;
    internal SemanticSymbol? Producer;
    internal SemanticSymbol? Declaration;
    internal bool Destroyed;
    private readonly List<SyntaxNode> Nodes = new();
    private readonly List<SemanticScope> Scopes = new();

    // Validates live same-compilation endpoints before attaching. Clones syntax
    // anchors only; checking creates fresh symbols later. Failure retires every
    // membership created so far without destroying either original endpoint.
    internal partial GeneratorExpansion(SyntaxNode site, SemanticSymbol producer);
    internal partial SyntaxNode Root();
    internal partial void AddSyntaxNode(SyntaxNode node, SourceFile source);
    internal partial void RemoveSyntaxNode(SyntaxNode node);
    internal partial void AddScope(SemanticScope scope);
    internal partial void RemoveScope(SemanticScope scope);
    internal partial void AddDeclaration(SemanticSymbol declaration);
    internal partial void RemoveDeclaration(SemanticSymbol declaration);
    // Invalidates IR before retiring declaration/scopes/syntax and detaching all
    // parents. The retired guard precedes recursive teardown.
    internal partial void Destroy();
}

internal sealed partial class SemanticAnalysis
{
    private readonly List<GeneratorExpansion> GeneratorExpansions = new();
    internal partial void AddGeneratorExpansion(GeneratorExpansion expansion);
    internal partial void RemoveGeneratorExpansion(GeneratorExpansion expansion);
}

internal sealed partial class SemanticSymbol
{
    // Only the fresh hidden declaration has an ExpansionOwner. The original
    // producer keeps dependent uses, which do not own that producer.
    internal GeneratorExpansion? ExpansionOwner;
    private readonly List<GeneratorExpansion> GeneratorExpansions = new();
    internal partial void AddGeneratorExpansion(GeneratorExpansion expansion);
    internal partial void RemoveGeneratorExpansion(GeneratorExpansion expansion);
}

internal sealed partial class SyntaxNode
{
    // A For site owns Expansion; cloned syntax belongs to ExpansionOwner. These
    // are distinct roles, including when a cloned body contains a nested For.
    internal GeneratorExpansion? Expansion;
    internal GeneratorExpansion? ExpansionOwner;
    internal partial void AddGeneratorExpansion(GeneratorExpansion expansion);
    internal partial void RemoveGeneratorExpansion(GeneratorExpansion expansion);
}

internal sealed partial class SemanticScope
{
    // Analysis and expansion co-own checked scopes; lexical parents are weak.
    internal GeneratorExpansion? ExpansionOwner;
}
