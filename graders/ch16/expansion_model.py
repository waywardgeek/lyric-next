#!/usr/bin/env python3
"""Public generator-expansion lifecycle contract. Python grades raw model observations.
Usage: python3 graders/ch16/expansion_model.py DOTNET CANDIDATE_ROOT
Requires the offline .NET 10 SDK; no source generator is executed.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

ADAPTER = r'''using System;
using System.Collections.Generic;
using System.Text;
using System.Text.Json;
namespace Lyric;
internal static class ExpansionProbe
{
    static IEnumerable<SyntaxNode> Walk(SyntaxNode root)
    {
        Stack<SyntaxNode> pending = new();
        pending.Push(root);
        while (pending.Count != 0)
        {
            SyntaxNode node = pending.Pop();
            yield return node;
            for (int i = node.ChildCount() - 1; i >= 0; i--)
            {
                pending.Push(node.ChildAt(i));
            }
        }
    }

    static string? Failure(Action action)
    {
        try
        {
            action();
            return null;
        }
        catch (Exception exception)
        {
            return exception.GetType().Name + ": " + exception.Message;
        }
    }

    static int Main()
    {
        Dictionary<string, object?> report = new();
        foreach (string retirement in new[] { "expansion", "declaration", "scope", "clone", "producer", "site", "analysis" })
        {
            Compilation compilation = new();
            try
            {
                SourceFile source = new(compilation, "expansion.ly", Encoding.UTF8.GetBytes("""
func producer() -> u32 { return 3u32 }
func first<T>() { for value in producer() { print("unused") } }
func second<T>() { for value in producer() { print("unused") } }
func yielded<T>() -> gen T { yield 0 }
func referenced<T>() -> ref T { return 0 }
func main() {}
"""));
                Diagnostic? diagnostic = source.Parse(false) ?? compilation.Check(true);
                if (diagnostic is not null)
                {
                    Console.Error.WriteLine($"{diagnostic.Code} {diagnostic.Line}:{diagnostic.Column}: {diagnostic.Message}");
                    return 2;
                }
                SemanticSymbol? selected = null;
                foreach (SyntaxNode node in Walk(source.SyntaxRoot()!))
                {
                    if (node.DeclaredSymbol?.Name == "producer")
                    {
                        selected = node.DeclaredSymbol;
                    }
                }
                if (retirement == "expansion")
                {
                    foreach (SyntaxNode node in Walk(source.SyntaxRoot()!))
                    {
                        SemanticSymbol? symbol = node.DeclaredSymbol;
                        if (symbol is null || symbol.Name is not ("producer" or "yielded" or "referenced"))
                        {
                            continue;
                        }
                        SyntaxNode? yielded = symbol.GeneratorYieldSyntax();
                        report["yield-query-" + symbol.Name] = yielded is not null;
                        if (yielded is not null)
                        {
                            report["yield-query-type"] = yielded.Source!.SourceText(yielded.TextOffset, yielded.TextLength);
                        }
                    }
                }
                SemanticSymbol producer = selected!;
                SemanticAnalysis analysis = producer.Scope!.Analysis!;
                List<SyntaxNode> sites = new();
                foreach (SyntaxNode node in Walk(source.SyntaxRoot()!))
                {
                    if (node.Kind == SyntaxKind.For)
                    {
                        sites.Add(node);
                    }
                }
                GeneratorExpansion first = new(sites[0], producer);
                GeneratorExpansion second = new(sites[1], producer);
                SemanticSymbol declaration = new(producer.Scope!, first.Root(), producer.Name, SymbolKind.Function,
                    producer.Type, false, expansion: first);
                SemanticSymbol otherDeclaration = new(producer.Scope!, second.Root(), producer.Name, SymbolKind.Function,
                    producer.Type, false, expansion: second);
                SemanticScope scope = new(declaration);
                SemanticScope otherScope = new(otherDeclaration);
                SemanticScope childScope = new(analysis, scope);
                SyntaxNode clone = first.Root();
                if (retirement == "expansion")
                {
                    report["distinct-syntax"] = clone != second.Root() && clone != producer.Declaration;
                    report["distinct-declarations"] = declaration != otherDeclaration;
                    report["lexical-producer"] = producer.Scope!.Lookup(producer.Name) == producer;
                    report["scope-owners"] = scope.ExpansionOwner == first && childScope.ExpansionOwner == first;
                    report["site-links"] = sites[0].Expansion == first && first.Site == sites[0];
                    report["duplicate-site"] = Failure(() => new GeneratorExpansion(sites[0], producer));
                    report["duplicate-unchanged"] = sites[0].Expansion == first && !first.Destroyed;
                    report["sealed-syntax"] = Failure(() => clone.RemoveChild(clone.ChildAt(0)));
                    report["sealed-unchanged"] = clone.ChildCount() == producer.Declaration!.ChildCount();
                }
                switch (retirement)
                {
                    case "expansion": first.Destroy(); break;
                    case "declaration": declaration.Destroy(); break;
                    case "scope": childScope.Destroy(); break;
                    case "clone": clone.Destroy(); break;
                    case "producer": producer.Destroy(); break;
                    case "site": sites[0].Destroy(); break;
                    case "analysis": analysis.Destroy(); break;
                }
                report[retirement + "-retired"] = first.Destroyed && declaration.Destroyed
                    && scope.Destroyed && childScope.Destroyed && clone.Destroyed;
                report[retirement + "-detached"] = first.Site is null && first.Producer is null
                    && first.Analysis is null && first.Declaration is null && sites[0].Expansion is null;
                report[retirement + "-producer-retired"] = producer.Destroyed;
                report[retirement + "-other-retired"] = second.Destroyed;
                // Idempotence is part of logical destruction; GC is not the cleanup.
                first.Destroy();
            }
            finally
            {
                compilation.Destroy();
            }
        }
        Console.WriteLine(JsonSerializer.Serialize(report));
        return 0;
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
    with tempfile.TemporaryDirectory(prefix='lyric-expansion-model-') as directory:
        work = Path(directory)
        (work / 'Probe.cs').write_text(ADAPTER)
        files = [p for p in (root / 'compiler').rglob('*.cs') if not {'bin', 'obj'} & set(p.parts)]
        includes = '\n'.join(f'<Compile Include="{escape(str(p))}" />' for p in files)
        (work / 'Probe.csproj').write_text(f'''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
<LangVersion>14.0</LangVersion><Nullable>enable</Nullable><EnableDefaultCompileItems>false</EnableDefaultCompileItems>
<StartupObject>Lyric.ExpansionProbe</StartupObject></PropertyGroup>
<ItemGroup>{includes}<Compile Include="Probe.cs" /></ItemGroup></Project>''')
        (work / 'NuGet.Config').write_text('<configuration><packageSources><clear /></packageSources></configuration>')
        environment = dict(os.environ, DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        run([dotnet, 'build', str(work / 'Probe.csproj'), '--nologo', '--tl:off'], env=environment)
        result = run([dotnet, str(work / 'bin/Debug/net10.0/Probe.dll'), str(work)], env=environment)
        actual = json.loads(result.stdout)
        expected = {
            "yield-query-producer": False,
            "yield-query-yielded": True,
            "yield-query-referenced": False,
            "yield-query-type": "T",
            'distinct-syntax': True, 'distinct-declarations': True,
            'lexical-producer': True, 'scope-owners': True, 'site-links': True,
            'duplicate-site': 'InvalidOperationException: Invalid generator expansion parents.',
            'duplicate-unchanged': True,
            'sealed-syntax': 'InvalidOperationException: Published derived syntax is structurally fixed.',
            'sealed-unchanged': True,
        }
        for retirement in ['expansion', 'declaration', 'scope', 'clone', 'producer', 'site', 'analysis']:
            expected[retirement + '-retired'] = True
            expected[retirement + '-detached'] = True
            expected[retirement + '-producer-retired'] = retirement in ['producer', 'site', 'analysis']
            expected[retirement + '-other-retired'] = retirement in ['producer', 'site', 'analysis']
        if actual != expected or any(type(actual[k]) is not type(v) for k, v in expected.items()):
            raise AssertionError((actual, expected))
        print(f'PASS expansion model: {len(expected)} lifecycle observations; no generator execution')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
