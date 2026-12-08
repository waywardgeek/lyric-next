#!/usr/bin/env python3
"""Retained native-pointer model checks. C# observes; Python owns verdicts."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

SOURCE = r'''using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using System.Text.Json;
namespace Lyric;
internal static class FormatterModelProbe
{
    private static void Main()
    {
        Compilation compilation = new();
        Compilation other = new();
        Dictionary<string, object> result = new();
        try
        {
            SourceFile source = new(compilation, "probe.ly", Array.Empty<byte>());
            SourceFile foreignSource = new(other, "foreign.ly", Array.Empty<byte>());
            SyntaxNode syntax = new(source, SyntaxKind.String, 0, 0);
            SyntaxNode foreignSyntax = new(foreignSource, SyntaxKind.String, 0, 0);
            SemanticAnalysis analysis = new(compilation, false);
            SemanticAnalysis foreignAnalysis = new(other, false);
            SemanticScope scope = new(analysis, null);
            SemanticSymbol formatter = new(scope, null, "formatter", SymbolKind.Function, null, false);
            SemanticFact fact = new(analysis, syntax, analysis.ScalarType(ScalarKind.U8), null);
            SemanticFact foreignFact = new(foreignAnalysis, foreignSyntax, foreignAnalysis.ScalarType(ScalarKind.U8), null);
            IList uses = (IList)typeof(SemanticSymbol).GetField("FormatterUses", BindingFlags.Instance | BindingFlags.NonPublic)!.GetValue(formatter)!;
            formatter.AddFormatterUse(fact);
            result["attached"] = fact.Formatter == formatter && uses.Count == 1 && uses.Contains(fact);
            bool refused = false;
            try { formatter.AddFormatterUse(foreignFact); }
            catch (InvalidOperationException) { refused = true; }
            result["cross_analysis_atomic"] = refused && foreignFact.Formatter == null && uses.Count == 1;
            refused = false;
            try { formatter.AddFormatterUse(fact); }
            catch (InvalidOperationException) { refused = true; }
            result["duplicate_atomic"] = refused && fact.Formatter == formatter && uses.Count == 1;
            formatter.RemoveFormatterUse(fact);
            result["detached"] = fact.Formatter == null && uses.Count == 0 && !fact.Destroyed;
            formatter.AddFormatterUse(fact);
            fact.Destroy();
            result["fact_destroy_detaches"] = fact.Formatter == null && uses.Count == 0 && syntax.Fact == null;
            SemanticFact replacement = new(analysis, syntax, analysis.ScalarType(ScalarKind.U8), null);
            formatter.AddFormatterUse(replacement);
            formatter.Destroy();
            result["formatter_destroy_invalidates"] = replacement.Destroyed && replacement.Formatter == null && syntax.Fact == null && uses.Count == 0;
        }
        finally
        {
            other.Destroy();
            compilation.Destroy();
        }
        foreach (var observation in result) { Console.WriteLine(JsonSerializer.Serialize(new { name = observation.Key, value = observation.Value })); }
    }
}'''

EXPECTED = {name: True for name in ('attached', 'cross_analysis_atomic', 'duplicate_atomic', 'detached', 'fact_destroy_detaches', 'formatter_destroy_invalidates')}
IDENTITIES = {}


def main():
    if len(sys.argv) not in (3, 4):
        raise SystemExit('usage: formatter_model.py DOTNET CANDIDATE_ROOT [Debug|Release]')
    sdk = sys.argv[1]
    root = Path(sys.argv[2]).resolve(strict=True)
    configuration = sys.argv[3] if len(sys.argv) == 4 else 'Debug'
    if configuration not in ('Debug', 'Release'):
        raise SystemExit('configuration must be Debug or Release')
    if not (root / 'compiler/Lyric.csproj').is_file():
        raise SystemExit('candidate root must contain compiler/Lyric.csproj')
    with tempfile.TemporaryDirectory(prefix='lyric-formatter-model-') as temporary:
        folder = Path(temporary)
        (folder / 'Probe.cs').write_text(SOURCE)
        (folder / 'NuGet.Config').write_text('<configuration><packageSources><clear /></packageSources></configuration>')
        compiler = escape(str(root / 'compiler'))
        (folder / 'Probe.csproj').write_text(f'''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
<LangVersion>14</LangVersion><Nullable>enable</Nullable><ImplicitUsings>disable</ImplicitUsings>
<TreatWarningsAsErrors>true</TreatWarningsAsErrors><StartupObject>Lyric.FormatterModelProbe</StartupObject>
</PropertyGroup><ItemGroup><Compile Include="{compiler}/**/*.cs"
Exclude="{compiler}/bin/**;{compiler}/obj/**" /></ItemGroup></Project>''')
        environment = dict(os.environ, DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        subprocess.run([sdk, 'build', 'Probe.csproj', '-c', configuration,
                        '--nologo', '--tl:off', '--configfile', str(folder / 'NuGet.Config')],
                       cwd=folder, env=environment, check=True, timeout=180)
        result = subprocess.run([sdk, str(folder / 'bin' / configuration / 'net10.0/Probe.dll')],
                                cwd=root, env=environment, check=False, timeout=60,
                                text=True, capture_output=True)
        if result.returncode != 0:
            raise SystemExit(f"observer failed ({result.returncode}): {result.stderr}")
        if result.stderr:
            raise ValueError(f'unexpected observer stderr: {result.stderr}')
        observations = {}
        for line in result.stdout.splitlines():
            record = json.loads(line)
            if set(record) != {'name', 'value'} or record['name'] in observations:
                raise ValueError('malformed or duplicate observation')
            observations[record['name']] = record['value']
        if set(observations) != set(EXPECTED) | set(IDENTITIES):
            raise ValueError('observation coverage mismatch')
        for name, expected in EXPECTED.items():
            if json.dumps(observations[name]) != json.dumps(expected):
                raise ValueError(f'{name}: expected {expected!r}, got {observations[name]!r}')
        for name, equal in IDENTITIES.items():
            pair = observations[name]
            if (not isinstance(pair, list) or len(pair) != 2
                    or any(type(value) is not int or value <= 0 for value in pair)
                    or (pair[0] == pair[1]) != equal):
                raise ValueError(f'{name}: unexpected identity observation {pair!r}')
        print(f'{len(observations)}/{len(observations)} formatter model observations passed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
