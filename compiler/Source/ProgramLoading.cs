using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace Lyric;

internal sealed partial class Compilation
{
    internal partial Diagnostic? LoadProgram(string inputPath)
    {
        if (Destroyed || Sources.Count != 0 || Modules.Count != 0)
        {
            throw new InvalidOperationException("Program loading requires an empty live compilation.");
        }

        // This map and queue are temporary discovery state. The model owns every
        // loaded object and its complete reciprocal memberships after we return.
        Dictionary<string, SourceModule> discovered = new(StringComparer.Ordinal);
        Queue<SourceModule> pending = new();
        string fullInput = Path.GetFullPath(inputPath);
        bool directoryInput = Directory.Exists(fullInput);
        string programRoot = directoryInput ? fullInput : Path.GetDirectoryName(fullInput)!;
        bool completed = false;

        SourceModule Admit(string directory)
        {
            string canonical = Path.TrimEndingDirectorySeparator(Path.GetFullPath(directory));
            if (discovered.TryGetValue(canonical, out SourceModule? existing))
            {
                return existing;
            }
            SourceModule module = new(this, canonical);
            discovered.Add(canonical, module);
            pending.Enqueue(module);
            return module;
        }

        try
        {
            SourceModule root = Admit(programRoot);
            while (pending.Count != 0)
            {
                SourceModule module = pending.Dequeue();
                string[] paths;
                if (!directoryInput && ReferenceEquals(module, root))
                {
                    paths = new[] { fullInput };
                }
                else
                {
                    // No recursive glob: subdirectories enter only through imports.
                    paths = Directory.GetFiles(module.DirectoryPath, "*.ly", SearchOption.TopDirectoryOnly);
                    Array.Sort(paths, StringComparer.Ordinal);
                }

                foreach (string path in paths)
                {
                    SourceFile source = new(this, path, File.ReadAllBytes(path));
                    module.AddSource(source);
                    Diagnostic? diagnostic = source.Scan(null);
                    if (diagnostic is null)
                    {
                        diagnostic = source.Parse(false);
                    }
                    if (diagnostic is not null)
                    {
                        return diagnostic;
                    }

                    SyntaxNode syntax = source.SyntaxRoot()!;
                    for (int index = 0; index < syntax.ChildCount(); index++)
                    {
                        SyntaxNode declaration = syntax.ChildAt(index);
                        if (declaration.Kind != SyntaxKind.Import)
                        {
                            continue;
                        }
                        SyntaxNode literal = declaration.ChildAt(0);
                        string importPath = Encoding.UTF8.GetString(
                            source.LiteralBytes(literal.TextOffset, literal.TextLength));
                        SourceModule imported = Admit(Path.Combine(programRoot, importPath));
                        // Repeated imports express the same availability relationship.
                        if (!source.Imports.Contains(imported))
                        {
                            imported.AddImporter(source);
                        }
                    }
                }
            }
            completed = true;
            return null;
        }
        finally
        {
            if (!completed)
            {
                // Source diagnostics are value-like and survive this rollback.
                // Destroy files first so every module membership is detached.
                while (Sources.Count != 0)
                {
                    Sources[^1].Destroy();
                }
                while (Modules.Count != 0)
                {
                    Modules[^1].Destroy();
                }
            }
        }
    }
}
