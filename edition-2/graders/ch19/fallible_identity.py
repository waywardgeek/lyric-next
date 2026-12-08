#!/usr/bin/env python3
"""Retained library-load rollback/retry checks against the real candidate model."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from xml.sax.saxutils import escape

# This adapter observes real relationships; Python owns all expected results.
ADAPTER = r'''
using System.Text.Json;
namespace Lyric;
internal sealed partial class Compilation
{
    internal SemanticType ProbeReturn(string name)
    {
        return Analysis!.FindPackage("main")!.Scope!.LookupMember(name)!.Type!;
    }
}
internal static class LibraryLifecycleProbe
{
    public static void Main(string[] args)
    {
        var compilation = new Compilation();
        try
        {
            Diagnostic? diagnostic = compilation.LoadProgram(args[0], args[1])
                ?? compilation.Check(false);
            if (diagnostic is not null)
            {
                throw new Exception(diagnostic.ToString());
            }
            SemanticType status = compilation.ProbeReturn("status");
            SemanticType number = compilation.ProbeReturn("number");
            SemanticType done = compilation.ProbeReturn("done");
            SemanticType plain = compilation.ProbeReturn("plain");
            SemanticType box = compilation.ProbeReturn("box");
            bool canonicalStatus = SemanticTypes.IsStatus(status);
            bool canonicalResult = ReferenceEquals(
                SemanticTypes.ResultValueType(number), plain);
            bool unitResult = ReferenceEquals(
                SemanticTypes.ResultValueType(done), compilation.ProbeReturn("plainUnit"));
            bool controls = !SemanticTypes.IsStatus(plain)
                && !SemanticTypes.IsStatus(number)
                && SemanticTypes.ResultValueType(status) is null
                && SemanticTypes.ResultValueType(box) is null;
            compilation.Destroy();
            bool retired = !SemanticTypes.IsStatus(status)
                && SemanticTypes.ResultValueType(number) is null;
            Console.Write(JsonSerializer.Serialize(new {
                canonicalStatus, canonicalResult, unitResult, controls, retired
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

        put('program/main.ly', """
enum Box<T> { Ok(value:T), Err(error:Status) }
func status() -> Status { return Status.ok() }
func number() -> Result<i32> { return Result<i32>.Ok(7) }
func done() -> Result<unit> { return Result<unit>.Ok(()) }
func plain() -> i32 { return 7 }
func plainUnit() {}
func box() -> Box<i32> { return Box<i32>.Ok(7) }
""")
        # The production build combines ordinary library sources with the
        # authoritative Ryu port. Load the same composition without changing
        # the candidate tree; older candidates need only their own stdlib.
        candidate = args.candidate_root.resolve()
        library = work / 'stdlib'
        shutil.copytree(candidate / 'stdlib', library)
        ryu = candidate / 'third_party/ryu/src'
        if ryu.is_dir():
            shutil.copytree(ryu, library / 'ryu', dirs_exist_ok=True)
        observed = run([args.dotnet, str(assembly), str(work / 'program'),
                        str(library)])
        assert not observed.stderr, observed.stderr
        value = json.loads(observed.stdout)
        expected = dict(canonicalStatus=True, canonicalResult=True,
                        unitResult=True, controls=True, retired=True)
        assert value == expected, value
        print('PASS canonical fallible identities: 5 observations')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
