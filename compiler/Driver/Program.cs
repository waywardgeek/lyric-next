using System;
using System.IO;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Text.Json;

namespace Lyric;

// Top-level orchestration owns the compilation lifetime and external I/O. No
// functional module needs to discover console services or import driver helpers.
internal static class Program
{
    private static int Main(string[] args)
    {
        // Native compilation is the ordinary command. Inspection flags keep their
        // existing interface; normalization lets both paths share checking/emission.
        bool native = args.Length > 0 && !args[0].StartsWith("--", StringComparison.Ordinal);
        string outputPath = "a.out";
        // Native inputs belong to this invocation, not the semantic model.
        // Separate translation-unit arguments from ordered library arguments so
        // static archives follow every source object that may reference them.
        List<string> nativeSourceArguments = new();
        List<string> nativeLibraryArguments = new();
        if (native)
        {
            string input = args[0];
            List<string> emissionArguments = new() { "--emit-c" };
            bool hasOutput = false;
            for (int i = 1; i < args.Length; i += 1)
            {
                if (args[i] == "-o" && !hasOutput && i + 1 < args.Length)
                {
                    outputPath = args[++i];
                    hasOutput = true;
                }
                else if (args[i] is "--c-source" or "--c-library" or "-I" or "-L" or "-l"
                    && i + 1 < args.Length)
                {
                    string option = args[i];
                    string value = args[++i];
                    List<string> destination = option is "--c-source" or "-I"
                        ? nativeSourceArguments
                        : nativeLibraryArguments;
                    if (option is "-I" or "-L" or "-l")
                    {
                        destination.Add(option);
                    }
                    // cc treats a leading '-' as an option even when the OS
                    // receives it as one argument. Explicit file inputs become
                    // absolute paths; no shell parsing or flag injection occurs.
                    destination.Add(option is "--c-source" or "--c-library"
                        ? Path.GetFullPath(value)
                        : value);
                }
                else if (args[i] is "--soa" or "--unsafe" or "--debug"
                    or "-O0" or "-O1" or "-O2" or "-O3")
                {
                    emissionArguments.Add(args[i]);
                }
                else
                {
                    Console.Error.WriteLine(
                        "usage: lyric INPUT [-o OUTPUT] [--soa] [--unsafe] [--debug] [-O0|-O1|-O2|-O3] " +
                        "[--c-source FILE] [--c-library FILE] [-I DIR] [-L DIR] [-l NAME]");
                    return 2;
                }
            }
            if (!hasOutput && !Directory.Exists(input))
            {
                // Keep the source directory and strip only its final suffix.
                // Explicit -o always wins; directory programs retain a.out.
                outputPath = Path.ChangeExtension(input, null);
            }
            emissionArguments.Add(input);
            args = emissionArguments.ToArray();
        }

        // Options precede the filename. Unsafe changes numeric checking as well
        // as emission; layout remains a representation-only backend choice.
        bool structureOfArrays = false;
        bool unsafeMode = false;
        int optimizationLevel = 0;
        bool optimizationSpecified = false;
        bool debugChecks = false;
        if (args.Length >= 2 && args[0] is "--emit-c" or "--emit-c-header" or "--check" or "--check-library" or "--inspect-ir")
        {
            for (int i = 1; i < args.Length - 1; i += 1)
            {
                if (args[i] == "--unsafe" && !unsafeMode)
                {
                    unsafeMode = true;
                }
                else if (args[i] == "--debug" && args[0] == "--emit-c" && !debugChecks)
                {
                    debugChecks = true;
                }
                else if (args[i] == "--soa" && args[0] == "--emit-c" && !structureOfArrays)
                {
                    structureOfArrays = true;
                }
                else if (args[0] == "--emit-c"
                    && (args[i] is "-O0" or "-O1" or "-O2" or "-O3")
                    && !optimizationSpecified)
                {
                    optimizationLevel = args[i][2] - '0';
                    optimizationSpecified = true;
                }
                else
                {
                    Console.Error.WriteLine("error: unknown or duplicate compiler option.");
                    return 2;
                }
            }
            args = new[] { args[0], args[^1] };
        }

        if (args.Length == 1 && args[0] == "--unicode-version")
        {
            Console.Out.WriteLine(SourceRules.UnicodeVersion);
            return 0;
        }

        if (args.Length == 2 && args[0] == "--inspect-unicode")
        {
            return InspectUnicode(args[1]);
        }

        if (args.Length != 2 || (args[0] != "--inspect-source" && args[0] != "--inspect-tokens"
            && args[0] != "--inspect-ir" && args[0] != "--emit-c" && args[0] != "--emit-c-header" && args[0] != "--check" && args[0] != "--check-library" && args[0] != "--inspect-syntax" && args[0] != "--inspect-expression"))
        {
            Console.Error.WriteLine("Usage: Lyric --inspect-source FILE | --unicode-version");
            return 2;
        }

        Compilation compilation = new();
        try
        {
            SourceFile? source = null;
            bool inspectTokens = args[0] == "--inspect-tokens";
            bool inspectSyntax = args[0] == "--inspect-syntax" || args[0] == "--inspect-expression";
            bool emitHeader = args[0] == "--emit-c-header";
            bool emitC = emitHeader || args[0] == "--emit-c";
            bool inspectIr = args[0] == "--inspect-ir";
            bool check = inspectIr || emitC || args[0] == "--check" || args[0] == "--check-library";
            bool loadModules = check;
            Diagnostic? diagnostic;
            try
            {
                if (loadModules)
                {
                    // Discovery parses the selected module closure. File input
                    // deliberately excludes adjacent, unimported scratch files.
                    string standardLibrary = Path.Combine(AppContext.BaseDirectory, "stdlib");
                    if (!Directory.Exists(standardLibrary))
                    {
                        Console.Error.WriteLine(
                            "error LYC007: Standard library directory is missing beside the compiler.");
                        return 1;
                    }
                    diagnostic = compilation.LoadProgram(args[1], standardLibrary);
                }
                else
                {
                    byte[] bytes = File.ReadAllBytes(args[1]);
                    source = new SourceFile(compilation, args[1], bytes);
                    if (inspectSyntax || check)
                    {
                        diagnostic = source.Parse(args[0] == "--inspect-expression");
                    }
                    else
                    {
                        diagnostic = inspectTokens ? source.Lex() : source.Scan(null);
                    }
                }
            }
            catch (Exception error) when (error is IOException || error is UnauthorizedAccessException
                || error is ArgumentException)
            {
                // Do not echo OS messages containing uncontrolled path text.
                Console.Error.WriteLine("error LYC004: Cannot read source file.");
                return 1;
            }
            if (diagnostic is null && check)
            {
                diagnostic = compilation.Check(
                    emitC || args[0] == "--check", unsafeMode,
                    entryPackageName: Directory.Exists(args[1]) ? "main" : null);
            }
            if (diagnostic is null && inspectIr)
            {
                diagnostic = compilation.LowerIr();
                if (diagnostic is null)
                {
                    compilation.WriteIr(Console.Out);
                }
            }
            using StringWriter nativeSource = new();
            using StringWriter nativeHeader = new();
            if (diagnostic is null && emitC)
            {
                TextWriter destination = emitHeader ? TextWriter.Null : native ? nativeSource : Console.Out;
                TextWriter? headerDestination = emitHeader ? Console.Out : native ? nativeHeader : null;
                diagnostic = compilation.EmitC(destination, structureOfArrays, debugChecks, headerDestination, optimizationLevel: optimizationLevel);
            }
            if (diagnostic is not null)
            {
                // JSON quoting makes even an unusual filename safe to display.
                string path = JsonSerializer.Serialize(diagnostic.SourcePath);
                Console.Error.WriteLine(
                    $"{path}:{diagnostic.Line}:{diagnostic.Column}: error {diagnostic.Code}: " +
                    $"{diagnostic.Message} (byte {diagnostic.ByteOffset})");
                return 1;
            }

            if (native)
            {
                return BuildExecutable(
                    nativeSource.ToString(),
                    nativeHeader.ToString(),
                    outputPath,
                    nativeSourceArguments,
                    nativeLibraryArguments,
                    optimizationLevel);
            }
            if (check)
            {
                return 0;
            }
            // Check modes return above; only single-file inspection remains.
            if (source is null)
            {
                throw new InvalidOperationException("Source inspection requires a file.");
            }
            if (inspectSyntax)
            {
                source.WriteSyntax(Console.Out);
            }
            else if (inspectTokens)
            {
                source.WriteTokens(Console.Out);
            }
            else
            {
                source.Scan(Console.Out);
            }
            return 0;
        }
        finally
        {
            compilation.Destroy();
        }
    }

    // Unicode inspection consumes scalar data, not Lyric source. Keeping this
    // boundary separate permits the official normalization vectors to contain
    // scalars that are deliberately forbidden when written literally in source.
    private static int InspectUnicode(string path)
    {
        string[] lines;
        try
        {
            lines = File.ReadAllLines(path);
        }
        catch (Exception error) when (error is IOException || error is UnauthorizedAccessException
            || error is ArgumentException)
        {
            Console.Error.WriteLine("error LYC004: Cannot read source file.");
            return 1;
        }

        System.Collections.Generic.List<int[]> requests = new();
        try
        {
            // Validate the entire request before emitting any success records.
            foreach (string line in lines)
            {
                int[]? scalars = JsonSerializer.Deserialize<int[]>(line);
                if (scalars is null)
                {
                    throw new JsonException();
                }

                foreach (int scalar in scalars)
                {
                    if (!System.Text.Rune.IsValid(scalar))
                    {
                        throw new JsonException();
                    }
                }

                requests.Add(scalars);
            }
        }
        catch (JsonException)
        {
            Console.Error.WriteLine("error LYC005: Invalid Unicode inspection data.");
            return 1;
        }

        foreach (int[] scalars in requests)
        {
            System.Text.StringBuilder text = new();
            bool[] start = new bool[scalars.Length];
            bool[] continuation = new bool[scalars.Length];
            for (int i = 0; i < scalars.Length; i += 1)
            {
                text.Append(new System.Text.Rune(scalars[i]).ToString());
                start[i] = IdentifierRules.IsStart(scalars[i]);
                continuation[i] = IdentifierRules.IsContinue(scalars[i]);
            }

            string normalized = IdentifierRules.Normalize(text.ToString());
            System.Collections.Generic.List<int> nfc = new();
            foreach (System.Text.Rune rune in normalized.EnumerateRunes())
            {
                nfc.Add(rune.Value);
            }

            Console.Out.WriteLine(JsonSerializer.Serialize(new { nfc, start, continuation }));
        }

        return 0;
    }


    // The driver owns the external process and disposable files. Never launch the
    // result: building a user's program must not perform that program's effects.
    private static int BuildExecutable(
        string source,
        string nativeHeader,
        string outputPath,
        List<string> sourceArguments,
        List<string> libraryArguments,
        int optimizationLevel)
    {
        string? temporaryDirectory = null;
        int result = 1;
        try
        {
            string destination = Path.GetFullPath(outputPath);
            string parent = Path.GetDirectoryName(destination)!;
            // Same-filesystem output staging leaves an existing executable intact
            // if generation or the external compiler fails.
            temporaryDirectory = Path.Combine(parent, ".lyric-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(temporaryDirectory);
            string cPath = Path.Combine(temporaryDirectory, "program.c");
            string executablePath = Path.Combine(temporaryDirectory, "program");
            File.WriteAllText(cPath, source);
            // Both translation units use the same generated declarations. The
            // header shares the temporary directory's explicit cleanup lifetime.
            File.WriteAllText(Path.Combine(temporaryDirectory, "lyric_native.h"), nativeHeader);
            ProcessStartInfo start = new("cc")
            {
                UseShellExecute = false,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
            };
            start.ArgumentList.Add($"-O{optimizationLevel}");
            start.ArgumentList.Add(cPath);
            start.ArgumentList.Add("-I");
            start.ArgumentList.Add(temporaryDirectory);
            // Standard-library adapters travel with the compiler, never cwd.
            // Minimal libraries may omit native code. Keep enumeration stable.
            string nativeDirectory = Path.Combine(AppContext.BaseDirectory, "stdlib", "native");
            if (Directory.Exists(nativeDirectory))
            {
                string[] adapters = Directory.GetFiles(nativeDirectory, "*.c");
                Array.Sort(adapters, StringComparer.Ordinal);
                foreach (string adapter in adapters)
                {
                    start.ArgumentList.Add(adapter);
                }
            }
            foreach (string argument in sourceArguments)
            {
                start.ArgumentList.Add(argument);
            }
            foreach (string argument in libraryArguments)
            {
                start.ArgumentList.Add(argument);
            }
            start.ArgumentList.Add("-o");
            start.ArgumentList.Add(executablePath);
            start.ArgumentList.Add("-lm");
            using Process process = Process.Start(start)
                ?? throw new InvalidOperationException("C compiler did not start.");
            // Drain both pipes concurrently; reading one to EOF first can deadlock
            // a compiler blocked on a full pipe for the other stream.
            Task<string> stdout = process.StandardOutput.ReadToEndAsync();
            Task<string> stderr = process.StandardError.ReadToEndAsync();
            process.WaitForExit();
            string output = stdout.GetAwaiter().GetResult();
            string errors = stderr.GetAwaiter().GetResult();
            if (process.ExitCode != 0)
            {
                Console.Error.WriteLine("error LYC006: C compilation failed.");
                Console.Error.Write(output);
                Console.Error.Write(errors);
            }
            else
            {
                Console.Error.Write(output);
                Console.Error.Write(errors);
                File.Move(executablePath, destination, overwrite: true);
                result = 0;
            }
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException
            or ArgumentException or Win32Exception)
        {
            Console.Error.WriteLine("error LYC006: Cannot produce executable.");
        }
        finally
        {
            if (temporaryDirectory is not null && Directory.Exists(temporaryDirectory))
            {
                try
                {
                    Directory.Delete(temporaryDirectory, recursive: true);
                }
                catch (Exception error) when (error is IOException or UnauthorizedAccessException)
                {
                    Console.Error.WriteLine("error LYC006: Cannot remove temporary compiler files.");
                    result = 1;
                }
            }
        }
        return result;
    }
}
