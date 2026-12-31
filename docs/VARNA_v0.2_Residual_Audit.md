# RC2 residual corpus audit — 681 positions

**Baseline:** [a1dd5e3](https://github.com/JayaKumarPommala/VARNA/commit/a1dd5e321b286d2872f427f63de8dd7612870465). All 681 remaining original markers outside the praṇava/candrabindu-virāma audit have been inspected in the pinned 108-Upaniṣad corpus. Every original marker now has an audit ledger row and a focused classification. This is not a claim that every Vedic pronunciation is uniquely recoverable.

## Classification results

| Category | Count | Interpretation |
|---|---:|---|
| Reference ranges | 66 | Printed numbered ranges bounded by daṇḍas |
| Reference numbers and separators | 19 | Edition-specific decimal/citation notation, including separator dots |
| Section numbers and separators | 64 | Inspected heading patterns and section prefixes |
| Enumerated numbers | 27 | Scoped explicit verse and item sequences |
| Separator dots | 142 | Observed printed dividers |
| Dotted runs | 62 | Remaining original marker positions in printed multi-dot runs; no lacuna reconstruction |
| **Additional structural roles** | **380** | Still preserve original positions and boundaries |
| Source-backed pluta | 22 | Three mātrās, separately indexed with validated native vowel anchor |
| Chant numbers | 97 | Digits occurring in inspected chant passages; no one-to-one pitch or duration decoding |
| Unresolved numerals | 14 | No inferred interpretation |
| Heading colons | 37 | Heading context; not automatically treated as structural because a colon may represent visarga |
| Other colons | 3 | Possible visarga or editorial mark |
| Other dots | 2 | Unresolved punctuation/function |
| Written short o | 37 | U+094A |
| Written short e | 1 | U+0946 |
| RRA + vocalic-r spelling | 84 | 42 adjacent pairs, both source positions retained |
| Other RRA | 3 | Includes two original opaque positions mapped to the same source span |
| Ordinary candrabindu | 1 | U+0901; historical source context retained |
| **Total** | **681** | Every original position represented |

Counts represent original token positions rather than Unicode characters or independent recitation events. Some preexisting structural markers, e.g. the other dots in a long dotted run, already belonged to the previous 16,810-position structural classification and are not counted again.

## Sanskrit and textual evidence

### Pluta

- Pāṇini 1.2.27 classifies vowel duration: **ऊकालोऽज्झ्रस्वदीर्घप्लुतः**. The scope of 8.2.82 **वाक्यस्य टेः प्लुत उदात्तः** is clarified in the [Kāśikā](https://sanskritdocuments.org/~sanskrit/learning_tools/ashtadhyayi/vyakhya/8/8.2.82.htm). This is not a blanket prescription that every numeral 3 implies an udātta. 
- [Kena 4.4](https://www.samyaksadhna.org/wisdom/upanishads/kena/4/4/): **व्यद्युतदा३** and **न्यमीमिषदा३**; Śaṅkara's [vākya-bhāṣya](https://indike.org/pramana/in.veda.upanisad.mukhya.kena%21sankara-vakya.4.4) explicitly comments on the ā3 particle as indicating comparison. Two annotations.
- [Chāndogya 4.5–4.9](https://www.vedicsamhita.in/vedas/upanishads/chandogya/14): **सत्यकाम३** in the five calls (4.5.1, 4.6.2, 4.7.2, 4.8.2, 4.9.1), and [4.14.1](https://upanishads.vidhyamitra.com/chandogya/4/14/) **उपकोसल३**, corroborated by the [Gita Press bhāṣya edition page](https://sarvakosh.com/granth/chandogya-upanishad-gita-press/420). Six annotations.
- [Bṛhadāraṇyaka with Śaṅkara's bhāṣya](https://sa.wikisource.org/wiki/बृहदारण्यकोपनिषद्भाष्यम्): 2.1.14 (एतावन्नू३), 3.1.2 (सामश्रवा३, ब्रह्मिष्ठोऽसी३), 3.9.18, 4.5.3, 5.2.1–3, 6.2.1–2. Fourteen annotations. Śaṅkara's commentary on 6.2.1 names **भर्त्सनार्था प्लुतिः** and on 6.2.2 **विचारणार्था प्लुतिः**, corroborating the duration interpretation in conversational contexts. The locator and written suffix are jointly checked for each audited position, not inferred from a digit alone.

These 22 annotations record an explicitly written three-mātrā value and attach it to the existing preceding vowel token by its original position. They do not assign accent, normalize the vowel ID, or rewrite the RC2 frame. They are queryable search annotations, not serialized replacement TLVs.

### Chant sequences

[Chāndogya 2.24](https://upanishads.vidhyamitra.com/chandogya/2/24/) prints sequences such as **र्णू३३** and **३२१११** within explicit sāman passages. The audited Chāndogya passages [1.12.5](https://upanishads.rkmm.org/m/छान्दोग्योपनिषत्-1/a/1-12-द्वादशः-खण्डः) and 2.24.4/8/12/13, and [Taittirīya 3.10](https://archangelraziel.com/library/hindu/upanishads/taittiriya/3/), are scoped to the imported record locators. Their individual digits are not silently interpreted as independent plutas or absolute pitch. A complete school-specific mapping remains a scholarly gate.

### Graphic variants

The [Unicode Devanagari chart](https://www.unicode.org/charts/nameslist/n_0900.html) identifies U+0946 and U+094A as short-e and short-o signs; they are distinct from ordinary e/o. The [Paramahaṃsa-Parivrājaka witness](https://sanskritdocuments.org/doc_upanishhat/paramahansaparivrAjaka.pdf) prints forms such as कीदृशं and गृहाद्वा in places where the imported record contains ऱृ sequences. This supports investigating digital spelling differences rather than interpreting every composite sequence as a new phoneme. No wholesale substitution is authorized. The 38 original dependent-vowel projection guards remain. Heading colons and the ordinary candrabindu are not merged with visarga or U+A8F3.

## Search and coverage

The new `varna_residual` table extends the previous notation index via a foreign key to the original marker. `ResidualIndex.find_residual('confirmed_pluta')` returns source ID, position, original byte range, role, native vowel anchor and mātrā count. Other roles carry null anchor and duration fields. No native segment, marker or source record is edited. The original strict phrase search still cannot cross an unresolved or classified marker.

| Metric | Result |
|---|---:|
| Original markers in initial audit | 18,709 |
| Structural roles before this audit | 16,810 |
| Structural roles after this audit | 17,190 |
| Original nonstructural positions remaining | 1,519 |
| Extra projection guards | 38 |
| Effective unresolved/nonstructural positions | 1,557 |
| Among these: confirmed duration, not full phonetic resolution | 22 |
| Native token postings | 1,294,776 |
| Source frames unchanged | 8,328 |

All 18,709 original positions have now been *audited* (16,810 structural in the first pass, 1,218 notation contexts in the second, 681 residual positions in this pass). This does not mean full phonetic resolution. The separate source-role coverage is 1,311,966 of 1,313,523 positions (99.8815%); strict native token coverage remains 98.5728%. The 22 timing annotations are not counted as fully resolved phonetic positions.

Reproduce using the prior notation-audited database; target must be a new file:

`python -m integration.residual_audit /path/to/notation-search.db /path/to/residual-search.db integration/residual-audit`

- [Implementation](../integration/residual_audit.py) · [Tests](../tests/test_residual_audit.py)
- [Machine-readable results](../integration/residual-audit/results.json) · [681-position ledger](../integration/residual-audit/positions.csv)
- All five previous index tables were compared in both directions, with identical rows. Frame digest, SQLite integrity and foreign keys verified; no native posting overlaps a residual marker. Source corpus and database are not redistributed.
- All 64 IDs, nine Pāṇinian masks and Khagola wire are unchanged. No new license grant or permanent registry allocation.

[Regression results](../integration/residual-audit/regression.json): 46 Python tests passed with both upstream integrations enabled; 12,993 Python–C++ differential checks returned zero mismatches; all six reference/compiled core file hashes verified and 648 Khagola requests matched.

**Follow-up:** [Final 1,557-position evidence audit](VARNA_v0.2_Final_Evidence_Audit.md) records the subsequent source collations and separates written signs from parallel readings without changing the original index.
