#!/usr/bin/env python3
"""Retained ch17-package-model: reciprocal memberships, refusal and teardown.

Usage: python3 graders/ch17/package_model.py --candidate-root PATH --dotnet PATH
The C# adapter observes real compiler results; all expectations live in Python.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from xml.sax.saxutils import escape

ADAPTER = r'''
using System;
using System.Collections.Generic;
using System.Text.Json;
namespace Lyric;
internal static class SemanticPackageProbe
{
    private static void Main()
    {
        Compilation compilation = new();
        Compilation other = new();
        Dictionary<string, object> result = new();
        int refused = 0;
        void Refuse(Action action)
        {
            try
            {
                action();
            }
            catch (InvalidOperationException)
            {
                refused++;
            }
        }
        try
        {
            SourceFile source = new(compilation, "main.ly", Array.Empty<byte>());
            SourceFile outsider = new(other, "other.ly", Array.Empty<byte>());
            SemanticAnalysis analysis = new(compilation, false);
            SemanticAnalysis foreignAnalysis = new(other, false);
            SemanticScope scope = new(analysis, null);
            SemanticScope foreignScope = new(foreignAnalysis, null);
            SemanticPackage package = new(analysis, "example.core");
            SemanticPackage second = new(analysis, "example.other");
            package.AddSource(source);
            package.AddScope(scope);
            result["attached"] = new[] {
                source.Package == package, package.Sources.Contains(source),
                scope.Package == package, package.Scope == scope,
                package.Analysis == analysis
            };
            Refuse(() => package.AddSource(outsider));
            Refuse(() => second.AddSource(source));
            Refuse(() => second.AddScope(foreignScope));
            Refuse(() => second.AddScope(scope));
            Refuse(() => analysis.RemovePackage(package));
            Refuse(() => new SemanticPackage(analysis, "example.core"));
            result["refused"] = refused;
            result["unchanged"] = new[] {
                source.Package == package, package.Sources.Count == 1,
                outsider.Package == null, second.Sources.Count == 0,
                second.Scope == null, foreignScope.Package == null,
                scope.Package == package, package.Analysis == analysis
            };
            package.Destroy();
            package.Destroy();
            result["packageDestroyed"] = new[] {
                package.Analysis == null, package.Scope == null,
                package.Sources.Count == 0, source.Package == null,
                scope.Package == null, !source.Destroyed, !scope.Destroyed
            };
            second.AddSource(source);
            second.AddScope(scope);
            scope.Destroy();
            result["scopeDestroyed"] = new[] {
                second.Scope == null, scope.Package == null,
                source.Package == second, second.Analysis == analysis
            };
            SemanticScope replacement = new(analysis, null);
            second.AddScope(replacement);
            analysis.Destroy();
            analysis.Destroy();
            result["analysisDestroyed"] = new[] {
                second.Analysis == null, second.Scope == null,
                second.Sources.Count == 0, source.Package == null,
                replacement.Package == null, replacement.Destroyed,
                !source.Destroyed, source.Parent == compilation,
                !outsider.Destroyed, !foreignScope.Destroyed
            };
            SemanticAnalysis renewed = new(compilation, false);
            SemanticScope renewedScope = new(renewed, null);
            SemanticPackage renewedPackage = new(renewed, "main");
            renewedPackage.AddSource(source);
            renewedPackage.AddScope(renewedScope);
            source.Destroy();
            result["sourceDestroyed"] = new[] {
                source.Destroyed, source.Parent == null, source.Package == null,
                renewed.Destroyed, renewedPackage.Analysis == null,
                renewedPackage.Sources.Count == 0, renewedScope.Package == null,
                renewedScope.Destroyed
            };
        }
        finally
        {
            compilation.Destroy();
            other.Destroy();
        }
        Console.WriteLine(JsonSerializer.Serialize(result));
    }
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-root', type=Path, required=True)
    parser.add_argument('--dotnet', default=os.environ.get('DOTNET', 'dotnet'))
    args = parser.parse_args()
    compiler = args.candidate_root.resolve() / 'compiler'
    sources = sorted(p for p in compiler.rglob('*.cs')
                     if not {'bin', 'obj'}.intersection(p.relative_to(compiler).parts))
    if not sources:
        raise SystemExit('FAIL: candidate compiler sources missing')
    with tempfile.TemporaryDirectory(prefix='lyric-ch17-packages-') as directory:
        work = Path(directory)
        includes = '\n'.join(f'<Compile Include="{escape(str(p), {chr(34): "&quot;"})}" />'
                             for p in sources)
        (work / 'Probe.cs').write_text(ADAPTER)
        (work / 'Probe.csproj').write_text(f'''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
<LangVersion>14.0</LangVersion><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings>
<EnableDefaultCompileItems>false</EnableDefaultCompileItems>
<StartupObject>Lyric.SemanticPackageProbe</StartupObject></PropertyGroup>
<ItemGroup>{includes}<Compile Include="Probe.cs" /></ItemGroup></Project>''')
        (work / 'NuGet.Config').write_text(
            '<configuration><packageSources><clear /></packageSources></configuration>')
        env = dict(os.environ, DOTNET_GENERATE_ASPNET_CERTIFICATE='false',
                   DOTNET_CLI_HOME=str(work / 'dotnet-home'), NUGET_PACKAGES=str(work / 'packages'))
        for command in ([args.dotnet, 'build', str(work / 'Probe.csproj'), '--nologo', '--tl:off'],
                        [args.dotnet, str(work / 'bin/Debug/net10.0/Probe.dll')]):
            result = subprocess.run(command, capture_output=True, text=True, env=env, timeout=180)
            if result.returncode:
                raise SystemExit(f'FAIL: command exited {result.returncode}\n{result.stdout}\n{result.stderr}')
        actual = json.loads(result.stdout)
        expected = {
            'attached': [True] * 5,
            'refused': 6,
            'unchanged': [True] * 8,
            'packageDestroyed': [True] * 7,
            'scopeDestroyed': [True] * 4,
            'analysisDestroyed': [True] * 10,
            'sourceDestroyed': [True] * 8,
        }
        if actual != expected:
            raise SystemExit(f'FAIL: expected {expected!r}, got {actual!r}')
        print('PASS ch17-package-model: 42 endpoint observations and 6 specific refusals')


if __name__ == '__main__':
    main()
