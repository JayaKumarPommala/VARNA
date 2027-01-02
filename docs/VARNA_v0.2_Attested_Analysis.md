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

## Reverse Pāṇinian candidate derivation (2026-12-31)

This additive pass starts from the 27,735 open occurrences in the whole-corpus queue and checks all 21,930 clean occurrences for bounded reverse derivations. The 5,805 marked occurrences are deliberately not promoted. It does not repeat exact-type matching. The pinned Pāṇini engine is `aba3c2da1f81c2dd813bb7a90798413067a68b8c`; the DCS corpus pin is unchanged. All 16,051 source-file SHA-256 values were verified again before use.

| Measure | Prior | Current |
|---|---:|---:|
| Candidate-bearing written occurrences | 94,323 | 101,599 |
| Remaining open | 27,735 | 20,459 |
| New candidate-bearing occurrences (union) | — | 7,276 |
| New distinct written forms | — | 5,074 |
| New occurrences with nominal candidates | — | 72 |
| New occurrences with finite candidates | — | 4 |
| New occurrences with external sandhi candidates | — | 7,243 |
| Occurrences with both morphology and sandhi candidates | — | 43 |
| Nominal / finite candidate rows | — | 119 / 7 |
| External sandhi candidate rows | — | 24,017 |
| Three-word external sandhi candidate rows | — | 19,484 |
| Forms with bounded search limits | — | 5 |

Only completed, exact native forward replay is accepted. A proposed regular masculine/neuter a-stem or feminine āp-stem hypothesis is qualified by an independently annotated DCS nontrivial inflection cell that the engine reproduces exactly, including its gender, case and number. This is class evidence rather than proof of the contextual analysis; no unsupported paradigm is extrapolated. Of 4,361 qualified stem/gender pairs, only forms actually matching clean open target spans are published. Finite hypotheses come from engine-licensed gaṇa cells, including qualified passive and impersonal requests and reviewed lexical preverbs, with exact tiṅ replay; accent-sensitive Vedic cells remain outside this pass.

External sandhi uses independently witnessed non-compound DCS word forms (355,210 eligible surface forms, one existence witness each) and the actual supported external vowel and stop junctions, plus the segmenter's unchanged vowel-to-consonant boundary. Ordered two- and three-word sequences use left-to-right replay. These are *external word divisions*, not automatically compound members or selected sentence parses. An existing native token sequence is never rewritten. The 32-candidate cap per subproblem is reported, not used to select a winner. Right-branching internal compound trees remain in the prior layer. No new semantic senses, arbitrary derivational suffixes, Vedic accents or commentaries are invented. Still open: 14,654 clean occurrences and 5,805 marked occurrences, wider kṛt/taddhita, unsupported nominal classes and historical/lexical sandhi, longer segmentations, contextual disambiguation, and remaining commentary texts. The 108-work commentary register remains unchanged (47 local commentary-containing works; 61 external-only).

The [reverse manifest](../reader/knowledge/reverse-manifest.json) pins the parent manifest, source locators, checksums and limits; [remaining queue](../reader/knowledge/reverse-remaining.json.gz) reconciles exactly to the published counts. Oliver Hellwig's Digital Corpus of Sanskrit, CC BY 3.0, remains independently attributed; software licensing stays unconfirmed. All 7,938 distinct source token witnesses in 3,068 source files were checked directly. The reader has a dedicated Reverse Pāṇinian derivation search with source citation links; ordinary sandhi lookup also includes these candidates.

Rebuild from the repository root with `python -m integration.reverse_derivation DCS_FILES PINNED_PANINI_REPO`. For an existing full-layer SQLite copy, call `integration.reverse_derivation.db(OUT, copy_path)`; it adds a `reverse_candidate` table and nominal/finite analysis rows, without changing original records. Independent forward/source tests can be run with `VARNA_PANINI_PATH` and `VARNA_DCS_PATH` set to the pinned local repositories. The 64 IDs, nine Pāṇinian masks, all archive and reader-data frames, and Khagola wire remain unchanged.

## Derivational, written-span and commentary locator pass (2026-12-31)

All 20,459 remaining occurrences were audited against the previous queue. The 14,654 clean occurrences were eligible for new candidate generation; the 5,805 marked occurrences remain outside strict grammar coverage. The complete pinned DCS source inventory (16,051 files) was SHA-256 verified before processing.

| Measure | Prior | Current |
|---|---:|---:|
| Strict candidate-bearing written occurrences | 101,599 | 102,994 |
| Remaining strict open occurrences | 20,459 | 19,064 |
| Newly candidate-bearing clean occurrences | — | 1,395 |
| Newly candidate-bearing clean forms | — | 792 |
| Exact DCS written-span candidate occurrences | — | 1,313 |
| Deeper recursive compound candidate occurrences | — | 80 |
| New recursive member groups | — | 400 |
| Kṛt completed conditional requests | — | 12 |
| Kṛt new candidate-bearing clean occurrences | — | 0 |
| Taddhita completed conditional requests | — | 353 |
| Taddhita new candidate-bearing clean occurrences | — | 2 |
| Marked avagraha occurrences with exact parallel span evidence (not promoted) | — | 311 |

The DCS CoNLL-U multi-token ranges directly preserve written saṃhitā spans with their annotated token members. They provide independent parallel type evidence rather than a contextual parse of every matching Upaniṣad occurrence. The analysis stores the exact literal range, source file/sentence/range ID, upstream member labels, and all retained distinct candidate annotations. The 32-candidate bound prevents unbounded ambiguity; 1,327 excess annotation observations hit this bound. No samāsa relation or affix is inferred from those labels. Four-level recursive compound search (up to 48 native tokens, eight hypotheses per node) adds 400 ordered-member groups, with 3,459 forms encountering a search bound. Existing tree and source interpretation remains untouched.

Kṛt uses the pinned engine's explicitly supported roots and affixes; taddhita uses attested nominal bases and conditional relation licenses (tva/tal, limited descendant and matup cases). Only completed exact output and supported inflection replay become candidates. This pass generated 12 completed kṛt requests but none added a new eligible written occurrence; it generated 353 completed taddhita requests and two new candidate-bearing occurrences. This is not a general kṛt/taddhita analyzer and no semantic relation is selected.

### Marked source and accent audit

| Existing marked occurrence category | Count |
|---|---:|
| Explicit avagraha with otherwise representable phonemes | 3,640 |
| Feature-marked spans (including nasal notation) | 672 |
| Opaque or other source notation | 1,493 |
| Total | 5,805 |

311 avagraha occurrences have exact external DCS written-span parallel evidence. They remain marked strict barriers; the sidecar exposes the upstream member annotations without changing source slots or promoting an unverified reading. Inspection of this particular marked queue found zero literal U+0951–U+0954 or U+1CD0–U+1CFF signs; the feature-marked subset contains nasal notation including candrabindu and U+A8F3. It does not justify recovering absent lexical svara or school-relative pitch. Earlier verified accent, kampa, pluta and notation evidence remains intact. The remaining clean queue is 13,259 occurrences; 5,805 marked occurrences remain separate.

[Derivational manifest](../reader/knowledge/derivation-manifest.json) · [remaining queue](../reader/knowledge/derivation-remaining.json.gz) · [marked source classification](../reader/knowledge/derivation-marked-audit.json.gz). Search **Kṛt, taddhita, attested spans and marked audit** in the research interface. The strict 64 IDs, nine masks, core archive, Khagola wire, previous data shards, and original source accents are unmodified.

### Searchable commentary locators for the 61 external-only works

The already pinned Pramāṇa/Indike commentary catalogue now has an additive literal word locator index for all 61 external-only works: **1,893 provider-labelled Sanskrit prose passages and 54,801 written word occurrences**. Each passage links to its original source, with page and prose digests; root-text blockquotes are excluded. Exact IAST query keys and strictly round-trippable Devanāgarī aliases are indexed as unordered SHA-256 word keys with counts and passage IDs, not as a locally redistributed transcription. There are 55,669 query hashes. This is a separate source-navigation tier, because the provider reports partial digitizations from the Adyar Library series and redistribution rights for individual edition transcriptions are not fully established. No facsimile collation, completeness, Sanskrit correction, or inferred commentary reading is claimed. The existing 47 local commentary-containing editions and their own attribution remain unchanged. Thus all 108 works now have local research or external partial commentary passage search, **not 108 complete local commentaries**.

[Search the 61 external commentary witnesses](../reader/knowledge/commentary-locators/index.html) · [attribution and scope](../reader/knowledge/commentary-locators/ATTRIBUTION.md).

Rebuild from the repository root: `python -m integration.derivational_evidence DCS_FILES PINNED_PANINI_REPO` and `python -m integration.commentary_locator_index PINNED_CATALOGUE_PAGES`. The corresponding `db(OUT, COPY_PATH)` functions append isolated derivational and external-commentary locator tables to a copy of the previous database. No alteration to canonical frames. Unknown, context-dependent and source-unavailable analyses remain open, including wider kṛt and taddhita, longer compounds, and missing original accent witnesses.

## Sanskrit Heritage and supplied Sanskrit witnesses (2026-12-31)

The previous 19,064-occurrence queue was rechecked with the independently licensed Sanskrit Heritage version 3.84 (2026-09-30), SHA-256 pinned in the [manifest](../reader/knowledge/heritage/manifest.json). 1,289,335 XML records processed, 487 records with unsupported literal spelling excluded. No SLP1 dependency enters the core: the external source notation is converted to immutable native IDs only for matching. Whole-word evidence retains the exact generated XML form, homonym-indexed stem and tag tree. These are generated candidate readings, not attested contextual parses. Compound evidence requires an explicitly labelled initial compound member and independently listed terminal full form, then exact bounded right-branching joining via the pinned Pāṇini vowel rules. Each leaf retains one existence witness, not an exhaustive inventory of competing lemmas. External candidate joins independently listed full forms, with bounded vowel replay and restricted Pāṇinian anusvāra (8.3.23), ru/guṇa (8.2.66, 6.1.113–114, 6.1.87), pūrvarūpa (6.1.109) and conditional final visarga (8.3.15); these depend on the supplied boundary, non-pluta and exception context, not selected by surface alone. All candidates are replay-tested. Rule-origin IDs are citations, not changes to the Pāṇini implementation.

| Coverage | Count |
|---|---:|
| Prior strict candidate-bearing spans | 102,994 |
| Additional generated morphology | 55 |
| Additional compound candidates | 415 |
| Additional external sandhi candidates | 613 |
| **Total additional clean occurrences** | **1,083** |
| **New strict candidate-bearing occurrences** | **104,077 of 122,058** |
| Remaining clean occurrences | 12,176 |
| Remaining marked occurrences | 5,805 |
| **Remaining total** | **17,981** |
| Marked avagraha occurrences with new Heritage hypotheses, not strict coverage | 1,284 |

The marked count may overlap previous DCS parallel witnesses; do not add it to strict coverage. Eight candidates per search node, right-branch depth three, length at most 48 native tokens. 287 clean forms hit search bounds. There is no asserted resolution of the preferred grammatical or Vedic reading. Selected source annotations and the remaining queue are published separately under [LGPL-LR](../reader/knowledge/heritage/ATTRIBUTION.md); the software license is still unconfirmed.

### Supplied Sanskrit PDFs

[Hashed inventory and source locators](../reader/knowledge/uploaded-witnesses.json) records six supplied PDFs (4,883 pages). The Adyar combined Sanskrit scan has exactly the earlier SHA-256; it supplies no new machine-readable commentary. Kāśikā is image-only and has no validated Sanskrit OCR. The Bṛhadāraṇyaka accented edition provides 15,776 extracted accent characters; 11 of 442 corpus records have unique entire-paragraph matches after removing only editorial punctuation, spaces, and the written accent characters. Those are separate page and recension locators, not automatic accent imports. No restricted volunteer transcription is republished. Other Bṛhadāraṇyaka records require further collation. Printed VP and TP locators are recorded in the Gate 1 register, with positive Kāṇva Nāsikya and Rule 06 still unallocated. The digital Ṛgveda Uvaṭa text confirms the four-class wording and spirant-origin exception but is not a new independent printed scan.

Rebuild with `python -m integration.heritage_evidence SOURCE_XML_GZ PINNED_PANINI_REPO`; `integration.heritage_evidence.db(OUT, COPY_PATH)` appends separate candidate and marked tables. The 64 IDs, all nine masks, RC2 source and frame data, all commentary source tiers, and Khagola are unchanged.

## Iterative Heritage replay pass

The pinned Heritage XML and Pāṇini revision were rechecked against the 17,981-span residual queue. The additive [loop manifest](../reader/knowledge/heritage/loop/manifest.json) pins the preceding manifest and all three output shards. The search uses both left and right binary bracketings, limits of 2, 3, 4 and 6 members, maximum 80 source tokens, eight retained candidates and 12,000 recursive states per search. It stops reprocessing a form when any candidates have been retained; later passes do **not** exhaust alternative parses. Each leaf carries one exact Heritage initial-compound or full-form existence witness; each binary node stores its input junction, output and rule trace. The bounded stop-sandhi engine extends external junctions. Identity concatenation is a lexical segmentation hypothesis, not a proof that all grammatical conditions hold. No candidate is selected as a correct contextual analysis.

| Maximum members | Eligible form examinations | New clean candidate-bearing occurrences | Marked candidate occurrences (not promoted) | Limited form examinations |
|---:|---:|---:|---:|---:|
| 2 | 13,161 | 30 | 691 | 0 |
| 3 | 12,696 | 72 | 400 | 25 |
| 4 | 12,323 | 229 | 271 | 1,332 |
| 6 | 11,947 | 524 | 168 | 2,936 |
| Total | 50,127 | 855 | 1,530 | 4,293 |

The 855 newly candidate-bearing occurrences span 761 distinct forms, with 700 compound and 4,534 external sandhi candidate records. Coverage is now 104,932 of 122,058 written occurrences (85.97%), leaving 11,321 clean and 5,805 marked occurrences, total 17,126. The 1,530 marked occurrences may overlap earlier marked witnesses and do not alter strict coverage. Examination counts include repeated forms across passes, and limited examinations are not unique forms. These counts measure candidate availability, not morphological accuracy or completed philological resolution.

Rebuild: `python -m integration.heritage_loop SOURCE_XML_GZ PINNED_PANINI_REPO`. Apply `integration.heritage_loop.db(OUT, COPY_PATH)` to a copy of the preceding SQLite index. The static reader verifies the parent and shard hashes, presents the new candidate trees and leaves marked barriers intact. The four scholarly gates, local commentary coverage (47 works; 61 external references), 64 IDs, nine masks, canonical frames, Khagola and project licensing remain unchanged. Further expansion requires authoritative contextual evidence; increasing search bounds alone is not a proof of a preferred reading.

## Same-work contextual witness audit

[Context witness ledger](../reader/knowledge/context-witness/manifest.json) is a separate read-only layer on the preceding iterative residual queue. It compares exact native token strings with eight clean phonemes on each side, within the same Upaniṣad and a single source record; it does not cross marked corpus tokens, punctuation, unresolved barriers, or excluded source units. Only ordinary whitespace is ignored. The matched target must start and end at whole written units in the witness. Source licensing, tier, checksum, record number and UTF-8 byte span are retained; no source transcription is copied into this layer.

| Evidence audit | Count |
|---|---:|
| Source collections | 4 |
| Works with available local witness shards | 47 |
| Witness records inspected | 8,287 |
| Residual occurrences with sufficient clean flanks and same-work pattern | 4,512 |
| Exact contextual matches (distinct corpus occurrences) | 531 |
| Occurrences with internal written boundaries in a witness | 88 |
| Stored source locators | 549 |

The 531 matches corroborate written sequences; the 88 show explicit spacing in a separate edition, not necessarily a grammatical pada division. Neither count is added to strict candidate coverage. The evidence refers to the previous residual ledger and can overlap new generated sandhi candidates. The 61 external commentary references remain separate; the audit does not claim newly transcribed commentaries. Rebuild with `python -m integration.context_witness PINNED_PANINI_REPO`; use `integration.context_witness.db(OUT, COPY_PATH)` to append the pointer table.


## Conditioned external sandhi and eight-member compound pass

The [sandhi manifest](../reader/knowledge/heritage/sandhi/manifest.json) pins the iterative parent, the Heritage XML, the unchanged Pāṇini commit and the original Aṣṭādhyāyī rule-table checksum. Added boundary candidates include final m and r retained before a vowel, conditional ru-to-r before a voiced sound after specified non-a vowels (8.2.66), nasal doubling after a short vowel (8.3.32), visarga-to-s before specified stops and place assimilation (8.3.15, 8.3.34, 8.4.40–41), and optional final anusvāra parasavarṇa (8.3.23, 8.4.58–59). Conditions are stored in the replay junction, with the conditioning vowel included where required; the lexical and syntactic conditions remain hypothetical, not proven by surface replay. Full original Sanskrit sūtras are retained in the manifest. The 8-member pass includes internal compound trees as well as external segmentation. No change to the core Pāṇini engine or phoneme inventory.

| Max members | Form examinations | New clean candidate-bearing occurrences | Additional marked candidate occurrences | Limited examinations |
|---:|---:|---:|---:|---:|
| 2 | 11,304 | 688 | 0 | 0 |
| 3 | 10,787 | 1,017 | 130 | 39 |
| 4 | 9,910 | 541 | 105 | 1,418 |
| 6 | 9,337 | 439 | 83 | 2,960 |
| 8 | 8,857 | 211 | 43 | 2,490 |

The new layer adds 2,896 clean occurrences across 2,395 forms (8 compound and 10,967 external candidate records), reaching 107,828/122,058 (88.34%). Remaining: 8,425 clean and 5,805 marked, total 14,230. The 361 marked occurrence hypotheses are new relative to both preceding Heritage marked layers, not necessarily new relative to DCS evidence; no promotion. Bounds: 80 native segments, up to eight member leaves, eight retained candidates, and 6,000 DP states per mode and form. Repeated examinations and limits are pass events, not unique forms. Stops after first candidate-bearing pass per form; this is not an exhaustive grammatical analysis.

Rebuild with `python -m integration.heritage_sandhi SOURCE_XML_GZ PINNED_PANINI_REPO` and append `integration.heritage_sandhi.db(OUT, COPY_PATH)`. The source remains separate under LGPL-LR. No change to canonical RC2 frames, 64 IDs, nine masks, Khagola or scholarly gates. The reader shows generated candidate trees and exact contextual witness pointers separately.

## Independent compound and scoped taddhita precision — 2027-01-02

The literal native-ID junction oracle in [compound_precision.py](../integration/compound_precision.py) checks all existing internal recursive trees before publication. It requires the complete stored rule trace, the explicit rule precondition, exact token output at each junction, valid leaf and group identity, no duplicate trees, and registered witness locator syntax where the layer supplies it. It does not select the samāsa class, infer a contextual reading, or authenticate external source files merely from their locators.

| Layer | Ordered groups | Trees replayed | Internal junctions |
| --- | ---: | ---: | ---: |
| Initial attested | 1,716 | 4,536 | 12,199 |
| Whole DCS overlay | 44,063 | 71,112 | 197,287 |
| Derivational overlay | 400 | 573 | 4,166 |
| Total | 46,179 | 76,221 | 213,652 |

All recorded trees passed. No corpus candidate was deleted or promoted. The five existing literal internal junction families (6.1.101, 6.1.87, 6.1.88, 6.1.77, 6.1.78) and unchanged non-vowel-vowel junctions are audited; a different rule trace or invalid boundary must be rejected, not silently replayed using its first rule. Future candidate generation uses this independent guard in group_trees. Negative tests include an added rule, a wrong intermediate output, a forbidden unchanged vowel pair, a shorter-than-permitted leaf, malformed witness locator and an invalid savarṇa/yaṇ substitution. [Machine-readable compound report](compound-precision-results.json).

### Two actual tal source checks

Aṣṭādhyāyī 5.1.119: **तस्य भावस्त्वतलौ**. The Kāśikā explains the two affixes in the sense of an abstract property; its examples distinguish अश्वत्वम् and अश्वता. [Sūtra and original Sanskrit commentary](https://sanskritdocuments.org/learning_tools/ashtadhyayi/vyakhya/5/5.1.119.htm).

| Archived Mahopaniṣad locus | Exact surface | Scoped base → abstract form | DCS source witness |
| --- | --- | --- | --- |
| Record 243 (printed 102) | चञ्चलता | cañcala → cañcalatā | Amṛtabindūpaniṣat, sent 87053 token 9; cañcalam, lemma cañcala |
| Record 491 (printed 29) | निर्विकल्पता | nirvikalpa → nirvikalpatā | Aṣṭasāhasrikā, sent 655878 token 8; nirvikalpa, lemma nirvikalpa |

Both source files were independently retrieved at DCS commit 8aeed5a1343d0e48b64eb32af8c00e8c6eb29359; their complete SHA-256 digests matched the existing manifest, and the named source rows matched the recorded base lemmas. The archive's exact target byte slices and record SHA-256 also matched. Four stored candidates (stem and conditional feminine nominative singular per surface) were checked; no contextual selection or new kṛt derivation was asserted. [Source receipts](taddhita-precision-results.json). [Replay](../integration/taddhita_precision.py) accepts the two original source files via explicit paths and verifies their full digests before reading the sentence/token rows. The DCS files are not redistributed here.

The 76,221-tree replay is an engineering consistency check, not a scholarly precision percentage. The two source-backed tal candidates do not certify the broader kṛt/taddhita inventory or resolve the remaining 14,230 occurrences. The external evidence regression gate remains separate.

## Contextual kṛt and taddhita review — 2027-01-02

[Occurrence-specific research view](../reader/knowledge/contextual-derivation.html) · [Evidence receipts](contextual-derivation-results.json) · [Reproducible scoped validator](../integration/contextual_derivation.py). This is a separate review ledger, not an automatic morphological promotion. Eleven archive loci were replayed with exact native IDs and original UTF-8 coordinates, including nine from the unresolved queue and two existing tal candidates.

| Written form | Occurrences | Scope and result |
|---|---:|---|
| स्पष्टीकृत्वा | 7 | Tripurātāpinī records 6–7; plausible स्पष्ट + च्वि + कृ + क्त्वा, but ordinary गतिकर्म compound replay would yield स्पष्टीकृत्य. Blocked pending an authoritative exception or alternate analysis. |
| स्थिरीभूत्वा | 1 | Nādabindu archive record 39, printed verse 38. Brahmayogin's gloss uses स्थिरीभवेत् in explicating the passage, supporting the change of state but not authorizing retention of क्त्वा instead of ल्यप्. |
| स्थूलीकर्तुं | 1 | Paiṅgala, first chapter, archive record 2: the subtle elements are the objects and the creator desires their transformation. A scoped contextual च्वि + तुमुन् candidate, not a complete derivation trace. |
| चञ्चलता | 1 | Mahā record 243, printed 102. The feminine agreement supports the already stored tal candidate. |
| निर्विकल्पता | 1 | Mahā record 491, printed 29. The series of abstract feminine nouns supports the existing tal candidate; no explicit commentary case annotation found. |

Source rule checks: [5.4.50 and Kāśikā](https://sanskritdocuments.org/learning_tools/ashtadhyayi/vyakhya/5/5.4.50.htm), [7.4.32](https://sanskritdocuments.org/learning_tools/ashtadhyayi/vyakhya/7/7.4.32.htm), [1.4.61](https://www.bhagavadgita.org.in/panini/1/4/61), [2.2.18 and Kāśikā](https://www.sanskritam.world/vyakaranam/sutraani/2/2/18?tab=vyakhya), [7.1.37](https://sanskritdocuments.org/learning_tools/ashtadhyayi/vyakhya/7/7.1.37.htm), [3.4.21](https://sanskritdocuments.org/learning_tools/ashtadhyayi/vyakhya/3/3.4.21.htm), [3.3.158 and Kāśikā](https://sanskritdocuments.org/learning_tools/ashtadhyayi/vyakhya/3/3.3.158.htm), [5.1.119](https://sanskritdocuments.org/learning_tools/ashtadhyayi/vyakhya/5/5.1.119.htm). The native oracle tests only the scoped a-final to ī-final substitution plus literal verbal surface attachment; it does not claim complete affix realization. In particular, lexical substring matching does not exempt cvi compounds from the lyap check.

The Nādabindu mixed witness shard is digest-checked at its existing Muktabodha pin, with independent locators for the verse and commentary lines 278–289. Paiṅgala's wording is corroborated by [Sanskrit Documents](https://sanskritdocuments.org/doc_upanishhat/paingala.html) and [Sanskrit Wikisource](https://sa.wikisource.org/wiki/पैङ्गलोपनिषत्); their textual independence is not asserted. No external source text is copied into the new report. Eight blockers, one new contextual candidate and two previously stored candidates are explicitly separated. The baseline remains 14,230 unresolved occurrences (8,425 clean and 5,805 marked); there is no new accent or general kṛt/taddhita coverage claim, and no archive, ID, mask or Khagola change.

## Occurrence-level residual review — 2027-01-02

[Search reviewed occurrences](../reader/knowledge/residual-review/index.html) · [Machine-readable manifest](../reader/knowledge/residual-review/manifest.json).

All 14,230 entries in the bounded Heritage sandhi residual occurrence queue were checked against immutable UTF-8 byte spans and record SHA-256 digests. The additive receipt ledger partitions the queue without duplicate loci.

| Disposition | Occurrences |
|---|---:|
| Contextual source-backed division candidate | 99 |
| Sacred syllable ॐ (not ordinary morphology) | 824 |
| Editorial Bṛhadāraṇyaka citation abbreviation बृह. | 229 |
| Open clean | 8,326 |
| Open marked | 4,752 |
| Total | 14,230 |

The explicit contextual candidates are पश्येम + अक्षभिः + यजत्राः (53; Ṛgveda 1.89.8 padapāṭha, 6.1.101 and lexical s/ru under 8.2.66), तत् + वक्तारम् + अवतु (18; contextual śānti, 8.2.39), and अहम् + एतम् + उपासे (28; Bṛhadāraṇyaka 2.1.2–13 and Kauṣītaki 4.2–17 independently, only with following इति, 6.1.78 and optional 8.3.19). The Bṛhadāraṇyaka commentary gloss receipt is scoped to Kāṇva 2.1.2, not applied as a Kauṣītaki textual witness. Each candidate reproduces its native surface bytes within the reviewed context; no full morphological derivation, unique parse, or Vedic accent reconstruction is claimed.

Candidate-bearing coverage becomes 107,927 of 122,058 including the separately searchable overlay (baseline 107,828 unchanged); 14,131 lack such a candidate, including 1,053 separately classified non-ordinary-morphological occurrences. The remaining open linguistic queue is 13,078. The overlay does not rewrite the baseline index, archived data or any 6-bit ID, mask, or Khagola wire. The scholarly gates remain open.

## Independent marked replay and Sanskrit witness pass — 2027-01-02

[Search the occurrence-level evidence](../reader/knowledge/residual-witness-review/index.html) · [Manifest](../reader/knowledge/residual-witness-review/manifest.json). This pass rechecked every one of the 13,078 open occurrence receipts against the immutable source record and the pinned parent ledger. It used original Sanskrit in 8 commentary shards, 3 edition witnesses, 23 mixed witnesses and 13 supplementary editions (47 works with usable contexts, 8,287 source records). No unavailable commentary is described as inspected.

| Separate evidence tier | Count |
|---|---:|
| Clean occurrences | 8,326 |
| Avagraha only, no feature loss | 3,640 |
| Other marked / unsupported | 1,112 |
| Exact-context eligible (eight phonemes each side) | 5,141 |
| Same-work whole-written-unit matches | 653 |
| Of these, explicit internal written whitespace boundaries | 100 |
| Previously generated marked candidate paths independently replayed | 7,431 / 7,561 |
| Occurrences with a replayed conditional marked candidate | 1,872 |
| Both a same-work witness and a replayed marked candidate | 133 |
| Newly verified scoped contextual divisions | 84 |
| Residual linguistic occurrences without a contextual candidate after this pass | 12,994 |

The replay operates on native IDs and preserves avagraha 55, uses bounded explicit junction rule sequences, and rejects unsupported paths from the independent success count rather than dropping a feature. 130 paths did not pass the restricted independent replay; this is not proof that those source-based hypotheses are invalid. Source-matching preserves unknown and accent-bearing positions as barriers; it ignores whitespace only, never guesses an accent or removes an avagraha. A matching context or a written boundary does not establish a unique grammatical reading.

Seven scoped division families reproduce the exact written stream in the following original passages (representative edition links, with each local source locus independently checked):

| Surface | Scoped division | Occurrences | Witness |
|---|---|---:|---|
| विष्णोर्यत्परमं | विष्णोः + यत् + परमम् (following पदम् required) | 10 | [Ṛgveda 1.22.21 padapāṭha](https://vedshala.org/rigveda/1/22/21) |
| इदममृतमिदं | इदम् + अमृतम् + इदम् (following ब्रह्म required) | 12 | [Bṛhadāraṇyaka 2.5.2](https://upanishads.org.in/u/brihadaranyaka/p/2.5.2), repeated Madhu passages |
| यश्चायमध्यात्मं | यः + च + अयम् + अध्यात्मं | 12 | [Bṛhadāraṇyaka 2.5.5](https://upanishads.org.in/u/brihadaranyaka/p/2.5.5), Madhu passages |
| एतमेवमुपास्ते | एतम् + एवम् + उपास्ते | 9 | [Bṛhadāraṇyaka 2.1.2](https://upanishads.org.in/u/brihadaranyaka/p/2.1.2), repeated 2.1.4–12 |
| तेजोमयोऽमृतमयः | तेजोमयः + अमृतमयः | 15 | [Bṛhadāraṇyaka 2.5.2](https://upanishads.org.in/u/brihadaranyaka/p/2.5.2), Madhu passages |
| पुरुषोऽयमेव | पुरुषः + अयम् + एव | 13 | same Madhu passage |
| योऽयमात्मा | यः + अयम् + आत्मा | 13 | same Madhu passage |

The aḥ + a path is narrowly scoped to lexical -as via Aṣṭādhyāyī 8.2.66, 6.1.113, 6.1.87 and 6.1.109; the [Kāśikā on 6.1.109](https://sanskritdocuments.org/learning_tools/ashtadhyayi/vyakhya/6/6.1.109.htm) requires pada-final e/o before short a. The Viṣṇu and idam cases require the actual right consonantal context for anusvāra (8.3.23). The yaś-ca case uses s/ru, visarga, sibilant substitution and ścutva (8.2.66, 8.3.15, 8.3.34, 8.4.40), followed by savarṇa length under 6.1.101. These are divisions of the preserved surface, not exhaustive derivations of every component. The Bṛhadāraṇyaka Kāṇva commentary shard is independently checksum-verified during witness traversal; its gloss is never substituted for the mūla.

Additive candidate-bearing coverage is now 108,011 / 122,058 (88.49%; original baseline remains 107,828). Of the 12,994 still-open linguistic occurrences, 8,283 are clean and 4,711 are marked. The 1,053 separately classified non-ordinary-morphological occurrences remain outside this count. Do not add 1,872 conditional marked candidates or 653 exact-context matches to the scoped coverage: these categories overlap, and the 84 new occurrences are the only promotion to the contextual division tier in this pass. All 64 IDs, the nine masks, original frames and Khagola wire are untouched.

## Shared Pāṇini documents and attested recursive chart

The shared **Panini_Computational_Research** folder was inspected: SOURCE_REGISTRY, COVERAGE_LEDGER, MECHANISM_MASTER, RULE_DEPENDENCIES and PANINI_COMPUTATIONAL_ARCHITECTURE. These explicitly distinguish provisional mechanisms from verified primary text (33 verified text records in the early ledger, zero complete pāda audits). They are useful dependency research, not sufficient to authorize all sūtras.

The shared **Sanskrit_reverse_engine.zip** (SHA-256 `7065dbc9783b283b2b52164929a478e5cc7c5ca3dfa0bb77a9de1971b069fcf1`) was retrieved and its SHA256SUMS checked. All ten bundled reverse-engine tests passed. Its `sutranI.tsv` SHA-256 exactly matches the earlier VARṆA sūtra-source pin `4e1cbc419a7e83278bcf8ecc5babbb0a85e6ed842ace09920b8cda4f0c8cc74e`. The bundle's corpus ranker, root recipes, hand-set weights and finite paradigms are explicitly incomplete: a ranked or generated form is not primary Sanskrit attestation. No private bundle or learned weights are republished.

The pinned [khagola-panini advanced derivation module](https://github.com/JayaKumarPommala/khagola-panini/blob/aba3c2da1f81c2dd813bb7a90798413067a68b8c/sanskrit-engine/sanskrit_engine/advanced_041.py) was inspected directly. It licenses a small subset of kṛt relations, with explicitly enumerated roots for each affix (e.g. bhū/kṛ for ktvā, kṛ for tṛc/tavya, paṭh for anīyar). Its ordinary abstract-property taddhita implementation is limited to short-a bases and tva/tal; descendant realization is limited to nara/dakṣa in that module. The separate purpose and possession pathways are dispatched by the package initializer. These limitations cannot be removed safely by suffix guessing; this change extends the VARṆA-side recursive search, not the upstream Pāṇini package or its scholarly coverage.

### Native recursive search

The new [recursive evidence interface](../reader/knowledge/recursive-evidence/index.html) uses the independently retrieved Sanskrit-Vedic test split (Git blob `e5254651453d43bc1ff297231ad412b191ef14d0`, 2,709 sentences). All source bytes were verified against the Git blob, and the receipt includes exact source token identifiers, Sanskrit forms, lemmas and annotation fields. The source layer is [separately attributed](../reader/knowledge/recursive-evidence/ATTRIBUTION.md) under CC BY-SA 4.0. The training corpus retrieval failed; the result is not an exhaustive Sanskrit lexicon.

A native-ID dynamic chart enumerates both binary branchings, retains all witnessed lexical alternatives for selected leaves, uses distinct initial compound and final independent lexical roles, and verifies forward junctions. Recursion is bounded by strictly shrinking surface length rather than a fixed three/eight-member cutoff. It distinguishes search exhaustion within this finite grammar from resource/candidate truncation (80-token input ceiling; 6,000 states per mode; eight materialized trees, overflow explicitly signaled). No single-vowel leaf or marked-accent deletion is permitted. Candidate paths are not semantic compound classifications.

Original Sanskrit rules consulted in the pinned `sutranI.tsv`:

| Rule | Sanskrit | Executed scope |
|---|---|---|
| 6.1.77 | इको यणचि | yaṇ |
| 6.1.78 | एचोऽयवायावः | ay/av transitions |
| 6.1.87 | आद्गुणः | guṇa |
| 6.1.88 | वृद्धिरेचि | vṛddhi |
| 6.1.101 | अकः सवर्णे दीर्घः | homorganic vowel coalescence |
| 6.1.109 | एङः पदान्तादति | pūrvarūpa, avagraha preserved |
| 8.2.66 / 6.1.113 / 6.1.87 / 6.1.109 | ससजुषो रुँः / अतो रोरप्लुतादप्लुते / आद्गुणः / एङः पदान्तादति | narrowly witnessed saḥ/yaḥ + a; no arbitrary visarga-to-s reconstruction |
| 8.2.39 / 8.4.55 | झलां जशोऽन्ते / खरि च | restricted stop junction replay |

Additional stop, nasal and sibilant transitions use the existing independently checked native oracle, not an asserted comprehensive śākhā sandhi implementation.

| Residual result | Occurrences |
|---|---:|
| Context-supported written division | 4 |
| Conditional candidate only | 419 |
| Search limited without candidate | 327 |
| No path in audited finite scope | 11,130 |
| Other marked (not analysed phonologically) | 1,112 |
| Outside supported native subinventory | 2 |
| **Total** | **12,994** |

The chart examined 10,039 distinct eligible forms, visited 826,955 states, and produced candidates for 255 forms. 271 of the candidate-bearing occurrences overlap the previous marked replay evidence; do not add conditional findings to contextual coverage.

Four divisions match whole written units in the prior same-work commentary witness layer with eight native tokens on both sides AND independently replay from source-attested lexical members: कुर्यात् सा (Yogatattva), पुरस्तात् स (Śāṇḍilya), स्यात् सर्वेषु (Nārada-parivrājaka and Sannyāsa). These are exact divisions, not unique syntactic parses or proof of an affix. The four context receipts carry the existing commentary record digest and byte locator and the treebank leaf witnesses.

Updated contextual candidate-bearing coverage: **108,015 / 122,058**; **12,990** linguistic occurrences remain (8,279 clean, 4,711 marked); separately classified non-ordinary occurrences: 1,053. No new complete kṛt/taddhita or Vedic-accent rules are claimed. All 64 native IDs, nine masks, original archive frames, and Khagola wire remain unchanged.

Reproduce with `python -m integration.recursive_evidence /path/to/sa_vedic-ud-test.conllu` (checks source and rebuilt receipt) or `python -m integration.recursive_evidence` (offline receipt, witness native and forward replay checks). See the source-linked manifest and full occurrence-level receipt in the research interface.
