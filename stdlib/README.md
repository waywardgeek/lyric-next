# Lyric standard library

This directory is library source, not compiler-generated declarations. Root public
vocabulary belongs to `package std`. The `std` package family is reserved for
sources admitted through the compiler's explicit library root.

The compiler project copies `.ly` files and `native/*.c` adapters here into `stdlib/` beside its assembly and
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

## POSIX I/O (`std.io`)

Chapter 22 promotes the Chapter 20 implementations into `io-files.ly`,
`io-write.ly`, and `io-directories.ly`. Public factories and descriptor writes
use qualified names such as `std.io.open_file` and `std.io.write_once`.
File and directory handles share resource ownership; explicit close reports
failures, and finalization is a best-effort fallback. `WriteProgress` preserves
both prefix count and status. Recursive traversal remains application policy.

Native builds link sorted `.c` files from the compiler-adjacent `stdlib/native`
before explicit C inputs. There is no working-directory search or download.
A missing native directory remains valid for minimal alternate libraries.
`--emit-c` and `--emit-c-header` emit artifacts only: external C consumers must
explicitly link required adapters. The native header takes no layout flags.
