#!/usr/bin/env python3
"""Retained library-load rollback/retry checks against the real candidate model."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from xml.sax.saxutils import escape

# This adapter observes real relationships; Python owns all expected results.
ADAPTER = r'''
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
namespace Lyric;
internal sealed partial class Compilation
{
    internal object ObserveLibraryGraph(string root)
    {
        return new
        {
            sources = Sources.Select(source => new
            {
                path = Path.GetRelativePath(root, source.Path),
                module = Path.GetRelativePath(root, source.Module!.DirectoryPath)
            }).OrderBy(source => source.path).ToArray(),
            modules = Modules.Select(module => new
            {
                path = Path.GetRelativePath(root, module.DirectoryPath),
                library = module.IsStandardLibrary
            }).OrderBy(module => module.path).ToArray()
        };
    }
}
internal static class LibraryLifecycleProbe
{
    static void Main(string[] args)
    {
        Compilation compilation = new();
        try
        {
            object? diagnostic = null;
            string? error = null;
            try
            {
                Diagnostic? result = compilation.LoadProgram(args[1], args[2]);
                if (result is not null)
                {
                    diagnostic = new
                    {
                        path = Path.GetRelativePath(args[0], result.SourcePath),
                        code = result.Code
                    };
                }
            }
            catch (IOException exception)
            {
                error = exception.GetType().Name;
            }
            object failedGraph = compilation.ObserveLibraryGraph(args[0]);
            // Reuse the same compilation: stale memberships must not survive rollback.
            Diagnostic? retry = compilation.LoadProgram(args[1], args[3]);
            Console.WriteLine(JsonSerializer.Serialize(new
            {
                diagnostic,
                error,
                failedGraph,
                retryCode = retry?.Code,
                retryGraph = compilation.ObserveLibraryGraph(args[0])
            }));
        }
        finally
        {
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
    with tempfile.TemporaryDirectory(prefix='lyric-library-lifecycle-') as temporary:
        work = Path(temporary)
        env = dict(os.environ, DOTNET_CLI_HOME=str(work / 'home'),
                   NUGET_PACKAGES=str(work / 'packages'),
                   DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        (work / 'NuGet.Config').write_text(
            '<configuration><packageSources><clear /></packageSources></configuration>')
        compiler = escape(str(args.candidate_root.resolve() / 'compiler'))
        (work / 'Probe.csproj').write_text(f'''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><TargetFramework>net10.0</TargetFramework><OutputType>Exe</OutputType>
<LangVersion>14</LangVersion><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings>
<TreatWarningsAsErrors>true</TreatWarningsAsErrors><EnableDefaultCompileItems>false</EnableDefaultCompileItems>
<StartupObject>Lyric.LibraryLifecycleProbe</StartupObject></PropertyGroup><ItemGroup>
<Compile Include="{compiler}/**/*.cs" Exclude="{compiler}/bin/**;{compiler}/obj/**" />
<Compile Include="Probe.cs" /></ItemGroup></Project>''')
        (work / 'Probe.cs').write_text(ADAPTER)

        def run(command):
            result = subprocess.run(command, cwd=work, env=env, text=True,
                                    capture_output=True, timeout=180)
            if result.returncode != 0:
                raise AssertionError(result.stdout + result.stderr)
            return result

        run([args.dotnet, 'build', 'Probe.csproj', '--nologo', '--tl:off', '-v:q'])
        assembly = work / 'bin/Debug/net10.0/Probe.dll'

        def put(relative, text):
            path = work / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

        put('program/main.ly', 'func main() {}\n')
        put('good/core.ly', 'package std\nimport "support"\n')
        put('good/support/extra.ly', 'package std.detail\n')
        put('bad-parse/a.ly', 'package std\n')
        put('bad-parse/b.ly', 'not a valid declaration !!!')
        put('bad-io/core.ly', 'package std\nimport "missing"\n')
        expected_retry = dict(sources=[
            dict(path='good/core.ly', module='good'),
            dict(path='good/support/extra.ly', module='good/support'),
            dict(path='program/main.ly', module='program')], modules=[
            dict(path='good', library=True),
            dict(path='good/support', library=True),
            dict(path='program', library=False)])
        cases = [
            ('bad-parse', dict(path='bad-parse/b.ly', code='LYC201'), None),
            ('bad-io', None, 'DirectoryNotFoundException'),
            # One lexical directory cannot simultaneously be user and library source.
            ('program', None, 'IOException')]
        for library, diagnostic, error in cases:
            result = run([args.dotnet, str(assembly), str(work),
                          str(work / 'program'), str(work / library), str(work / 'good')])
            assert result.stderr == '', result.stderr
            observed = json.loads(result.stdout)
            expected = dict(diagnostic=diagnostic, error=error,
                            failedGraph=dict(sources=[], modules=[]),
                            retryCode=None, retryGraph=expected_retry)
            assert observed == expected, (library, observed, expected)
            print(f'PASS: {library} rollback and same-compilation retry')
        print('PASS: 3 library lifecycle scenarios (Debug model observer)')


if __name__ == '__main__':
    main()
