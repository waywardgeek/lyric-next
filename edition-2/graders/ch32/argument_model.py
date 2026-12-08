#!/usr/bin/env python3
"""Retained real-model dependency refusal/retirement probe; Python owns verdicts.

The adapter observes real compiler objects through test-only partial members.
It does not replace their constructors, relationship operations, or destruction.
Usage: argument_model.py DOTNET CANDIDATE_ROOT
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape
from relationship_parameters import CONTRACT, PROGRAM

EXPECTED = {
    'live-type-dependency-detach-refused-without-mutation': True,
    'type-retirement-detaches-instance-arguments': True,
}
SOURCE = r'''
using System;
using System.Collections.Generic;
using System.Text.Json;
namespace Lyric;

internal sealed partial class Compilation
{
    internal SemanticAnalysis ProbeAnalysis() => Analysis!;
}
internal sealed partial class SemanticAnalysis
{
    internal MultiClassInstantiation ProbeInstance() => MultiClassInstantiations[0];
}
internal sealed partial class SemanticType
{
    internal int ProbeDependencyCount() => MultiClassArguments.Count;
    internal bool ProbeContains(MultiClassArgument argument) => MultiClassArguments.Contains(argument);
}
internal static class ArgumentModelContract
{
    private static void Main()
    {
        var compilation = new Compilation();
        var file = new SourceFile(compilation, "argument-model", System.Text.Encoding.UTF8.GetBytes(@"FIXTURE"));
        Diagnostic? diagnostic = file.Parse(false);
        if (diagnostic is null)
        {
            diagnostic = compilation.Check(true);
        }
        if (diagnostic is not null)
        {
            throw new InvalidOperationException($"Model fixture did not compile: {diagnostic}");
        }
        SemanticAnalysis analysis = compilation.ProbeAnalysis();
        MultiClassInstantiation instance = analysis.ProbeInstance();
        MultiClassArgument argument = instance.ArgumentAt(2);
        SemanticType type = argument.Type!;
        int before = type.ProbeDependencyCount();
        bool refused = false;
        try
        {
            type.RemoveMultiClassArgument(argument);
        }
        catch (InvalidOperationException)
        {
            refused = true;
        }
        bool unchanged = refused && !instance.Destroyed && !argument.Destroyed
            && argument.Instantiation == instance && argument.Type == type
            && type.ProbeDependencyCount() == before && type.ProbeContains(argument)
            && instance.ArgumentAt(2) == argument;

        // Do not invoke teardown on a candidate that already corrupted the model.
        // Report the failed observation; process termination reclaims the probe.
        if (!unchanged)
        {
            Console.WriteLine(JsonSerializer.Serialize(new Dictionary<string, bool>
            {
                ["live-type-dependency-detach-refused-without-mutation"] = false,
                ["type-retirement-detaches-instance-arguments"] = false,
            }));
            return;
        }

        // Canonical dependency destruction must retire the actual instance.
        type.Destroy();
        bool retired = type.Destroyed && instance.Destroyed && argument.Destroyed
            && argument.Type is null && argument.Instantiation is null
            && instance.ArgumentCount() == 0 && type.ProbeDependencyCount() == 0;
        var observations = new Dictionary<string, bool>
        {
            ["live-type-dependency-detach-refused-without-mutation"] = unchanged,
            ["type-retirement-detaches-instance-arguments"] = retired,
        };
        Console.WriteLine(JsonSerializer.Serialize(observations));
        compilation.Destroy();
    }
}
'''

def main():
    if len(sys.argv) != 3:
        raise SystemExit('usage: argument_model.py DOTNET CANDIDATE_ROOT')
    sdk = sys.argv[1]
    root = Path(sys.argv[2]).resolve(strict=True)
    if not (root / 'compiler/Lyric.csproj').is_file():
        raise SystemExit('candidate root must contain compiler/Lyric.csproj')
    fixture_program = PROGRAM[:PROGRAM.index('func main')]
    fixture_program += 'func main() { var graph = Graph(); graph.destroy() }'
    fixture = (CONTRACT + fixture_program).replace('"', '""')
    with tempfile.TemporaryDirectory(prefix='lyric-argument-model-') as temporary:
        folder = Path(temporary)
        (folder / 'Probe.cs').write_text(SOURCE.replace('FIXTURE', fixture))
        (folder / 'NuGet.Config').write_text('<configuration><packageSources><clear /></packageSources></configuration>')
        compiler = escape(str(root / 'compiler'))
        (folder / 'Probe.csproj').write_text(f'''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
<LangVersion>14</LangVersion><Nullable>enable</Nullable><ImplicitUsings>disable</ImplicitUsings>
<TreatWarningsAsErrors>true</TreatWarningsAsErrors><StartupObject>Lyric.ArgumentModelContract</StartupObject>
</PropertyGroup><ItemGroup><Compile Include="{compiler}/**/*.cs"
Exclude="{compiler}/bin/**;{compiler}/obj/**" /></ItemGroup></Project>''')
        environment = dict(os.environ, DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        subprocess.run([sdk, 'build', 'Probe.csproj', '-c', 'Release', '--nologo', '--tl:off',
                        '--configfile', str(folder / 'NuGet.Config')], cwd=folder,
                       env=environment, check=True, timeout=180)
        result = subprocess.run([sdk, str(folder / 'bin/Release/net10.0/Probe.dll')],
                                cwd=root, env=environment, timeout=60,
                                text=True, capture_output=True)
        if result.returncode != 0:
            raise ValueError(f"model observer exit {result.returncode}: {result.stderr}")
        if result.stderr:
            raise ValueError('model observer emitted unexpected stderr: ' + result.stderr)
        if json.loads(result.stdout) != EXPECTED:
            raise ValueError('unexpected model observations: ' + result.stdout)
        for name in EXPECTED:
            print('PASS ' + name)
        print('2/2 argument dependency observations passed')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
