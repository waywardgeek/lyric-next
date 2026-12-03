#!/usr/bin/env python3
"""Retained native-pointer model checks. C# observes; Python owns verdicts."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

SOURCE = r'''
using System;
using System.Collections.Generic;
using System.Text.Json;
namespace Lyric;
internal sealed partial class SemanticType
{
    internal int ObservedPointerUses() { return NativePointerUses.Count; }
}
internal static class PointerModelProbe
{
    private static readonly Dictionary<object, int> identities = new();
    private static int Id(object item)
    {
        if (!identities.TryGetValue(item, out int id))
        {
            id = identities.Count + 1;
            identities.Add(item, id);
        }
        return id;
    }
    private static void Observe(string name, object? value)
    {
        Console.WriteLine(JsonSerializer.Serialize(new { name, value }));
    }
    private static void Attempt(string name, Action action)
    {
        string? error = null;
        try { action(); }
        catch (Exception exception) { error = exception.GetType().FullName; }
        Observe(name, error);
    }
    public static void Main()
    {
        var compilation = new Compilation();
        var analysis = new SemanticAnalysis(compilation);
        var scalar = analysis.ScalarType(ScalarKind.I32);
        var pointer = analysis.NativePointerType(scalar);
        Observe("identity", new[] { Id(pointer), Id(analysis.NativePointerType(scalar)) });
        Observe("kind", pointer.Kind.ToString());
        Observe("component", new[] { Id(scalar), Id(pointer.Element!) });
        Observe("scalar-classification", pointer.Scalar.ToString());
        Observe("reverse", scalar.ObservedPointerUses());
        Attempt("duplicate", () => new SemanticType(analysis, SemanticTypeKind.NativePointer,
            ScalarKind.Unit, scalar, null));
        Observe("reverse-after-duplicate", scalar.ObservedPointerUses());
        var otherCompilation = new Compilation();
        var other = new SemanticAnalysis(otherCompilation);
        Attempt("foreign", () => analysis.NativePointerType(other.ScalarType(ScalarKind.I32)));
        Observe("reverse-after-refusal", scalar.ObservedPointerUses());
        pointer.Destroy();
        Observe("detach", new[] { pointer.Destroyed, pointer.IsUnlinked(), scalar.Destroyed });
        Observe("reverse-after-detach", scalar.ObservedPointerUses());
        var replacement = analysis.NativePointerType(scalar);
        Observe("recreation", new[] { Id(pointer), Id(replacement) });
        var array = analysis.ArrayType(replacement);
        scalar.Destroy();
        Observe("cascade", new[] { scalar.Destroyed, replacement.Destroyed, array.Destroyed });
        Observe("unlinked", new[] { scalar.IsUnlinked(), replacement.IsUnlinked(), array.IsUnlinked() });
        Attempt("retired", () => analysis.NativePointerType(scalar));
        // Declaration retirement invalidates incomplete identity and every dependent type.
        var opaqueCompilation = new Compilation();
        SourceFile opaqueSource = new(opaqueCompilation, "opaque.ly",
            System.Text.Encoding.UTF8.GetBytes("extern \"C\" opaque Directory;"));
        Observe("opaque-parse", opaqueSource.Parse(false)?.ToString());
        Observe("opaque-check", opaqueCompilation.Check(false)?.ToString());
        SemanticSymbol declaration = opaqueSource.SyntaxRoot()!.ChildAt(0).DeclaredSymbol!;
        SemanticAnalysis opaqueAnalysis = declaration.Scope!.Analysis!;
        SemanticType opaque = opaqueAnalysis.OpaqueType(declaration);
        Observe("opaque-canonical", ReferenceEquals(opaque, opaqueAnalysis.OpaqueType(declaration)));
        SemanticType handle = opaqueAnalysis.NativePointerType(opaque);
        SemanticType handles = opaqueAnalysis.ArrayType(handle);
        declaration.Destroy();
        Observe("opaque-cascade", new[] { opaque.Destroyed, handle.Destroyed, handles.Destroyed });
        Observe("opaque-unlinked", new[] { opaque.IsUnlinked(), handle.IsUnlinked(), handles.IsUnlinked() });
        opaqueCompilation.Destroy();
        compilation.Destroy();
        otherCompilation.Destroy();
    }
}
'''

EXPECTED = {
    'opaque-parse': None,
    'opaque-check': None,
    'opaque-canonical': True,
    'opaque-cascade': [True, True, True],
    'opaque-unlinked': [True, True, True],
    'kind': 'NativePointer',
    'scalar-classification': 'Unit',
    'reverse': 1,
    'duplicate': 'System.InvalidOperationException',
    'reverse-after-duplicate': 1,
    'foreign': 'System.InvalidOperationException',
    'reverse-after-refusal': 1,
    'detach': [True, True, False],
    'reverse-after-detach': 0,
    'cascade': [True, True, True],
    'unlinked': [True, True, True],
    'retired': 'System.InvalidOperationException',
}
IDENTITIES = {'identity': True, 'component': True, 'recreation': False}


def main():
    if len(sys.argv) not in (3, 4):
        raise SystemExit('usage: pointer_model.py DOTNET CANDIDATE_ROOT [Debug|Release]')
    sdk = sys.argv[1]
    root = Path(sys.argv[2]).resolve(strict=True)
    configuration = sys.argv[3] if len(sys.argv) == 4 else 'Debug'
    if configuration not in ('Debug', 'Release'):
        raise SystemExit('configuration must be Debug or Release')
    if not (root / 'compiler/Lyric.csproj').is_file():
        raise SystemExit('candidate root must contain compiler/Lyric.csproj')
    with tempfile.TemporaryDirectory(prefix='lyric-pointer-model-') as temporary:
        folder = Path(temporary)
        (folder / 'Probe.cs').write_text(SOURCE)
        (folder / 'NuGet.Config').write_text('<configuration><packageSources><clear /></packageSources></configuration>')
        compiler = escape(str(root / 'compiler'))
        (folder / 'Probe.csproj').write_text(f'''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
<LangVersion>14</LangVersion><Nullable>enable</Nullable><ImplicitUsings>disable</ImplicitUsings>
<TreatWarningsAsErrors>true</TreatWarningsAsErrors><StartupObject>Lyric.PointerModelProbe</StartupObject>
</PropertyGroup><ItemGroup><Compile Include="{compiler}/**/*.cs"
Exclude="{compiler}/bin/**;{compiler}/obj/**" /></ItemGroup></Project>''')
        environment = dict(os.environ, DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        subprocess.run([sdk, 'build', 'Probe.csproj', '-c', configuration,
                        '--nologo', '--tl:off', '--configfile', str(folder / 'NuGet.Config')],
                       cwd=folder, env=environment, check=True, timeout=180)
        result = subprocess.run([sdk, str(folder / 'bin' / configuration / 'net10.0/Probe.dll')],
                                cwd=root, env=environment, check=True, timeout=60,
                                text=True, capture_output=True)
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
        print(f'{len(observations)}/{len(observations)} native-pointer model observations passed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
