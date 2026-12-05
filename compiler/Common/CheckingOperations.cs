using System;
using System.Collections.Generic;

namespace Lyric;

internal sealed partial class Compilation
{
    // Converge interprocedural lifetime summaries for already-checked bodies,
    // then diagnose finalizer, relationship-preparation, and stale-borrow errors.
    // Summary tables belong to this invocation. Semantic failures propagate to
    // Check, which owns analysis rollback and diagnostic publication.
    private partial void CheckLifetimeEffects(
        SemanticAnalysis analysis,
        Dictionary<SemanticSymbol, SyntaxNode> bodies);

    /// <summary>
    /// Returns the body syntax of a checked generator, including its separate implementation when present.
    /// </summary>
    private static partial SyntaxNode GeneratorBody(SemanticSymbol producer);

    /// <summary>
    /// Identifies array, struct, and tuple storage; this is not the predicate for recursively owned contents.
    /// </summary>
    private static partial bool AggregateStorage(SemanticType type);

    /// <summary>
    /// Reads the source spelling represented by a syntax node without copying semantic identity.
    /// </summary>
    private static partial string Text(SyntaxNode node);

    /// <summary>
    /// Raises the existing located semantic diagnostic; callers do not continue after rejection.
    /// </summary>
    private static partial void Fail(SyntaxNode node, string code, string message);

    /// <summary>
    /// Finds native indexed storage through groups and inline field projections, or returns null.
    /// </summary>
    private static partial SyntaxNode? NativeStorageIndex(SyntaxNode node);

    /// <summary>
    /// Builds and solves one callable's lifetime graph using canonical analysis objects.
    /// Summary tables belong to the caller's interprocedural fixed point; they are
    /// updated in place, never copied. Returns true when summary information grows.
    /// With diagnose=false, collect summaries for convergence. With diagnose=true,
    /// report invalid uses through Fail after convergence. The optional callback
    /// validates destruction/link effects during diagnostic checking.
    /// </summary>
    private static partial bool CheckBorrows(
        SemanticAnalysis analysis,
        SemanticSymbol function,
        SyntaxNode body,
        Dictionary<SemanticSymbol, HashSet<(SemanticSymbol Root, int Depth, int Component)>> effects,
        Dictionary<SemanticSymbol, HashSet<((SemanticSymbol Root, int Depth, int Component) Changed,
            (SemanticSymbol Root, int Depth, int Component) Used)>> obligations,
        Dictionary<SemanticSymbol, HashSet<SemanticSymbol>> classEffects,
        Dictionary<SemanticSymbol, Dictionary<(SemanticSymbol Parameter, int Component),
            (HashSet<(SemanticSymbol Root, int Depth, int Component)> Targets,
             HashSet<(SemanticSymbol Root, int Depth, int Component)> Causes,
             bool Expired)>> replacements,
        HashSet<SemanticSymbol> returningFunctions,
        Dictionary<SemanticSymbol, List<
            (HashSet<(SemanticSymbol Root, int Depth, int Component)> Targets,
             HashSet<(SemanticSymbol Root, int Depth, int Component)> Causes,
             bool Expired, List<HashSet<int>> Referents, bool Repeated)>> initializerResults,
        bool diagnose,
        Func<SemanticSymbol, bool>? destructionWritesLinks = null);
}
