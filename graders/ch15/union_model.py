#!/usr/bin/env python3
"""Compile real compiler sources with a bounded canonical-union lifecycle probe.

Run: python3 graders/ch15/union_model.py /path/to/dotnet CANDIDATE_ROOT [Debug|Release]
No packages or production test APIs are added. NuGet sources are explicitly empty.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

SOURCE = r'''
using System;
namespace Lyric;
// Test-only access to the actual owned analysis. No production inspection API.
internal sealed partial class Compilation
{
    internal IrProgram UnionContractIr()
    {
        return Analysis!.Ir!;
    }
}
internal static class UnionModelContract
{
    // Probe-local serialization IDs are not model identities or a compiler cache.
    private static readonly System.Collections.Generic.Dictionary<object, int> ids =
        new(System.Collections.Generic.ReferenceEqualityComparer.Instance);
    private static int Id(object value)
    {
        if (!ids.TryGetValue(value, out int id))
        {
            id = ids.Count + 1;
            ids.Add(value, id);
        }
        return id;
    }
    private static void Observe(string name, object? value)
    {
        Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(new { name, value }));
    }
    // Report any outcome; Python, not this adapter, decides which is required.
    private static void Capture(Action operation, string name)
    {
        string? outcome = null;
        try
        {
            operation();
        }
        catch (Exception error)
        {
            outcome = error.GetType().FullName;
        }
        Observe(name, outcome);
    }
    private static void CheckOperations()
    {
        Compilation compiled = new();
        try
        {
            string text = "func main() { let item:i32|bool = 42; match item { number:i32 => { assert(number==42) }; flag:bool => { assert(flag) } } }";
            SourceFile source = new(compiled, "union-contract.ly", System.Text.Encoding.UTF8.GetBytes(text));
            Observe("ir.parse", source.Parse(false)?.ToString());
            Observe("ir.check", compiled.Check(true)?.ToString());
            Observe("ir.lower", compiled.LowerIr()?.ToString());
            IrProgram program = compiled.UnionContractIr();
            program.ValidateStructure();
            program.ValidateOperations();
            program.ValidateExecution();
            IrNode? value = null;
            for (int f = 0; f < program.FunctionCount(); f += 1)
            {
                IrFunction function = program.FunctionAt(f);
                for (int n = 0; n < function.NodeCount(); n += 1)
                {
                    if (function.NodeAt(n).Kind == IrKind.UnionValue)
                    {
                        value = function.NodeAt(n);
                    }
                }
            }
            Observe("ir.construction-kind", value?.Kind.ToString());
            SemanticType union = value!.Type!;
            SemanticType boolean = program.Analysis!.ScalarType(ScalarKind.Bool);
            SemanticType integer = program.Analysis.ScalarType(ScalarKind.I32);
            int integerIndex = SemanticTypes.UnionAlternativeIndex(integer, union);
            void Corrupt(IrKind kind, int index, SemanticType result, IrNode operand, string contract)
            {
                IrNode invalid = new(value.Function!, kind, result: IrResult.Value,
                    type: result, origin: value.Origin, literal: new IrLiteral(index));
                try
                {
                    value.Parent!.InsertAfter(value, invalid);
                    _ = new IrOperand(invalid, operand);
                    Capture(() => program.ValidateOperations(), contract);
                }
                finally
                {
                    invalid.Destroy();
                }
                program.ValidateStructure();
                program.ValidateOperations();
            }
            Corrupt(IrKind.UnionPayload, -1, integer, value, "Negative union index must reject.");
            Corrupt(IrKind.UnionPayload, union.ComponentCount(), integer, value, "Past-end union index must reject.");
            Corrupt(IrKind.UnionPayload, integerIndex, boolean, value, "Extraction type must match alternative.");
            Corrupt(IrKind.UnionIs, integerIndex, integer, value, "Tag test must return bool.");
            int booleanIndex = SemanticTypes.UnionAlternativeIndex(boolean, union);
            Corrupt(IrKind.UnionValue, booleanIndex, union, value.OperandAt(0).Definition!, "Construction payload must match alternative.");
        }
        finally
        {
            compiled.Destroy();
        }
    }
    private static void CheckOwnedOperations()
    {
        Compilation compiled = new();
        try
        {
            string text = "func main() { let item:[u8]|bool = \"abc\"; match item { bytes:[u8] => { print(bytes) }; flag:bool => {} } }";
            SourceFile source = new(compiled, "owned-union-contract.ly", System.Text.Encoding.UTF8.GetBytes(text));
            Observe("owned.parse", source.Parse(false)?.ToString());
            Observe("owned.check", compiled.Check(true)?.ToString());
            Observe("owned.lower", compiled.LowerIr()?.ToString());
            IrProgram program = compiled.UnionContractIr();
            IrNode? construction = null;
            bool hasCleanup = false;
            for (int f = 0; f < program.FunctionCount(); f += 1)
            {
                IrFunction function = program.FunctionAt(f);
                for (int n = 0; n < function.NodeCount(); n += 1)
                {
                    IrNode node = function.NodeAt(n);
                    if (node.Kind == IrKind.UnionValue)
                    {
                        construction = node;
                    }
                    if (node.Kind == IrKind.DropUnion)
                    {
                        hasCleanup = true;
                    }
                }
            }
            Observe("owned.construction-kind", construction?.Kind.ToString());
            Observe("owned.cleanup-present", hasCleanup);
            IrNode value = construction!;
            IrNode move = value.OperandAt(0).Definition!;
            Observe("owned.input-kind", move.Kind.ToString());
            IrNode invalid = new(value.Function!, IrKind.UnionValue, result: IrResult.Value,
                type: value.Type, origin: value.Origin, literal: value.Literal);
            try
            {
                value.Parent!.InsertAfter(value, invalid);
                // Bypass only the transfer, retaining the real payload type and tag.
                _ = new IrOperand(invalid, move.OperandAt(0).Definition!);
                Capture(() =>
                {
                    program.ValidateStructure();
                    program.ValidateOperations();
                    program.ValidateExecution();
                }, "Owned union construction without transfer must reject.");
            }
            finally
            {
                invalid.Destroy();
            }
            program.ValidateStructure();
            program.ValidateOperations();
            program.ValidateExecution();
        }
        finally
        {
            compiled.Destroy();
        }
    }
    private static int Main()
    {
        Compilation compilation = new();
        Compilation otherCompilation = new();
        try
        {
            SemanticAnalysis analysis = new(compilation);
            SemanticAnalysis other = new(otherCompilation);
            SemanticType integer = analysis.ScalarType(ScalarKind.I32);
            SemanticType boolean = analysis.ScalarType(ScalarKind.Bool);
            SemanticType bytes = analysis.ArrayType(analysis.ScalarType(ScalarKind.U8));
            SemanticType union = analysis.UnionType(new[] { integer, boolean });
            Observe("union.kind", union.Kind.ToString());
            Observe("union.default", SemanticTypes.HasDefaultValue(union));
            SemanticType containingTuple = analysis.TupleType(new[] { union, integer });
            Observe("tuple.default", SemanticTypes.HasDefaultValue(containingTuple));
            Observe("array.default", SemanticTypes.HasDefaultValue(analysis.ArrayType(containingTuple)));
            Observe("identity.reorder", new[] { Id(analysis.UnionType(new[] { boolean, integer })), Id(union) });
            Observe("identity.flatten", new[] { Id(analysis.UnionType(new[] { union, integer, boolean })), Id(union) });
            Observe("identity.singleton", new[] { Id(analysis.UnionType(new[] { integer, integer })), Id(integer) });
            SemanticType wider = analysis.UnionType(new[] { bytes, union });
            Observe("identity.nested", new[] { Id(wider), Id(analysis.UnionType(new[] { boolean, bytes, integer })) });
            Observe("wider.components", wider.ComponentCount());
            SemanticType tuple = analysis.TupleType(new[] { integer, boolean });
            Observe("identity.tuple-order", new[] { Id(tuple), Id(analysis.TupleType(new[] { boolean, integer })) });
            Capture(() => analysis.UnionType(Array.Empty<SemanticType>()), "Empty union must reject.");
            Capture(() => analysis.UnionType(new[] { integer, other.ScalarType(ScalarKind.Bool) }), "Foreign alternative must reject.");
            Observe("identity.after-refusal", new[] { Id(analysis.UnionType(new[] { integer, boolean })), Id(union) });
            // Retiring a container removes dependencies without deleting alternatives.
            union.Destroy();
            Observe("retire.container", new[] { union.IsUnlinked(), integer.Destroyed, boolean.Destroyed });
            Observe("retire.wider-destroyed", wider.Destroyed);
            SemanticType recreated = analysis.UnionType(new[] { boolean, integer });
            Observe("identity.recreated", new[] { Id(recreated), Id(union) });
            Observe("recreated.destroyed", recreated.Destroyed);
            // Retiring an alternative cascades to every dependent container.
            integer.Destroy();
            Observe("cascade.destroyed", new[] { recreated.Destroyed, wider.Destroyed, tuple.Destroyed });
            Observe("cascade.unlinked", new[] { recreated.IsUnlinked(), wider.IsUnlinked(), tuple.IsUnlinked() });
            Capture(() => analysis.UnionType(new[] { integer, boolean }), "Retired alternative must reject.");
            Observe("cascade.peer-destroyed", new[] { boolean.Destroyed, bytes.Destroyed });
            CheckOperations();
            CheckOwnedOperations();
            return 0;
        }
        finally
        {
            compilation.Destroy();
            otherCompilation.Destroy();
        }
    }
}
'''


# Public expected observations. The C# adapter only constructs/exercises real
# objects and serializes results; all verdicts and identity comparisons are here.
EXPECTED = {'ir.parse': None,
 'ir.check': None,
 'ir.lower': None,
 'owned.parse': None,
 'owned.check': None,
 'owned.lower': None,
 'ir.construction-kind': 'UnionValue',
 'Negative union index must reject.': 'System.InvalidOperationException',
 'Past-end union index must reject.': 'System.InvalidOperationException',
 'Extraction type must match alternative.': 'System.InvalidOperationException',
 'Tag test must return bool.': 'System.InvalidOperationException',
 'Construction payload must match alternative.': 'System.InvalidOperationException',
 'Owned union construction without transfer must reject.': 'System.InvalidOperationException',
 'Empty union must reject.': 'System.InvalidOperationException',
 'Foreign alternative must reject.': 'System.InvalidOperationException',
 'Retired alternative must reject.': 'System.InvalidOperationException',
 'owned.construction-kind': 'UnionValue',
 'owned.cleanup-present': True,
 'owned.input-kind': 'Move',
 'union.kind': 'Union',
 'union.default': False,
 'tuple.default': False,
 'array.default': True,
 'wider.components': 3,
 'retire.container': [True, False, False],
 'retire.wider-destroyed': False,
 'recreated.destroyed': False,
 'cascade.destroyed': [True, True, True],
 'cascade.unlinked': [True, True, True],
 'cascade.peer-destroyed': [False, False]}
IDENTITIES = {'identity.reorder': 'equal',
 'identity.flatten': 'equal',
 'identity.singleton': 'equal',
 'identity.nested': 'equal',
 'identity.tuple-order': 'different',
 'identity.after-refusal': 'equal',
 'identity.recreated': 'different'}


def same_value(actual, expected):
    """Compare JSON values without Python's bool/int equality coercion."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, list):
        if len(actual) != len(expected):
            return False
        return all(same_value(a, e) for a, e in zip(actual, expected))
    return actual == expected


def compare_observations(text):
    observations = {}
    for line in text.splitlines():
        record = json.loads(line)
        if set(record) != {'name', 'value'} or record['name'] in observations:
            raise ValueError('malformed or duplicate model observation')
        observations[record['name']] = record['value']
    required = set(EXPECTED) | set(IDENTITIES)
    if set(observations) != required:
        missing = sorted(required - set(observations))
        extra = sorted(set(observations) - required)
        raise ValueError(f'model observation coverage mismatch: missing={missing}, extra={extra}')
    for name, expected in EXPECTED.items():
        actual = observations[name]
        if not same_value(actual, expected):
            raise ValueError(f'{name}: expected {expected!r}, received {actual!r}')
    for name, relation in IDENTITIES.items():
        pair = observations[name]
        if not isinstance(pair, list) or len(pair) != 2 or any(type(x) is not int or x <= 0 for x in pair):
            raise ValueError(f'{name}: expected two positive probe-local object IDs')
        equal = pair[0] == pair[1]
        if equal != (relation == 'equal'):
            raise ValueError(f'{name}: expected {relation} identities, received {pair!r}')
    return len(required)


def main():
    if len(sys.argv) not in (3, 4):
        raise SystemExit('usage: union_model.py DOTNET CANDIDATE_ROOT [Debug|Release]')
    sdk = sys.argv[1]
    root = Path(sys.argv[2]).resolve(strict=True)
    configuration = sys.argv[3] if len(sys.argv) > 3 else 'Debug'
    if configuration not in ('Debug', 'Release'):
        raise SystemExit('configuration must be Debug or Release')
    if not (root / 'compiler' / 'Lyric.csproj').is_file():
        raise SystemExit('candidate root must contain compiler/Lyric.csproj')
    with tempfile.TemporaryDirectory(prefix='lyric-union-model-') as temporary:
        folder = Path(temporary)
        (folder / 'Probe.cs').write_text(SOURCE)
        (folder / 'NuGet.Config').write_text('<configuration><packageSources><clear /></packageSources></configuration>')
        compiler = escape(str(root / 'compiler'))
        (folder / 'Probe.csproj').write_text(f'''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
<LangVersion>14</LangVersion><Nullable>enable</Nullable><ImplicitUsings>disable</ImplicitUsings>
<TreatWarningsAsErrors>true</TreatWarningsAsErrors><StartupObject>Lyric.UnionModelContract</StartupObject>
</PropertyGroup><ItemGroup><Compile Include="{compiler}/**/*.cs"
Exclude="{compiler}/bin/**;{compiler}/obj/**" /></ItemGroup></Project>''')
        environment = dict(os.environ, DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        subprocess.run([sdk, 'build', 'Probe.csproj', '-c', configuration,
                        '--nologo', '--tl:off', '--configfile', str(folder / 'NuGet.Config')],
                       cwd=folder, env=environment, check=True, timeout=180)
        result = subprocess.run([sdk, str(folder / 'bin' / configuration / 'net10.0' / 'Probe.dll')],
                                cwd=root, env=environment, check=True, timeout=60,
                                text=True, capture_output=True)
        if result.stderr:
            raise ValueError(f'model adapter emitted unexpected stderr: {result.stderr}')
        count = compare_observations(result.stdout)
        print(f'{count}/{count} canonical union and IR observations passed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
