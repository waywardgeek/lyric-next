using System;
using System.Collections.Generic;
using System.Linq;

namespace Lyric;

// Interprocedural lifetime analysis: converge summaries before diagnosing uses.
// Per-function graph construction and solving remain in LifetimeChecking.cs.
internal sealed partial class Compilation
{
    private partial void CheckLifetimeEffects(
        SemanticAnalysis analysis,
        Dictionary<SemanticSymbol, SyntaxNode> bodies)
    {
        Dictionary<SemanticSymbol, HashSet<(SemanticSymbol Root, int Depth, int Component)>> effects = new();
        Dictionary<SemanticSymbol, HashSet<((SemanticSymbol Root, int Depth, int Component) Changed,
            (SemanticSymbol Root, int Depth, int Component) Used)>> obligations = new();
        foreach (SemanticSymbol function in bodies.Keys)
        {
            effects.Add(function, new());
            obligations.Add(function, new());
        }
        Dictionary<SemanticSymbol, HashSet<SemanticSymbol>> classEffects = new();
        foreach (SemanticSymbol function in bodies.Keys)
        {
            classEffects.Add(function, new());
        }
        // Exit summaries describe externally writable contained-reference slots.
        // Targets alone are insufficient: copying an invalid or expired alias
        // into a caller's holder must preserve that history.
        Dictionary<SemanticSymbol, Dictionary<(SemanticSymbol Parameter, int Component),
            (HashSet<(SemanticSymbol Root, int Depth, int Component)> Targets,
             HashSet<(SemanticSymbol Root, int Depth, int Component)> Causes,
             bool Expired)>> replacements = new();
        foreach (SemanticSymbol function in bodies.Keys)
        {
            replacements.Add(function, new());
        }
        // Bottom means no returning path has been established, not an
        // identity replacement. Otherwise an early forward/recursive call
        // would permanently export an obsolete unchanged target.
        HashSet<SemanticSymbol> returningFunctions = new();
        // Initializer result graphs use ordered result positions, never the
        // handles of a particular flow-graph build. Edges retain overlapping
        // reachable storage; facts grow monotonically with the fixed point.
        Dictionary<SemanticSymbol, List<
            (HashSet<(SemanticSymbol Root, int Depth, int Component)> Targets,
             HashSet<(SemanticSymbol Root, int Depth, int Component)> Causes,
             bool Expired, List<HashSet<int>> Referents, bool Repeated)>> initializerResults = new();
        // Summaries only gain facts. A complete unchanged sweep therefore
        // establishes the same fixed point in either traversal direction.
        // Alternate directions so a long call chain does not propagate only
        // one edge per sweep while repeatedly checking unrelated library bodies.
        // This is an ordering improvement, not a dependency scheduler: every
        // sweep still visits every function, and arbitrary graphs may need more
        // rounds. The list holds temporary traversal references, not new facts.
        // Final diagnostic validation below retains the original body order.
        var sweepFunctions = new List<SemanticSymbol>(bodies.Keys);
        bool changed;
        do
        {
            changed = false;
            foreach (SemanticSymbol function in sweepFunctions)
            {
                changed |= CheckBorrows(analysis, function, bodies[function], effects, obligations, classEffects, replacements, returningFunctions, initializerResults, false);
            }
            sweepFunctions.Reverse();
        }
        while (changed);
        // Preparation may validate and reserve storage, but may not publish
        // relationship changes. These temporary summaries follow resolved
        // symbol identities, including forward/recursive helper calls.
        HashSet<SemanticSymbol> managedWriters = new();
        bool ManagedDestination(SyntaxNode node)
        {
            if (node.Fact?.Symbol?.IsManagedLink() == true)
            {
                return true;
            }
            if (node.Kind is SyntaxKind.Group or SyntaxKind.Member or SyntaxKind.Index)
            {
                return node.ChildCount() != 0 && ManagedDestination(node.ChildAt(0));
            }
            return false;
        }
        bool DestructionWritesLinks(SemanticSymbol owner)
        {
            Stack<SemanticSymbol> pending = new();
            HashSet<SemanticSymbol> visited = new();
            pending.Push(owner);
            while (pending.Count != 0)
            {
                SemanticSymbol current = pending.Pop();
                if (!visited.Add(current))
                {
                    continue;
                }
                foreach (SemanticSymbol method in current.MemberScope!.Methods())
                {
                    if ((method.IsFinalHook() || method.IsDestructorFragment())
                        && managedWriters.Contains(method))
                    {
                        return true;
                    }
                }
                // The existing class-effect closure already includes releases
                // and generated teardown; do not reconstruct object identities.
                foreach (SemanticSymbol method in current.MemberScope.Methods())
                {
                    if ((method.IsFinalHook() || method.IsDestructorFragment())
                        && classEffects.TryGetValue(method, out var affected))
                    {
                        foreach (SemanticSymbol other in affected)
                        {
                            pending.Push(other);
                        }
                    }
                }
            }
            return false;
        }
        bool WritesManagedLinks(SyntaxNode root)
        {
            Stack<SyntaxNode> pending = new();
            pending.Push(root);
            while (pending.Count != 0)
            {
                SyntaxNode node = pending.Pop();
                if (node.Kind == SyntaxKind.TypeOf)
                {
                    continue;
                }
                if (node.Kind == SyntaxKind.MatchType)
                {
                    pending.Push(node.ChildAt(node.Fact!.SelectedArmIndex).ChildAt(1));
                    continue;
                }
                if (node.Expansion is GeneratorExpansion expanded)
                {
                    pending.Push(GeneratorBody(expanded.Declaration!));
                }
                if ((node.Kind == SyntaxKind.Assignment
                        || (node.Kind == SyntaxKind.Unary && Text(node) is "ref" or "const"))
                    && ManagedDestination(node.ChildAt(0)))
                {
                    return true;
                }
                if ((node.Kind is SyntaxKind.Call or SyntaxKind.Symbol)
                    && node.Fact is SemanticFact call)
                {
                    if (call.ArrayOperation != ArrayOperation.None
                        && ManagedDestination(node.ChildAt(0).ChildAt(0)))
                    {
                        return true;
                    }
                    if (call.ClassOperation == ClassOperation.Destroy
                        && DestructionWritesLinks(call.Symbol!))
                    {
                        return true;
                    }
                    if (call.Symbol is SemanticSymbol target && managedWriters.Contains(target))
                    {
                        return true;
                    }
                }
                for (int index = node.ChildCount() - 1; index >= 0; index -= 1)
                {
                    pending.Push(node.ChildAt(index));
                }
            }
            return false;
        }
        do
        {
            changed = false;
            foreach (SemanticSymbol function in bodies.Keys)
            {
                if (managedWriters.Contains(function))
                {
                    continue;
                }
                bool writes = WritesManagedLinks(bodies[function]);
                foreach (SemanticSymbol owner in classEffects[function])
                {
                    writes |= DestructionWritesLinks(owner);
                }
                if (writes)
                {
                    changed |= managedWriters.Add(function);
                }
            }
        }
        while (changed);
        foreach (SyntaxNode body in bodies.Values)
        {
            if (body.ChildCount() != 0 && body.ChildAt(0).Kind == SyntaxKind.Prepare
                && WritesManagedLinks(body.ChildAt(0)))
            {
                Fail(body.ChildAt(0), "LYC308", "Preparation may not mutate managed relationship links, directly or through helpers.");
            }
        }
        // Check the full fixed point before ordinary stale-use diagnostics:
        // the final contract forbids same-class destruction even without a
        // later source read, and includes effects of other generated hooks.
        foreach (SemanticSymbol function in bodies.Keys)
        {
            if (function.IsFinalHook() && classEffects[function].Contains(function.Scope!.Class!))
            {
                Fail(function.Declaration!, "LYC334", "A final hook may not transitively destroy its own class.");
            }
        }
        foreach (SemanticSymbol function in bodies.Keys)
        {
            CheckBorrows(analysis, function, bodies[function], effects, obligations, classEffects, replacements, returningFunctions, initializerResults, true, DestructionWritesLinks);
        }
    }
}
