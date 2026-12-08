#!/usr/bin/env python3
"""Public scope-IR contract. Python grades observations and emitted C, not C# assertions.
Usage: python3 graders/ch16/scope_ir.py DOTNET CANDIDATE_ROOT
Requires the offline .NET 10 SDK and clang; uses only disposable build artifacts.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

ADAPTER = r'''
using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
namespace Lyric;
internal sealed partial class Compilation
{
    internal IrProgram ScopeProbeIr() { return Analysis!.Ir!; }
}
internal static class ScopeProbe
{
    static string? Failure(Action action)
    {
        try { action(); return null; }
        catch (Exception error) { return error.GetType().Name + ": " + error.Message; }
    }
    static int Main(string[] args)
    {
        Compilation compilation = new();
        try
        {
            SourceFile source = new(compilation, "scope.ly", System.Text.Encoding.UTF8.GetBytes("""
    func main() {
        var payload = "owned"
        var answer = 1u32
        while true {
            answer = 2u32
            while true {
                answer = 3u32
                break
            }
            answer = 4u32
            break
        }
        if answer == 4u32 { print("4") } else if answer == 3u32 { print("3") } else { print("wrong") }
    }
    """));
            Diagnostic? diagnostic = source.Parse(false) ?? compilation.Check(true)
                ?? compilation.LowerIr();
            if (diagnostic is not null) { Console.Error.WriteLine(diagnostic); return 2; }
            IrProgram program = compilation.ScopeProbeIr();
            IrFunction function = program.FunctionAt(0);
            List<IrNode> loops = new();
            for (int index = 0; index < function.NodeCount(); index += 1)
            {
                IrNode node = function.NodeAt(index);
                if (node.Kind == IrKind.While) { loops.Add(node); }
            }
            Dictionary<IrNode, IrNode> scopes = new();
            Dictionary<IrNode, IrNode> leaves = new();
            // Move the real checked body into a one-shot boundary. Conditions have
            // no effects here; the probe explicitly retires their subtrees below.
            foreach (IrNode loop in loops)
            {
                IrNode scope = new(function, IrKind.Scope, origin: loop.Origin);
                IrNode body = loop.ChildAt(1);
                loop.RemoveChild(body);
                scope.AddChild(body);
                loop.Parent!.ReplaceChild(loop, scope);
                scopes.Add(loop, scope);
            }
            List<IrNode> breaks = new();
            for (int index = 0; index < function.NodeCount(); index += 1)
            {
                IrNode node = function.NodeAt(index);
                if (node.Kind == IrKind.Break) { breaks.Add(node); }
            }
            foreach (IrNode transfer in breaks)
            {
                IrNode oldTarget = transfer.Target!;
                IrNode leave = new(function, IrKind.Leave, origin: transfer.Origin);
                transfer.Parent!.ReplaceChild(transfer, leave);
                scopes[oldTarget].AddTransfer(leave);
                leaves.Add(scopes[oldTarget], leave);
                transfer.Destroy();
            }
            foreach (IrNode loop in loops)
            {
                // Tree edges are weak; retire the unused condition arena explicitly.
                List<IrNode> retired = new() { loop.ChildAt(0) };
                for (int index = 0; index < retired.Count; index += 1)
                {
                    IrNode node = retired[index];
                    for (int child = 0; child < node.ChildCount(); child += 1)
                    {
                        retired.Add(node.ChildAt(child));
                    }
                }
                for (int index = retired.Count - 1; index >= 0; index -= 1)
                {
                    retired[index].Destroy();
                }
                loop.Destroy();
            }
            void Validate()
            {
                program.ValidateStructure();
                program.ValidateOperations();
                program.ValidateExecution();
            }
            Dictionary<string, object?> observations = new();
            observations.Add("nested", Failure(Validate));
            using (StreamWriter writer = new(Path.Combine(args[0], "nested.c")))
            {
                compilation.EmitIrC(writer);
            }
            IrNode outer = scopes[loops[0]];
            IrNode inner = scopes[loops[1]];
            IrNode innerLeave = leaves[inner];
            inner.RemoveTransfer(innerLeave);
            outer.AddTransfer(innerLeave);
            observations.Add("outer-exit", Failure(Validate));
            using (StreamWriter writer = new(Path.Combine(args[0], "outer.c")))
            {
                compilation.EmitIrC(writer);
            }
            outer.RemoveTransfer(innerLeave);
            inner.AddTransfer(innerLeave);
            // A natural completion is legal too; remove both terminating leaves.
            innerLeave.Destroy();
            leaves[outer].Destroy();
            observations.Add("fallthrough", Failure(Validate));
            using (StreamWriter writer = new(Path.Combine(args[0], "fallthrough.c")))
            {
                compilation.EmitIrC(writer);
            }
            IrNode invalidContinue = new(function, IrKind.Continue);
            observations.Add("refused-continue", Failure(() => inner.AddTransfer(invalidContinue)));
            observations.Add("refusal-unchanged", invalidContinue.Target is null);
            invalidContinue.Destroy();
            IrNode detached = new(function, IrKind.Scope);
            IrNode badLeave = new(function, IrKind.Leave);
            inner.ChildAt(0).AddChild(badLeave);
            detached.AddTransfer(badLeave);
            observations.Add("nonancestor", Failure(program.ValidateStructure));
            badLeave.Destroy();
            detached.Destroy();
            observations.Add("restored", Failure(Validate));
            // Values declared inside a scope cannot be used after that scope.
            IrNode hidden = new(function, IrKind.Constant, result: IrResult.Value,
                type: inner.ChildAt(0).ChildAt(0).Type,
                literal: new IrLiteral(new System.Numerics.BigInteger(9)));
            inner.ChildAt(0).AddChild(hidden);
            IrNode use = new(function, IrKind.Copy, result: IrResult.Value, type: hidden.Type);
            _ = new IrOperand(use, hidden);
            function.Body!.InsertAfter(outer, use);
            observations.Add("private-value", Failure(program.ValidateExecution));
            use.Destroy();
            hidden.Destroy();
            observations.Add("restored-again", Failure(Validate));
            IrNode? holder = null;
            for (int index = 0; index < function.NodeCount(); index += 1)
            {
                IrNode node = function.NodeAt(index);
                if (node.Kind == IrKind.Local && node.Symbol?.Name == "payload")
                {
                    holder = node;
                }
            }
            IrNode move = new(function, IrKind.Move, result: IrResult.Value, type: holder!.Type);
            _ = new IrOperand(move, holder);
            IrNode earlyExit = new(function, IrKind.Leave);
            inner.AddTransfer(earlyExit);
            IrNode store = new(function, IrKind.Store);
            _ = new IrOperand(store, holder);
            _ = new IrOperand(store, move);
            inner.ChildAt(0).AddChild(move);
            inner.ChildAt(0).AddChild(earlyExit);
            inner.ChildAt(0).AddChild(store);
            observations.Add("pending-structure", Failure(program.ValidateStructure));
            observations.Add("pending-operations", Failure(program.ValidateOperations));
            observations.Add("pending-transfer", Failure(program.ValidateExecution));
            store.Destroy();
            earlyExit.Destroy();
            move.Destroy();
            observations.Add("pending-restored", Failure(Validate));
            IrNode doomed = new(function, IrKind.Scope);
            IrNode incoming = new(function, IrKind.Leave);
            doomed.AddTransfer(incoming);
            doomed.Destroy();
            observations.Add("destroy-detaches", incoming.Target is null);
            incoming.Destroy();
            Console.WriteLine(JsonSerializer.Serialize(observations));
            return 0;
        }
        finally
        {
            compilation.Destroy();
        }
    }
}
'''


def run(command, **kwargs):
    result = subprocess.run(command, text=True, capture_output=True, timeout=180, **kwargs)
    if result.returncode:
        raise RuntimeError(f'{command!r}: exit {result.returncode}\n{result.stdout}{result.stderr}')
    return result


def main():
    dotnet, candidate = sys.argv[1:]
    root = Path(candidate).resolve()
    with tempfile.TemporaryDirectory(prefix='lyric-scope-ir-') as directory:
        work = Path(directory)
        (work / 'Probe.cs').write_text(ADAPTER)
        files = [p for p in (root / 'compiler').rglob('*.cs') if not {'bin', 'obj'} & set(p.parts)]
        includes = '\n'.join(f'<Compile Include="{escape(str(p))}" />' for p in files)
        (work / 'Probe.csproj').write_text(f'''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
<LangVersion>14.0</LangVersion><Nullable>enable</Nullable><EnableDefaultCompileItems>false</EnableDefaultCompileItems>
<StartupObject>Lyric.ScopeProbe</StartupObject></PropertyGroup>
<ItemGroup>{includes}<Compile Include="Probe.cs" /></ItemGroup></Project>''')
        (work / 'NuGet.Config').write_text('<configuration><packageSources><clear /></packageSources></configuration>')
        environment = dict(os.environ, DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        run([dotnet, 'build', str(work / 'Probe.csproj'), '--nologo', '--tl:off'], env=environment)
        result = run([dotnet, str(work / 'bin/Debug/net10.0/Probe.dll'), str(work)], env=environment)
        actual = json.loads(result.stdout)
        expected = {
            'nested': None, 'outer-exit': None, 'fallthrough': None,
            'refused-continue': 'InvalidOperationException: Cannot attach Transfer relationship.', 'refusal-unchanged': True,
            'nonancestor': 'InvalidOperationException: Invalid IR structure: transfer must target an enclosing compatible boundary.', 'restored': None,
            'private-value': 'InvalidOperationException: Invalid IR execution: operand definition has not executed.', 'restored-again': None,
            'destroy-detaches': True,
            'pending-structure': None, 'pending-operations': None,
            'pending-transfer': 'InvalidOperationException: Invalid IR execution: boundary transfer abandons or consumes pending transfers.',
            'pending-restored': None,
        }
        if actual != expected or any(type(actual[k]) is not type(v) for k, v in expected.items()):
            raise AssertionError((actual, expected))
        for case, output in [('nested', '4'), ('outer', '3'), ('fallthrough', '4')]:
            for optimization in ['-O0', '-O2']:
                executable = work / 'program'
                run(['clang', '-std=c11', optimization, str(work / f'{case}.c'), '-o', str(executable)])
                result = run([str(executable)])
                if result.stdout != output or result.stderr:
                    raise AssertionError((case, optimization, result.stdout, result.stderr))
        print('PASS scope IR: 14 model observations; 6 emitted-C executions')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
