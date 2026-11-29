using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;

namespace Lyric;

// Tuple keys are ordered identities, not names or recursively compared shapes.
internal sealed partial class SemanticAnalysis
{
    internal partial SemanticType TupleType(IReadOnlyList<SemanticType> components)
    {
        if (Destroyed || Compilation is null || components.Count == 0)
        {
            throw new InvalidOperationException("A tuple requires a live analysis and at least one component.");
        }
        foreach (SemanticType component in components)
        {
            if (component.Destroyed || component.Analysis != this)
            {
                throw new InvalidOperationException("Tuple component belongs to a different or retired analysis.");
            }
        }
        int hash = SemanticType.TupleHash(components);
        int bucket = (int)((uint)hash % (uint)TypeBuckets.Length);
        List<SemanticType>? entries = TypeBuckets[bucket];
        if (entries is not null)
        {
            foreach (SemanticType candidate in entries)
            {
                if (candidate.Kind == SemanticTypeKind.Tuple && candidate.MatchesComponents(components))
                {
                    return candidate;
                }
            }
        }
        return new SemanticType(this, components);
    }
}

internal sealed partial class SemanticType
{
    internal static partial int TupleHash(IReadOnlyList<SemanticType> components)
    {
        HashCode hash = new();
        hash.Add(SemanticTypeKind.Tuple);
        hash.Add(components.Count);
        foreach (SemanticType component in components)
        {
            hash.Add(RuntimeHelpers.GetHashCode(component));
        }
        return hash.ToHashCode();
    }

    internal partial bool MatchesComponents(IReadOnlyList<SemanticType> components)
    {
        if (Components.Count != components.Count)
        {
            return false;
        }
        for (int index = 0; index < Components.Count; index += 1)
        {
            SemanticType component = Components[index].Component!;
            if (Kind == SemanticTypeKind.Union)
            {
                bool found = false;
                foreach (SemanticType requested in components)
                {
                    if (requested == component)
                    {
                        found = true;
                        break;
                    }
                }
                if (!found)
                {
                    return false;
                }
            }
            else if (component != components[index])
            {
                return false;
            }
        }
        return true;
    }

    internal partial bool SameKey(SemanticType other)
    {
        if (Kind != other.Kind || ScalarTag != other.ScalarTag
            || Element != other.Element || Declaration != other.Declaration
            || Components.Count != other.Components.Count)
        {
            return false;
        }
        for (int index = 0; index < Components.Count; index += 1)
        {
            SemanticType component = Components[index].Component!;
            if (Kind == SemanticTypeKind.Union)
            {
                bool found = false;
                foreach (SemanticTypeComponent candidate in other.Components)
                {
                    if (candidate.Component == component)
                    {
                        found = true;
                        break;
                    }
                }
                if (!found)
                {
                    return false;
                }
            }
            else if (component != other.Components[index].Component)
            {
                return false;
            }
        }
        return true;
    }

    internal partial SemanticType(SemanticAnalysis analysis, IReadOnlyList<SemanticType> components,
        SemanticTypeKind kind)
    {
        if (analysis.Destroyed || analysis.Compilation is null || components.Count == 0
            || kind is not (SemanticTypeKind.Tuple or SemanticTypeKind.Union)
            || (kind == SemanticTypeKind.Union && components.Count < 2))
        {
            throw new InvalidOperationException("Invalid structural type owner or component key.");
        }
        // Validate the complete request before establishing any relationships.
        foreach (SemanticType component in components)
        {
            if (component.Destroyed || component.Analysis != analysis)
            {
                throw new InvalidOperationException("Invalid structural type component.");
            }
        }
        if (kind == SemanticTypeKind.Union)
        {
            HashSet<SemanticType> unique = new();
            foreach (SemanticType component in components)
            {
                if (component.Kind == SemanticTypeKind.Union || !unique.Add(component))
                {
                    throw new InvalidOperationException("A union key must be flattened and distinct.");
                }
            }
        }
        Kind = kind;
        ScalarTag = ScalarKind.Unit;
        Hash = kind == SemanticTypeKind.Tuple ? TupleHash(components) : UnionHash(components);
        try
        {
            foreach (SemanticType component in components)
            {
                _ = new SemanticTypeComponent(this, component);
            }
            analysis.AddType(this);
        }
        catch
        {
            Destroyed = true;
            while (Components.Count != 0)
            {
                Components[Components.Count - 1].Destroy();
            }
            throw;
        }
    }

    internal partial int ComponentCount()
    {
        return Components.Count;
    }

    internal partial SemanticType ComponentAt(int index)
    {
        return Components[index].Component!;
    }

    internal partial void AddComponent(SemanticTypeComponent link, SemanticType component)
    {
        if (Destroyed || Kind is not (SemanticTypeKind.Tuple or SemanticTypeKind.Union) || Analysis is not null
            || link.Container is not null || link.Component is not null
            || component.Destroyed || component.Analysis is null || component.Analysis.Destroyed
            || (Components.Count != 0
                && Components[0].Component!.Analysis != component.Analysis))
        {
            throw new InvalidOperationException("Cannot change a published structural key or attach an invalid component.");
        }
        Components.EnsureCapacity(Components.Count + 1);
        component.ComponentUses.EnsureCapacity(component.ComponentUses.Count + 1);
        Components.Add(link);
        component.ComponentUses.Add(link);
        link.Container = this;
        link.Component = component;
    }

    internal partial void RemoveComponent(SemanticTypeComponent link)
    {
        SemanticType? component = link.Component;
        if (!Destroyed || link.Container != this || component is null
            || !Components.Contains(link) || !component.ComponentUses.Contains(link))
        {
            throw new InvalidOperationException("Cannot remove a live structural key component or an unrelated link.");
        }
        Components.Remove(link);
        component.ComponentUses.Remove(link);
        link.Container = null;
        link.Component = null;
    }
}

internal sealed partial class SemanticTypeComponent
{
    internal partial SemanticTypeComponent(SemanticType container, SemanticType component)
    {
        container.AddComponent(this, component);
    }

    internal partial void Destroy()
    {
        // The container owns the link. Detaching it never deletes the shared
        // component; component retirement asks dependent containers to retire.
        Container?.RemoveComponent(this);
    }
}
