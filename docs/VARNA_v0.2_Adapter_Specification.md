# VARṆA v0.2 — Script and transliteration adapter candidate RC1

**Status: executable, provisional. No 6-bit ID, pratyāhāra mask, or Khagola modification.** The adapter is an independent layer around the numeric codec. It does not freeze the phonetic, school, pitch or materialized-surface registries.

## 1. Three layers of losslessness

| Layer | Guarantee of this implementation |
|---|---|
| Original source bytes | Exact UTF-8, NFC/NFD differences, whitespace, punctuation, verse numerals, joiners, unknown symbols, and even invalid UTF-8 are recoverable from the Archive payload. SHA-256 checks integrity, not authenticity. |
| Native numerical phonetic stream | Explicitly representable segments and supported accents are parsed into IDs and indexed features. No guessed reading for collapsed script distinctions. |
| Target projection | Strict renderer re-imports its own output and compares tokens and features. Unsupported or ambiguous projection fails (15 or 19). The successful target plus original archive sidecar preserves the exact source, not merely equivalent text. |

Plain target text alone cannot reconstruct another script's exact spelling or recover distinctions it never records. No claim of universal bare-text losslessness. A successful native phonetic round trip is distinct from original byte recovery. Formatting normalized in the numeric stream remains intact in the archive. Inputs requiring opaque tokens are not silently passed into Compute.

## 2. Architecture and file format

The standard-library-only module [reference/adapters.py](../reference/adapters.py) works directly with numeric IDs. ITRANS, SLP1, IPA and Unicode are boundary representations, not intermediate requirements. The encoder uses existing Archive mode with exact original source bytes, source maps for opaque ID 57, and feature records including ambiguity TLV 5.

New provisional profile 128 = **orthographic archive, śākhā unspecified**. It is accepted only for a top-level Archive, never as a positive school rule or Compute/Interchange profile. This was the adapter-stage change to the numeric codec's registry; the 52-byte header, native IDs and feature wire layout are unchanged. Old RC1 archives and fixtures are still valid. Earlier decoders that do not know profile 128 must reject it; this is not a claim of universal backward compatibility for new archives.

The outer UTF-8 JSON adapter bundle contains a revision (adapter-rc3 for new imports, adapter-rc1 and adapter-rc2 for historical replay), format name, explicit notation, Unicode database version, base64-encoded original VARṆA Archive container, and SHA-256 of the container. On loading, the adapter verifies the digest, validates the inner container, and re-ingests the raw source under the pinned format and notation, checking byte-identical container reconstruction. A differing Unicode database or unsupported revision fails rather than silently substituting a renderer. No external dependency, delta compression, or automatic source-format detection. Archive payload includes original bytes even for canonical spellings. Default adapter caps are provisional (1 MB source, 4096 opaque spans).

The source map is for raw opaque spans, not glyph-to-phoneme alignment for every recognized letter. Unicode normalization maps combining clusters to raw byte ranges; overlapping source spans are allowed when marks belong to one original cluster.

## 3. Format support and exact inventory coverage

All 25 formats named in the v0.1 plan have an explicit adapter entry. The shared repertoire is verified by cross-converting a manually listed common word, rāma, in every ordered pair. The inventory column counts individually representable phonetic IDs (0–52); the remaining IDs in each profile fail closed. A count of 53 still does not mean every string/feature sequence is representable.

| Format | Individual IDs / 53 | Notation scope |
|---|---:|---|
| IAST | 51 | Classical and explicit Roman lexical/bar notation |
| ISO 15919 | 51 | Sanskrit subset, not all ISO languages |
| ITRANS | 50 | Sanskrit canonical spellings, selected aliases, explicit bars |
| Harvard–Kyoto | 50 | Classical/nasalization |
| SLP1 | 53 | Basic segments, lexical accents, nasalization, standard pluta 3; other modifiers opaque |
| SLP2 | 53 | Explicit 3-hex-digit numerical transport, basic segments and vowel accent/nasalization subset; no complete raw SLP2 encoding claim |
| WX | 48 | Sanskrit subset |
| Velthuis | 50 | Sanskrit subset |
| IPA | 49 | Declared broad Sanskrit transcription convention; not arbitrary IPA or acoustic reconstruction |
| Devanagari | 52 | Sanskrit abugida, shared Vedic bars, special visarga signs |
| Bengali | 48 | Sanskrit subset, no invented distinct va where unavailable |
| Gujarati | 50 | Sanskrit subset |
| Gurmukhi | 44 | Sanskrit subset; unresolved bindi/tippi |
| Odia | 50 | Sanskrit subset |
| Telugu | 50 | Sanskrit subset |
| Kannada | 52 | Sanskrit subset, special visarga signs |
| Malayalam | 50 | Sanskrit subset |
| Tamil | 26 | Collapsed stops represented by ambiguity TLV 5, no guessed voicing or aspiration |
| Grantha | 50 | Sanskrit subset |
| Śāradā | 50 | Sanskrit subset |
| Brāhmī | 50 | Unicode Sanskrit subset, not a universal historical orthography |
| Siddham | 49 | Sanskrit subset |
| Nandināgarī | 48 | Sanskrit subset |
| Newa | 48 | Sanskrit subset |
| Tirhuta | 49 | Sanskrit subset |

Script tables derive directly from Unicode character names, with explicit exceptions for Sanskrit long e/o, Brahmi virama, Kannada special visarga signs, and ambiguous inventory. Independent vowels, dependent signs, inherent a, virama, conjunct consonant sequencing and supported nasal/visarga marks are parsed. Ligature shaping is a renderer/font issue. Unmapped nuktas, historical signs, chillu variants, mixed-script text, numerals and formatting are archived rather than fabricated. Roman schemes use longest-match spellings; if rendering conflates a digraph with sequential sounds, reparse rejects it. Roman letter case is significant in case-sensitive schemes.

SLP2 is specifically a human-readable sequence of three hexadecimal digits per code unit, using documented numeric values from Scharf and Hyman; spaces delimit hex units and are not grammatical word boundaries in this transport. Unknown values are archived. Extended SLP2 values, pluta, explicit word-boundary transport, and accent contour interoperability are not finalized.

## 4. Vedic marks and no-inference policy

| Explicit notation | Supported semantics |
|---|---|
| SLP1 /, backslash, caret | udātta, anudātta, independent svarita; tilde nasalization and 3 standard pluta |
| Roman lexical profile (IAST / ISO Sanskrit subset) | combining acute = udātta, underline = anudātta, grave = independent svarita; tilde nasalization |
| rigvedic-bars profile | U+0951 upper mark = generic svarita, U+0952 lower mark = anudātta; IAST/ISO under-circumflex/underline and ITRANS escaped apostrophe/underscore corresponding to the same marks |
| unresolved default | unknown or context-dependent marks never assigned a pitch value; no assertion made about unmarked vowels |

Roman combining mark order is normalized without stripping vowel-quality diacritics; accent can precede a macron in canonical combining order. Generic svarita is not silently treated as independent svarita. A target that lacks the distinction must reject it. In the shared-bar synthetic matrix these Unicode marks are exercised with all 16 Indic-script adapters; this is an interoperability test, not a claim that each script or śākhā historically uses this notation.

U+0951 has a misleading Unicode name: its typical Vedic use is svarita, but usage depends on tradition. The caller must explicitly select the notation convention. The adapter does not infer lexical udātta or pracaya from unmarked source, nor treat absence as explicit ekaśruti. Double/triple svarita, Sāmavedic numeral and letter signs, special Yajurvedic/Kāṭhaka marks, contour, kampa and unclear Vedic digits remain opaque, with blocking TLV 5 cause 2 when the mark is undecoded. No mapping of such glyphs to an acoustic scale is assumed. The 19-format Vedic matrix tests only the two explicit bars.

Tamil collapsed stop columns are stored as opaque 57 with a blocking ambiguity TLV 5 cause 1 and finite possible stop/vowel candidates where known. The candidate set is a conservative Sanskrit stop analysis, not a complete Tamil phonological model. Gurmukhi bindi/tippi remain unresolved. Transliteration to a target missing native distinctions fails, even when a lossy conventional rendering exists. Original bytes remain exactly recoverable.

Sources consulted:
- Unicode Devanagari names list: https://www.unicode.org/charts/nameslist/n_0900.html
- Unicode Vedic Extensions names list: https://www.unicode.org/charts/nameslist/n_1CD0.html
- Scharf & Hyman, Linguistic Issues in Encoding Sanskrit, 2011, Appendix B (SLP1), Appendix C/D (SLP2 numerical table, pp. 207–214): https://www.sanskritlibrary.org/Sanskrit/pub/lies_sl.pdf
- Vedic Heritage Portal, Ṛgveda Śākala Saṃhitā, maṇḍala 1, sūkta 1: https://vedicheritage.gov.in/hi/samhitas/rigveda/shakala-samhita/mandal-01/

The cited sources support the limited mapping; implementation names and profiles are local candidate conventions, not ratification by standards bodies.

## 5. Executed adapter regression

| Coverage | Result |
|---|---:|
| Declared common-format ordered pairs, 25 × 25 | 625/625 |
| Explicit Vedic-bar ordered pairs, 19 × 19 | 361/361 |
| Native inventory × format | 1325 inspected |
| Strict representable inventory cases | 1221 passed |
| Unrepresentable inventory cases | 104 correctly blocked |
| Exact raw-byte cases (5 byte samples × 25) | 125/125 |
| Attested accented Śākala excerpt target round trips | 8/8 |
| Worked TLV vectors, including old/new variants | 10/10 expected statuses |
| Existing Yama and numeric status coverage | 100/100 and 22/22 |
| Standard-library unittest methods, numeric + adapter | 20/20 |
| Optional independent transliteration oracle (indic-transliteration 2.7.6, 23 formats × 6 words) | 129 matches, 0 differences among successful targets; 9 blocked |

The oracle is an optional check; it is not a runtime dependency or a second VARṆA binary implementation. All 625/361 cases are cross-format tests of shared synthetic vocabulary or explicit markings, not exhaustive language conformance. Inventory tests assert stable counts and exact reparse. The 8 attested conversions refer to **one verse**, not eight independent editions. The digital source is not an original manuscript collation.

Fixtures are separated as [synthetic](../tests/fixtures/synthetic/common_rama.json) and [attested](../tests/fixtures/attested/rigveda_1_1_1.json). The earlier [golden_vectors.json](../tests/golden_vectors.json) remains at its original path for compatibility and contains only synthetic structural vectors. The [optional oracle ledger](../tests/fixtures/synthetic/oracle_results.json) records each comparison. No synthetic Yama row is treated as an attested Vedic occurrence.

## 6. Direct TV-V2-01 through TV-V2-06 cross-check

The published RC1 files, including the actual encoder, old fixture JSON and tests, were directly opened from the branch's prior commit. Each supplied TLV hex record is independently framed inside a full container, then decoded by the reference validator. The literal historical bytes remain in [worked_vectors.json](../tests/fixtures/synthetic/worked_vectors.json).

| Worked record | Actual RC1 status | Reason |
|---|---:|---|
| TV-V2-01 | 0 | raṅga, exact sum 2/1 |
| TV-V2-02 original | 18 | slot 63 lacks extension reference |
| TV-V2-02 revised with bit 6 | 18 | no materialized surface-to-base mapping yet |
| TV-V2-03 | 14 | Kauthuma pitch scale remains unaudited |
| TV-V2-04 old TLV11 | 10 | earlier layout interpreted as reserved field |
| TV-V2-05 old TLV11 | 10 | earlier layout interpreted as reserved field |
| TV-V2-06 old TLV11 | 11 | earlier layout interpreted as invalid origin |
| TV-V2-04 current layout | 11 | Mādhyandina nāsikya exclusion |
| TV-V2-05 current layout | 14 | Kāṇva positive rule unresolved |
| TV-V2-06 current layout | 0 | Taittirīya rule 1, adjacent inserted yama |

The latest candidate TLV 11 has explicit relation, origin, following-index delta, authority and rule IDs; it is not the older following-nasal-ID/citation-string proposal. The corrected bytes are respectively 0B 07 02 01 2E 01 02 02 00; 0B 07 02 01 2E 01 03 02 00; 0B 07 01 01 00 01 04 01 01. The revised TV-V2-02 still cannot reach 19 until materialized mapping exists; the separate valid native-ID + TLV11 ambiguity test does reach 19.

## 7. Use and promotion checklist

Python 3.10+ (test run used Python 3.12 / Unicode database 15.0.0; envelopes pin the actual runtime database). From root:

```text
python -m unittest tests.test_codec tests.test_adapters -v
python -m reference.adapters archive input.txt input.varna.json devanagari --notation rigvedic-bars
python -m reference.adapters render input.varna.json output.txt iast --notation rigvedic-bars
python -m reference.adapters recover input.varna.json original.txt
python -m tests.independent_oracle
```

Last command requires optional indic-transliteration==2.7.6. All others use the standard library. Retain the bundle alongside a successful rendered output; on strict rendering failure it is still possible to recover the exact source. The API convert() returns the target and archive sidecar together on success.

Freeze gates remain in the recommended order:

1. Audit positive and negative school-specific nāsikya and dvirvacana Yama matrix, with primary verse + commentary locators.
2. Complete distinct accent and recitation states, all school-relative pitch registries and source notation profiles. Missing, undecoded and explicitly unmarked states must not be conflated; the present adapter only claims the explicit supported subset.
3. Complete materialized slot 63 surface mapping and deterministic grammatical category registry.
4. Promote adapters from this candidate subset only after exact mappings, renderer versions, ambiguity scopes, and external corpus checks are established.
5. Add independent compiled codec and compare raw bytes, original source recovery, and primary statuses for all historical and current vectors, including invalid inputs and resource limits. Expand the attested fixture corpus across all schools before freezing.

No tag or license grant. License remains unconfirmed at the owner's explicit direction. Khagola's code and astronomical wire format remain untouched.

**Gate 1 evidence update:** [Śākhā-specific Nāsikya and Dvirvacana Yama matrix](VARNA_v0.2_Gate1_Evidence_Register.md) tracks 52 separate profile/rule rows and explicitly distinguishes scholarly evidence from the RC1 executable registry (additive Śaunaka Nāsikya rule 5; no wire changes). No profile 128 wire change or inferred Kāṇva permission.

**Gate 1 follow-up:** Uvaṭa direct digital commentary distinguishes four Yama classes from twenty conditioned origins. The restricted Śaunaka Nāsikya rule 5 is executable; all remaining unsupported relations fail closed. See the [evidence matrix](VARNA_v0.2_Gate1_Evidence_Register.md).

### Audit hardening

Unsupported dependent vowel signs are preserved as opaque ambiguity without inventing inherent a. The previous adapter-rc1 replay remains explicit for source bundles and the frozen corpus coordinates; do not use it as a new phonetic projection. An ordinary source without a dependent sign retains its inherent vowel.

## Precision guard (adapter-rc3)

Incompatible dependent vowel signs or repeated/conflicting virāmas following a known consonant are preserved as a single opaque ambiguity barrier (TLV 5), rather than asserting the first vowel or a vowel-free consonant cluster. The consonant remains known where the script establishes it. Strict rendering rejects the ambiguous span; original source bytes remain recoverable. No 6-bit inventory or container version change.
