#!/usr/bin/env python3
"""Retained program-discovery checks; expectations live outside the candidate."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from xml.sax.saxutils import escape

ADAPTER = r'''
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
namespace Lyric;
internal sealed partial class Compilation
{
    internal object ObserveDiscovery(string root)
    {
        return new {
            sources = Sources.Select(source => new {
                path = Path.GetRelativePath(root, source.Path),
                module = Path.GetRelativePath(root, source.Module!.DirectoryPath),
                imports = source.Imports.Select(module => Path.GetRelativePath(root, module.DirectoryPath)).Order().ToArray()
            }).OrderBy(source => source.path).ToArray(),
            modules = Modules.Select(module => Path.GetRelativePath(root, module.DirectoryPath)).Order().ToArray()
        };
    }
}
internal static class DiscoveryProbe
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
                Diagnostic? result = compilation.LoadProgram(args[0]);
                if (result is not null)
                {
                    diagnostic = new { path = Path.GetRelativePath(args[1], result.SourcePath), code = result.Code };
                }
            }
            catch (IOException exception)
            {
                error = exception.GetType().Name;
            }
            Console.WriteLine(JsonSerializer.Serialize(new {
                diagnostic, error, graph = compilation.ObserveDiscovery(args[1])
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
    candidate = args.candidate_root.resolve()
    with tempfile.TemporaryDirectory(prefix='lyric-discovery-') as temporary:
        work = Path(temporary)
        env = dict(os.environ, DOTNET_CLI_HOME=str(work / 'home'),
                   NUGET_PACKAGES=str(work / 'packages'),
                   DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        (work / 'NuGet.Config').write_text('<configuration><packageSources><clear /></packageSources></configuration>')
        compiler = escape(str(candidate / 'compiler'))
        (work / 'Probe.csproj').write_text(f'''<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<TargetFramework>net10.0</TargetFramework><OutputType>Exe</OutputType><LangVersion>14</LangVersion>
<Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings><EnableDefaultCompileItems>false</EnableDefaultCompileItems>
<StartupObject>Lyric.DiscoveryProbe</StartupObject></PropertyGroup><ItemGroup>
<Compile Include="{compiler}/**/*.cs" Exclude="{compiler}/bin/**;{compiler}/obj/**" />
<Compile Include="Probe.cs" /></ItemGroup></Project>''')
        (work / 'Probe.cs').write_text(ADAPTER)

        def run(command):
            result = subprocess.run(command, cwd=work, env=env, text=True,
                                    capture_output=True, timeout=180)
            if result.returncode != 0:
                raise AssertionError(result.stdout + result.stderr)
            return result.stdout

        run([args.dotnet, 'build', 'Probe.csproj', '--nologo', '--tl:off', '-v:q'])
        assembly = work / 'bin/Debug/net10.0/Probe.dll'
        root = work / 'program'

        def put(relative, text):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

        def observe(input_path):
            return json.loads(run([args.dotnet, str(assembly), str(input_path), str(root)]))

        def source(path, module, imports):
            return dict(path=path, module=module, imports=imports)

        put('main.ly', 'import "common"\nimport "left"\n')
        put('other.ly', '')
        put('common/a.ly', 'import "left"\n')
        put('left/b.ly', 'import "common"\nimport "common"\n')
        put('ignored/bad.ly', 'not a valid declaration !!!')
        expected = dict(diagnostic=None, error=None, graph=dict(
            modules=['.', 'common', 'left'], sources=[
                source('common/a.ly', 'common', ['left']),
                source('left/b.ly', 'left', ['common']),
                source('main.ly', '.', ['common', 'left']),
                source('other.ly', '.', [])]))
        assert observe(root) == expected, 'directory closure/cycle/root-relative discovery'
        expected['graph']['sources'].pop()
        assert observe(root / 'main.ly') == expected, 'single-file isolation'
        put('common/a.ly', 'not a valid declaration !!!')
        result = observe(root)
        assert result == dict(diagnostic=dict(path='common/a.ly', code='LYC201'),
                              error=None, graph=dict(modules=[], sources=[])), result
        put('common/a.ly', '')
        put('main.ly', 'import "missing"\n')
        result = observe(root)
        assert result == dict(diagnostic=None, error='DirectoryNotFoundException',
                              graph=dict(modules=[], sources=[])), result
        print('PASS: 4 discovery scenarios (closure, single file, parse rollback, I/O rollback)')


if __name__ == '__main__':
    main()
