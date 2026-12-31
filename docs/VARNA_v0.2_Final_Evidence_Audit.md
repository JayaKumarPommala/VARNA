# Final residual evidence audit — all 108 Upaniṣads

**RC2 development baseline; not a release freeze.** Baseline branch `varna-v0.2`, commit `a428256`. Corpus SHA-256 `edc968729f4598d9f3f290032eb2c020cca023c4f78bc080086b7ad47edf1a94`. All 8,328 records, 1,313,523 positions, 18,709 original markers and 1,557 effective residual positions accounted for. The source archive is not redistributed.

## Result: identified written information is not necessarily a recoverable recitation

| State | Effective positions | Treatment |
|---|---:|---|
| Verified duration | 34 | 22 previously confirmed plus 12 newly collated three-mātrā marks; keyed vowel anchor and duration |
| Parallel accent | 2 | Short/long Ṛgvedic kampa witness, not tone asserted for Upaniṣad edition |
| Parallel textual reading | 89 | 84 positions belonging to 42 vocalic-ṛ pairs; two positions for one hrasva variant; one visarga candidate, one editorial artifact, one idam variant |
| Written short-vowel quality | 38 | 37 short-o and one short-e; preserve distinct written quality, not the long native vowel ID |
| Short-vowel projection guard | 38 | Retain suppression of spurious inherent a |
| Written signs, realization not uniquely established | 1,218 | 862 praṇava signs, 356 Vedic nasal signs |
| Remaining unresolved | 138 | 97 chant numerals, 37 heading colons, two other colons, one dot and one other RRA |
| **Total** | **1,557** | Every effective position has an evidence entry |

The native exact-search index remains at **1,294,776 postings**; the 17,190 structural classifications remain in the previous ledger. Do not add parallel or partial readings to that count. The new indexed evidence table has 1,557 rows and 42 vocalic-ṛ candidate postings (one per pair) plus a separate visarga candidate. None of these changes the exact archive search result, removes a lexical barrier, or asserts a missing śākhā. The original six SQLite tables compare equal in both directions, the 8,328 frame digests verify, and integrity/foreign-key checks pass.

## Source and commentary verification

The source edition is a profile-128 orthographic archive, not an asserted śākhā. A complete scan of archived source code points U+0951, U+0952, U+1CD0–1CFF and U+A8E0–A8FF found only U+A8F3 (356 occurrences). Ordinary accent bars and the full accent sequences are not in the supplied text. Missing is not unaccented, udātta, ekaśruti or pracaya. An independent parallel edition is evidence for that edition; no automatic transfer to the archive.

### Numeral marks — 14 of 14 investigated

| Source coordinate | Witness, textual reading | Decision |
|---|---|---|
| 6:17 / 188, 236 | Taittirīya 2.6: गच्छी३, समश्नुता ३; different witnesses spell the first गच्छती३ | Three-mātrā marks, source vowel retained |
| 7:21 / 111 | Aitareya 1.3.13: इदमदर्शनमिती ३ | Three-mātrā mark |
| 8:126 / 46 | Chāndogya 2.9.3: मनुष्या३ | Three-mātrā mark; not chant-profile assignment |
| 8:288 / 105 | Chāndogya 4.1.8: ह्यरा३; Madhva identifies this as प्लुतिः | Three-mātrā mark |
| 8:385 / 73, 141; 8:386 / 31 | Chāndogya 5.3.2–3: पुनरावर्तन्त३, व्यावर्तना३, सम्पूर्यत३; Śaṅkara's mūla text preserves the numeral | Three-mātrā marks |
| 15:3 / 481, 493 | Āruṇeya 3: रक्षते३, रक्षतो३ | Three-mātrā marks |
| 24:52 / 62, 683 | Kauṣītaki 4: बालाका३, आगा३ | Three-mātrā marks |
| 80:7 / 39 | Devī Upaniṣad parallel Ṛgveda Śākala 10.125.2: सुप्रा॒व्ये॒३ | Long kampa in the parallel Ṛgvedic notation; **not** an automatically inferred pluta |
| 105:20 / 298 | Sarasvatīrahasya 2.9 parallel Ṛgveda 10.71.4: त॒न्वं१॒॑ | Short kampa in the parallel Ṛgvedic notation; **not** a duration of one mātrā inferred from the numeral |

The numeral rules are scoped to these exact positions. Pāṇini 1.2.27 (hrasva/dīrgha/pluta) and 8.2.82–96 provide grammatical context, not a license to invent lexical accents. The two Ṛgvedic witnesses demonstrate why interpreting every ३ as pluta would be wrong. No melodic or recitation reconstruction is made. The source does not declare the required school, so the parallel kampa values remain separate from source TLV annotations.

**Evidence identifiers and locators**

- T6: [Taittirīya 2.6 Sanskrit](https://readthevedas.com/vedas/upanishads/taittiriya/2-6/); [mūla and Śrīnivāsatīrtha khaṇḍārtha](https://www.dvaitavedanta.in/category-details/15505/932/upanas/7-tata/taka-t/braham/athata), query section following athāto'nu praśnāḥ.
- A13: [Aitareya 1.3.13](https://sanatankosh.sanatanhindudharma.org/upanishads/aitareyopanishad/1/3/13).
- C293: [Chāndogya 2.9.3](https://mouseia.org/texts/chandogya-upanishad/section-22).
- C418: [Chāndogya 4.1.8 Sanskrit](https://sanatankosh.sanatanhindudharma.org/upanishads/chhandogyopanishad/4/1/8), [Madhva bhāṣya, chapter 4.1, IIT Kanpur](https://heritage.iitk.ac.in/CHU/4.1.4/read) explicitly identifies pluti.
- C53: [Chāndogya 5.3.2–3](https://mouseia.org/texts/chandogya-upanishad/section-76); [Śaṅkara bhāṣya](https://sa.wikisource.org/wiki/छान्दोग्योपनिषद्भाष्यम्), section 5.3.
- AR3: [Āruṇeya 3](https://sa.wikisource.org/wiki/आरुणेय_उपनिषद्).
- K4: [Kauṣītaki 4](https://sanskrit.anshir.ru/corpus/kaushitaki-upanishad-syrkin/), Bālāki–Ajātaśatru dialogue; [Śāṅkhāyana Āraṇyaka 6](https://bikashacharya.com/shruti/aranyakas/02-6.verses.html).
- RV125: [Śākala Ṛgveda 10.125.2, Vedic Heritage Portal](https://vedicheritage.gov.in/hi/samhitas/rigveda/shakala-samhita/rigveda-shakala-samhita-mandal-10-sukta-125/).
- RV71: [Ṛgveda 10.71.4, accented and plain text](https://www.wisdomlib.org/hinduism/book/rig-veda-english-translation/d/doc839339.html), [parallel notation](https://www.vedicsamhita.in/vedas/rigveda/10/71?lang=en); [Sarasvatīrahasya 2.9](https://sanskritdocuments.org/doc_upanishhat/sarasvati_upan.pdf).
- Kampa interpretation: [Whitney Sanskrit Grammar ch. II](https://en.wikisource.org/wiki/Sanskrit_Grammar/Chapter_II), [Vedic accent-mark convention](https://sa.supermind.org/sri-aurobindo.in/workings/matherials/accents.pdf). These describe the conventional numeral distinction, not a universal numerical pitch scale.

### Vocalic ṛ — 42 contextual collations

The Paramahaṃsa-Parivrājaka record contains a systematic RRA + vocalic-r representation: 42 pairs, corresponding to 84 positions. Explicitly compare at least six normalized Sanskrit characters on each side of the proposed reading (whitespace/punctuation omitted). Where a preceding virāma occurs, the parallel vowel is represented as dependent ृ; otherwise independent ऋ. Both correspond to native ID 31 in a separately identified parallel reading. No substitution in the archived stream. Each pair has two matching digital witnesses, and 36 have a third matching witness.

- PARAMA: [Sanskrit Documents longer recension](https://sanskritdocuments.org/doc_upanishhat/paramahansaparivrAjaka.html), [Sanskrit and IAST witness](https://www.tititudorancea.org/z/paramahamsa_parivrajaka_upanishad_sanskrit_devanagari_with_transliteration.htm), [Sanskrit Documents shorter recension](https://sanskritdocuments.org/doc_upanishhat/parama.html). These are digital textual witnesses, not claimed to be independent manuscript lineages. The context hashes and retrieved line numbers are recorded in the collation certificate.
- VARAHA: [Varāha Upaniṣad Sanskrit, p. 22 of PDF](https://sanskritdocuments.org/doc_upanishhat/varaha.pdf), ह्रस्वो reading differs from the archived RRA sequence. Two opaque positions kept together; no token-by-token assignment.
- NIRVANA: [Nirvāṇa text, the संकेत passage](https://sanskritdocuments.org/doc_upanishhat/nirvana.html), parallel सङ्केतः supports visarga candidate ID 48; not automatic colon conversion.
- BRHAD437: [Bṛhadāraṇyaka 4.3.7 with commentary](https://sanatanplatform.in/hi/granth/brihadaranyaka-upanishad-with-commentary/4.3), parallel omits stray editorial text before मृत्यो रूपाणि.
- C687: [Chāndogya bhāṣya 6.8.7](https://sa.wikisource.org/wiki/छान्दोग्योपनिषद्भाष्यम्), the parallel mūla has इदं where the source has a visibly unusual candrabindu sequence. This is a variant, not an automatic nasalization.
- UNICODE-SHORT: [Unicode short e/o proposal, with Mahābhāṣya references](https://www.unicode.org/L2/L2011/11011-short-e-and-o.pdf). U+0946 and U+094A are explicit short-vowel signs. The length detail must remain distinct from native long e/o; no new native ID or unapproved registry meaning. The 38 guard positions remain.
- NOTATION: [prior notation audit](VARNA_v0.2_Notation_Audit.md) and [prior residual audit](VARNA_v0.2_Residual_Audit.md). The 862 praṇava and 356 nasal signs are fully located, not uniquely resolved to phonetic sequences; school-specific pronunciation, nasalization, pitch and durations may vary.

## Rebuild and verification

- [Complete position ledger](../integration/final-evidence/positions.csv)
- [Collation certificates](../integration/final-evidence/rra-collation.json)
- [Machine-readable results](../integration/final-evidence/results.json)
- [Rebuild module](../integration/final_evidence_audit.py)
- [Regression tests](../tests/test_final_evidence.py)

Run `python -m integration.final_evidence_audit BASE.db NEW.db integration/final-evidence` using the audited residual database and checked-in certificates. To regenerate the certificates from retrieved Sanskrit witness lines, provide `--witness PATH.json` (three ordered arrays of numbered witness lines). Only the certificate hashes and coordinates are published, not the source corpus or fetched full text. The evidence table is indexed by role and candidate; the ordinary exact search stays unchanged. Candidate hits are not exact phrase matches.

Executed: **50/50 Python tests**, **12,993 Python–C++ differential checks with zero mismatches**, **648/648 byte-identical Khagola comparisons** (external pinned library), and six unchanged core SHA-256 digests. [Regression record](../integration/final-evidence/regression.json).

**Release boundary:** all 1,557 positions audited, not all 1,557 phonetically resolved. A facsimile/profile for this particular input is still needed to resolve school-specific signs and chant numerals. Do not claim all available commentaries or all manuscript editions have been exhaustively collated. The 64 IDs, nine Pāṇinian masks, six codec files, Khagola wire rules, and the unconfirmed license remain unchanged. No promotion of Kāṇva nāsikya, dvirvacana Rule 06, school-specific pitch, or slot-63 registry is implied.
