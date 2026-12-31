# VARṆA / VARNA-6 — Draft 0.1
Independent binary-first Sanskrit encoding specification

Status: design draft, not a registered standard or implemented library. Name and Apache-2.0 licensing are proposals. No ASCII or existing transliteration dependency in the computational core.

## 1. Scope and invariants
- Input/output adapters for Classical and Vedic Sanskrit; distinguish decoding, phonetic analysis and rendering.
- Core tokens are numeric identifiers, not ASCII/Unicode codepoints.
- Preserve all input bytes in archival mode, including byte order marks, spaces, unknown marks and line endings. An archive can reconstruct only what its input contains; absent accent or illegible text cannot be recovered by inference.
- Source-preservation data is opaque to phonetic computation. Do not synthesize absent information.
- Strict rendering refuses unrepresentable distinctions; annotated rendering may preserve them in a sidecar; lossy rendering requires explicit opt-in and a loss report.
- A physical manuscript's glyph shape, color or layout is not guaranteed by a text transcription. Preserve original image/document bytes separately if needed.

## 2. Base alphabet (candidate)
All numbers below are decimal. A six-bit code has values 0–63. The table is a proposal; final assignments need independent phonetic audit.

| Range | IDs in order |
|---|---|
| 0–4 | k kh g gh ṅ |
| 5–9 | c ch j jh ñ |
| 10–14 | ṭ ṭh ḍ ḍh ṇ |
| 15–19 | t th d dh n |
| 20–24 | p ph b bh m |
| 25–38 | a ā i ī u ū ṛ ṝ ḷ ḹ e ai o au |
| 39–42 | y r l v |
| 43–46 | ś ṣ s h |
| 47–48 | retroflex lateral ḻ, aspirated retroflex lateral ḻh |
| 49–52 | anusvāra, visarga, jihvāmūlīya, upadhmānīya |
| 53–56 | space, single daṇḍa, double daṇḍa, avagraha |
| 57 | undecoded or explicitly illegible source span (requires annotation) |
| 58–62 | reserved; reject in v0.1 |
| 63 | extended phonetic segment (requires registered extension feature) |

53 phonetic slots, four structural slots, one opaque marker, five reserved slots, one extension slot.
The core distinguishes /l/ and syllabic /ḷ/ from retroflex lateral. Orthographic conventions may map ambiguously and require annotation. The inventory is a candidate, not a claim of exhaustive phonetic coverage.

For stop IDs 0–24, place = id / 5 (integer division), manner = id % 5. Place classes are velar, palatal, retroflex, dental, labial. Manner classes are unvoiced unaspirated, unvoiced aspirated, voiced unaspirated, voiced aspirated, nasal. All other articulatory predicates use a small immutable metadata table, not assumptions about bit masks. This classification is a computational abstraction, not a complete articulatory model.

## 3. Base packing
Pack tokens in logical order, most significant bit first within each six-bit field and each byte. Store token count explicitly. Final unused low bits must be zero; reject nonzero pad bits. Payload length is ceil(6*N/8); N=0 has empty payload.
Example: kama has tokens 0,25,24,25, bit groups 000000 011001 011000 011001, bytes 01 96 19. Four tokens use 3 bytes in the bare stream. A byte-per-token representation uses 4 bytes. Total archive overhead is excluded.

## 4. Sparse phonetic features
A feature record is (token_index, feature_tag, payload_length, payload). Each integer is canonical unsigned LEB128 (a binary integer representation); payload is bytes. Indices are zero-based; sorted by (index, tag); duplicate keys forbidden in v0.1. Unknown feature tags are preserved but unsupported semantic operations must fail explicitly. The record stream begins with its record count.
Candidate feature registry:
- 1 accent: one byte; 0 explicitly unaccented, 1 udātta, 2 anudātta, 3 svarita (unspecified dependency), 4 independent svarita, 5 dependent svarita, 6 pracaya. Missing record = not specified by the normalized analysis; do not equate to udātta or explicit absence. 7–255 reserved.
- 2 pitch contour: ordered registered level IDs (one byte each; 0 extra-low, 1 low, 2 high, 3 extra-high). This preliminary scale does not assert that all schools share identical acoustic pitches.
- 3 duration: positive count of half-moras in canonical unsigned LEB128, e.g. 6 = three moras. Distinguish phonemic vowel length from surface duration.
- 4 nasalization: one byte, 0 explicit absence, 1 presence.
- 5 stricture: one-byte flags, bit0 heavy, bit1 light, bit2 unreleased; reject mutually exclusive heavy/light.
- 6 kampa: one byte, 1 short, 2 long; other values reserved.
- 7 sharpness/effort: one byte, 1 marked; other values reserved.
- 8 epenthesis: one byte, 1 epenthetic/svarabhakti; other values reserved.
- 9 extended segment: canonical unsigned LEB128 registered identifier; mandatory on token 63.
- 10 opaque span: one byte, 0 undecoded, 1 explicitly illegible; mandatory on token 57.
Additional traditions use new tags or extended segment IDs after audit. Preserve source conventions and ambiguous readings separately. Semantic distinctions not known from text remain unspecified.

Example: token 25 (a), accent=udātta, duration=6 half-moras, nasalization=present has three sparse records (index 0, tags 1,3,4). No printable delimiter participates in the encoding.

## 5. Container proposal
Header: binary magic bytes D6 56 4E 01; version major=1 byte (0), minor=1 byte (1); flags=1 byte (bit0 archive source present, other bits reserved); token_count=canonical unsigned LEB128; section_count=canonical unsigned LEB128.
Then section_count sections, each (section_type=ULEB128, byte_length=ULEB128, payload). Strictly increasing unique section types. Length and counts checked before allocation. Unknown sections retained by archival editors and ignored only when operation does not depend on them.
- 1 base packed stream: mandatory, exact size from N.
- 2 sparse features: optional; format above.
- 3 source descriptor: optional in compute mode, required archive mode. Fields in order: format_id, encoding_id, tradition_id, notation_profile_id, adapter_version, all ULEB128. IDs are registered; 0 = unspecified. Registry entries and tooling pending. Archive originals remain recoverable even if profile unknown.
- 4 source bytes: exact immutable input bytes; mandatory in archive mode, forbidden if archive flag clear.
- 5 source map: optional. ULEB128 record count, then records (start_token, token_count, start_byte, byte_count), all unsigned LEB128. Zero-token records can represent formatting, but each must map a nonempty byte span. Many-to-many spans allowed; bound indices against respective stream lengths. Map describes associations, not necessarily one-to-one alignment.
- 6 source digest: optional SHA-256 (32 bytes) of exact source bytes, allowed only in archive mode. Verification is not an authenticity signature.
- 7 orthographic metadata: reserved for profile-aware structured annotations; opaque preservation allowed, no semantic contract until registry defined.
Untrusted counts and lengths must be bounded by decoder resource policy. Canonical ULEB128 must use shortest representation. Unknown major versions rejected; newer minor versions may be preserved but semantic compatibility must be established. No native machine-endian assumptions.

## 6. Processing modes
COMPUTE: base + relevant linguistic features. Fast sequential access, decode once, cache derived articulation metadata.
ARCHIVE: compute representation plus original bytes and source descriptor. Original byte retrieval is exact by construction; if phonetic stream edited, retain original as historical provenance and mark edited annotation/new rendering as distinct. Exact original input bytes are not equivalent to rendering the edited stream.
INTERCHANGE: render requested supported script/transliteration; strict/annotated/lossy policies. Text encoder may be unable to represent a distinction natively; do not promise lossless cross-format conversion without sidecar.
Input formats planned: ITRANS, SLP1, SLP2, Harvard-Kyoto, WX, Velthuis, IAST, ISO 15919, IPA; Devanagari, Telugu, Kannada, Tamil, Malayalam, Bengali, Gujarati, Odia, Gurmukhi, Grantha, Sharada, Brahmi, Siddham, Nandinagari, Newa, Tirhuta. Each requires an explicit profile and independent tests. Ambiguous scripts (e.g. unmarked voicing) retain ambiguity instead of guessing.
Vedic profiles planned separately: Rigvedic, Madhyandina, Kanva, Taittiriya, Maitrayani, Kathaka, Kapisthala, Kauthuma, Ranayaniya, Jaiminiya, Shaunaka, Paippalada. Distinguish grammatical accent, recitation annotation, contour and glyph source; do not assume a profile captures all edition exceptions.

## 7. Engine integration and API
VARNA standalone dependency shared by BitEngine, Panini, Khagola and corpus/search. Khagola KH-0, astronomical numerical rules and existing one-byte Pada wire format remain unchanged.
Proposed API: decode(bytes, profile, mode)->document; phonemes(document)->token view; features(document, index)->feature records; original(document)->bytes (archive only); render(document, profile, policy)->bytes + diagnostics. Grammar works on numeric token views; search may choose exact phonetic/feature-insensitive or source-exact matching. Neither parser nor astronomy depends on ASCII.
A Java implementation can initially use packed byte arrays and sparse primitive arrays; measure whether unpacked byte tokens are faster for hot loops. A 6-bit format is a storage choice, not proof of execution speed.

## 8. Verification and release gates
1. Audit complete segment inventory, accent/contour/modifier system and school-specific notations against original Siksha/Pratisakhya and relevant editions; compare existing published formats as interoperability references.
2. Freeze registries and name only after audit; versioned specification and reference implementation.
3. Exhaustive packing tests for all legal token values, padding lengths and truncated/invalid payloads; cross-language golden vectors.
4. Feature tag, ordering, legal combinations and unknown extension tests. Resource-limit fuzzing.
5. Per-adapter golden examples; original-byte round trip under archive mode, phonetic round trip only for representable combinations. Evidence corpus includes accents, nasalization, pluta, jihvamuliya/upadhmaniya, editorial marks, ligature controls and loss cases.
6. Benchmarks against SLP1 ASCII and Unicode UTF-8 with equivalent information, report bare payload, entire archive, throughput, memory allocation and random access. No performance guarantee before measurement.
7. Regression of existing Sanskrit and Khagola engines; no wire-format change without explicit migration.
8. Proposed public repository: VARNA; normative spec + Apache-2.0 reference code + open test vectors with verified redistribution rights. Publication and final license await owner decision.

## 9. Reference context
Scharf/Hyman, Linguistic Issues in Encoding Sanskrit, Appendix B, https://www.sanskritlibrary.org/pub/SLP1LiesAppendixB.pdf — interoperability reference, not the internal representation. Exact feature inventories and input mappings remain unverified in this draft.
