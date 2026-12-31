# VARṆA v0.2 — Proposed design corrections
Status: review/addendum to v0.1 and supplied 52-byte-header proposal. Not frozen, implemented, or published. Existing v0.1 remains unchanged. The proposed changes to IDs 47–56 and header syntax are wire-incompatible with v0.1; do not label them as the same wire version.

## 1. Pāṇinian grammatical layer
42 distinct base sounds, 43 positional entries (ha twice), and 14 final it marker occurrences. Six bits suffice for flat fixed-width unique identifiers (32 < 42 <= 64). This is a modern encoding capacity argument, not a claim that Pāṇini proposed binary coding. Five bits can encode any individual 13-member class if scoped to that class, but cannot encode all distinct base sounds in one flat namespace.
Keep a distinct positional table, the sūtra marker occurrence/boundary table, and canonical identifiers. Both ha entries map to 46. Repeated ṇ markers retain independent boundary identities (sūtras 1 and 6); resolve alternatives via grammatical conventions rather than first-match guessing.
Positional table, native IDs in original Māheśvara order by sūtra:
1: 25,27,29 (ṇ); 2:31,33 (k); 3:35,37 (ṅ); 4:36,38 (c); 5:46,39,42,40 (ṭ); 6:41 (ṇ); 7:9,24,4,14,19 (m); 8:8,23 (ñ); 9:3,13,18 (ṣ); 10:7,22,2,12,17 (ś); 11:1,21,6,11,16,5,10,15 (v); 12:0,20 (y); 13:43,44,45 (r); 14:46 (l).
Membership mask sets bit native ID, one unsigned 64-bit word:
| Class | Raw positional range inclusive | Cardinality unique | Mask hex |
|---|---|---:|---|
| ac | 0–8 | 9 | 0000007AAA000000 |
| hal | 9–42 | 33 | 00007F8001FFFFFF |
| al | 0–42 | 42 | 00007FFAABFFFFFF |
| haś | 9–28 | 20 | 0000478001CE739C |
| khar | 29–41 | 13 | 0000380000318C63 |
| śal | 39–42 | 4 | 0000780000000000 |
| yaṇ | 10–13 | 4 | 0000078000000000 |
| jaś | 24–28 | 5 | 0000000000421084 |
| jhaṣ | 19–23 | 5 | 0000000000842108 |
These are raw upadeśa masks; context-sensitive savarṇa expansion (1.1.69) is a separate operation and does not blanket-expand all occurrences. 34 consonant positions are 33 distinct consonants. Under the supplied 18/12-form assumptions, 4*18+5*12+33=165 distinct forms, not 166. That arithmetic is illustrative, not a complete Vedic segment inventory.
Bāhya-prayatna classes in the traditional grammatical exposition: khar/haś and alpaprāṇa/mahāprāṇa yield 5,8,14,6 members, total 33. Store derived classification in masks / lookup tables; do not add two redundant bits per token. Attribute explanatory classification separately from Pāṇini's own numbered sūtras.
References: Aṣṭādhyāyī 1.1.8–9, 1.1.69, 1.1.71, 1.2.27–31, 1.2.33–39, 8.4.58. https://sanskritdocuments.org/doc_z_misc_major_works/aShTAdhyAyI.html ; https://brijs.github.io/ashtadhyayi-explorer/sutra/1.1.71/ ; https://sanskritvidya.com/panini/1/1/69 ; traditional classification overview https://prameya.org/reading-panini-part-2/ .

## 2. Candidate v0.2 native slot changes
Keep 0–46 as v0.1: 25 stops, 14 vowel slots (34 explicitly structural/extended long vocalic ḷ; not asserted classical), y/r/l/v, ś/ṣ/s/h. Proposed 47 anusvāra, 48 visarga, 49 jihvāmūlīya, 50 upadhmānīya, 51 retroflex lateral, 52 aspirated retroflex lateral, 53 standalone stream terminator, 54 word/pada boundary, 55 avagraha, 56 verse/sūtra boundary, 57 opaque source reference, 58–62 reserved (reject, not silently encode zero), 63 extended segment. Keep different daṇḍa types and boundary semantics in annotations. Do not silently map grammatical pada to metrical pāda. Additional yama and nāsikya require audited extension registry; not yet assign new IDs.
Do not freeze inventory before Śikṣā, Prātiśākhya and edition-profile audit.

## 3. Normalization and features
Canonical pluta paired vowels use hrasva-base ID plus duration, regardless of archival or compute mode. Archive records original spelling separately; otherwise equivalent phonetic streams diverge. E/o/ai/au unpaired in this table.
Anusvāra separate ID 47; nasalization feature distinct. Encoder does not perform parasavarṇa or grammatical transformations.
The svara class byte retains 0 unspecified, 1 udātta, 2 anudātta, 3 svarita; subtype 0 general, 1 independent, 2 dependent, 3 reserved. Ekaśruti/recitation state and pracaya do not reuse either unspecified or svarita subtype: reserve a distinct feature field. Source absence, undecoded accent and explicit no marking are distinguishable at the profile/annotation layer. The glyph in sáṁyā̐ḥ does not alone prove an independent svarita on ā; test annotations must be supplied explicitly.
Retain grouped feature records (one per index), but require length-delimited future extension payloads or reject unknown bits safely; bit 15 cannot simply add a mask without lengths/definitions. Keep fractional/submora duration, stricture, sharpness, explicit nasality absence, pitch contour/profile, and opaque-source mapping expressible by extension records. A one-byte whole-mora field alone cannot meet full Vedic coverage. Define pitch contour unit or school-relative registry; no universal pitch scale assumption.
Index deltas: canonical ULEB128 up to 10 bytes for uint64 positions; a 5-byte restriction must instead explicitly cap supported indices. Count uint32 bounds feature record count, not necessarily token count. Require extension ID feature iff slot 63; opaque slot 57 requires associated source mapping; validate declared underlying segment category for extended phonemes.

## 4. Header/container
The 52-byte arithmetic is correct: 4 magic + 2 version + 2 mode/flags + five 8-byte integers + 4 checksum.
Candidate wire version 0.2, separate from old draft. Specify magic, exact flag allocation, reserved bits, and checksum algorithm (proposed CRC-32C, checksum over bytes 0..47, 32-bit LE). Section offsets alone do not establish lengths or overlap checks: require strict increasing section order and contiguous payloads with section bounds from next present offset or EOF; first packed section starts at header boundary, no unexplained gaps. Base length = ceil(6N/8), checked with overflow-safe arithmetic. Future header expansion requires explicit header length or a new wire version. Profile/feature sections must consume exactly their bounded range.
Framed container: count N is authoritative; reject EOS within N. Unframed standalone token stream: append EOS 53 before byte padding, exactly one EOS; reading a stream without count still requires byte boundary and feature framing. The EOS does not count toward grammatical token indices. No need to place both termination mechanisms in the framed primary stream.
For archive, preserve raw source bytes and source descriptor; digest (proposed SHA-256) verifies integrity, not authenticity. Exact source retrieval is distinct from rendering the canonical phonetic stream. A deterministic delta format can be added later only after exact reconstruction, compression and corruption tests. Do not imply that raw-source archive can reconstruct lost accent information or that all target scripts can express it.
Compute, Archive, and Interchange policies must explicitly distinguish ambiguous analysis, malformed data, and unrepresentable output. If target cannot represent a feature, require supplemental metadata or explicit lossy opt-in. Do not infer accents or voicing omitted in source script.

## 5. Independently recomputed test vectors
| Tokens | Pad bits | Payload |
|---|---:|---|
| 0,25,24,25 | 0 | 01 96 19 |
| 45,25,47,39,26,48 | 4 | B5 9B E7 6B 00 |
| 45,25,47,39,26,48,53 | 6 | B5 9B E7 6B 0D 40 |
| 0,25,24 | 6 | 01 96 00 |
Grouped feature vector for explicitly assigned udātta at index 1 and independent svarita plus nasalization at index 4: 02 00 00 00 01 01 00 01 02 05 00 07 (12 bytes). It is a synthetic semantic assertion, not inferred from the printed word.
Padding N modulo 4: 0→0, 1→2, 2→4, 3→6. The N=3 vector really can yield a phantom ka from six padding zeros if count ignored; the N=6 vector has only four padding bits and does not furnish a full seventh token. Validate any nonzero padding.
Nine class masks and packing vectors above were recomputed by script. Full malformed-container tests (including CRC-32C, profiles, delta reconstruction, unknown feature handling and the supplied 12 status vectors) remain unexecuted because reference decoder is not implemented. Keep deterministic status codes but add explicit overflow/truncation, missing required feature, and ambiguous analysis errors. Set validation precedence before freeze.

## 6. Next steps
Complete audit of extended phonemes, exact śākhā profile registry, length-delimited extension and source map definitions, status-code precedence and binary/reference decoder before freezing. No ASCII dependence; no changes to Khagola astronomical wire or rules. Proposed license Apache-2.0, publication pending.
