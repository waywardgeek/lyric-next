using System;

namespace Lyric;

internal sealed partial class Compilation
{
    internal partial void AddModule(SourceModule module)
    {
        if (Destroyed || module.Destroyed || module.Parent is not null
            || Modules.Contains(module))
        {
            throw new InvalidOperationException("Module cannot be attached.");
        }
        ClearAnalysis();
        Modules.Add(module);
        module.Parent = this;
    }

    internal partial void RemoveModule(SourceModule module)
    {
        if (module.Parent != this || !Modules.Contains(module)
            || module.Sources.Count != 0 || module.Importers.Count != 0)
        {
            throw new InvalidOperationException("Module must be attached and empty before removal.");
        }
        ClearAnalysis();
        Modules.Remove(module);
        module.Parent = null;
    }
}

internal sealed partial class SourceModule
{
    internal partial SourceModule(Compilation parent, string directoryPath, bool isStandardLibrary)
    {
        DirectoryPath = directoryPath;
        IsStandardLibrary = isStandardLibrary;
        parent.AddModule(this);
    }

    internal partial void AddSource(SourceFile source)
    {
        if (Destroyed || Parent is null || source.Destroyed
            || source.Parent != Parent || source.Module is not null
            || Sources.Contains(source))
        {
            throw new InvalidOperationException("Source cannot join this module.");
        }
        Parent.ClearAnalysis();
        Sources.Add(source);
        source.Module = this;
    }

    internal partial void RemoveSource(SourceFile source)
    {
        if (source.Module != this || !Sources.Contains(source))
        {
            throw new InvalidOperationException("Source is not a member of this module.");
        }
        Parent?.ClearAnalysis();
        Sources.Remove(source);
        source.Module = null;
    }

    internal partial void AddImporter(SourceFile source)
    {
        if (Destroyed || Parent is null || source.Destroyed
            || source.Parent != Parent || Importers.Contains(source)
            || source.Imports.Contains(this))
        {
            throw new InvalidOperationException("Source cannot import this module.");
        }
        Parent.ClearAnalysis();
        Importers.Add(source);
        source.Imports.Add(this);
    }

    internal partial void RemoveImporter(SourceFile source)
    {
        if (!Importers.Contains(source) || !source.Imports.Contains(this))
        {
            throw new InvalidOperationException("Source does not import this module.");
        }
        Parent?.ClearAnalysis();
        Importers.Remove(source);
        source.Imports.Remove(this);
    }

    internal partial void Destroy()
    {
        if (Destroyed)
        {
            return;
        }
        // Retire semantic facts before detaching the source relationships they use.
        Parent?.ClearAnalysis();
        Destroyed = true;
        while (Importers.Count != 0)
        {
            RemoveImporter(Importers[Importers.Count - 1]);
        }
        while (Sources.Count != 0)
        {
            RemoveSource(Sources[Sources.Count - 1]);
        }
        Parent?.RemoveModule(this);
    }
}
