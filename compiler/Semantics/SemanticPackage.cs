using System;

namespace Lyric;

internal sealed partial class SemanticAnalysis
{
    internal partial SemanticPackage? FindPackage(string name)
    {
        foreach (SemanticPackage package in Packages)
        {
            if (package.Name == name)
            {
                return package;
            }
        }
        return null;
    }

    internal partial bool HasPackageQualifier(string qualifier)
    {
        foreach (SemanticPackage package in Packages)
        {
            if (package.Name == qualifier ||
                package.Name.StartsWith(qualifier + ".", StringComparison.Ordinal))
            {
                return true;
            }
        }
        return false;
    }

    internal partial void AddPackage(SemanticPackage package)
    {
        if (Destroyed || package.Analysis != null)
        {
            throw new InvalidOperationException("Package requires a live, unattached analysis membership.");
        }
        foreach (SemanticPackage existing in Packages)
        {
            if (existing.Name == package.Name)
            {
                throw new InvalidOperationException("Package name already belongs to this analysis.");
            }
        }
        Packages.Add(package);
        package.Analysis = this;
    }

    internal partial void RemovePackage(SemanticPackage package)
    {
        if (package.Analysis != this || !Packages.Contains(package) ||
            package.Scope != null || package.Sources.Count != 0)
        {
            throw new InvalidOperationException("Package must detach its weak memberships before removal.");
        }
        Packages.Remove(package);
        package.Analysis = null;
    }
}

internal sealed partial class SemanticPackage
{
    internal partial SemanticPackage(SemanticAnalysis analysis, string name)
    {
        if (string.IsNullOrEmpty(name))
        {
            throw new ArgumentException("Package name must not be empty.", nameof(name));
        }
        Name = name;
        analysis.AddPackage(this);
    }

    internal partial void AddSource(SourceFile source)
    {
        if (Analysis == null || Analysis.Destroyed || source.Destroyed || source.Package != null ||
            source.Parent != Analysis.Compilation)
        {
            throw new InvalidOperationException("Source must be unassigned and belong to the package compilation.");
        }
        Sources.Add(source);
        source.Package = this;
    }

    internal partial void RemoveSource(SourceFile source)
    {
        if (source.Package != this || !Sources.Contains(source))
        {
            throw new InvalidOperationException("Source does not belong to this package.");
        }
        Sources.Remove(source);
        source.Package = null;
    }

    internal partial void AddScope(SemanticScope scope)
    {
        if (Analysis == null || Analysis.Destroyed || Scope != null ||
            scope.Destroyed || scope.Analysis != Analysis || scope.Package != null)
        {
            throw new InvalidOperationException("Package scope must be unassigned and belong to the same analysis.");
        }
        Scope = scope;
        scope.Package = this;
    }

    internal partial void RemoveScope(SemanticScope scope)
    {
        if (Scope != scope || scope.Package != this)
        {
            throw new InvalidOperationException("Scope does not belong to this package.");
        }
        Scope = null;
        scope.Package = null;
    }

    internal partial void Destroy()
    {
        if (Analysis == null)
        {
            return;
        }
        while (Sources.Count != 0)
        {
            RemoveSource(Sources[^1]);
        }
        if (Scope != null)
        {
            RemoveScope(Scope);
        }
        Analysis.RemovePackage(this);
    }
}
