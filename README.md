# VARṆA · वर्ण

ASCII-independent six-bit Sanskrit phonetic encoding, with Vedic pronunciation and source-preserving extensions.

**Status:** v0.2 research candidate, executable RC2 additive numerical encoder/validator, not a frozen standard. Base IDs 0–63 remain unchanged from the v0.2 candidate. The earlier v0.1 draft is wire-incompatible.

## Documentation

- [Static documentation site](https://jayakumarpommala.github.io/VARNA/#overview) (GitHub Pages)
- [v0.2 candidate specification](docs/VARNA_v0.2_Candidate_Specification.md)
- [v0.2 design review](docs/VARNA_v0.2_Design_Review.md)
- [v0.2 validation and phonetic audit](docs/VARNA_v0.2_Validation_and_Phonetic_Audit.md)
- [v0.1 historical draft](docs/VARNA_Binary_Encoding_v0.1.md)

The current specification, reference supplement and adapter report are updated; earlier review documents remain historical. The latest candidate takes precedence over the older proposals. The evidence register distinguishes verified passages from pending sources; The reference suite passes 20/20 Yama classes, 100/100 stop/nasal combinations and 22/22 error statuses; wider conformance remains pending.

## Reference codec

- [Implementation and regression report](docs/VARNA_v0.2_Reference_Codec.md)
- [Codec](reference/codec.py) · [tests](tests/test_codec.py) · [binary fixtures](tests/golden_vectors.json)

Run `python -m unittest tests.test_codec -v` or `python -m reference --help` with Python 3.10+.

## Independent compiled RC1 codec

- [C++17 codec and performance report](docs/VARNA_v0.2_Compiled_Codec.md) · [implementation](compiled/codec.cpp) · [C ABI](compiled/codec.h).
- [Differential results](compiled/conformance.json) · [benchmark measurements](compiled/benchmark-results.json). Native implementation is independent of Python; ctypes is only a harness.
- Run `python -m compiled.check` (requires a C++17 compiler and OpenSSL libcrypto development headers). The Python codec remains the reference. RC2 registers TLV 13 (origin), TLV 15 (accent state), and a narrowly scoped Nāradīyā textual-pitch inventory; Rule 06 remains unallocated.

## Script and transliteration adapters

- [Adapter specification and test report](docs/VARNA_v0.2_Adapter_Specification.md)
- [Adapter implementation](reference/adapters.py) · [tests](tests/test_adapters.py)
- 25 formats, 625 common-format ordered pairs, 361 explicit Vedic-bar pairs, 125 exact source-byte recovery cases. Unsupported target features or unresolved script distinctions fail closed; retain the original Archive sidecar.
- Run `python -m unittest tests.test_codec tests.test_adapters -v` or `python -m reference.adapters --help`.

## Gate 1 — Śākhā evidence matrix

- [Original Sanskrit and commentary audit](docs/VARNA_v0.2_Gate1_Evidence_Register.md) · [52-row JSON register](docs/gate1-evidence.json).
- 4 explicit permissions, 1 exclusion, 3 commentary-only attestations, 44 no assertions. These are evidence states; all four positive rows now have a restricted executable registry entry, including additive Śaunaka Nāsikya rule 5. Gate remains open. 25 test methods pass, including six Śaunaka Rule 5 vectors and seven Dvirvacana pre-promotion rejection fixtures. Rule 6 is not allocated.
- Run `python -m unittest discover -v` for full regression including matrix and profile 128 checks.

## RC2 implementation closure

- [RC2 report and remaining evidence gates](docs/VARNA_v0.2_RC2_Closure.md) · [registry](docs/rc2-registry.json).
- [Differential results](compiled/rc2-conformance.json) · [source-backed corpus checks](compiled/rc2-corpus-results.json). All base IDs, Pāṇinian masks, and Khagola unchanged.
- Run `python -m compiled.check` and `python -m compiled.corpus_check /path/to/libvarna.so` (optional second argument: external corpus JSON).

## RC2 corpus resolution audit

- [Exhaustive 18,709-position audit](docs/VARNA_v0.2_Corpus_Resolution_Audit.md) · [machine-readable results and position ledger](integration/corpus-audit/results.json).
- 16,810 structural positions classified; 1,899 phonetic/notation cases remain fail-closed. All original barriers now have exact glyph lookup. Native IDs and archive frames are unchanged; 38 false inherent-a postings are suppressed in the audited search projection.

## RC2 engine integration

- [Master TLV registry and engine integration](docs/VARNA_v0.2_Engine_Integration.md) · [machine-readable registry](docs/rc2-registry.json).
- [Python/SQLite bridges](integration/bridge.py) · [native numeric bridge](integration/bitengine.h) · [Java counted packed view](integration/BitEngineView.java) · [integration tests](tests/test_integration.py).
- Actual pinned Pāṇini/Sanskrit index and Khagola kernel used in compatibility tests; BitEngine consumer-facing bridges are tested independently, not linked to an unavailable BitEngine repository. No downstream repository or native codec modification.

## Static site

`index.html` is a standalone static file with embedded CSS and JavaScript. No server, external libraries, or build is needed to read it. The layout follows the project's ResearchPapers navigation style. To regenerate from the Markdown sources, install Pandoc and run `python3 build_site.py`. GitHub Pages can publish the root of the `varna-v0.2` branch.

Khagola's astronomical wire format is unchanged. The owner has directed that licensing remain unconfirmed. No LICENSE file, license grant, or frozen codec release is implied by documentation publication.

## RC2 praṇava and nasal-sign audit

- [1,218-position notation audit](docs/VARNA_v0.2_Notation_Audit.md) · [results](integration/notation-audit/results.json) · [ledger](integration/notation-audit/positions.csv). Separate search for ॐ and ꣳ contexts; no new inferred phonemes.

## RC2 residual marker and pluta audit

- [681-position final audit](docs/VARNA_v0.2_Residual_Audit.md) · [results](integration/residual-audit/results.json) · [ledger](integration/residual-audit/positions.csv). 380 additional structural roles and 22 separately indexed source-backed durations. No native rewrites.

- [Final 1,557-position evidence audit](docs/VARNA_v0.2_Final_Evidence_Audit.md) · [ledger](integration/final-evidence/positions.csv) · [results](integration/final-evidence/results.json): 34 duration marks, 42 contextual vocalic-ṛ collations, two witness-scoped kampa readings; exact search and source archives unchanged. Full recitation remains unresolved.

## Upaniṣad research reader

- [Open the static 108-work reader](reader/index.html) · [reader and locus documentation](docs/VARNA_v0.2_Upanishad_Reader.md) · [corpus manifest](reader/catalog.json). All 8,328 source records and 1,557 evidence rows are accessible. The pinned public source differs byte-for-byte from the former archive; the projected marker and guard ledger matches exactly. The [complete commentary reference register](docs/VARNA_v0.2_Upanishad_Commentary_Register.md) now covers all 108 works (111 printed starts in eight Adyar Library volumes), with distinct locus-specific evidence links. It is not a full commentary transcription.

- [Edition-scoped reading slices and SQLite API](docs/VARNA_v0.2_Locus_Slices.md): 8,604 lossless source reading slices, 19 intact ranges, exact citation and marker search, and all 38 projection guards tested.

## Knowledge research index

[Open morphology, concepts and graph search](reader/knowledge/index.html) · [Specification and coverage](docs/VARNA_v0.2_Knowledge_Index.md). All 108 works indexed; 122,058 written lexical occurrences, 18,560 candidate-bearing occurrences, 53 editorial concepts. Unresolved forms remain searchable without inferred analyses.

### Expanded grammatical and commentary research

[Expanded search](reader/knowledge/index.html) · [Original Sanskrit commentary search](reader/knowledge/commentary/index.html) · [Coverage, methods and limits](docs/VARNA_v0.2_Knowledge_Expansion.md). The additive expansion covers 44,882 of 122,058 written occurrences with candidates; 77,176 remain open. Eight works have 1,202 source-anchored commentary sections. Commentary data licensing is separate; the software license remains unconfirmed.

### Attested morphology, recursive compounds and commentary source verification

[Search](reader/knowledge/index.html) · [Mixed Sanskrit editions and all-work source register](reader/knowledge/witnesses/index.html) · [Analysis](docs/VARNA_v0.2_Attested_Analysis.md) · [Kena/Muṇḍaka/Śvetāśvatara checklist](docs/VARNA_v0.2_Commentary_Source_Checklist.md) · [Five regression cases](docs/VARNA_v0.2_Recursive_Splitter_Regression.md). Current candidate-bearing coverage: 59,715 of 122,058; 62,343 remain open. Separate licensed mixed editions for 23 works supplement eight existing commentary-only sources.

**Current supplemental evidence:** 65,901 of 122,058 written occurrences have at least one analysis/split candidate; 56,157 remain open. [Original Sanskrit digital edition search (Kena, Muṇḍaka, Śvetāśvatara)](reader/knowledge/edition-witnesses/index.html) adds source-separated prose and printed-page navigation without claiming complete facsimile verification. See [parallel DCS manifest](reader/knowledge/parallel-manifest.json).

**Whole-corpus research pass:** 94,323/122,058 candidate-bearing written occurrences; 27,735 remain open. [Full DCS evidence manifest](reader/knowledge/full-manifest.json) and [current search](reader/knowledge/index.html). [108-work commentary source register](reader/knowledge/commentary-register/index.html) verifies external source locators; [13 additional Brahmayogin mixed editions](reader/knowledge/mukta-supplement/index.html) bring local searchable commentary-containing works to 47. No unverified OCR or selected contextual parse is claimed.

**Reverse Pāṇinian derivation:** 101,599/122,058 candidate-bearing written occurrences; 20,459 remain open (14,654 clean, 5,805 marked). The 7,276 newly covered occurrences use qualified suP/tiṅ replay or conditional two-/three-word external sandhi with exact source witnesses. [Reverse manifest](reader/knowledge/reverse-manifest.json) · [Search](reader/knowledge/index.html) · [Methods and bounds](docs/VARNA_v0.2_Attested_Analysis.md). Candidates are not contextually selected analyses. No changes to the commentary collections, native IDs, masks or Khagola.

**Derivational and commentary locator pass:** 102,994/122,058 strict candidate-bearing occurrences; 19,064 remain open (13,259 clean + 5,805 marked). Exact DCS written-span evidence, deeper recursive trees and conditional derivation candidates add 1,395 clean occurrences. 311 marked avagraha occurrences gain separate parallel evidence without strict promotion. [Derivational manifest](reader/knowledge/derivation-manifest.json) · [Search 61 external commentary witnesses](reader/knowledge/commentary-locators/index.html) (1,893 partial Sanskrit prose passage locators, not complete transcriptions). All 64 IDs, masks, RC2 frames, Khagola and existing commentary licenses remain unchanged.

### Sanskrit Heritage research layer

[Heritage candidate search](reader/knowledge/index.html) · [manifest](reader/knowledge/heritage/manifest.json) · [separate LGPL-LR attribution](reader/knowledge/heritage/ATTRIBUTION.md) · [uploaded-source audit](reader/knowledge/uploaded-witnesses.json). 104,077/122,058 written spans now have strict candidates; 17,981 remain without strict candidates. 1,284 marked avagraha occurrences have separate generated hypotheses; no source accent or frame was rewritten. The candidate layer is not contextual grammatical resolution. All 64 IDs, nine masks and Khagola remain unchanged.

**Iterative Heritage replay:** 104,932/122,058 candidate-bearing occurrences (85.97%); 17,126 remain open (11,321 clean and 5,805 marked). Four bounded passes through six members add 855 clean occurrences and 5,234 candidate records. [Loop manifest](reader/knowledge/heritage/loop/manifest.json) · [Research reader](reader/knowledge/index.html) · [Method and limits](docs/VARNA_v0.2_Attested_Analysis.md). 1,530 marked candidate occurrences stay separate; no contextual parse, new accent or commentary transcription is asserted. All 64 IDs, nine masks, RC2 frames and Khagola remain unchanged.

**Conditioned sandhi and contextual evidence:** 107,828/122,058 (88.34%) candidate-bearing occurrences; 14,230 remaining (8,425 clean, 5,805 marked). Five passes add 2,896 clean occurrences; 531 exact same-work contextual witnesses are indexed separately, 88 with written internal boundaries. [Sandhi ledger](reader/knowledge/heritage/sandhi/manifest.json) · [Context ledger](reader/knowledge/context-witness/manifest.json) · [Reader](reader/knowledge/index.html). No contextual grammatical selection or new accent inference; core, masks, source frames and Khagola unchanged.

## VRC Engine — Vedic Recitation and Chandas

**Śrutisvara (श्रुतिस्वर)** is the source-scoped phonetic realization and recording-validation layer. [Śikṣā and Prātiśākhya specification](docs/VARNA_v0.2_Srutisvara.md) · [implementation](vrc_engine/srutisvara.py). Six pillars, exact rational quantities, conditional allophones, reviewed alignment diagnostics and explicitly unresolved school variants. No voice synthesis or oral certification claimed.

[Recitation and metrical validation specification](docs/VARNA_v0.2_Recitation.md) · [VRC Engine package](vrc_engine/) · [legacy import](integration/varna_recitation.py) · [tests](tests/test_recitation.py). Eleven explicit word-order schedulers, seven regular metrical count shapes, and aligned RC2 accent-witness comparisons. Gāyatrī received 7+8+8 vs. parallel 8+8+8; 11 explicit surface accent marks and 12 unresolved vowels. Includes scoped Taittirīya vowel joins, lexical accent relations, six RV 1.1.1 witness replays and pairwise boundary audits. Full śākhā-specific rule coverage and certified oral realization remain pending. All 64 IDs, nine masks, archive frames, Khagola and license status unchanged.

**VRC verification:** opt-in structured JSON diagnostics, typed error rejections and bounded projection work; 12,160 stress checks and 12,993 Python–C++ differential checks with zero failures/mismatches. [Diagnostic section](docs/VARNA_v0.2_Recitation.md#7-diagnostic-logging-and-adversarial-regression).

### Production hardening

[Native integrity API, CI and release gates](docs/VARNA_v0.2_Production_Hardening.md) · [Executed results](docs/production-hardening-results.json). Full dependency-required 126/126 regression tests passed without skips; separate 117-file compatibility guard passed; 12,993 differential checks, 4,155 C bridge checks, and 648 Khagola comparisons. Eight-thread native mutation stress and authenticated receipt tests passed with ASan/UBSan; local LeakSanitizer was blocked by ptrace. Native detached HMAC/SHA-256 receipt support and atomic BitEngine bridge rejection are additive. No scholarly gate was promoted without evidence, no permanent slot-63 assignment, no software license grant.

**2027-01-01 production follow-up:** [hosted CI run 53097300632](https://github.com/JayaKumarPommala/VARNA/actions/runs/53097300632) passed LeakSanitizer as well as the public regression, differential codec and C bridge. Java boundary/snapshot tests passed 303 checks in addition to 133,120 membership checks. All 8,328 reader projections passed Python/native authenticated receipt comparison, native verification, mutation and wrong-locus rejection; the fixed ordered stream digest and corpus audit are included in CI. [Updated production report](docs/VARNA_v0.2_Production_Hardening.md). BitEngine in-tree access and scholarly rules remain evidence-gated; all 64 IDs, masks, reader data, and Khagola bytes are unchanged.

**Implementation audit remediation:** [production hardening report](docs/VARNA_v0.2_Production_Hardening.md#implementation-audit-remediation-2027-01-01). Fixes native integer truncation, contradictory timing, duplicate nasal events, new-import phantom vowels, cumulative budgets, opaque-map complexity and optional profile/receipt-aware search. Historical corpus replay remains pinned to adapter-rc1; new imports default to adapter-rc2. No scholarly permission or license change.

**Accuracy-first audit:** [phonetic precision report](docs/VARNA_v0.2_Production_Hardening.md#accuracy-and-precision-audit--2027-01-01). New adapter-rc3 rejects contradictory dependent-vowel projections while retaining RC1/RC2 replay. Literal phonetic oracles and full 108-work token comparisons passed. Exactly 38 audited phantom vowels suppressed, no other token changes; archived frames and all frozen native IDs/masks remain unchanged.

**Search precision follow-up:** [immutable-archive search guards and exact context](docs/VARNA_v0.2_Engine_Integration.md#search-precision-and-immutable-historical-projections). Suppresses disputed historical vowel postings, rejects exact matches on unresolved adjacent marks or clipped registered feature spans, and keeps base-only search and original source recovery separate.

**Derivational precision:** [independent structural and scoped tal audit](docs/VARNA_v0.2_Attested_Analysis.md#independent-compound-and-scoped-taddhita-precision--2027-01-02). 76,221 compound trees and 213,652 internal junctions replay exactly; two pinned DCS base witnesses independently checked against Mahopaniṣad cañcalatā and nirvikalpatā surface loci. No candidate promoted to contextual fact.

**Contextual derivation review:** [occurrence-level research view](reader/knowledge/contextual-derivation.html) · [evidence receipts](docs/contextual-derivation-results.json). Eleven loci reviewed; eight contextual lyap blockers retained, one scoped cvi/tumun candidate supported, and two existing tal candidates contextualized. Baseline counts unchanged; no automatic grammatical promotion.

**Residual occurrence review:** [Searchable contextual evidence](reader/knowledge/residual-review/index.html) · [receipt manifest](reader/knowledge/residual-review/manifest.json). All 14,230 queue occurrences byte-checked; 99 contextual division candidates, 1,053 separately classified sacred syllable/editorial references, 13,078 still open. No accent inference, archive rewrite, or core change.

**Residual witness and marked replay:** [Evidence search](reader/knowledge/residual-witness-review/index.html) · [manifest](reader/knowledge/residual-witness-review/manifest.json). All 13,078 remaining occurrence receipts checked; 84 additional scoped divisions, 653 exact-context witnesses and 7,431 independently replayed conditional paths. 12,994 linguistic occurrences remain open; candidate-bearing coverage 108,011/122,058. No inferred accent, chosen ambiguous parse, or core change.

**Attested recursive chart and shared Pāṇini source audit:** [Evidence interface](reader/knowledge/recursive-evidence/index.html) · [manifest](reader/knowledge/recursive-evidence/manifest.json). All 12,994 residuals classified; four additional exact-context divisions, 419 conditional candidates only, 12,990 linguistic occurrences remain without a scoped contextual candidate. Current candidate-bearing coverage 108,015/122,058. Shared reverse-engine bundle verified, 10/10 bundled tests. Upstream general kṛt/taddhita and Vedic rules are still bounded; no guessed parses or phonetic wire changes.
