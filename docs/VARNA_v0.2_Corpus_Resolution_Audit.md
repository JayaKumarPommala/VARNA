# RC2 corpus resolution audit — all 18,709 barriers

**Baseline:** [44ca05c](https://github.com/JayaKumarPommala/VARNA/commit/44ca05c8b91fc1811545213e51e7a65b9fbf11f1). The exact workspace-supplied 108-Upaniṣad corpus is pinned by SHA-256 `edc968729f4598d9f3f290032eb2c020cca023c4f78bc080086b7ad47edf1a94`. This is a corpus-specific, reproducible orthographic audit, not an independent critical edition, proof of every recitation, or change of wire format. The corpus is not redistributed in this branch.

## Executive results

| Metric | RC2 baseline | Audit / rebuilt index |
|---|---:|---:|
| Works | 108 | 108 |
| Recovered records | 8,328 | 8,328 |
| Native segment positions | 1,313,523 | 1,313,523 |
| Native token postings (includes existing boundary IDs) | 1,294,814 | 1,294,776 (98.5728%); 38 invalid default-vowel postings suppressed |
| Original opaque/barrier positions | 18,709 | 18,709 accounted for |
| Exact source-marker postings | Not indexed separately | 18,709 (100% of barriers) |
| Resolved structural/formatting roles | Not separately counted | 16,810 (89.85% of barriers) |
| Remaining unresolved phonetic/notation positions | Not separately counted | 1,899 |
| Known native positions plus resolved structural roles | 1,294,814 | 1,311,586 (99.8525%) |
| Records with no remaining unresolved phonetic/notation markers | 286 fully native-indexed | 7,539 (90.53% of records; structural barriers remain) |
| New inferred native phonemes | — | 0 |

**Coverage distinction:** 99.8525% is combined position-role coverage, not phonetic decipherment accuracy. Native token coverage is 98.5728%, compared with 98.5757% previously. The conservative projection guard removes 38 falsely assumed inherent-a tokens before explicit unsupported short-vowel signs. Exact-glyph access for every barrier provides another explicitly separate search mode. No phrase query is allowed to cross a barrier, even a classified structural marker. The 286 fully native-indexed records are unchanged. The 7,539 count includes records carrying known structural marks and does not certify an uninterrupted native phonetic sequence. No other existing native postings are reclassified, including previously parsed source abbreviations.

## Exhaustive mutually exclusive triage

| Bucket | Count | Disposition |
|---|---:|---|
| U-01 explicit structural/layout role | 16,810 | Separate postings, raw bytes preserved; no lexical bridge |
| U-02 recitation/duration or nasal-mark ambiguity | 647 | Exact glyph accessible; no automatic recitation mapping |
| U-03 literal sign, unsupported spelling or ambiguous punctuation | 1,252 | Exact glyph accessible; do not assert a unique phonetic reading |
| U-04 deferred extended segment (slot 63) | 0 | No occurrence in the audited positions |
| **Total** | **18,709** | Every position has exactly one audit row |

| Reason | Count | Decision rule |
|---|---:|---|
| R01 | 14,584 | Numeric reference bounded by daṇḍa or double periods, including a final post-daṇḍa reference |
| R02 | 1,486 | Exact printed Bṛhadāraṇyaka citation pattern, including punctuation in its abbreviation and reference |
| R03 | 306 | Explicit Unicode punctuation identity, not a claim about lexical or metrical meaning |
| R04 | 432 | Explicit ASCII double-period divider |
| R05 | 2 | ZWNJ between an explicit virāma and recognized consonant; formatting control, not a new sound |
| R06 | 290 | Numeral outside verified reference pattern; possible duration, chant or numbering |
| R07 | 357 | 356 U+A8F3 candrabindu-virāma and one unresolved ordinary candrabindu |
| R08 | 862 | U+0950 ॐ: identifiable written sign; do not replace with a guessed phonetic sequence |
| R09 | 125 | Unsupported or orphan vowel signs and RRA-related forms |
| R10 | 265 | Full stop/colon without verified divider or reference context |
| R11 | 0 | Other unsupported source |
| R12 | 0 | Deferred slot 63 |

The 290 numeral cases include 134 Devanāgarī digit three and ten ASCII digit three. These are not all pluta; a numeral inside the text may denote duration or an edition number. E.g. Kena 4.4 has attached digit-three forms and Taittirīya 2.6 and 3.10 display extended-recitation forms. The [Kena bhāṣya witness](https://www.ahambrahma.in/upanishads/kenopanishad) and [Sanskrit notation guide](https://prakrit.info/vrddhi/assets/pdf/av-deva.pdf) corroborate the duration convention, but do not establish a per-occurrence active edition/recitation profile for the entire imported corpus. All 290 remain exact-source searchable without guessing a value or anchor.

The [Unicode Devanagari Extended chart](https://www.unicode.org/charts/nameslist/n_A8E0.html) distinguishes the candrabindu-virāma sign from ordinary candrabindu. Its written identity does not license a uniform nasal realization across schools. Similarly the [Devanagari chart](https://www.unicode.org/charts/nameslist/n_0900.html) identifies the ॐ sign and the separate short vowel signs. Neither the 862 ॐ tokens nor 125 spelling cases are declared corrupt; they lack a unique supported full phonetic encoding under this archive profile. No transliteration, correction, or acoustic interpretation was invented. All 401 existing ambiguity-TLV positions (357 nasal-mark and 44 RRA cases) remain blocked.

## Rebuilt search index

The new additive SQLite `varna_marker` table is keyed by source ID and original token position and records byte start, byte length, exact glyph bytes, reason, ambiguity flag and slot number. Exact glyph search and reason filtering are supplied by `AuditedSearchIndex.find_marker()`; `find_resolved_structure()` lists only the positively classified structural rows. The existing `varna_token` schema, phrase query behavior and original RC2 frames stay intact. The new `varna_projection_guard` table removes 38 false inherent-a postings (37 preceding short-o and one preceding short-e). Their original frames are preserved; no replacement vowel is asserted. A separate [38-row guard ledger](../integration/corpus-audit/projection-guards.csv) identifies the exact source locations and linked marker. The 18,709 baseline ledger rows are unchanged, and 38 additional dependent positions are guarded, so effective phonetic/notation uncertainty comprises 1,937 positions besides the classified structural ones.

Reproduce from the pinned copy of the corpus (new database path required):

`python -m integration.corpus_triage /path/to/corpus.json /path/to/new-search.db integration/corpus-audit`

- [Implementation](../integration/corpus_triage.py) · [tests](../tests/test_corpus_triage.py)
- [Machine-readable results / all 39 source forms / per-work breakdown](../integration/corpus-audit/results.json)
- Complete position ledger: [1–5,000](../integration/corpus-audit/positions-01.csv), [5,001–10,000](../integration/corpus-audit/positions-02.csv), [10,001–15,000](../integration/corpus-audit/positions-03.csv), [15,001–18,709](../integration/corpus-audit/positions-04.csv).
- Ledger coordinates are zero-based work index, record index, native token position and UTF-8 byte range in the pinned record. Glyph hex is original bytes. The CSVs give every position, not a sample, and do not copy the surrounding source passages. Ledger digests are recorded in results.json.
- The rebuilt local database includes complete source frames and is not published with the repository, to avoid redistributing the source corpus. The generator and complete audit ledger are published.

## Verification

The audit rebuilt a fresh persistent index, decoded and recovered all 8,328 original records byte-for-byte, reconciled all 1,313,523 positions, tested exact lookup of all 39 raw forms totaling 18,709 positions, verified zero overlap between marker/guard and native-token postings, and passed SQLite integrity and foreign-key checks. Synthetic tests verify that a potential duration digit is not treated as a citation, same-glyph roles are distinguishable, matching never crosses a classified barrier, and no false inherent-a match survives an unsupported explicit short-vowel sign. The per-position ledger is hash-verified and counted independently.

[Regression results](../integration/corpus-audit/regression.json): all 38 Python methods passed with both pinned upstream engines enabled, 12,993 Python–C++ differential checks produced zero mismatches, and 648 Khagola kernel comparisons passed. All 64 IDs, nine raw Pāṇinian masks, reference adapter, Python codec, C++ codec/C ABI, and Khagola wire remain unchanged. No new TLV or slot-63 allocations. The four scholarly release gates remain open. No license grant is introduced by this audit.

## Follow-up audit

[Praṇava and Vedic nasal notation](VARNA_v0.2_Notation_Audit.md) examines all 1,218 ॐ and ꣳ positions and adds a separate notation-identity/context search without asserting a new phonetic expansion.
