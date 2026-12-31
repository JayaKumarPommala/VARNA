# VARṆA 0.2 RC2 — bounded implementation and release-gate report

**31 December 2026.** This is an additive candidate milestone, not a claim to have collated every manuscript or a frozen scholarly standard. Same 52-byte header (00 02), same native IDs 0–63, same Māheśvara position table and Pāṇinian masks, same Khagola astronomy wire and rules. No licensing grant. RC1 reports are historical measurements; the new implementation supersedes them for the additions below.

## 1. Evidence resolution — what changed and what did not

The 52-row [Gate 1 evidence register](VARNA_v0.2_Gate1_Evidence_Register.md) remains the authority ledger: 4 restricted positive permissions, 1 explicit exclusion, 3 commentary-only attestations and 44 no assertions. Rule 6 is still unallocated, not a hidden positive rule. The finite pass included the following additional accessible witnesses:

| Witness | Direct finding | Encoding decision |
|---|---|---|
| Nāradīyā Śikṣā I.1.2–3 and I.8.1 | The text distinguishes tonal **intervals** (antara) and itself describes three ārcika svaras; “one interval” does not establish one tone. | Do not equate ārcika/gāthika/sāmika with cardinalities 1/2/3. |
| Nāradīyā Śikṣā I.1.12, I.7.1–2 | Seven separately named ranks, from kruṣṭa through atisvāra. I.7 describes their relative placement, not a measured pitch law. | Executable textual rank inventory 129, not the Kauthuma/Rāṇāyanīya/Jaiminīya scale mapping. |
| Nāradīyā Śikṣā II, clause immediately following rules 6–7 on doubling (verse 8 in the displayed section) | Non-final varga member before final member, with Yama in between. | A Sāmavedic parallel only, no assertion for profiles 8–10. |
| Atharva Prātiśākhya, Whitney edition, printed p.396, I.100 | Commentary paraphrases the same-word post-ha interposition; it supplies examples including brahma and vi hnute. | Reinforces existing rule 5; does not expand to velar/palatal nasal. |
| Taittirīya Prātiśākhya, Whitney edition, printed pp.19, 80, I.18 and II.49 | Commentary identifies nose-sounds with Yamas; editor separately discusses XXI.14. | No new nasalized-ha replacement rule. XXI.14 commentary facsimile remains unverified. |
| Vājasaneyi 1934 Madras and Weber | Tamil Digital Library and IIIT catalogue confirm a printed witness exists; relevant printed pages not obtained. The prior independently typeset MIU mūla and digital commentary crosswalk stands. | Do not change the branch-specific status or activate Rule 6. |

Primary Sanskrit anchors (short excerpts): Nāradīyā I.8.1 **उदात्तश्चानुदात्तश्च तृतीयः स्वरितः स्वरः**. Its Yama clause reads **अनन्त्यश्च भवेत् पूर्वोऽन्त्यश्च परतो यदि । तत्र मध्ये यमस्तिष्ठेत्**. The named ranks are listed in I.1.12; their order is also given in I.7.1–2. The Nāradīyā distinction is not sufficient to infer lexical accent from chant notation.

Sources consulted:
- [Nāradīyā Śikṣā, Sanskrit transcription](https://vishvasa.github.io/sanskrit/shixA/granthAH/sAma-vedaH/naradIyA_shixA/)
- [Nāradīyā Śikṣā, MIU typeset witness](https://vedicreserve.miu.edu/shiksha/naradiya_shiksha.pdf)
- [Whitney, Atharva Prātiśākhya (1862), printed p.396](https://upload.wikimedia.org/wikipedia/commons/7/73/The_Atharva-Veda_Pr%C3%A2ti%C3%A7%C3%A2khya%2C_or_%C3%87%C3%A2unak%C3%AEy%C3%A2_Catur%C3%A2dhy%C3%A2yik%C3%A2_%28IA_jstor-592161%29.pdf#page=64)
- [Whitney, Taittirīya Prātiśākhya with Tribhāṣyaratna (1871), scanned first portion](https://upload.wikimedia.org/wikipedia/commons/2/23/The_Taittiriya_Pratisakhya_%28IA_in.ernet.dli.2015.61160%29.pdf#page=83)
- [Ramakrishnan, secondary quotation of XXI.14 commentary, p.200](https://sanskrit.uohyd.ac.in/faculty/amba/PUBLICATIONS/books/WSC17book.pdf#page=216) — corroboration only; not a direct facsimile.
- [Madras 1934 catalogue](https://tamildigitallibrary.in/book-details/TlRjMk16WT1BdG9aYXRvejB0bzk-/TkE9PUF0b1phdG96MHRvOQ--/TWpBPUF0b1phdG96MHRvOQ--), [IIIT scan catalogue](https://sanskritdocuments.org/scannedbooks/SanskritIIIT.html).
- [Paippalāda study, Vedic Heritage Portal](https://www.vedicheritage.gov.in/pdf/Paipalada_Samhita_Atharvaveda.pdf) — identifies relevant textual witnesses, but no independent phonetic permission inferred.

No new permission was established for Maitrāyaṇī, Kāṭhaka, Kapiṣṭhala, Kauthuma, Rāṇāyanīya, Jaiminīya or Paippalāda. Kāṇva Nāsikya remains 14, not a positive rule inferred from non-exclusion. The direct printed commentary collation, especially IV.163–164 and XXI.14, could not be completed; absence of access or evidence is not historical exclusion. The code does not pretend that all available Śikṣā commentaries have been inspected.

## 2. Executable additive registry

[Machine-readable RC2 registry](rc2-registry.json). The codec still treats unrecognized odd TLVs as mandatory (21) and preserves even raw TLVs. ID 13 and 15 are mandatory when present; no new fixed feature bits. Old decoders safely reject the new mandatory records with 21. New readers accept old valid frames unchanged; previously unsupported metadata may now be valid, and known malformed metadata has precise failure statuses. The wire minor byte stays 2, with these additive prerelease registry changes recorded explicitly.

### TLV 13 — derivation-origin metadata

Type 13, then canonical ULEB128 payload length; payload bytes: origin class (0 unknown, 1 primary sparśa, 2 spirant-derived), flags (bit0 independently authorized doubling asserted; bit1 post-spirant exclusion asserted), canonical ULEB128 UTF-8 citation byte count, then the citation. Reserved class/flags return 10. Maximum one per grouped segment; duplicate or contradictory origin-and-authorization flags return 20. A citation string is descriptive evidence, not authentication; this metadata does not by itself prove derivation. It attaches only to an oral non-nasal stop; other anchors return 11. Nonzero flags require a supported asserted school, not profile 128 or an archival-only identity.

For derived Yama (RC1 provenance 01), explicit spirant-origin under Śākala returns 11 at level 9. For proposed relation 3 under profile 2 or 3, where TLV13 is supplied, a missing preceding vowel or authorization, post-spirant exclusion, or spirant-derived origin returns 11. If all narrow preliminary guards pass, Rule 6 remains unallocated and the frame returns 14 at level 11. This is not a comprehensive doubling rule; no auto-promotion via caller flags. Unknown origin alone is a preservable metadata assertion, not an automatic ambiguity error. A valid explicit blocking TLV5 returns 19 under unique decode after earlier validation succeeds. Old relation-3 frames without metadata retain existing failures.

Minimal origin payloads: `0D 03 01 01 00` (primary + authorized assertion), `0D 03 01 00 00` (primary), `0D 03 02 00 00` (spirant), `0D 03 00 00 00` (unknown). The base consonant is untouched. First-component de-aspiration remains the research formula s−1 for zero-based columns 1/3; no surface expansion is executed until a positive scoped rule has been registered.

### TLV 15 — independent accent-state metadata

Two bytes: source marking state (0 unspecified, 1 absent, 2 undecoded, 3 explicitly unmarked, 4 decoded) and recitation state (0 unspecified, 1 ekaśruti, 2 pracaya). Single record per vowel; duplicate, inconsistent decoded/undecoded versus nonzero bit-0 lexical svara, or decoded without the nonzero svara returns 20. Reserved values return 10, nonvowel attachment 11. Lexical svara and recitation are independent; no silent accent inference or contour reconstruction from an unmarked form. Existing adapters do not auto-generate these new assertions; they retain raw source and may refuse strict target rendering. TLV 15 is a new design decision, not a claim that an ancient text specified its wire format.

### Pitch TLV 7 and śākhā identities

Profiles 1–8 remain named but unbound; status 14. Synthetic profile 127 remains test-only. New ULEB128 ID 129 (81 01) explicitly means **Nāradīyā named-rank inventory**, not a branch or measured pitch scale: 0 kruṣṭa, 1 prathama, 2 dvitīya, 3 tṛtīya, 4 caturtha, 5 mandra, 6 atisvāra. Only movement 0 (no movement assertion) is accepted; other movements or out-of-domain ranks return 11, reserved movement values also fail validation. No interval, absolute frequency, melody, duration, school-specific numeral mapping or cross-profile conversion is inferred. No chant melody has been generated or reconstructed.

Separate profile identities 5–10 and 12 now work in top-level **Archive** with original source bytes, even though their semantic rule registries are unbound. Profile 128 remains likewise Archive-only and school-unspecified. These identities do not inherit another school's phonetic permissions; Compute/Interchange without support still return 14. No new permanent extended segment ID allocated; slot 63 remains a reserved escape requiring supported mapping (1/2 historical placeholders still fail 18; unknown extension IDs fail 21). Choosing no allocation is safer than an invented independent phoneme.

## 3. Finite validation and release decision

Run the standard-library Python reference tests, independent C++17 differential tests, and corpus harness. The latter tests source-byte recovery, independent native validation, exact native re-encoding and primary-token equality; all strict rendered text is reparsed. Unsupported targets are counted separately as expected failures, not successful conversions. The 21 source-backed digital phrases across all 12 profile identities (including two ancillary Gṛhyasūtra phrases in place of directly inspected Rāṇāyanīya/Jaiminīya Saṃhitā passages) are not a collation of independent manuscripts, and the broader workspace corpus is not an accented Vedic corpus.

The existing 25 input formats preserve source data in Archive, but not every target can express every feature. No claim of universally lossless strict cross-script text projection. Default runtime resource ceilings remain implementation policy; finite x86-64 validation is not proof of correctness on every platform. The old benchmark remains RC1 historical data; new benchmark, when recorded, is same workload methodology.

**Release decision:** RC2 candidate implementation closes the explicit origin metadata, accent-state separation, archived identity coverage and bounded corpus check gates. It defines a conservative textual-pitch registry without guessing branch contour rules. The broader historical rule, facsimile, slot-63 materialization, cross-school pitch mapping, comprehensive corpus and full release freeze gates remain open; do not tag a frozen standard or assert an open-source license. No further iterative search is implied by this report.

## 4. Executed conformance and corpus results

**26 Python unittest methods passed; 12,993 independent differential probes, 0 mismatches, all 23 statuses 0–22, including 171 new RC2 fixture checks and 1,668 accepted framed vectors re-encoded byte for byte.** The separate C++ undefined-behavior sanitizer build (-fsanitize=undefined, nonrecovering) completed the identical differential suite with no reported sanitizer errors; [results](../compiled/rc2-ubsan-results.json). This does not certify memory safety or other architectures.

[Conformance JSON](../compiled/rc2-conformance.json) · [Source-backed fixture manifest](../tests/fixtures/attested/vedic_excerpts.json) · [Corpus results JSON](../compiled/rc2-corpus-results.json). Digital snippets are identified by phrase locator and URL, and the two ancillary texts are explicitly marked. All 12 profile identities appear as source-backed Archive examples; 9 and 10 are ancillary texts only. Roman lexical marking is a declared input notation, not proof of each exact recitation system.

| Scope | Records | Source bytes | Primary tokens | Opaque tokens | Accent fields | Exact native/Archive recovery |
|---|---:|---:|---:|---:|---:|---|
| Digital Vedic/ancillary phrases | 21 | 2,041 | 768 | 2 | 109 | All |
| Workspace-supplied 108 Upanishad corpus | 8,328 | 3,416,749 | 1,313,523 | 18,709 | 0 | All |

Across 21 × 25 = 525 attempted strict format renders, **286** passed signature reparse and **239** failed closed (15). Not a 525/525 semantic conversion claim. All original bytes recover even when target rendering is blocked. The 8,328 broader records include 18,709 opaque tokens: these are preserved, not phonologically decoded. Its input SHA-256: `edc968729f4598d9f3f290032eb2c020cca023c4f78bc080086b7ad47edf1a94`. The input corpus is not redistributed here; pass the original JSON to the corpus harness to reproduce the stress test.

### Updated benchmark — 100,000 plain segments

| Operation | Python (ms) | Native (ms) | Speedup |
|---|---:|---:|---:|
| validated_encode_prepared | 175.431 | 1.809 | 96.97× |
| validated_encode_binding | 253.265 | 2.977 | 85.07× |
| validate_prepared | 123.581 | 0.637 | 193.92× |
| decode_tokens_tuple | 129.156 | 11.342 | 11.39× |
| pack_bytes | 21.933 | 0.188 | 116.96× |

[Full measurements](../compiled/rc2-benchmark-results.json). Single machine, five batch medians; binding includes Python conversion, and prepared native buffers exclude it. Speedups vary with scheduling and document size. GCC x86-64, OpenSSL libcrypto dependency; no extrapolation to Khagola.

### Engine integration supplement

The complete master TLV registry and downstream compatibility checks are consolidated in [Engine integration](VARNA_v0.2_Engine_Integration.md). This supplement does not change the release-gate decisions above.
