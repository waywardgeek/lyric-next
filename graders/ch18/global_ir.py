#!/usr/bin/env python3
"""Retained global-address validation checks against candidate compiler objects."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from xml.sax.saxutils import escape

SOURCE = r'''
using System.Text;
using System.Text.Json;
namespace Lyric;
internal sealed partial class Compilation
{
    internal IrProgram GlobalProbeIr() { return Analysis!.Ir!; }
}
internal static class Probe
{
    private static Compilation Build()
    {
        var compilation = new Compilation();
        var source = new SourceFile(compilation, "globals.ly", Encoding.UTF8.GetBytes(
            "var total:i32\nvar flag:bool\nfunc main() { total = 1i32 }\n"));
        Diagnostic? diagnostic = source.Parse(false) ?? compilation.Check(true)
            ?? compilation.LowerIr();
        if (diagnostic is not null)
        {
            throw new Exception(diagnostic.ToString());
        }
        return compilation;
    }

    private static bool Valid(IrProgram program)
    {
        try
        {
            program.ValidateOperations();
            return true;
        }
        catch (InvalidOperationException error) when (error.Message ==
            "Invalid IR operation Global: global storage requires a live same-analysis global symbol and matching type.")
        {
            return false;
        }
    }

    public static void Main()
    {
        var compilation = Build();
        var other = Build();
        try
        {
            IrProgram program = compilation.GlobalProbeIr();
            IrNode? address = null;
            for (int f = 0; f < program.FunctionCount(); f++)
            {
                IrFunction function = program.FunctionAt(f);
                for (int n = 0; n < function.NodeCount(); n++)
                {
                    if (function.NodeAt(n).Kind == IrKind.Global)
                    {
                        address = function.NodeAt(n);
                        break;
                    }
                }
            }
            if (address is null) { throw new Exception("no global address"); }
            SemanticSymbol original = address.Symbol!;
            SemanticSymbol flag = original.Scope!.Lookup("flag")!;
            SemanticSymbol main = original.Scope.Lookup("main")!;
            var results = new Dictionary<string, bool>();
            results["valid"] = Valid(program);
            original.RemoveIrSymbol(address);
            results["missing"] = Valid(program);
            main.AddIrSymbol(address);
            results["function"] = Valid(program);
            main.RemoveIrSymbol(address);
            flag.AddIrSymbol(address);
            results["wrong-type"] = Valid(program);
            flag.RemoveIrSymbol(address);
            SemanticSymbol? foreign = null;
            IrProgram foreignProgram = other.GlobalProbeIr();
            for (int f = 0; f < foreignProgram.FunctionCount(); f++)
            {
                IrFunction function = foreignProgram.FunctionAt(f);
                for (int n = 0; n < function.NodeCount(); n++)
                {
                    IrNode node = function.NodeAt(n);
                    if (node.Kind == IrKind.Global) { foreign = node.Symbol; }
                }
            }
            if (foreign is null) { throw new Exception("missing foreign global"); }
            bool refused = false;
            try
            {
                foreign.AddIrSymbol(address);
            }
            catch (InvalidOperationException error) when
                (error.Message == "Cannot attach IrSymbol relationship.")
            {
                refused = address.Symbol is null;
            }
            results["foreign-analysis-refused"] = refused;
            original.AddIrSymbol(address);
            results["restored"] = Valid(program);
            Console.WriteLine(JsonSerializer.Serialize(results));
        }
        finally
        {
            other.Destroy();
            compilation.Destroy();
        }
    }
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-root', type=Path, required=True)
    parser.add_argument('--dotnet', required=True)
    args = parser.parse_args()
    compiler = args.candidate_root.resolve() / 'compiler'
    with tempfile.TemporaryDirectory(prefix='lyric-global-ir-') as directory:
        root = Path(directory)
        files = [p for p in compiler.rglob('*.cs') if not {'bin', 'obj'} & set(p.parts)]
        includes = ''.join(f'<Compile Include="{escape(str(p))}" />' for p in files)
        (root / 'Probe.csproj').write_text(
            '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>'
            '<OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>'
            '<StartupObject>Lyric.Probe</StartupObject>'
            '<LangVersion>14.0</LangVersion><Nullable>enable</Nullable>'
            '<ImplicitUsings>enable</ImplicitUsings><TreatWarningsAsErrors>true</TreatWarningsAsErrors>'
            '</PropertyGroup><ItemGroup>' + includes + '</ItemGroup></Project>')
        (root / 'NuGet.Config').write_text('<configuration><packageSources><clear /></packageSources></configuration>')
        (root / 'Program.cs').write_text(SOURCE)
        for command in (
            [args.dotnet, 'restore', '--configfile', str(root / 'NuGet.Config'), '--nologo'],
            [args.dotnet, 'build', '--no-restore', '--nologo', '--tl:off'],
        ):
            run = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=120)
            if run.returncode:
                raise RuntimeError(run.stdout + run.stderr)
        run = subprocess.run([args.dotnet, str(root / 'bin/Debug/net10.0/Probe.dll')],
                             capture_output=True, text=True, timeout=60)
        if run.returncode or run.stderr:
            raise RuntimeError(run.stdout + run.stderr)
        expected = {'valid': True, 'missing': False, 'function': False,
                    'wrong-type': False, 'foreign-analysis-refused': True, 'restored': True}
        actual = json.loads(run.stdout)
        if actual != expected:
            raise AssertionError(f'{actual!r} != {expected!r}')
        print('global IR: 6 validation observations PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
