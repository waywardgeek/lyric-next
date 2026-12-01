#!/usr/bin/env python3
"""Retained ch17-module-model: reciprocal memberships, refusal and teardown.

Usage: python3 graders/ch17/module_model.py --candidate-root PATH --dotnet PATH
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
internal static class SourceModuleProbe
{
    public static void Main()
    {
        Compilation compilation = new Compilation();
        Compilation other = new Compilation();
        Dictionary<string, object> result = new();
        try
        {
            SourceModule common = new SourceModule(compilation, "/program/common");
            SourceModule driver = new SourceModule(compilation, "/program");
            SourceFile declaration = new SourceFile(compilation, "common/api.ly", Array.Empty<byte>());
            SourceFile caller = new SourceFile(compilation, "main.ly", Array.Empty<byte>());
            SourceFile outsider = new SourceFile(other, "other.ly", Array.Empty<byte>());
            common.AddSource(declaration);
            driver.AddSource(caller);
            common.AddImporter(caller);
            result["attached"] = new[] {
                declaration.Module == common, common.Sources.Contains(declaration),
                caller.Imports.Contains(common), common.Importers.Contains(caller)
            };
            int refused = 0;
            try
            {
                common.AddSource(outsider);
            }
            catch (InvalidOperationException)
            {
                refused++;
            }
            try
            {
                common.AddImporter(outsider);
            }
            catch (InvalidOperationException)
            {
                refused++;
            }
            try
            {
                common.AddImporter(caller);
            }
            catch (InvalidOperationException)
            {
                refused++;
            }
            try
            {
                driver.RemoveSource(declaration);
            }
            catch (InvalidOperationException)
            {
                refused++;
            }
            try
            {
                compilation.RemoveSource(caller);
            }
            catch (InvalidOperationException)
            {
                refused++;
            }
            try
            {
                compilation.RemoveModule(common);
            }
            catch (InvalidOperationException)
            {
                refused++;
            }
            result["refused"] = refused;
            result["unchanged"] = new[] {
                outsider.Module is null, outsider.Imports.Count == 0,
                common.Sources.Count == 1, common.Importers.Count == 1,
                caller.Imports.Count == 1, caller.Parent == compilation,
                common.Parent == compilation, declaration.Module == common
            };
            // A module owns no source files: detach its links, preserve the files.
            common.Destroy();
            common.Destroy();
            result["moduleDestroyed"] = new[] {
                common.Parent is null, common.Sources.Count == 0,
                common.Importers.Count == 0, caller.Imports.Count == 0,
                declaration.Module is null, !declaration.Destroyed,
                declaration.Parent == compilation, !caller.Destroyed
            };
            driver.AddImporter(declaration);
            declaration.Destroy();
            result["sourceDestroyed"] = new[] {
                declaration.Parent is null, declaration.Imports.Count == 0,
                driver.Importers.Count == 0, !driver.Destroyed,
                driver.Sources.Contains(caller)
            };
            compilation.Destroy();
            compilation.Destroy();
            result["compilationDestroyed"] = new[] {
                caller.Destroyed, caller.Parent is null, caller.Module is null,
                driver.Destroyed, driver.Parent is null, driver.Sources.Count == 0,
                !outsider.Destroyed, outsider.Parent == other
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
    with tempfile.TemporaryDirectory(prefix='lyric-ch17-modules-') as directory:
        work = Path(directory)
        includes = '\n'.join(f'<Compile Include="{escape(str(p), {chr(34): "&quot;"})}" />'
                             for p in sources)
        (work / 'Probe.cs').write_text(ADAPTER)
        (work / 'Probe.csproj').write_text(f'''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
<LangVersion>14.0</LangVersion><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings>
<EnableDefaultCompileItems>false</EnableDefaultCompileItems>
<StartupObject>Lyric.SourceModuleProbe</StartupObject></PropertyGroup>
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
            'attached': [True] * 4,
            'refused': 6,
            'unchanged': [True] * 8,
            'moduleDestroyed': [True] * 8,
            'sourceDestroyed': [True] * 5,
            'compilationDestroyed': [True] * 8,
        }
        if actual != expected:
            raise SystemExit(f'FAIL: expected {expected!r}, got {actual!r}')
        print('PASS ch17-module-model: 33 endpoint observations and 6 specific refusals')


if __name__ == '__main__':
    main()
