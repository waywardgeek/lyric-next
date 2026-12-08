#!/usr/bin/env python3
"""Retained package-collection checks; Python owns semantic expectations."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from xml.sax.saxutils import escape

ADAPTER = r'''
using System;
using System.Linq;
using System.Text.Json;
namespace Lyric;
internal sealed partial class Compilation
{
    internal object ObserveClasses()
    {
        var rows = new System.Collections.Generic.List<object>();
        foreach (SourceFile source in Sources)
        {
            SyntaxNode root = source.SyntaxRoot()!;
            for (int index = 0; index < root.ChildCount(); index += 1)
            {
                SyntaxNode node = root.ChildAt(index);
                if (node.Kind != SyntaxKind.Class || node.DeclaredSymbol is null) continue;
                SemanticSymbol symbol = node.DeclaredSymbol;
                rows.Add(new {
                    name = symbol.Name,
                    declarations = symbol.Declarations.Count,
                    reciprocal = symbol.Declarations.All(item =>
                        ReferenceEquals(item.DeclaredSymbol, symbol)),
                    contains = symbol.Declarations.Contains(node)
                });
            }
        }
        return rows;
    }

    internal object ObserveDeclarationRetirement()
    {
        var declarations = new System.Collections.Generic.List<SyntaxNode>();
        var symbols = new System.Collections.Generic.List<SemanticSymbol>();
        foreach (SourceFile source in Sources)
        {
            SyntaxNode? root = source.SyntaxRoot();
            if (root is null) continue;
            for (int index = 0; index < root.ChildCount(); index += 1)
            {
                SyntaxNode node = root.ChildAt(index);
                if (node.Kind != SyntaxKind.Class || node.DeclaredSymbol is null) continue;
                declarations.Add(node);
                symbols.Add(node.DeclaredSymbol);
            }
        }
        GenericSpecialization[] specializations = Analysis?.ObserveSpecializations() ?? [];
        SyntaxNode[] derivedNodes = specializations.SelectMany(item => item.ObserveNodes()).ToArray();
        bool bodyLinksAttached = specializations.All(item => item.ImplementationRoot is null
            || item.Declaration?.Implementation == item.ImplementationRoot);
        Destroy();
        return new {
            symbolsDetached = symbols.All(symbol => symbol.Declarations.Count == 0),
            syntaxDetached = declarations.All(node => node.DeclaredSymbol is null),
            bodyLinksAttached,
            specializationsDetached = specializations.All(item => item.Analysis is null
                && item.Declaration is null && item.ImplementationRoot is null && item.ObserveNodes().Length == 0),
            derivedNodesDetached = derivedNodes.All(node => node.Specialization is null
                && node.DeclaredSymbol is null && node.ImplementedSymbol is null)
        };
    }

    internal object ObservePackages()
    {
        return Sources.Select(source => new {
            file = System.IO.Path.GetFileName(source.Path),
            package = source.Package?.Name,
            hasScope = source.Package?.Scope is not null
        }).ToArray();
    }
}
internal sealed partial class GenericSpecialization
{
    internal SyntaxNode[] ObserveNodes()
    {
        return Nodes.ToArray();
    }
}
internal sealed partial class SemanticAnalysis
{
    internal GenericSpecialization[] ObserveSpecializations()
    {
        return Specializations.ToArray();
    }
}
internal static class DiscoveryProbe
{
    private static void Main(string[] args)
    {
        Compilation compilation = new();
        try
        {
            Diagnostic? diagnostic = compilation.LoadProgram(args[0]);
            if (diagnostic is null)
            {
                diagnostic = compilation.Check(args.Length > 1, false);
            }
            if (diagnostic is null && args.Length > 1)
            {
                using var output = new StreamWriter(args[1]);
                diagnostic = compilation.EmitC(output, false, false);
            }
            object packages = compilation.ObservePackages();
            object classes = compilation.ObserveClasses();
            object retirement = compilation.ObserveDeclarationRetirement();
            Console.WriteLine(JsonSerializer.Serialize(new {
                code = diagnostic?.Code,
                message = diagnostic?.Message,
                offset = diagnostic?.ByteOffset,
                packages,
                classes,
                retirement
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
<Nullable>enable</Nullable><TreatWarningsAsErrors>true</TreatWarningsAsErrors><ImplicitUsings>enable</ImplicitUsings><EnableDefaultCompileItems>false</EnableDefaultCompileItems>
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
        cases = [
            ("distinct", {"a.ly": "package left\nfunc value() -> u32 { return 1u32; }\n",
                          "b.ly": "package right\nfunc value() -> u32 { return 2u32; }\n"},
             None, ["left", "right"]),
            ("shared", {"a.ly": "package lyric.core\nfunc value() -> u32 { return helper(); }\n",
                        "b.ly": "package lyric.core\nfunc helper() -> u32 { return 2u32; }\n"},
             None, ["lyric.core", "lyric.core"]),
            ("implicit", {"a.ly": "func value() -> u32 { return helper(); }\n",
                          "b.ly": "func helper() -> u32 { return 2u32; }\n"},
             None, ["main", "main"]),
            ("cross-package", {"a.ly": "package left\nfunc value() -> u32 { return helper(); }\n",
                               "b.ly": "package right\nfunc helper() -> u32 { return 2u32; }\n"},
             "LYC301", None),
        ]
        cases.append((
            "duplicate",
            {"a.ly": "package shared\nfunc value() -> u32 { return 1u32; }\n",
             "b.ly": "package shared\nfunc value() -> u32 { return 2u32; }\n"},
            "LYC302", None))
        cases.extend([
            ("enum-hidden-does-not-ambiguate", {
                "a.ly": 'import "helper"\nimport "bridge"\nfunc value() { let item = Token(); }\n',
                "helper/a.ly": 'enum Item { Token }\n',
                "bridge/a.ly": 'import "hidden"\nfunc bridge() {}\n',
                "hidden/a.ly": 'enum Hidden { Token }\n',
            }, None, None),
            ("enum-direct-import", {
                "a.ly": 'import "helper"\nfunc value() { let item = Token(); }\n',
                "helper/a.ly": 'enum Item { Token }\n',
            }, None, None),
            ("enum-nontransitive-import", {
                "a.ly": 'import "bridge"\nfunc value() { let item = Token(); }\n',
                "bridge/a.ly": 'import "helper"\nfunc bridge() {}\n',
                "helper/a.ly": 'enum Item { Token }\n',
            }, "LYC301", None),
            ("direct-import", {
                "a.ly": 'import "helper"\nfunc value() -> u32 { return helper(); }\n',
                "helper/a.ly": 'func helper() -> u32 { return 7u32; }\n',
            }, None, None),
            ("nontransitive-import", {
                "a.ly": 'import "bridge"\nfunc value() -> u32 { return helper(); }\n',
                "bridge/a.ly": 'import "helper"\nfunc bridge() -> u32 { return helper(); }\n',
                "helper/a.ly": 'func helper() -> u32 { return 7u32; }\n',
            }, "LYC301", None),
            ("explicit-import", {
                "a.ly": 'import "bridge"\nimport "helper"\nfunc value() -> u32 { return helper(); }\n',
                "bridge/a.ly": 'import "helper"\nfunc bridge() -> u32 { return helper(); }\n',
                "helper/a.ly": 'func helper() -> u32 { return 7u32; }\n',
            }, None, None),
        ])
        # Paired controls ensure discovery succeeds in both cases; only the
        # caller's direct import changes availability of the generic declaration.
        for label, declaration, consumer in [
            ("generic", "func identity<T>(value:T) -> T { return value; }\n",
             "func consume() -> u32 { return identity(7u32); }\n"),
            ("generator", "func once<T>(value:T) -> gen T { yield value; }\n",
             "func consume() { for item in once(7u32) { let observed = item; } }\n"),
        ]:
            for direct in [False, True]:
                imports = 'import "bridge"\n'
                if direct:
                    imports += 'import "helper"\n'
                cases.append((
                    f"{label}-{'direct' if direct else 'nontransitive'}",
                    {
                        "a.ly": imports + consumer,
                        "bridge/a.ly": 'import "helper"\nfunc bridge() {}\n',
                        "helper/a.ly": declaration,
                    },
                    None if direct else "LYC301",
                    None,
                ))
        # Qualified types retain canonical identity while enforcing availability
        # and cross-package privacy. Alias spelling never supplies an import.
        public_type = "package library.model\npub enum Item { Token }\n"
        for label, header, type_name, declaration, expected in [
            ("qualified-public", 'import "library"\n', "library.model.Item", public_type, None),
            ("qualified-alias", 'import "library"\nalias library.model as m\n', "m.Item", public_type, None),
            ("qualified-private", 'import "library"\n', "library.model.Item",
             public_type.replace("pub enum", "enum"), "LYC301"),
            ("qualified-no-import", 'import "bridge"\n', "library.model.Item", public_type, "LYC301"),
            ("alias-no-import", 'import "bridge"\nalias library.model as m\n', "m.Item", public_type, "LYC301"),
            ("same-package-qualified-private", 'package library.model\nimport "library"\n',
             "library.model.Item", public_type.replace("pub enum", "enum"), None),
            ("duplicate-alias", 'import "library"\nalias library.model as m\nalias library.model as m\n',
             "m.Item", public_type, "LYC302"),
            ("ambiguous-alias", 'import "library"\nalias library.model as library\n',
             "library.Item", public_type, "LYC302"),
            ("qualified-generic", 'import "library"\n', "library.model.Box<u32>",
             "package library.model\npub enum Box<T> { Value(value:T) }\n", None),
            ("alias-generic", 'import "library"\nalias library.model as m\n', "m.Box<u32>",
             "package library.model\npub enum Box<T> { Value(value:T) }\n", None),
        ]:
            cases.append((label, {
                "a.ly": header + f"func consume(item: {type_name}) {{}}\n",
                "bridge/a.ly": 'import "library"\n',
                "library/a.ly": declaration,
            }, expected, None))
        cases.append(("qualified-variant-test", {
            "a.ly": 'import "library"\nfunc test(item: library.model.Item) -> bool { return item is library.model.Item.Token }\n',
            "library/a.ly": public_type,
        }, None, None))
        cases.append(("alias-variant-test", {
            "a.ly": 'import "library"\nalias library.model as m\nfunc test(item: m.Item) -> bool { return item is m.Item.Token }\n',
            "library/a.ly": public_type,
        }, None, None))
        cases.append(("private-variant-test-qualifier", {
            "a.ly": 'import "library"\nfunc test() -> bool { let item = library.model.make(); return item is library.model.Item.Token }\n',
            "library/a.ly": 'package library.model\nenum Item { Token }\npub func make() -> Item { return Item.Token }\n',
        }, "LYC301", None))
        cases.append(("unimported-variant-test-qualifier", {
            "a.ly": 'import "bridge"\nfunc test() -> bool { let item = library.model.make(); return item is library.model.Item.Token }\n',
            "bridge/a.ly": 'package library.model\nimport "library"\npub func make() -> Item { return Item.Token }\n',
            "library/a.ly": public_type,
        }, "LYC301", None))
        cases.append(("qualified-variant-pattern", {
            "a.ly": 'import "library"\nfunc test(item: library.model.Item) -> i32 { return match item { library.model.Item.Token => { 7i32 } } }\n',
            "library/a.ly": public_type,
        }, None, None))
        cases.append(("alias-variant-pattern", {
            "a.ly": 'import "library"\nalias library.model as m\nfunc test(item: m.Item) -> i32 { return match item { m.Item.Token => { 7i32 } } }\n',
            "library/a.ly": public_type,
        }, None, None))
        cases.append(("qualified-generic-variant-pattern", {
            "a.ly": 'import "library"\nalias library.model as m\nfunc test(item: m.Box<i32>) -> i32 { return match item { m.Box<i32>.Item(number) => { number } } }\n',
            "library/a.ly": 'package library.model\npub enum Box<T> { Item(value:T) }\n',
        }, None, None))
        cases.append(("public-empty-generic-enum", {
            "a.ly": "pub enum Empty<T> {}\n",
        }, "LYC304", None))
        cases.append(("public-empty-enum", {
            "a.ly": "pub enum Empty {}\n",
        }, "LYC304", None))
        cases.append(("alias-file-local", {
            "a.ly": 'import "library"\nalias library.model as m\n',
            "b.ly": 'import "library"\nfunc consume(item: m.Item) {}\n',
            "library/a.ly": public_type,
        }, "LYC301", None))
        # Calls must reuse canonical package resolution, not runtime receivers.
        for name, package, alias, call, exported, direct, expected in [
            ("qualified-call", "library", "", "library.answer()", True, True, None),
            ("dotted-call", "library.model", "", "library.model.answer()", True, True, None),
            ("alias-call", "library.model", "alias library.model as m\n", "m.answer()", True, True, None),
            ("private-call", "library", "", "library.answer()", False, True, "LYC301"),
            ("transitive-call", "library", "", "library.answer()", True, False, "LYC301"),
            ("alias-transitive-call", "library", "alias library as m\n", "m.answer()", True, False, "LYC301"),
        ]:
            imported = "library" if direct else "bridge"
            visibility = "pub " if exported else ""
            cases.append((name, {
                "a.ly": f'import "{imported}"\n{alias}func consume() -> u32 {{ return {call} }}\n',
                "bridge/a.ly": 'import "library"\n',
                "library/a.ly": f'package {package}\n{visibility}func answer() -> u32 {{ return 7u32 }}\n',
            }, expected, None))
        # Inference resolves parameter type names in the declaration file,
        # including its aliases, rather than treating a member as a bare name.
        for label, qualifier, alias in [
            ("qualified-generic-parameter-inference", "library.model", ""),
            ("alias-generic-parameter-inference", "m", "alias library.model as m\n"),
        ]:
            cases.append((label, {
                "a.ly": 'import "library"\n' + alias
                    + f"func extract<T>(item: {qualifier}.Box<T>) -> T {{ return match item {{ {qualifier}.Box<T>.Value(number) => {{ number }} }} }}\n"
                    + "func consume() -> u32 { return extract(library.model.Box<u32>.Value(7u32)) }\n",
                "library/a.ly": "package library.model\npub enum Box<T> { Value(value:T) }\n",
            }, None, None))
        # An importing application's package must not reserve a name in a library.
        cases.append(("unavailable-package-does-not-shadow-receiver", {
            "main.ly": 'package state\nimport "library"\nfunc consume() -> i32 { return library.read() }\n',
            "library/a.ly": 'package library\nstruct State { lower:i32 }\npub func read() -> i32 { let state=State { lower:7 }; return state.lower }\n',
        }, None, None))
        cases.append(("generic-inference-declaration-file-alias", {
            "a.ly": 'import "library"\nimport "helper"\nfunc consume() -> u32 { return helper.extract(library.model.Box<u32>.Value(7u32)) }\n',
            "helper/a.ly": 'package helper\nimport "library"\nalias library.model as local\npub func extract<T>(item:local.Box<T>) -> T { return match item { local.Box<T>.Value(number) => { number } } }\n',
            "library/a.ly": "package library.model\npub enum Box<T> { Value(value:T) }\n",
        }, None, None))
        cases.append(("generic-inference-caller-import-not-declaration-authority", {
            "a.ly": 'import "library"\nimport "helper"\nfunc consume() -> u32 { return helper.extract(library.model.Box<u32>.Value(7u32)) }\n',
            "helper/a.ly": 'package helper\nalias library.model as local\npub func extract<T>(item:local.Box<T>) -> T { return match item { local.Box<T>.Value(number) => { number } } }\n',
            "library/a.ly": "package library.model\npub enum Box<T> { Value(value:T) }\n",
        }, "LYC304", None))
        cases.append(("qualified-generic-call", {
            "a.ly": 'import "library"\nfunc consume() -> u32 { return library.identity(7u32) }\n',
            "library/a.ly": 'package library\npub func identity<T>(item: T) -> T { return item }\n',
        }, None, None))
        cases.append(("ambiguous-call-qualifier", {
            "a.ly": 'import "library"\nfunc consume(library: u32) -> u32 { return library.answer() }\n',
            "library/a.ly": 'package library\npub func answer() -> u32 { return 7u32 }\n',
        }, "LYC302", None))
        # Qualified constructors resolve the enum before selecting its variant.
        for name, imports, expression, public, expected in [
            ("enum-full", 'import "library"\n', "library.model.Color.Red()", True, None),
            ("enum-alias", 'import "library"\nalias library.model as m\n', "m.Color.Red()", True, None),
            ("enum-private", 'import "library"\n', "library.model.Color.Red()", False, "LYC301"),
            ("enum-indirect", 'import "bridge"\n', "library.model.Color.Red()", True, "LYC301"),
        ]:
            visibility = "pub " if public else ""
            cases.append((name, {
                "main.ly": imports + "func consume() { let color = " + expression + "; }\n",
                "library/types.ly": "package library.model\n" + visibility + "enum Color { Red }\n",
                "bridge/load.ly": 'import "library"\n',
            }, expected, None))

        for name, expression, public, expected in [
            ("enum-generic-full", "library.model.Box<i32>.Item(7i32)", True, None),
            ("enum-generic-alias", "m.Box<i32>.Item(7i32)", True, None),
            ("enum-generic-private", "m.Box<i32>.Item(7i32)", False, "LYC301"),
            ("enum-member-value", "m.Color.Red", True, None),
        ]:
            visibility = "pub " if public else ""
            cases.append((name, {
                "main.ly": 'import "library"\nalias library.model as m\nfunc consume() { let result = ' + expression + '; }\n',
                "library/types.ly": "package library.model\n" + visibility + "enum Box<T> { Item(value:T) }\npub enum Color { Red }\n",
            }, expected, None))

        for name, package, visibility, expected in [
            ("field-public", "consumer", "pub ", None),
            ("field-private", "consumer", "", "LYC301"),
            ("field-same-package-private", "library.model", "", None),
        ]:
            cases.append((name, {
                "main.ly": 'package ' + package + '\nimport "library"\n'
                    + 'func consume(item:library.model.Record) -> i32 { return item.value; }\n',
                "library/types.ly": 'package library.model\npub struct Record { '
                    + visibility + 'value:i32; }\n',
            }, expected, None))

        cases.append(("field-public-default", {
            "main.ly": 'package consumer\nimport "library"\n'
                'func consume(item:library.model.Record) -> i32 { return item.value; }\n',
            "library/types.ly": 'package library.model\npub struct Record { pub value:i32 = 7i32; }\n',
        }, None, None))

        for direct in (False, True):
            cases.append(("field-bridge-direct" if direct else "field-bridge-hidden", {
                "main.ly": 'package consumer\nimport "bridge"\n'
                    + ('import "library"\n' if direct else '')
                    + 'func consume() -> i32 { let item = library.model.make(); return item.value; }\n',
                "bridge/api.ly": 'package library.model\nimport "library"\n'
                    'pub func make() -> Record { return Record { value:7i32 }; }\n',
                "library/types.ly": 'package library.model\npub struct Record { pub value:i32; }\n',
            }, None if direct else "LYC301", None))

        # Explicit field binding requires access; omitted defaults belong to
        # the declaration and still initialize private storage.
        for suffix, package, visibility, expected in [
            ("public", "consumer", "pub ", None),
            ("private", "consumer", "", "LYC301"),
            ("same-package", "library.model", "", None),
        ]:
            cases.append(("construct-field-" + suffix, {
                "main.ly": 'package ' + package + '\nimport "library"\n'
                    'func consume() { let item = library.model.Record { value:7i32 }; }\n',
                "library/types.ly": 'package library.model\npub struct Record { '
                    + visibility + 'value:i32; }\n',
            }, expected, None))
            cases.append(("construct-class-" + suffix, {
                "main.ly": 'package ' + package + '\nimport "library"\n'
                    'func consume() { let item = library.model.Record(); }\n',
                "library/types.ly": 'package library.model\npub class Record { '
                    + visibility + 'func Record(self) {} }\n',
            }, expected, None))
        cases.append(("construct-private-default", {
            "main.ly": 'package consumer\nimport "library"\n'
                'func consume() { let item = library.model.Record {}; }\n',
            "library/types.ly": 'package library.model\n'
                'pub struct Record { value:i32=7i32; }\n',
        }, None, None))

        cases.append(("construct-private-required", {
            "main.ly": 'package consumer\nimport "library"\n'
                'func consume() { let item = library.model.Record {}; }\n',
            "library/types.ly": 'package library.model\n'
                'pub struct Record { value:i32; }\n',
        }, "LYC304", None))

        # Access follows the method declaration, not its receiver form.
        for kind in ("struct", "class"):
            for suffix, package, visibility, expected in [
                ("public", "consumer", "pub ", None),
                ("private", "consumer", "", "LYC301"),
                ("same-package", "library.model", "", None),
            ]:
                cases.append(("method-" + kind + "-" + suffix, {
                    "main.ly": 'package ' + package + '\nimport "library"\n'
                        'func consume(item:library.model.Record) -> i32 { return item.get(); }\n',
                    "library/types.ly": 'package library.model\npub ' + kind + ' Record { '
                        + visibility + 'func get(self) -> i32 { return 7i32; } }\n',
                }, expected, None))

        for direct in (False, True):
            cases.append(("method-static-direct" if direct else "method-static-hidden", {
                "main.ly": 'package library.model\nimport "bridge"\n'
                    + ('import "library"\n' if direct else '')
                    + 'func consume() -> i32 { return Record.get(); }\n',
                "bridge/api.ly": 'package library.model\nimport "library"\n',
                "library/types.ly": 'package library.model\nstruct Record { '
                    'func get() -> i32 { return 7i32; } }\n',
            }, None if direct else "LYC301", None))

        # Receiving a type through a bridge does not import its members.
        for direct in (False, True):
            cases.append(("method-bridge-" + str(direct), {
                "main.ly": 'package consumer\nimport "bridge"\n'
                    + ('import "library"\n' if direct else '')
                    + 'func consume() -> i32 { let item = library.model.make(); return item.get(); }\n',
                "bridge/make.ly": 'package library.model\nimport "library"\n'
                    'pub func make() -> Record { return Record {}; }\n',
                "library/types.ly": 'package library.model\npub struct Record { '
                    'pub func get(self) -> i32 { return 7i32; } }\n',
            }, None if direct else "LYC301", None))

        # A generic specialization must preserve the contract as well as its body.
        cases.append(("generic-separate-identity", {
            "a.ly": "func identity<T>(value:T) -> T;\n",
            "b.ly": "func identity<T>(value:T) -> T { return value; }\n",
            "main.ly": "func consume() -> i32 { return identity(7i32); }\n",
        }, None, None))

        # Header mismatches must reject even when the generic is never called.
        for label, body in (
            ("missing-types", "func identity(value:i32) -> i32 { return value; }"),
            ("type-name", "func identity<U>(value:U) -> U { return value; }"),
            ("type-arity", "func identity<T,U>(value:T) -> T { return value; }"),
            ("parameter-name", "func identity<T>(other:T) -> T { return other; }"),
            ("parameter-count", "func identity<T>() -> T { return 7i32; }"),
            ("reference-mode", "func identity<T>(value:ref T) -> T { return value; }"),
        ):
            cases.append(("generic-unused-" + label, {
                "a.ly": "func identity<T>(value:T) -> T;\n",
                "b.ly": body + "\n",
            }, "LYC342", None))
        for label, declaration, body, code in (
            ("parameter-type", "func identity<T>(value:T) -> T;",
             "func identity<T>(value:u32) -> T { return 7i32; }", "LYC342"),
            ("result-type", "func identity<T>(value:T) -> T;",
             "func identity<T>(value:T) -> u32 { return 7u32; }", "LYC342"),
            ("typeof-result", "func identity<T>(value:T) -> typeof(value);",
             "func identity<T>(value:T) -> typeof(value) { return value; }", None),
        ):
            cases.append(("generic-concrete-" + label, {
                "a.ly": declaration + "\n",
                "b.ly": body + "\n",
                "main.ly": "func consume() -> i32 { return identity(7i32); }\n",
            }, code, None))

        # Class bodies share the same contract/body identity as struct methods.
        for role, header, body in [
            ("method", "func get(self) -> i32;", "func Record.get(self) -> i32 { return 7i32; }"),
            ("constructor", "value:i32; func Record(self);", "func Record.Record(self) { self.value=7i32; }"),
            ("final", "final func finish(self);", "func Record.finish(self) {}"),
        ]:
            cases.append(("class-separate-" + role, {
                "a.ly": "class Record { " + header + " }\n",
                "b.ly": body + "\n",
            }, None, None))

        for label, files in [
            ("undeclared", {"a.ly": "class Record {}\nfunc Record.get(self) -> i32 { return 7i32; }\n"}),
            ("duplicate", {"a.ly": "class Record { func get(self) -> i32; }\nfunc Record.get(self) -> i32 { return 7i32; }\nfunc Record.get(self) -> i32 { return 8i32; }\n"}),
            ("renamed", {"a.ly": "class Record { func get(self, amount:i32) -> i32; }\nfunc Record.get(self, other:i32) -> i32 { return other; }\n"}),
            ("missing", {"a.ly": "class Record { func get(self) -> i32; }\n"}),
        ]:
            cases.append(("class-body-" + label, files, "LYC342", None))
        for direct in [False, True]:
            cases.append(("class-body-import-" + str(direct), {
                "main.ly": 'import "contract"\nimport "body"\n',
                "contract/a.ly": "class Record { func get(self) -> i32; }\n",
                "body/a.ly": ('import "contract"\n' if direct else '') +
                    "func Record.get(self) -> i32 { return 7i32; }\n",
            }, None if direct else "LYC301", None))

        # Loading the implementation elsewhere must not add a caller import obligation.
        cases.append(("method-separate-body-import", {
            "main.ly": 'package consumer\nimport "library"\n'
                'func consume(item:library.model.Record) -> i32 { return item.get(); }\n',
            "load.ly": 'package consumer\nimport "implementation"\n',
            "library/types.ly": 'package library.model\npub struct Record { '
                'pub func get(self) -> i32; }\n',
            "implementation/body.ly": 'package library.model\nimport "library"\n'
                'func Record.get(self) -> i32 { return 7i32; }\n',
        }, None, None))

        # Bodies need their own direct import of the contract, not the caller's.
        for method in [False, True]:
            for direct in [False, True]:
                declaration = ('pub struct Record { pub func get(self, amount:i32) -> i32; }'
                    if method else 'pub func seven(amount:i32) -> i32;')
                body = ('func Record.get(self, amount:i32) -> i32 { return amount; }'
                    if method else 'func seven(amount:i32) -> i32 { return amount; }')
                cases.append((f"body-import-{method}-{direct}", {
                    "main.ly": 'package consumer\nimport "library"\nimport "implementation"\n',
                    "library/a.ly": 'package library.model\n' + declaration + '\n',
                    "implementation/a.ly": 'package library.model\n'
                        + ('import "library"\n' if direct else '') + body + '\n',
                }, None if direct else "LYC301", None))

        # Top-level contracts and bodies are one callable, regardless of file order.
        for body_first in [False, True]:
            contract_file = "z.ly" if body_first else "a.ly"
            body_file = "a.ly" if body_first else "z.ly"
            cases.append(("function-body-order-" + str(body_first), {
                contract_file: 'func seven(value:i32) -> i32;\n',
                body_file: 'func seven(value:i32) -> i32 { return value; }\n',
                "main.ly": 'func use() -> i32 { return seven(7i32); }\n',
            }, None, None))
        cases.extend([
            ("function-body-missing", {"main.ly": 'func seven(value:i32) -> i32;\n'}, "LYC342", None),
            ("function-body-duplicate", {"main.ly": 'func seven(value:i32) -> i32;\n'
                'func seven(value:i32) -> i32 { return value; }\n'
                'func seven(value:i32) -> i32 { return value; }\n'}, "LYC342", None),
            ("function-body-renamed", {"main.ly": 'func seven(value:i32) -> i32;\n'
                'func seven(other:i32) -> i32 { return other; }\n'}, "LYC342", None),
            ("function-body-type", {"main.ly": 'func seven(value:i32) -> i32;\n'
                'func seven(value:u32) -> i32 { return 7i32; }\n'}, "LYC342", None),
        ])

        # Parameter spelling is part of the declaration/body agreement across modules.
        for renamed in [False, True]:
            parameter = "other" if renamed else "amount"
            cases.append(("method-body-name-" + str(renamed), {
                "main.ly": 'package consumer\nimport "library"\n'
                    'func consume(item:library.model.Record) -> i32 { return item.get(7i32); }\n',
                "load.ly": 'package consumer\nimport "implementation"\n',
                "library/types.ly": 'package library.model\npub struct Record { '
                    'pub func get(self, amount:i32) -> i32; }\n',
                "implementation/body.ly": 'package library.model\nimport "library"\n'
                    f'func Record.get(self, {parameter}:i32) -> i32 {{ return {parameter}; }}\n',
            }, "LYC342" if renamed else None, None))

        # Conditional inference previews must not grant member access. The
        # ordinary checker remains responsible for the located rejection.
        for member_kind, expression, declaration in [
            ("field", "item.value", "value:i32"),
            ("method", "item.get()", "func get(self) -> i32 { return 7i32; }"),
        ]:
            for public in (False, True):
                visibility = "pub " if public else ""
                cases.append((f"conditional-{member_kind}-{'public' if public else 'private'}", {
                    "a.ly": 'import "library"\n'
                        'func choose(item:library.model.Record, flag:bool) -> i32 { '
                        f'let result = if flag {{ {expression} }} else {{ 7i32 }}; '
                        'return result; }\n',
                    "library/a.ly": 'package library.model\npub struct Record { '
                        + visibility + declaration + ' }\n',
                }, None if public else "LYC301", None))

        cases.extend([
            ("class-contributions-one-identity", {
                "a.ly": 'class Record { left:i32; func Record(self) { self.left=3i32; self.right=4i32; } }\n',
                "b.ly": 'class Record { right:i32; func sum(self) -> i32 { return self.left+self.right; } }\n',
                "c.ly": 'func use(item:Record) -> i32 { return item.sum(); }\n',
            }, None, None),
            ("class-contributions-duplicate-field", {
                "a.ly": 'class Record { value:i32; }\n',
                "b.ly": 'class Record { value:i32; }\n',
            }, "LYC302", None),
            ("class-contributions-duplicate-method", {
                "a.ly": 'class Record { func get(self) -> i32 { return 1i32; } }\n',
                "b.ly": 'class Record { func get(self) -> i32 { return 2i32; } }\n',
            }, "LYC302", None),
        ])

        # Countedness is a class-wide header contract, independent of file order.
        for first, second, code in (
            ("value class", "value class", None),
            ("class", "value class", "LYC302"),
            ("value class", "class", "LYC302"),
        ):
            cases.append(("class-header-" + first + "-" + second, {
                "a.ly": first + " Record { left:i32; func Record(self) { self.left=3i32; self.right=4i32; } }\n",
                "b.ly": second + " Record { right:i32; func sum(self) -> i32 { return self.left+self.right; } }\n",
                "main.ly": "func consume() -> i32 { let item = Record(); return item.sum(); }\n",
            }, code, None))

        cases.append(("counted-contributions-reversed", {
            "a.ly": "value class Record { right:i32; func sum(self) -> i32 { return self.left+self.right; } }\n",
            "b.ly": "value class Record { left:i32; func Record(self) { self.left=3i32; self.right=4i32; } }\n",
            "main.ly": "func consume() -> i32 { let item=Record(); return item.sum(); }\n",
        }, None, None))
        cases.append(("counted-contributions-duplicate-field", {
            "a.ly": "value class Record { value:i32; }\n",
            "b.ly": "value class Record { value:i32; }\n",
        }, "LYC302", None))

        cases.append(("class-contributions-two-final-hooks", {
            "a.ly": 'class Record { final func first(self) {} }\n',
            "b.ly": 'class Record { final func second(self) {} }\n',
        }, "LYC333", None))

        for direct in (False, True):
            cases.append((f"class-contribution-member-{'direct' if direct else 'hidden'}", {
                "a.ly": 'import "later"\n' + ('import "first"\n' if direct else '')
                    + 'func use(item:library.model.Record) -> i32 { return item.get(); }\n',
                "first/a.ly": 'package library.model\npub class Record { '
                    'pub func get(self) -> i32 { return 7i32; } }\n',
                "later/a.ly": 'package library.model\nimport "first"\n'
                    'pub class Record {}\n',
            }, None if direct else "LYC301", None))
        cases.append(("class-contribution-later-import-exposes-identity", {
            "a.ly": 'import "first"\n',
            "b.ly": 'import "later"\nfunc use(item:library.model.Record) {}\n',
            "first/a.ly": 'package library.model\nclass Record {}\n',
            "later/a.ly": 'package library.model\npub class Record {}\n',
        }, None, None))

        for name, files, code, packages in cases:
            root = work / name
            root.mkdir()
            for filename, source in files.items():
                path = root / filename
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source)
            result = json.loads(run([args.dotnet, str(assembly), str(root)]))
            assert result["code"] == code, (name, result)
            assert result["retirement"] == {
                "symbolsDetached": True, "syntaxDetached": True,
                "bodyLinksAttached": True, "specializationsDetached": True,
                "derivedNodesDetached": True,
            }, (name, result)
            if name == "class-contributions-one-identity":
                assert result["classes"] == [
                    {"name": "Record", "declarations": 2, "reciprocal": True, "contains": True},
                    {"name": "Record", "declarations": 2, "reciprocal": True, "contains": True},
                ], (name, result)
            if packages is not None:
                expected = [{"file": filename, "package": package, "hasScope": True}
                            for filename, package in zip(sorted(files), packages)]
                assert result["packages"] == expected, (name, result)
        program = root / "execution"
        (program / "library").mkdir(parents=True)
        (program / "a.ly").write_text(
            'import "library"\nalias library.model as m\n'
            'func main() {\n'
            '  if library.model.answer() == 7i32 { print("7") } else { print("bad") }\n'
            '  if m.answer() == 7i32 { print("7") } else { print("bad") }\n'
            '  if m.identity(7i32) == 7i32 { print("7") } else { print("bad") }\n'
            '  let color = library.model.Color.Red()\n'
            '  let boxed = m.Box<i32>.Item(7i32)\n'
            '  if color is library.model.Color.Red {} else { print("bad") }\n'
            '  if boxed is m.Box.Item {} else { print("bad") }\n'
            '  let payload = match boxed { m.Box<i32>.Item(number) => { number } }\n'
            '  if payload == 7i32 { print("E") } else { print("bad") }\n'
            '  if m.extract(boxed) == 7i32 {} else { print("bad") }\n'
            '  let record = m.make()\n'
            '  if record.value == 7i32 { print("F") } else { print("bad") }\n'
            '  if record.get() == 7i32 { print("M") } else { print("bad") }\n'
            '  let defaults = m.DefaultRecord {};\n'
            '  if defaults.get() == 7i32 { print("D") } else { print("bad") }\n'
            '  let split = m.Split();\n'
            '  if split.sum() == 7i32 { print("S") } else { print("bad") }\n'
            '  split.destroy();\n'
            '  if m.seven(7i32) == 7i32 { print("B") } else { print("bad") }\n'
            '  m.countedExercise();\n'
            '}\n', encoding="utf-8")
        (program / "library" / "a.ly").write_text(
            'package library.model\n'
            'pub func seven(amount:i32) -> i32;\n'
            'pub func answer() -> i32 { return 7i32 }\n'
            'pub func identity<T>(item:T) -> T;\n'
            'pub enum Color { Red }\n'
            'pub enum Box<T> { Item(value:T) }\n'
            'pub struct DefaultRecord { value:i32=7i32; '
            'pub func get(self) -> i32 { return self.value; } }\n'
            'pub struct Record { pub value:i32; '
            'pub func get(self) -> i32 { return self.value; } }\n'
            'pub func make() -> Record { return Record { value:7i32 }; }\n', encoding="utf-8")
        with (program / "library" / "a.ly").open("a", encoding="utf-8") as source:
            source.write('pub class Split { left:i32; pub func Split(self); }\n')
            source.write(
                'value class Leaf { amount:i32; '
                'func Leaf(self, amount:i32) { self.amount=amount; }; '
                'final func finish(self) { print("L"); } }\n'
                'value class CountedSplit { left:Leaf; '
                'func CountedSplit(self) { self.left=Leaf(3i32); self.right=Leaf(4i32); } }\n'
                'pub func countedExercise() { let item=CountedSplit(); let alias=item; '
                'if item.sum()+alias.sum()==14i32 { print("V"); } else { print("bad"); } }\n')
        (program / "library" / "b.ly").write_text(
            'package library.model\nclass Split { right:i32; '
            'pub func sum(self) -> i32; '
            'final func finish(self); }\n'
            'value class CountedSplit { right:Leaf; '
            'func sum(self) -> i32 { return self.left.amount+self.right.amount; }; '
            'final func finish(self) { print("C"); } }\n', encoding="utf-8")
        (program / "library" / "inference.ly").write_text(
            'package library.model\nalias library.model as local\n'
            'pub func extract<T>(item:local.Box<T>) -> T { '
            'return match item { local.Box<T>.Item(number) => { number } } }\n',
            encoding="utf-8")
        (program / "load.ly").write_text('import "implementation"\n', encoding="utf-8")
        (program / "implementation").mkdir()
        (program / "implementation" / "body.ly").write_text(
            'package library.model\nimport "library"\n'
            'func seven(amount:i32) -> i32 { return amount; }\n'
            'func identity<T>(item:T) -> T { return item; }\n'
            'func Split.Split(self) { self.left=3i32; self.right=4i32; }\n'
            'func Split.sum(self) -> i32 { return self.left+self.right; }\n'
            'func Split.finish(self) { print("X"); }\n', encoding="utf-8")
        emitted = root / "qualified.c"
        result = run([str(args.dotnet), str(assembly), str(program), str(emitted)])
        observation = json.loads(result)
        assert observation["code"] is None, ("qualified-emission", observation)
        for optimization in ("-O0", "-O2"):
            executable = root / ("qualified" + optimization)
            run(["cc", "-std=c11", optimization, str(emitted), "-lm", "-o", str(executable)])
            execution = subprocess.run(
                [str(executable)], cwd=work, env=env, text=True,
                capture_output=True, timeout=180)
            assert execution.returncode == 0, (optimization, execution.returncode, execution.stderr)
            assert execution.stdout == "777EFMDSXBVCLL", (optimization, execution.stdout)
            assert execution.stderr == "", (optimization, execution.stderr)
        print(f"PASS: {len(cases)} package collection and resolution scenarios; 2 emitted-C executions")

if __name__ == '__main__':
    main()
