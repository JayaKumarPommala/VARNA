# Independent attested morphology, recursive compounds and commentary witnesses

[Search expanded analysis](../reader/knowledge/index.html) · [Search mixed Sanskrit commentary editions](../reader/knowledge/witnesses/index.html) · [Commentary-only index](../reader/knowledge/commentary/index.html).

## Coverage and methodological limits

| Measure | Result |
|---|---:|
| Written occurrences across 108 Upaniṣads | 122,058 |
| Previous candidate-bearing occurrences | 44,882 |
| Current candidate-bearing occurrences | 59,715 |
| New candidate-bearing occurrences (union) | 14,833 |
| Still without a candidate | 62,343 |
| Marked occurrences within remaining total | 5,805 |
| DCS source works / files / strict source tokens | 13 / 269 / 46,676 |
| Exact DCS matched forms / occurrences | 4,727 / 49,511 |
| Newly candidate-bearing direct occurrences | 13,192 |
| Recursive compound forms / occurrences | 1,305 / 1,787 |
| Distinct recursive ordered member groups | 1,716 |
| Retained bracket witnesses | 4,536 |
| Forms flagged limited | 701 |
| Semantic concepts / candidate concept mentions | 121 / 13,142 |

DCS is the Digital Corpus of Sanskrit, Oliver Hellwig, [CC BY 3.0](https://www.sanskrit-linguistics.org/dcs/index.php?contents=impressum). Pinned source commit `8aeed5a1343d0e48b64eb32af8c00e8c6eb29359`; 269 selected CoNLL-U files, each independently matched to its Git blob hash during retrieval and recorded by SHA-256. Only exact reversible native forms are admitted; DCS uses sandhi-split words, so a type attested in the parallel corpus does not establish that grammatical interpretation at every target occurrence. Each candidate retains a source file, sentence and token witness and attestation count. No context-sensitive parse, accent or case is inferred. Counts are overlapping, not additive except the union.

Recursive candidate trees use attested word/stem leaves and the pinned Pāṇini internal vowel sandhi procedures or unchanged concatenation. Each binary node retains its exact native output and applicable rule. Ordered member alternatives are grouped while distinct bracketings remain inspectable. Single-vowel leaves are rejected by this scoped conservative implementation. Search is bounded by 48 native tokens, depth four and eight tree candidates per node; limit flags make potentially incomplete groups visible. No assertion that any given compound is semantically valid or uniquely parsed.

[Five synthetic regression cases](VARNA_v0.2_Recursive_Splitter_Regression.md). An independent replay test checks every stored node against the supported native vowel rules.

## Sanskrit commentary editions and verification

The eight previous GRETIL commentary-only shards and 1,202 explicit sections stay unchanged. In addition, 23 independent Muktabodha Sanskrit editions of Upaniṣadbrahmayogin are indexed as a **separate mixed mūla/commentary evidence tier**: 3,304 source paragraphs, 44,687 written occurrences, and 23 explicitly bounded vivaraṇam paragraphs within six works. The remaining material is mixed and never labelled as commentary-only. Source line spans are literal transcription line numbers, not invented verse citations.

The six Yoga texts have explicit inspected opening vivaraṇam regions. The Saṃnyāsa volume has 17 verified work-heading ranges: Avadhūta, Āruṇeya, Kaṭharudra, Kuṇḍikā, Jābāla, Turīyātītāvadhūta, Nāradaparivrājaka, Nirvāṇa, Parabrahma, Paramahaṃsaparivrājaka, Paramahaṃsa, Brahma, Bhikṣuka, Maitreyī, Yājñavalkya, Śāṭyāyanīya and Saṃnyāsa.

The source files are from the pinned [Muktabodha corpus](https://github.com/tokushige-koyasan/muktabodha-corpus/tree/44608ff3167d3b6f4186015e33bbf7694ebb6645), whose catalogue lists CC BY-NC 4.0 for each of the seven source files. The witness data and its attribution are isolated from GRETIL CC BY-NC-SA data and DCS CC BY 3.0. Software license remains unconfirmed.

The complete all-108 printed source register is accessible beside the mixed-edition search. The remaining 77 works do not yet have separately published searchable Sanskrit commentary-containing texts in these two indexes. The Adyar scan has 3,580 pages and its Archive OCR metadata records English OCR, not trustworthy Sanskrit. It is not promoted into a verified search index.

[Source-verification checklist: Kena, Muṇḍaka and Śvetāśvatara](VARNA_v0.2_Commentary_Source_Checklist.md). All three are held pending verification of edition, attribution, reuse, anchor separation and collation.

## Additive storage and validation

Rebuild `python -m integration.attested_analysis --dcs PATH --panini PATH --sqlite NEW_DB` (or omit the source options to rebuild from static data). Add witness tables with `python -m integration.commentary_witness --source PATH --sqlite NEW_DB`. DCS and recursive data are separate from RC2; the commentary witnesses are separate from both root and commentary-only tables. No shared server is needed.

The 64 native IDs, nine masks, existing archive frames, Khagola wire and Pāṇini implementation are untouched. Existing commentary data remains unchanged. The remaining 62,343 occurrences, sense/parse disambiguation, additional compound rules, blocked single-vowel members and unresolved commentary boundaries are open research rather than inferred completions.

## Supplemental exact-type evidence (2026-12-31)

A separate [DCS parallel manifest](../reader/knowledge/parallel-manifest.json) adds 162 CoNLL-U source files from 10 works (108,593 eligible annotated source tokens). The same pinned DCS commit and CC BY 3.0 terms apply. Only exact reversible native written-form matches are added for previously open clean forms. No selected contextual analysis or new compound inference is claimed.

| Measure | Previous | Current |
|---|---:|---:|
| Candidate-bearing written occurrences | 59,715 | 65,901 |
| Remaining without candidates or marked | 62,343 | 56,157 |
| Additional distinct written forms with candidates | — | 2,282 |

The [current queue](../reader/knowledge/parallel-remaining.json.gz) retains all remaining positions. No existing source shard, recursive tree, root index or morphological assignment is rewritten. Three new digital edition Sanskrit witnesses add searchable prose blocks; see the source checklist for the remaining collation gates. Total distinct works with searchable commentary-containing text across the three isolated collections is 34 (8 original, 23 mixed, 3 digital edition witnesses); 74 remain outside those published collections. This is not the count of fully verified bhāṣya texts.

## Whole-corpus candidate pass (2026-12-31)

The complete pinned DCS CoNLL-U corpus was downloaded from its commit archive and each of 16,051 source files independently checked against the pinned Git blob hash. Across 271 source works, 5,738,242 eligible annotated tokens supply additional exact-form or bounded compound-member witnesses. The 6-bit core is not changed.

| Measure | Prior | Current |
|---|---:|---:|
| Candidate-bearing written occurrences | 65,901 | 94,323 |
| Open written occurrences | 56,157 | 27,735 |
| Additional exact-form candidate occurrences | — | 9,023 |
| Additional compound candidate occurrences | — | 19,399 |
| Additional compound member groups | — | 44,063 |

The new layer only touches previously open, clean forms. It accepts exact written forms or replayable internal vowel junctions/unchanged concatenation with every member attested as a DCS nominal stem or final word. Both branchings are supported. Limits: 40 native tokens, depth 3, 8 hypotheses per node; 8,343 forms hit search limits or are over length. These are **candidates, not resolved Sanskrit contextual morphology**. One exact member attestation is retained per surface member; alternative senses and grammatical analyses are not exhausted. Marked forms and unresolved source text are not guessed. The complete source and queue manifests, plus 19 hashed analysis shards, remain separate from the earlier indices.
