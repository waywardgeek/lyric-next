#!/usr/bin/env python3
"""Independent, retained syntax-tree cases. No solution imports or output oracle."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ch01'))
from grade import same_json


def n(kind, text=None, *children):
    """A readable spelling of an explicitly authored expected tree node."""
    return dict(kind=kind, text=text, children=list(children))


def cases():
    name = lambda text: n('name', text)
    integer = lambda text: n('integer', text)
    binary = lambda op, a, b: n('binary', op, a, b)
    call = lambda f, *args: n('call', None, f, *args)
    expression = lambda tree: n('expression', None, tree)
    # Chapter 10 admits one-element tuples without changing grouping.
    yield ('single-tuple', True, '(1,)', expression(n('tuple', None, integer('1'))))
    yield ('single-tuple-type', True, 'x as (i32,)',
        expression(n('cast', 'as', name('x'), n('type-group', ',', n('type-name', 'i32')))))
    yield ('grouped-type', True, 'x as (i32)',
        expression(n('cast', 'as', name('x'), n('type-group', None, n('type-name', 'i32')))))
    # Optional type suffixes must restore input when the whole suffix fails.
    yield ('cast-before-comparison', True, 'x as T < y',
        expression(binary('<',
            n('cast', 'as', name('x'), n('type-name', 'T')),
            name('y'))))
    yield ('cast-before-tuple-selector', True, 'x as T.0',
        expression(n('member', '0',
            n('cast', 'as', name('x'), n('type-name', 'T')))))
    yield ('variant-before-tuple-selector', True, 'x is T.0',
        expression(n('member', '0',
            n('variant-test', None, name('x'), name('T')))))
    # Successful suffixes stay committed; failed lookahead restores both angles.
    yield ('complete-generic-cast', True, 'x as T<U>',
        expression(n('cast', 'as', name('x'),
            n('type-application', None, n('type-name', 'T'),
                n('type-arguments', None, n('type-name', 'U'))))))
    yield ('qualified-cast', True, 'x as pkg.T',
        expression(n('cast', 'as', name('x'),
            n('type-member', 'T', n('type-name', 'pkg')))))
    yield ('qualified-variant', True, 'x is pkg.T',
        expression(n('variant-test', None, name('x'),
            n('member', 'T', name('pkg')))))
    yield ('nested-generic-rollback', True, 'f<A<B>> c',
        expression(binary('<', binary('<', name('f'), name('A')),
            binary('>>', name('B'), name('c')))))
    yield('hello-world',
        False,
        'func main() { print("Hello, world!") }',
        n('file',
            None,
            n('function',
                None,
                name('main'),
                n('parameters'),
                n('block',
                    None,
                    n('expression-statement',
                        None,
                        call(name('print'),
                            n('string',
                                '"Hello, world!"')))))))
    yield('precedence',
        True,
        '1 + 2 * 3',
        expression(binary('+',
                integer('1'),
                binary('*',
                    integer('2'),
                    integer('3')))))
    yield('left-association',
        True,
        '9 - 3 - 1',
        expression(binary('-',
                binary('-',
                    integer('9'),
                    integer('3')),
                integer('1'))))
    yield('grouping',
        True,
        '(1 + 2) * 3',
        expression(binary('*',
                n('group',
                    None,
                    binary('+',
                        integer('1'),
                        integer('2'))),
                integer('3'))))
    yield('unary',
        True,
        '! - !-x',
        expression(n('unary',
                '!',
                n('unary',
                    '-',
                    n('unary',
                        '!-',
                        name('x'))))))
    yield('bitwise-before-comparison',
        True,
        'a & 1 == 0',
        expression(binary('==',
                binary('&',
                    name('a'),
                    integer('1')),
                integer('0'))))
    yield('logical',
        True,
        'a || b && c',
        expression(binary('||',
                name('a'),
                binary('&&',
                    name('b'),
                    name('c')))))
    yield('suffix-not-conversion',
        True,
        '999999999999999999999u8',
        expression(integer('999999999999999999999u8')))
    yield ('float', True, '123f32', expression(n('float', '123f32')))
    yield('member-call',
        True,
        'a.b(1).0',
        expression(n('member',
                '0',
                call(n('member',
                        'b',
                        name('a')),
                    integer('1')))))
    yield ('unit-argument', True, 'f(())', expression(call(name('f'), n('unit'))))
    yield('generic-priority',
        True,
        'a < b > (c)',
        expression(call(n('generic',
                    None,
                    name('a'),
                    n('type-arguments',
                        None,
                        n('type-name',
                            'b'))),
                name('c'))))
    yield('comparison-parentheses',
        True,
        '(a < b) > c',
        expression(binary('>',
                n('group',
                    None,
                    binary('<',
                        name('a'),
                        name('b'))),
                name('c'))))
    yield('generic-rollback',
        True,
        'a < b >> c',
        expression(binary('<',
                name('a'),
                binary('>>',
                    name('b'),
                    name('c')))))
    yield('cast-boundary',
        True,
        'x as u32 | y',
        expression(binary('|',
                n('cast',
                    'as',
                    name('x'),
                    n('type-name',
                        'u32')),
                name('y'))))
    yield('return-newline',
        False,
        'func f() { return\nx }',
        n('file',
            None,
            n('function',
                None,
                name('f'),
                n('parameters'),
                n('block',
                    None,
                    n('return'),
                    n('expression-statement',
                        None,
                        name('x'))))))
    yield('semicolon-retained',
        False,
        'func f() { 1; }',
        n('file',
            None,
            n('function',
                None,
                name('f'),
                n('parameters'),
                n('block',
                    None,
                    n('expression-statement',
                        None,
                        integer('1')),
                    n('discard-result',
                        ';')))))

    t = lambda text: n('type-name', text)
    pattern = lambda text: n('pattern-name', None, name(text))
    stmt = lambda value: n('expression-statement', None, value)
    block = lambda *items: n('block', None, *items)
    file = lambda *items: n('file', None, *items)
    function = lambda *body: file(n('function', None, name('f'), n('parameters'), block(*body)))
    endpoint = lambda typ, role: n('endpoint', None, t(typ), n('role', role))
    yield ('empty-file', False, '', file())
    yield ('tuple', True, '(1, 2,)', expression(n('tuple', None, integer('1'), integer('2'))))
    yield ('array', True, '[1, 2,]', expression(n('array', None, integer('1'), integer('2'))))
    yield('dictionary',
        True,
        '{"a": 1}',
        expression(n('dictionary',
                None,
                n('entry',
                    None,
                    n('string',
                        '"a"'),
                    integer('1')))))
    yield('record-fields',
        True,
        'Point { x: 1, y: 2 }',
        expression(n('record',
                None,
                t('Point'),
                n('field-value',
                    'x',
                    integer('1')),
                n('field-value',
                    'y',
                    integer('2')))))
    yield('closure',
        True,
        '(x: i32) -> i32 { return x }',
        expression(n('closure',
                None,
                n('parameters',
                    None,
                    n('parameter',
                        'x',
                        t('i32'))),
                n('result-type',
                    None,
                    t('i32')),
                block(n('return',
                        None,
                        name('x'))))))
    yield('interpolation-tree',
        True,
        'f"hi {x}"',
        expression(n('interpolated-string',
                None,
                n('string-text',
                    'hi '),
                n('interpolation',
                    None,
                    name('x')))))
    yield ('index', True, 'a[1]', expression(n('index', None, name('a'), integer('1'))))
    yield('full-slice',
        True,
        'a[:]',
        expression(n('slice',
                None,
                name('a'),
                n('lower-bound'),
                n('upper-bound'))))
    yield('bounded-slice',
        True,
        'a[1:2]',
        expression(n('slice',
                None,
                name('a'),
                n('lower-bound',
                    None,
                    integer('1')),
                n('upper-bound',
                    None,
                    integer('2')))))
    yield('variant-test-tree',
        True,
        'x is E.A',
        expression(n('variant-test',
                None,
                name('x'),
                n('member',
                    'A',
                    name('E')))))
    yield('ref-grouping',
        True,
        'ref a[1] + b',
        expression(binary('+',
                n('unary',
                    'ref',
                    n('index',
                        None,
                        name('a'),
                        integer('1'))),
                name('b'))))
    yield('optional-cast',
        True,
        'x as T?',
        expression(n('cast',
                'as',
                name('x'),
                n('optional-type',
                    None,
                    t('T')))))
    yield('cast-result-propagation',
        True,
        '(x as T)?',
        expression(n('postfix',
                '?',
                n('group',
                    None,
                    n('cast',
                        'as',
                        name('x'),
                        t('T'))))))
    yield('if-tree',
        True,
        'if ready { 1 } else { 2 }',
        expression(n('if',
                None,
                name('ready'),
                block(stmt(integer('1'))),
                block(stmt(integer('2'))))))
    yield('if-else-if-tree',
        True,
        'if ready { 1 } else if other { 2 } else { 3 }',
        expression(n('if',
                None,
                name('ready'),
                block(stmt(integer('1'))),
                n('if',
                    None,
                    name('other'),
                    block(stmt(integer('2'))),
                    block(stmt(integer('3')))))))
    yield('match-tree',
        True,
        'match x { A | B if ready => { 1 } }',
        expression(n('match',
                None,
                name('x'),
                n('match-arm',
                    None,
                    n('patterns',
                        None,
                        pattern('A'),
                        pattern('B')),
                    n('guard',
                        None,
                        name('ready')),
                    block(stmt(integer('1')))))))
    yield('newline-semicolon-tree',
        False,
        'func f() { 1\n;\n}',
        function(stmt(integer('1')),
            n('discard-result',
                ';')))
    yield('local-binding-tree',
        False,
        'func f() { let x: i32 = 1 }',
        function(n('binding',
                'let',
                pattern('x'),
                n('annotation',
                    None,
                    t('i32')),
                integer('1'))))
    yield('uninitialized-tree',
        False,
        'func f() { var x: i32 }',
        function(n('binding',
                'var',
                pattern('x'),
                n('annotation',
                    None,
                    t('i32')))))
    yield('assignment-tree',
        False,
        'func f() { x !+= 1 }',
        function(n('assignment',
                '!+=',
                name('x'),
                integer('1'))))
    yield('while-tree',
        False,
        'func f() { while ready { break } }',
        function(n('while',
                None,
                name('ready'),
                block(n('break')))))
    yield('for-tree',
        False,
        'func f() { for x, i in items { continue } }',
        function(n('for',
                None,
                pattern('x'),
                n('iteration-index',
                    'i'),
                n('iterable',
                    None,
                    name('items')),
                block(n('continue')))))
    yield('for-reference-tree',
        False,
        'func f() { for ref text in texts { continue } }',
        function(n('for',
                'ref',
                pattern('text'),
                n('iterable', None, name('texts')),
                block(n('continue')))))
    yield ('yield-tree', False, 'func f() { yield x }', function(n('yield', None, name('x'))))
    yield('binding-if-initializer-tree',
        False,
        'func f() { let x = if ready { 1 } else { 2 } }',
        function(n('binding',
                'let',
                pattern('x'),
                n('if',
                    None,
                    name('ready'),
                    block(stmt(integer('1'))),
                    block(stmt(integer('2')))))))
    yield ('block-not-dictionary', False, 'func f() { {} }', function(block()))
    yield('dictionary-statement-tree',
        False,
        'func f() { {"a": 1} }',
        function(stmt(n('dictionary',
                    None,
                    n('entry',
                        None,
                        n('string',
                            '"a"'),
                        integer('1'))))))
    yield ('import-tree', False, 'import "io"', file(n('import', None, n('string', '"io"'))))
    yield ('package-tree', False, 'package lyric.compiler',
           file(n('package', None, n('name', 'lyric'), n('name', 'compiler'))))
    yield ('package-alias-tree', False, 'alias lyric.logical as l',
           file(n('package-alias', None, n('name', 'lyric'), n('name', 'logical'), n('name', 'l'))))
    yield('global-tree',
        False,
        'pub let x: i32 = 1',
        file(n('global',
                'let',
                name('x'),
                n('annotation',
                    None,
                    t('i32')),
                integer('1'),
                n('visibility',
                    'pub'))))
    yield('type-tree',
        False,
        'type T = ref [A | B]?',
        file(n('type-alias',
                'T',
                n('type-prefix',
                    'ref',
                    n('optional-type',
                        None,
                        n('array-type',
                            None,
                            n('union-type',
                                None,
                                t('A'),
                                t('B'))))))))
    yield('function-type-tree',
        False,
        'type F = fn(i32,) -> unit',
        file(n('type-alias',
                'F',
                n('function-type',
                    None,
                    t('i32'),
                    n('result-type',
                        None,
                        t('unit'))))))
    yield('contextual-type-tree',
        False,
        'type T = gen?',
        file(n('type-alias',
                'T',
                n('optional-type',
                    None,
                    t('gen')))))
    yield('tuple-type-tree',
        False,
        'type T = (A, B)',
        file(n('type-alias',
                'T',
                n('type-group',
                    None,
                    t('A'),
                    t('B')))))
    yield('nested-generic-tree',
        False,
        'type T = Box<Box<i32>>',
        file(n('type-alias',
                'T',
                n('type-application',
                    None,
                    t('Box'),
                    n('type-arguments',
                        None,
                        n('type-application',
                            None,
                            t('Box'),
                            n('type-arguments',
                                None,
                                t('i32'))))))))
    yield('struct-tree',
        False,
        'pub struct S<T> { pub x: T = 1 }',
        file(n('struct',
                'S',
                n('type-parameters',
                    None,
                    n('type-parameter',
                        'T')),
                n('field',
                    'x',
                    t('T'),
                    integer('1'),
                    n('visibility',
                        'pub')),
                n('visibility',
                    'pub'))))
    # Struct members use the same function shape as class members.
    yield('struct-method-tree',
        False,
        'struct S { func f(self) }',
        file(n('struct', 'S',
            n('function', None, name('f'),
                n('parameters', None, n('parameter', 'self'))))))
    yield('class-tree',
        False,
        'value class C { func f(self) }',
        file(n('class',
                'C',
                n('modifier',
                    'value'),
                n('function',
                    None,
                    name('f'),
                    n('parameters',
                        None,
                        n('parameter',
                            'self'))))))
    yield('enum-tree',
        False,
        'enum E { A B(x: i32,) }',
        file(n('enum',
                'E',
                n('variant',
                    'A'),
                n('variant',
                    'B',
                    n('variant-fields',
                        None,
                        n('variant-field',
                            'x',
                            t('i32')))))))
    yield('function-contract-tree',
        False,
        'func N.f<T:Base>(self) -> gen T where T:Base, Copy<T>',
        file(n('function',
                None,
                n('member',
                    'f',
                    name('N')),
                n('type-parameters',
                    None,
                    n('type-parameter',
                        'T',
                        name('Base'))),
                n('parameters',
                    None,
                    n('parameter',
                        'self')),
                n('result-type',
                    None,
                    n('type-prefix',
                        'gen',
                        t('T'))),
                n('where',
                    None,
                    n('requirement',
                        'T',
                        name('Base')),
                    n('capability',
                        None,
                        name('Copy'),
                        n('type-arguments',
                            None,
                            t('T')))))))
    yield('relation-tree',
        False,
        'relation Linked A:children owns [B:parent]',
        file(n('relation',
                None,
                name('Linked'),
                endpoint('A',
                    'children'),
                n('relation-kind',
                    'owns'),
                n('many-endpoint',
                    None,
                    endpoint('B',
                        'parent')))))
    yield('interface-tree',
        False,
        'interface I extends Base { field P.x: T\nrelation Single P:a C:b\ndestructor refs P {} }',
        file(n('interface',
                'I',
                n('extends',
                    None,
                    n('capability',
                        None,
                        name('Base'))),
                n('interface-field',
                    'x',
                    name('P'),
                    t('T')),
                n('abstract-relation',
                    None,
                    name('Single'),
                    endpoint('P',
                        'a'),
                    endpoint('C',
                        'b')),
                n('cleanup-template',
                    'P',
                    n('relation-kind',
                        'refs'),
                    block()))))
    yield('impl-tree', False, 'impl I<A:a,B:b> refs',
        file(n('impl', None, name('I'),
            n('type-arguments', None,
                n('role-binding', 'a', t('A')),
                n('role-binding', 'b', t('B'))),
            n('relation-kind', 'refs'))))
    yield('bodyless-impl-tree', False, 'impl I<A>',
        file(n('impl', None, name('I'), n('type-arguments', None, t('A')))))


def main():
    command = sys.argv[1:]
    if command[:1] == ['--']:
        command.pop(0)
    if not command:
        raise SystemExit('usage: trees.py -- COMMAND ...')
    failures = []
    count = 0
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'case.ly'
        for label, expr, source, expected in cases():
            count += 1
            path.write_text(source, encoding='utf8')
            mode = '--inspect-expression' if expr else '--inspect-syntax'
            try:
                result = subprocess.run(command + [mode, str(path)], capture_output=True, text=True, timeout=10)
                actual = json.loads(result.stdout)
                if result.returncode != 0 or result.stderr or not same_json(actual, expected):
                    raise ValueError(f'exit={result.returncode}, stderr={result.stderr!r}, tree={actual!r}')
            except (ValueError, subprocess.TimeoutExpired) as error:
                failures.append(label)
                print(f'FAIL {label}: {error}')
    print(f'{count - len(failures)}/{count} syntax trees passed')
    return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
