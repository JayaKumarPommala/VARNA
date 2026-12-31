# VARṆA v0.2 — Validation precedence and source-separated phonetic audit
Status: proposed supplementary requirements and initial textual evidence. Existing candidate native IDs, raw masks, and 52-byte container rules are unchanged. No claim of final conformance or full corpus audit.

## A. Deterministic validation
Result contains status (stable integer), byte offset if meaningful, token index if known, section ID and diagnostic detail. Return the first failure by stage, then by ascending section offset, then by ascending record/token index, then by ascending field order. Do not recover silently in strict mode. A distinct diagnostic/archival input adapter may preserve undecoded source with explicit opaque mappings. A CRC is integrity, not authenticity.

### Precedence table (proposed)
| Stage | Check | First applicable status |
|---:|---|---|
| 1 | Complete 52-byte minimum header for supported candidate; no reads beyond supplied span | 16 ERR_TRUNCATED |
| 2 | Magic | 1 ERR_BAD_SIGNATURE |
| 3 | Version support | 2 ERR_UNSUPPORTED_VERSION |
| 4 | CRC-32C bytes 0–47 vs stored LE uint32 | 3 ERR_HEADER_CHECKSUM |
| 5 | Mode, reserved flags, presence/offset consistency; archive source required; compute no source | 4 ERR_INVALID_MODE |
| 6 | Checked size/count arithmetic and index arithmetic | 17 ERR_OVERFLOW |
| 7 | Resource limits before allocation or large scan | 22 ERR_RESOURCE_LIMIT |
| 8 | Sections bounded, aligned with required ordering, nonoverlap, exact coverage; lengths verified against next offset or EOF | 5 ERR_SECTION_BOUNDS; 16 for a bounded section record truncated mid-field |
| 9 | Primary padding bits all zero | 6 ERR_NONZERO_PADDING |
| 10 | EOS absent inside framed primary; standalone token framing requires one final EOS and valid padding | 7 ERR_TERMINATOR_RULE |
| 11 | Reserved IDs 58–62 illegal; opaque ID in pure compute forbidden | 8 ERR_RESERVED_SEGMENT |
| 12 | Feature framing, canonical ULEB128, record count and limits; length-delimited fields consumed exactly | 16 ERR_TRUNCATED / 20 ERR_NONCANONICAL_RECORD / 17 ERR_OVERFLOW / 22 ERR_RESOURCE_LIMIT |
| 13 | Feature indices strictly increasing, in [0,N), no duplicate records | 9 ERR_FEATURE_ORDER |
| 14 | Reserved masks/codes and unknown mandatory extensions | 10 ERR_RESERVED_FEATURE / 21 ERR_UNSUPPORTED_EXTENSION |
| 15 | Required feature/mapping present on 63/57; validate 63 iff extension ID tag | 18 ERR_MISSING_REQUIRED_FEATURE / 11 ERR_ILLEGAL_ATTACHMENT |
| 16 | Legal segment-feature attachment and compatibility, known extension category | 11 ERR_ILLEGAL_ATTACHMENT |
| 17 | Canonical pluta representation in every operating mode | 12 ERR_NONCANONICAL_PLUTA |
| 18 | Required profile known and valid before interpreting school-specific data | 14 ERR_MISSING_PROFILE / 21 ERR_UNSUPPORTED_EXTENSION |
| 19 | Archive source length, mapping and SHA-256 integrity if present/required by profile | 13 ERR_ARCHIVE_MISMATCH |
| 20 | Analysis ambiguity when a requested operation requires a unique reading | 19 ERR_AMBIGUOUS_ANALYSIS |
| 21 | Target format cannot represent present feature under strict policy | 15 ERR_LOSSY_TARGET |
| 22 | Success | 0 OK |

Within parsing stages 8, 12, 14 and 15, field order breaks ties; arithmetic overflow is reported before using the affected value and resource checks before allocation. Stage 6 validates arithmetic available from header; later parse arithmetic reuses status 17 immediately. A decoder may report multiple diagnostics separately but primary code is first applicable. Transport errors are not phonetic ambiguity. A structurally valid archive with explicitly represented ambiguity may return OK when only retrieving original bytes.

### Status registry
0 OK; 1 ERR_BAD_SIGNATURE; 2 ERR_UNSUPPORTED_VERSION; 3 ERR_HEADER_CHECKSUM; 4 ERR_INVALID_MODE; 5 ERR_SECTION_BOUNDS; 6 ERR_NONZERO_PADDING; 7 ERR_TERMINATOR_RULE; 8 ERR_RESERVED_SEGMENT; 9 ERR_FEATURE_ORDER; 10 ERR_RESERVED_FEATURE; 11 ERR_ILLEGAL_ATTACHMENT; 12 ERR_NONCANONICAL_PLUTA; 13 ERR_ARCHIVE_MISMATCH; 14 ERR_MISSING_PROFILE; 15 ERR_LOSSY_TARGET; 16 ERR_TRUNCATED; 17 ERR_OVERFLOW; 18 ERR_MISSING_REQUIRED_FEATURE; 19 ERR_AMBIGUOUS_ANALYSIS; 20 ERR_NONCANONICAL_RECORD; 21 ERR_UNSUPPORTED_EXTENSION; 22 ERR_RESOURCE_LIMIT.

IDs 0–15 retain previous proposed meanings. IDs 16–22 are additions, not changes to primary token codes. Error codes are API status values, not 6-bit phonemes. Unknown optional extensions can be preserved in archive when framing permits; compute must not silently claim interpretation of unavailable mandatory semantics.

### Boundary and test design
- CRC-32C reflected polynomial 0x82F63B78; init/final XOR 0xFFFFFFFF; known check sequence bytes 31 32 33 34 35 36 37 38 39 -> E3069283; LE stored bytes 83 92 06 E3.
- Packed length without overflow-prone 6*N: 3*(N//4) + (0,1,2,3)[N%4] for uint64 N; confirm length <= section size before reading. Check offset+length via length <= file_size-offset, after offset <= file_size.
- Canonical uint64 ULEB128 uses at most 10 bytes, final tenth byte <= 1 with continuation clear; reject overlong encodings and incomplete sequences.
- Multi-fault cases: header truncated + bad magic -> 16; bad CRC + invalid mode -> 3; nonzero pad + reserved primary token -> 6; unexpected EOS + reserved ID -> 7; missing extension metadata -> 18; valid extension metadata on ordinary base token -> 11; long paired vowel + pluta -> 12 in both modes; strict export of nasalization to incapable target -> 15.
- Full decoder test execution pending; these expected results constitute planned conformance cases, not executed end-to-end.

## B. Four-source phonetic audit matrix
Use separate provenance layers; do not merge traditional inventory counts or assume that all traditions have identical phonetics. Every item must have exact Sanskrit passage, work/edition, location, variant readings, scope, category, example, operational distinction, current native mapping, extension proposal, evidence state and test ID. Distinguish text from commentaries and later editions.

| Family | Initial witnesses | Targets | Initial evidence status |
|---|---|---|---|
| Pāṇini | Māheśvara Sūtras; Aṣṭādhyāyī 1.1.8–10, 1.1.69, 1.1.71, 1.2.27–31, 1.2.33–39, 8.4.58 | Raw pratyāhāra ranges, savarṇa, accent, duration, nasality, grammatical transformations | 43 positions / 42 unique raw sounds and nine masks verified previously; rule-context audit pending |
| Patañjali | Mahābhāṣya, Pratyāhārāhnika; discussion on ayogavāha and related vārttikas | Sounds not taught in the basic sequence, grammatical class-inclusion rules, actual examples, commentator vs vārttika attribution | Direct passage located (ayogavāha heard though not taught); full analysis pending |
| Śikṣā | Pāṇinīya 3–5, 9–11, 16–18, 26–28, 38–40, 43–48; Āpiśali, Śaunaka, Śaiśirīya, Yājñavalkya, Vāsiṣṭhī, Bhāradvāja, Vyāsa, Nāradiyā, Gautamī, Māṇḍūkī; remaining catalogued witnesses | Total inventories, vowel qualities/durations, yama, ayogavāha, articulatory features, raṅga, pitch and recitation; differing editions | Pāṇinīya 3–5 and select later verses inspected in two digital witnesses; others queued |
| Prātiśākhyas | Ṛk with Uvaṭa, Taittirīya with Tribhāṣyaratna, Vājasaneyi with Uvaṭa/Anantabhaṭṭa, Śaunakīyā Caturādhyāyikā, Sāmavedic Ṛktantra and Puṣpasūtra | School-specific phonetics, independent/dependent svarita, pracaya, kampa, pitch contours, svarabhakti, accent orthography and saṃhitā/padapāṭha boundaries | Editions identified; Taittirīya opening inventory located; full passage-by-passage audit pending |

### Initial textual clues and design effect
- Pāṇinīya Śikṣā 3–5: explicit 63/64 inventory, categories 21 vowels, 25 stops, eight yādi sounds, four yamas. The four ayogavāha-like entries and additional categories require variant-sensitive accounting. One digital witness reads śambhumate, another sambhavato in verse 3. Neither count is automatically 64 binary tokens: some distinctions are durations or features. Do not allocate yama IDs yet.
- Pāṇinīya Śikṣā 9–11: classification by svara, kāla, sthāna, prayatna and anupradāna; separate features/derived classification are appropriate.
- Pāṇinīya Śikṣā 26–28: raṅga and fractional-mora descriptions warrant explicit duration/recitation feature audit; do not infer a universal acoustical model.
- Pāṇinīya Śikṣā 43–48: recitation distinctions include pracaya; retain independent recitation-state representation.
- Mahābhāṣya, Pratyāhārāhnika: separate ayogavāha discussion is evidence that raw pratyāhāra positions alone do not exhaust grammatical sound treatment. Do not assign extra sound IDs based on one discussion without cross-tradition audit.
- Nāradīyā Śikṣā opening distinguishes ārcika, gāthika and sāmika contexts; a universal signed numeric pitch scale cannot be presumed.
- Taittirīya-Prātiśākhya opening 1.2–3 distinguishes simple vowels and short/long homogeneous pairs. Compare inventory and exception contexts with other schools, rather than forcing one map.

### Classification gate for each proposed sound
A independent phonetic segment; B contextual realization/feature; C duration/contour; D structural boundary/annotation; E orthographic source representation; F unresolved or ambiguous. Assign extension ID only after supporting evidence, context, equivalent-representation policy, assigned registry ID and golden vectors are approved. Original spelling and graphemes are preserved separately in archive mode. Preserve independently each school's evidence.

### Source registry (initial)
- Aṣṭādhyāyī: https://sanskritdocuments.org/doc_z_misc_major_works/aShTAdhyAyI.html
- Mahābhāṣya, Pratyāhārāhnika: https://sa.wikisource.org/wiki/महाभाष्यम्/प्रत्याहाराह्निकम्
- Pāṇinīya Śikṣā, two digital witnesses: https://sanskritdocuments.org/doc_z_misc_major_works/pANinIyashikShA.html ; https://vedicreserve.miu.edu/shiksha/paniniya_shiksha.html
- Nāradīyā Śikṣā: https://vedicreserve.miu.edu/shiksha/naradiya_shiksha.html
- Śikṣā witness catalogs: https://vedicheritage.gov.in/vedangas/shiksha/ ; https://vedicreserve.miu.edu/shiksha/shiksha.html
- Ṛgveda-Prātiśākhya catalog: https://sanskritlibrary.org/catalogsText/fgveda_prAtiSAKya.html ; Uvaṭa edition scan https://www.ebharatisampat.in/pdfs/28142-Rikpratishakyam.pdf
- Taittirīya original text / Whitney edition: https://sanskritweb.net/yajurveda/tp-comb.pdf ; https://sanskritlibrary.org/catalogsText/taittriya_prAtiSAKya.html
- Vājasaneyi edition: https://vishvasa.github.io/sanskrit/shixA/granthAH/yajur-vedaH/shuklaH/vAjasaneyiprAtishAkyam/
- Śaunakīyā Caturādhyāyikā, Whitney 1862 edition record: https://books.google.com/books/about/The_Atharva_Veda_Pr%C3%A2ti%C3%A7%C3%A2khya_Or_%C3%87%C3%A2u.html?id=GVbT8e1mEwgC
Catalog identification is not text verification. Modern transcriptions may have restrictions; independently transcribe public-domain editions or verify redistribution permissions before shipping test corpora.

## C. Release gates
1. Fill all evidence rows and resolve variant-sensitive segment/feature distinction.
2. Define concrete śākhā, length-delimited extension, source-map and ambiguity registries.
3. Freeze error precedence after executable multi-fault vectors.
4. Implement ASCII-independent reference encoder/decoder and execute complete conformance suite.
5. Publish only once scope and limitations are explicit. Existing Khagola astronomical wire representation unaffected, no implementation changes made.
