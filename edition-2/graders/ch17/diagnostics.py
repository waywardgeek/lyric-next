#!/usr/bin/env python3
"""Retained ch17-diagnostics: source provenance survives multi-source teardown.

Usage: python3 graders/ch17/diagnostics.py --candidate-root PATH --dotnet PATH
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
using System.Text.Json;
namespace Lyric;
internal static class SourceDiagnosticProbe
{
    public static void Main()
    {
        Compilation compilation = new Compilation();
        Diagnostic? first;
        Diagnostic? second;
        Diagnostic? valid;
        try
        {
            SourceFile good = new SourceFile(compilation, "common/good.ly", Array.Empty<byte>());
            SourceFile bad = new SourceFile(compilation, "parser/first.ly", new byte[] { 0xff });
            SourceFile later = new SourceFile(compilation, "checker/second.ly", new byte[] { 10, 0xff });
            valid = good.Scan(null);
            first = bad.Scan(null);
            second = later.Scan(null);
        }
        finally
        {
            compilation.Destroy();
        }
        // Diagnostics deliberately outlive their source objects.
        Console.WriteLine(JsonSerializer.Serialize(new
        {
            Valid = valid is null,
            First = new { first!.SourcePath, first.Code, first.ByteOffset, first.Line, first.Column },
            Second = new { second!.SourcePath, second.Code, second.ByteOffset, second.Line, second.Column }
        }));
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
    with tempfile.TemporaryDirectory(prefix='lyric-ch17-diagnostics-') as directory:
        work = Path(directory)
        includes = '\n'.join(f'<Compile Include="{escape(str(p), {chr(34): "&quot;"})}" />'
                             for p in sources)
        (work / 'Probe.cs').write_text(ADAPTER)
        (work / 'Probe.csproj').write_text(f'''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
<LangVersion>14.0</LangVersion><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings>
<EnableDefaultCompileItems>false</EnableDefaultCompileItems>
<StartupObject>Lyric.SourceDiagnosticProbe</StartupObject></PropertyGroup>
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
            'Valid': True,
            'First': {'SourcePath': 'parser/first.ly', 'Code': 'LYC001', 'ByteOffset': 0, 'Line': 1, 'Column': 1},
            'Second': {'SourcePath': 'checker/second.ly', 'Code': 'LYC001', 'ByteOffset': 1, 'Line': 2, 'Column': 1},
        }
        if actual != expected:
            raise SystemExit(f'FAIL: expected {expected!r}, got {actual!r}')
        print('PASS ch17-diagnostics: valid source and two independent diagnostic origins after teardown')


if __name__ == '__main__':
    main()
