# Run from the repository root. Override tools with make DOTNET=/path/to/dotnet.
DOTNET ?= dotnet
PYTHON ?= python3
NODE ?= node
NPM ?= npm
GRADERS ?= graders

.PHONY: release spin01 spin02 spin03 spin04 spin05 spin06 spin07 spin08 spin09 spin10 spin11 spin12 test grammar-setup grammar-check syntax spin21 billtest

release:
	"$(DOTNET)" build compiler/Lyric.csproj -c Release --nologo --tl:off

billtest:
	 compiler/bin/Release/net10.0/lyric foo.ly

# Build first so the walkthrough never silently uses an old executable.
spin01: release
	"$(PYTHON)" tools/spin01.py "$(DOTNET)"

spin02: release
	"$(PYTHON)" tools/spin02.py "$(DOTNET)"

spin03: release
	"$(PYTHON)" tools/spin03.py "$(DOTNET)"

spin04: release
	"$(PYTHON)" tools/spin04.py "$(DOTNET)"

spin05: release
	"$(PYTHON)" tools/spin05.py "$(DOTNET)"

spin06: release
	"$(PYTHON)" tools/spin06.py "$(DOTNET)"

spin07: release
	"$(PYTHON)" tools/spin07.py "$(DOTNET)"

spin08: release
	"$(PYTHON)" tools/spin08.py "$(DOTNET)"

spin09: release
	"$(PYTHON)" tools/spin09.py "$(DOTNET)"

spin10: release
	"$(PYTHON)" tools/spin10.py "$(DOTNET)"

spin11: release
	"$(PYTHON)" tools/spin11.py "$(DOTNET)"

spin12: release
	"$(PYTHON)" tools/spin12.py "$(DOTNET)"

.PHONY: spin13
spin13: release
	"$(PYTHON)" tools/spin13.py "$(DOTNET)"

.PHONY: spin14
spin14: release
	"$(PYTHON)" tools/spin14.py "$(DOTNET)"

# Chapter 21 walkthrough; optionally point it at a reconstructed candidate.
spin21:
	"$(DOTNET)" build "$(if $(CANDIDATE_ROOT),$(CANDIDATE_ROOT),.)/compiler/Lyric.csproj" -c Release --no-restore --nologo --tl:off
	"$(PYTHON)" tools/spin21.py "$(DOTNET)" --candidate-root "$(if $(CANDIDATE_ROOT),$(CANDIDATE_ROOT),.)"

# Build offline before the walkthrough so it never uses a stale assembly.
.PHONY: spin15
spin15:
	"$(DOTNET)" build compiler/Lyric.csproj -c Release --no-restore --nologo --tl:off
	"$(PYTHON)" tools/spin15.py "$(DOTNET)"

# These are the public retained graders, not a second test implementation.
# Stop immediately if a build or any grader fails.
test:
	"$(PYTHON)" "$(GRADERS)/ch01/check_comparisons.py"
	@set -eu; for configuration in Debug Release; do \
		"$(DOTNET)" build compiler/Lyric.csproj -c "$$configuration" --no-restore --nologo --tl:off; \
		assembly="compiler/bin/$$configuration/net10.0/Lyric.dll"; \
		"$(PYTHON)" "$(GRADERS)/ch01/grade.py" -- "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch02/unicode.py" -- "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch02/tokens.py" -- "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch03/trees.py" -- "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch03/recognition.py" -- "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch03/boundaries.py" -- "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch04/check.py" --chapter=8 "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch05/run.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch06/run.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch06/unsafe.py" --chapter=8 "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch07/run.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch08/run.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch08/check.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch08/layout.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch14/allocation.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch08/ownership.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch09/ir.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch09/ownership.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch09/c_emission.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch10/canonical.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch10/tuples.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch10/structs.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch10/struct_values.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch10/array_defaults.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch10/borrowed_structs.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch11/generics.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch11/typeof.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch11/matchtype.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch03/recognition.py" --fixtures "$(GRADERS)/ch12/multi-class-syntax.json" -- "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch13/multi_class_migration.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch13/object_fields_migration.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch12/nullable_handles.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch13/list_refusals.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch14/debug_mode.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch13/debug_identity.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch13/relationships.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch13/relationships.py" --runtime-debug "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch13/participant_ir.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch14/aggregate_participants.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch14/aggregate_participants.py" --soa "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch14/aggregate_participants.py" --runtime-debug "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch14/aggregate_participants.py" --soa --runtime-debug "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch14/safety_calls.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch14/safety_initialization.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch14/safety_access.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch14/safety_boundaries.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch14/handles.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch03/recognition.py" --fixtures "$(GRADERS)/ch13/relationship-syntax.json" -- "$(DOTNET)" "$$assembly"; \
	done
	$(MAKE) test-ch15

# Chapter 15 public behavioral and externally judged model/IR graders.
.PHONY: test-ch15
test-ch15:
	@set -eu; for configuration in Debug Release; do \
		"$(DOTNET)" build compiler/Lyric.csproj -c "$$configuration" --no-restore --nologo --tl:off; \
		assembly="compiler/bin/$$configuration/net10.0/Lyric.dll"; \
		"$(PYTHON)" "$(GRADERS)/ch15/enums.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch15/union_defaults.py" "$(DOTNET)" "$$assembly"; \
		"$(PYTHON)" "$(GRADERS)/ch15/union_model.py" "$(DOTNET)" "$(CURDIR)" "$$configuration"; \
		"$(PYTHON)" "$(GRADERS)/ch03/recognition.py" --fixtures "$(GRADERS)/ch15/enum-pattern-syntax.json" -- "$(DOTNET)" "$$assembly"; \
	done

# Explicit one-time setup; ordinary grammar checks do not install dependencies.
grammar-setup:
	"$(NPM)" ci --prefix tools/peg --ignore-scripts --no-audit --no-fund

grammar-check: release
	DOTNET="$(DOTNET)" "$(NODE)" tools/peg/test.mjs

syntax: release
	@test -n "$(FILE)" || { printf 'Usage: make syntax FILE=path/to/example.ly\n' >&2; exit 2; }
	DOTNET="$(DOTNET)" "$(NODE)" tools/peg/check.mjs "$(FILE)"

# Source-derived chapter diagrams; no compiler execution or package downloads.
.PHONY: diagrams
diagrams:
	sh tools/common-diagrams/regenerate.sh "$(DOTNET)"

# Existing Pandoc, Chrome, Poppler and a Python with PyMuPDF are prerequisites.
-include .book-tools.mk
export BOOK_NODE BOOK_PLAYWRIGHT_MODULE
BOOK_PYTHON ?= python3.13
.PHONY: book book-pdf book-print-test
book: book-pdf book-epub
book-pdf:
	"$(BOOK_PYTHON)" book/build-print.py

book-print-test:
	"$(BOOK_PYTHON)" -m unittest discover -s book -p 'test_*print*.py'

.PHONY: book-epub
book-epub:
	$(BOOK_PYTHON) book/build-epub.py

# Short user guide: 5 x 8 inch paperback interior (separate from the codebook).
.PHONY: introducing-lyric introducing-lyric-epub
introducing-lyric:
	$(BOOK_PYTHON) introducing-lyric/build-print.py
	$(BOOK_PYTHON) introducing-lyric/build-epub.py

introducing-lyric-epub:
	$(BOOK_PYTHON) introducing-lyric/build-epub.py
