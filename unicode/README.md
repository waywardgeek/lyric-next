# Pinned Unicode data

Lyric's initial source-character contract uses Unicode **16.0.0**. These files are unmodified upstream data, not a reference compiler or private test fixtures.

- `16.0.0/DerivedCoreProperties.txt`: https://www.unicode.org/Public/16.0.0/ucd/DerivedCoreProperties.txt
- `16.0.0/PropList.txt`: https://www.unicode.org/Public/16.0.0/ucd/PropList.txt
- `16.0.0/UnicodeData.txt`: https://www.unicode.org/Public/16.0.0/ucd/UnicodeData.txt
- `16.0.0/DerivedNormalizationProps.txt`: https://www.unicode.org/Public/16.0.0/ucd/DerivedNormalizationProps.txt
- `16.0.0/NormalizationTest.txt`: https://www.unicode.org/Public/16.0.0/ucd/NormalizationTest.txt
- `LICENSE.txt`: https://www.unicode.org/license.txt

`SHA256SUMS` records the downloaded bytes. The compiler's generated source-ban table uses Default_Ignorable_Code_Point, Bidi_Control, and General_Category Cc. HT, LF, and CR have explicit scanner handling. Identifier XID and NFC checks are not implemented in Chapter 1.

The reference table can be regenerated from the repository root with `python3 tools/generate_source_properties.py`. That tool belongs to the reference implementation and is not supplied to reconstruction students; students construct their own table generator from Chapter 1 and the upstream data. Graders read these upstream data independently; they do not import any generator or compiler table.

Chapter 2 adds pinned XID classification and NFC using canonical decompositions,
combining classes, composition exclusions, and algorithmic Hangul rules. Its
reference-only generator is `tools/generate_identifier_properties.py`. Public
graders use the official property data and normalization vectors independently.

## Why retain this data?

Strict UTF-8 decoding rejects overlong and malformed encodings without a Unicode property table. The generated identifier data serves different purposes: XID character membership and NFC (Normalization Form C). NFC validation prevents canonically equivalent sequences, such as U+00E9 versus U+0065 U+0301, from becoming distinct identifier spellings that normally look identical. The compiler rejects non-NFC identifiers with a suggested spelling rather than silently rewriting source. Pinned data keeps these rules independent of host Unicode upgrades.

This is not a guarantee of visually unique identifiers. NFC does not detect ASCII `I`/`l` ambiguity or all cross-script lookalikes; XID membership is not a confusable-name check. Source-wide forbidden-character ranges separately reject literal bidi controls and default-ignorables, including in comments and literals. Retaining the generated data preserves these specific protections, not a claim that all Trojan Source or identifier-impersonation attacks have been eliminated.
