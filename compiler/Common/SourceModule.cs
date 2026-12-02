using System.Collections.Generic;

namespace Lyric;

// A directory/import unit, not a package or a second owner of source files.
// Compilation owns the module. Sources and importing files are non-owning links;
// each link has a reciprocal endpoint on SourceFile.
internal sealed partial class SourceModule
{
    internal Compilation? Parent;
    internal readonly string DirectoryPath;

    // Admitted by the explicit library root, never inferred from package spelling.
    internal readonly bool IsStandardLibrary;
    internal readonly List<SourceFile> Sources = new();
    internal readonly List<SourceFile> Importers = new();
    internal bool Destroyed;

    // The loader supplies a normalized directory path. Construction attaches this
    // module to its compilation only after all local state is initialized.
    internal partial SourceModule(Compilation parent, string directoryPath, bool isStandardLibrary = false);

    // Attach/detach a source's module membership at both ends. The source remains
    // owned by Compilation. Wrong membership or cross-compilation attachment is
    // refused before either endpoint changes.
    internal partial void AddSource(SourceFile source);
    internal partial void RemoveSource(SourceFile source);

    // An import grants availability to one file, not its whole module or clients.
    // These operations maintain SourceFile.Imports and this module's Importers.
    // Repeated attachment is refused; the loader handles repeated declarations.
    internal partial void AddImporter(SourceFile source);
    internal partial void RemoveImporter(SourceFile source);

    // Idempotently detach all non-owning links, then compilation ownership.
    // Does not destroy source files, whose sole strong owner is Compilation.
    internal partial void Destroy();
}
