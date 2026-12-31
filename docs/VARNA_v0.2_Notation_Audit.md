# RC2 notation audit — praṇava and candrabindu-virāma

**Baseline:** [03a45f0](https://github.com/JayaKumarPommala/VARNA/commit/03a45f0e290acef705a1d28a4ec2bd412dabf2e9). All 1,218 target positions in the previously audited 108-Upaniṣad corpus were inspected. This release adds an exact written-sign identity and observed context index, not a universal recitation mapping.

## Findings

| Source sign | Occurrences | Works | Search classification |
|---|---:|---:|---|
| ॐ (U+0950) | 862 | 106 | 824 delimiter-isolated; 38 attached to adjacent printed characters |
| ꣳ (U+A8F3) | 356 | 18 | 323 before a spirant, 23 before r, 10 before l |
| **Total** | **1,218** | — | All target positions accounted for |

The 824 isolated signs can be retrieved as written praṇava signs without a transliteration or pronunciation guess. The 38 attached signs are searchable by notation identity but not automatically separated into lexical words; e.g., ॐकार and an attached sign in a Muktikā spelling have different contexts. A delimiter is a source whitespace character, daṇḍa or end of record, not an assertion about grammatical pada.

The nasal context is the next printed non-whitespace character (no punctuation skipped). This is an orthographic observation, not a claim about morpheme boundaries, duration or pronunciation.

| Following character | Count |
|---|---:|
| स | 217 |
| श | 66 |
| ह | 36 |
| ष | 4 |
| र | 23 |
| ल | 10 |
| **Total** | **356** |

325 of the 356 occur in Chāndogya; the remaining 31 occur in 17 other works. The ordinary candrabindu, U+0901, is not conflated with U+A8F3 and is outside this focused audit.

## Sanskrit evidence (mūla and commentary distinguished)

| Source and locator | Original Sanskrit anchor | Evidence / limit |
|---|---|---|
| [Māṇḍūkya 1, 8–12](https://sanskritdocuments.org/doc_upanishhat/maandu.html) | ॐ इत्येतदक्षरम्; अकार उकारो मकार इति | Explicit sign and constituent mātrā identities. These do not impose one surface sequence, pitch or duration on other occurrences. |
| [Śaṅkara, Māṇḍūkya bhāṣya 8](https://www.advaitasharada.sringeri.net/read/mandukya-karika-bhashya/1/) | आत्मनो ये पादाः, ते ओङ्कारस्य मात्राः । | Commentary explicitly interprets the mātrās, not a universal machine expansion of every ॐ glyph. |
| [Chāndogya 1.1.1](https://sanskritdocuments.org/doc_upanishhat/chhaandogya.pdf) | ओमिति ह्युद्गायति | Supports praṇava's recitational role. The independent witness also prints सर्वाँश्च at 8.7.1, showing different nasal notation from the corpus's सर्वाꣳश्च. |
| [Taittirīya Āraṇyaka 7.8 / Taittirīya Upaniṣad 1.8](https://sanskritdocuments.org/doc_veda/taittirIyaAraNyaka.html) | ओमिति॒ ब्रह्म॑; ओꣳ शोमिति॑ | Distinct written forms in explicitly accented material. Do not impose their accents on unasserted profile 128. |
| [Pāṇini 8.4.60 with Kāśikā and Balamanoramā](https://sanskritdocuments.org/learning_tools/ashtadhyayi/vyakhya/8/8.4.60.htm) | तोर्लि; नस्यानुनासिको लः (Laghusiddhāntakaumudī) | Supports nasalized l as a separate grammatical possibility; especially relevant to the 10 printed l contexts, not proof that every ꣳ is a nasalized vowel or ID 47. |
| [Unicode Devanagari Extended](https://www.unicode.org/charts/nameslist/n_A8E0.html); [Sanskrit Library Vedic marks, p. 3](https://www.sanskritlibrary.org/VedicUnicode/passages/VedicMarks2007Feb24V.pdf) | ꣳ | Technical distinction: the candrabindu-virāma glyph can denote anusvāra or nasalization before r or spirants in particular witnesses. Source-specific variation prevents a universal mapping. |

No claim is made that the input edition matches every external witness, or that the listed sources exhaust all commentaries. The archive profile remains 128; no inferred śākhā, accent, nasal duration, anusvāra ID, or TLV is added.

## Search implementation and reproduction

The additive `varna_notation` table has one row for each target marker, anchored to its original source ID and token position. The foreign key ties each row to an existing exact-byte marker posting. `NotationSearchIndex.find_notation('OM')` returns all ॐ positions; `find_pranava_sign()` returns only the delimiter-isolated signs. `find_notation('NASAL','spirant')`, `'ra'` or `'la'` returns the corresponding printed contexts. These are not substitutes for the strict phonetic `find()` interface.

Rebuild from the previous pinned corpus audit database (new target required):

`python -m integration.notation_audit /path/to/audited-search.db /path/to/notation-search.db integration/notation-audit`

The generator performs an SQLite backup, verifies stored frame digests and actual source byte spans, rebuilds only the notation table, and compares every row of all four preceding index tables in both directions. It checks integrity, foreign keys, and zero overlap with native tokens. The source records and all prior barriers remain byte-for-byte identical.

- [Implementation](../integration/notation_audit.py) · [Tests](../tests/test_notation_audit.py)
- [Results](../integration/notation-audit/results.json) · [Complete 1,218-position ledger](../integration/notation-audit/positions.csv)
- The ledger publishes positions, byte ranges and classification only, not corpus passages. The SQLite file is local and reproducible; the original corpus is not redistributed.

## Coverage and remaining gates

| Metric | Current |
|---|---:|
| Original source records unchanged | 8,328 |
| Native token postings | 1,294,776 |
| Original unresolved phonetic/notation positions | 1,899 |
| Of these, notation contexts audited here | 1,218 |
| Other original unresolved positions | 681 |
| Additional dependent-vowel projection guards | 38 |
| Effective unresolved phonetic/notation positions | 1,937 |
| New inferred native phonemes | 0 |

The 1,218 signs have additional search classifications, **not** newly resolved unique phonetic interpretations. The combined coverage metric from the preceding audit is not inflated by counting these signs twice. No claim of full phonetic closure. The remaining 681 include 290 ambiguous numerals, 265 punctuation contexts, 125 unsupported spelling/vowel-sign contexts and one ordinary candrabindu. The four scholarly release gates remain open.

All 64 IDs, nine Pāṇinian masks, Khagola's astronomical wire and the RC2 reference/compiled codecs are unchanged. No license grant is added.

[Regression report](../integration/notation-audit/regression.json): 42 Python test methods passed (upstream integrations enabled), 12,993 Python–C++ differential checks passed with zero mismatches, and reference source hashes matched the frozen baseline.

[Follow-up: all 681 remaining original markers](VARNA_v0.2_Residual_Audit.md) now have a focused audit, with 380 additional structural roles and 22 verified pluta annotations.
