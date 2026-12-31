# Expanded morphology, sandhi, compounds and Sanskrit commentary

Additive RC2 research overlay. The previous index and 8,328 archived corpus records remain immutable. These are **candidate analyses, not a completed contextual parse**.

[Open expanded search](../reader/knowledge/index.html) · [Search original Sanskrit commentary](../reader/knowledge/commentary/index.html).

## Coverage

| Measure | Count |
|---|---:|
| Written occurrences across 108 Upaniṣads | 122,058 |
| Previous candidate-bearing occurrences | 18,560 |
| Direct candidates after expansion | 39,541 |
| Occurrences with direct or split candidates (union) | 44,882 |
| Newly covered occurrences (union) | 26,322 |
| Still without a candidate | 77,176 |
| Distinct forms with split candidates | 1,892 |
| Distinct candidate splits | 2,327 |
| Occurrences with split candidates | 5,707 |
| Sandhi candidate forms / occurrences | 1,526 / 4,876 |
| Compound candidate forms / occurrences | 542 / 1,343 |
| Semantic concepts | 121 |
| Candidate concept mentions | 11,795 |

The baseline open-occurrence frequency audit reconciles to 103,498. Direct and split counts overlap; do not sum them. Coverage is 36.77%, not disambiguation accuracy.

## Analysis methods

* Explicit candidate lexicon: pronoun paradigms, indeclinables, nominal stems and contextual aliases; multiple grammatical cells remain distinct.
* Pin Pāṇini implementation at `aba3c2da1f81c2dd813bb7a90798413067a68b8c`. Computed forms use the existing engine, not suffix guesses. Whitney (1889), chapters VII and XVI, provides classical paradigm and indeclinable reference tables; editorial entries and contextual aliases are labelled.
* Two-member native-token recombination uses Pāṇinian vowel and stop sandhi and specified visarga transformations. Candidate splits retain member lemma sets and sūtra locators. Unchanged concatenation is a compound candidate only, not evidence of a particular samāsa relationship. This is not a recursive comprehensive parser.
* The expansion only annotates eligible clean forms. Marked/barrier occurrences remain unresolved. No inferred Vedic accents, no re-encoding or source rewriting.
* Concept links are editorial candidate vocabulary. Co-occurrence is not a theological or causal assertion.

## Original Sanskrit commentaries

The separate commentary index contains explicit bhāṣya-anchored sections from GRETIL Sanskrit IAST transcription (source repository pinned at `96e96220c686c9083d1646f85d5289cf0ab9e9ff`). The manifest retains source URL, attribution, license and original TEI SHA-256. Commentaries ascribed to Śaṃkara are not authenticated by this index.

| Work | Anchored sections | Written occurrences |
|---|---:|---:|
| Īśā | 18 | 1,362 |
| Aitareya | 26 | 1,807 |
| Bṛhadāraṇyaka | 386 | 55,696 |
| Chāndogya | 543 | 30,281 |
| Māṇḍūkya | 12 | 1,174 |
| Praśna | 67 | 4,636 |
| Taittirīya | 33 | 8,782 |
| Kaṭha | 117 | 7,405 |
| **Total** | **1,202** | **111,143** |

110,173 written occurrences have strict native projections; 8,330 candidate concept mentions are indexed. Unassigned prefaces, independent mūla sections, undocumented boundaries and other commentaries are not published as attributed commentary. Embedded quotations remain part of the commentary section. Source references are edition-specific and are not automatically aligned to the root edition. This is original Sanskrit transcription, not English translation; it does not claim facsimile collation or complete bhāṣya coverage. The remaining 100 works have the earlier commentary reference register only, pending reliable text and redistribution verification.

The adapted commentary data is CC BY-NC-SA 4.0 per the source TEI license. See [attribution](../reader/knowledge/commentary/ATTRIBUTION.md). This does not grant a license for the VARṆA code.

## Rebuild

From the repository root, with a checkout of the pinned Pāṇini engine and the eight pinned GRETIL TEI source files:

* `python -m integration.knowledge_expansion --help` — rebuild the overlay and optional SQLite tables.
* `python -m integration.commentary_index --help` — extract and index commentary; add the commentary SQLite tables to the expanded database.

The static UI validates shard digests. SQLite tables `additional_analysis`, `split_candidate`, `split_occurrence`, `commentary_source`, `commentary_record`, `commentary_term`, `commentary_concept` and `commentary_concept_mention` are additive. No shared server is required.

## Open gates

77,176 occurrences still need morphological or segmentation candidates, and candidate-bearing forms need contextual validation. Remaining commentaries, recursive compounds, Vedic irregular and verbal paradigms, contextual case and sense disambiguation require further evidence. The four pre-existing RC2 scholarly gates remain open. All 64 base IDs, nine masks, RC2 frames and Khagola wire rules are unchanged.
