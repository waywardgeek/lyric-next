# Lyric standard library

This directory is library source, not compiler-generated declarations. Root public
vocabulary belongs to `package std`. The `std` package family is reserved for
sources admitted through the compiler's explicit library root.

The compiler project copies `.ly` files here into `stdlib/` beside its assembly and
native launcher. Semantic CLI commands load that adjacent directory once through
the ordinary compilation-owned module graph. They do not search the working
directory, another installation, or the network. A missing directory reports
LYC007. Token and syntax inspection do not load the library.

Library imports are relative to the library root; user imports remain relative to
the program root. Public root-std declarations are available unqualified, with
normal no-shadowing checks, or qualified through std. Private declarations remain
private. Source modules retain their actual library role; a user's package spelling
cannot grant library identity. Symbols are not copied into user package scopes.

Chapter 19 establishes loading and lookup plus ordinary error values in
`errors.ly`: StatusCode, Status, Result<T>, and their public helper functions.
`core.ly` declares the root package. Canonical propagation, successful fallthrough,
mandatory handling, and Err(OK) protection are compiler obligations; see Chapter 19
and its retained graders for the construction and verification boundaries.
