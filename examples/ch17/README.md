# Chapter 17 hub-and-spoke walkthrough

`hub-spoke/common` declares the complete Counter state and contract. The worker
imports Common and supplies the bodies. Both files use package `example.counter`,
which permits the worker to access the private field, but only because it imports
the declaration module. The default-package caller imports Common and aliases the
package name. The separate `load.ly` file loads the worker for program composition;
it does not confer a worker import on `main.ly`.

From the repository root, after building the native compiler:

```sh
work=$(mktemp -d)
./compiler/bin/Debug/net10.0/lyric examples/ch17/hub-spoke -o "$work/counter"
"$work/counter"
rm -rf "$work"
```

Compilation produces the executable but never runs it. The second command should
print `seven` followed by a newline. The build requires .NET 10 SDK; running the
framework-dependent compiler requires its runtime, and compilation invokes `cc`.
If the runtime is installed outside the system search path, set `DOTNET_ROOT` to
that existing installation. No installation, download, service, or network request
is part of this walkthrough. The temporary directory contains only this example's
output; cleanup does not destroy repository sources.

This demonstration is not a generic-body or counted-class contribution example.
The documented Debug apphost sequence passed in authoring: exact `seven\n`, exit zero, and empty stderr. Human walkthrough acceptance remains pending.
