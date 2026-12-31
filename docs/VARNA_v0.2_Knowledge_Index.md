# VARṆA RC2 — Morphological, semantic and knowledge graph index

**Status:** runnable development baseline, not a complete grammatical or semantic analysis. The original Sanskrit, accent metadata, RC2 packed streams, reader shards, 64 IDs, nine masks, and Khagola are unchanged. No shared research MCP server is introduced. License remains unconfirmed.

[Open the knowledge research interface](../reader/knowledge/index.html) · [Source reader](../reader/index.html) · [Index manifest](../reader/knowledge/manifest.json).

## Corpus and verification

| Measure | Count |
|---|---:|
| Upaniṣads / archived public-snapshot records / reader slices | 108 / 8,328 / 8,604 |
| Records whose independently chunked tokens equal the existing packed stream | 8,328 |
| Native positions checked | 1,313,523 |
| Written lexical span occurrences / distinct written forms | 122,058 / 51,463 |
| Strict clean spans / spans kept as barriers or with features | 116,253 / 5,805 |
| Written forms with morphology or editorial candidates | 1,256 |
| Written forms with completed Pāṇini-derived candidates | 1,147 |
| Finite-verb forms / distinct matched root identities | 954 / 500 |
| Candidate analyses / forms with multiple candidates | 1,834 / 340 |
| Occurrences with any candidate / with a computed candidate | 18,560 / 8,878 |
| Occurrences without a candidate (including barriers) | 103,498 |
| Editorial concepts / candidate concept mentions | 53 / 2,773 |
| Same-slice concept pair evidence rows / matched quotation loci | 1,059 / 13 |

15.21% of written occurrences have a morphological or editorial candidate; 7.27% have a computed candidate. All written lexical occurrences are indexed, including those with no analysis. Candidate concepts occur in 107 works. These are coverage measures, not precision or semantic accuracy estimates.

The public reader raw and normalized projection digests are respectively f1a2d8c3fe97b751c97831a9e9e06e50c46a3711f2b3a79d3c91d23a49a1e424 and ae01ff630c2661e76caeb53d332d3f5903ed42835a72e6665653a6c5ffc1f0e5. These are not claims of access to the former workspace archive. SHA-256 is integrity, not authenticity.

## Three independent layers

1. **Morphology.** Exact written spans are aligned to the native stream and archived UTF-8 bytes. The bounded nominal paradigms and finite-form candidates of the pinned [Pāṇini engine](https://github.com/JayaKumarPommala/khagola-panini/tree/aba3c2da1f81c2dd813bb7a90798413067a68b8c/sanskrit-engine) commit `aba3c2da1f81c2dd813bb7a90798413067a68b8c` are used. A finite candidate is prefiltered by the engine's licensed stem/ending pattern and then independently required to complete the actual derivation and produce exactly matching native IDs. All matching candidates and their sūtra trace identifiers are retained; no parse is selected in context. The prefilter is not exhaustive (prefixes, special augment cases, Vedic verbal forms, compounds, sandhi and unlicensed paradigms can be missed). The explicit editorial aliases are not computational derivations and are not assigned inferred case/number.
2. **Semantic retrieval.** A small, explicit editorial lexicon maps candidate lemmas to 53 concepts. The search returns exact written loci with candidate labels and does not perform sense disambiguation, embedding inference, translation, or assertion of a philosophical interpretation. Marks and ambiguous spans never yield strict semantic hits merely because a neighboring word resembles them. No external language model is required.
3. **Knowledge graph.** Work → record → slice → attested written form → candidate lemma → candidate concept. Each mention has its occurrence coordinate; the SQLite co-occurrence view detects different written positions in the same slice, not a doctrinal or causal relationship. A separate quotation register contains only exact matched source strings, with editorial relation types; unobserved candidate quotations are not emitted. Work, record and slice nodes include unnumbered material. The underlying reader remains the source for context, Vedic accents, witnesses and commentary references, which are not promoted to verified interpretations.

## Native BitEngine boundary

Every primary record is unpacked with the existing six-bit core and compared with the independently chunked adapter output. The stored per-form mask is an unsigned 64-bit native membership word; the nine existing pratyāhāra masks can be intersected directly. No modified phonetic IDs are used. The existing independent Java packed-view and C ABI bridge remain the tested interface; this is not an in-tree deployment into the unavailable BitEngine repository. Pāṇini candidate generation is performed by the pinned engine at build time, not by the static browser.

## Rebuild or query locally

The static index is divided into 26 independently SHA-256-verified gzip shards (2,900,159 compressed data bytes). The browser loads them on first search. The SQLite database is generated locally rather than duplicating it in the published site.

- Build from the existing reader snapshot and pinned Pāṇini checkout: `python -m integration.knowledge_index --panini /path/to/pinned/panini --sqlite /tmp/varna-knowledge.sqlite`.
- Reconstruct SQLite without installing Pāṇini: `python -m integration.knowledge_index --from-static --sqlite /tmp/varna-knowledge.sqlite`. Refuses to overwrite an existing file.
- Query tables `form`, `occurrence`, `analysis`, `concept`, `statement`, `locus`, and views `graph_edge`, `concept_mention`, `concept_cooccurrence`.
- Example: `SELECT * FROM analysis WHERE lemma='ātman';` and `SELECT * FROM concept_cooccurrence WHERE subject='atman' OR object='atman';`.
- Occurrence arrays are zero-based (work, record, slice, raw start/length, projected start/length, native start/count, status). Status 0 is an exact clean native span; status 1 remains a written-text match only. Slice -1 is a span crossing a reading-slice boundary, and the reader link falls back to the whole record.
- Browser surface lookup searches literal written spans; lemma lookup searches candidates; conceptual lookup searches the editorial vocabulary; co-occurrence and quotation views link back to the original source. Mask mode is membership, not a morphological rule.

## Remaining limits

Complete automatic morphology, sandhi segmentation and disambiguation require more source-licensed lexical coverage and context; 103,498 occurrences currently have no candidate. The concept inventory is deliberately small, not an exhaustive ontology. School-specific pitch and permanent slot-63 allocations remain fail-closed. No claim is made that all 108 commentaries have been transcribed or analyzed. The existing commentary references remain separate.

## Executed regression

61 Python tests discovered: 59 passed, 2 skipped. The new full-index test checked all 122,058 raw/projected source coordinates, exact clean native spans, all 13 quotation witnesses and SQLite graph construction. Existing Python–C++ suite: 12,993 checks, zero mismatches; Java packed membership: 133,120 checks passed. No core, codec, bridge, reader source shard or prior locus manifest file was modified.
