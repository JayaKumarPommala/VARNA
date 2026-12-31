# Commentary source-verification checklist

Scope: Kena, Muṇḍaka and Śvetāśvatara. No source is promoted simply because a Sanskrit page is accessible. Existing GRETIL shards remain under their own CC BY-NC-SA 4.0 attribution; other licenses are kept in separate data directories and manifests. VARṆA software licensing remains unconfirmed.

| Work | edition/source lead | specific verification | state |
|---|---|---|---|
| Kena | [Sanskrit Wikisource, Kena bhāṣya](https://sa.wikisource.org/wiki/केनोपनिषद्भाष्यम्?oldid=334086); [Adyar commentary register](../reader/commentaries.json) | Distinguish pada-bhāṣya and vākya-bhāṣya, and distinguish Śaṅkara, Raṅgarāmānuja and Madhva witnesses. Verify four khaṇḍas, prose/metrical divisions, transcription against named facsimile; source contains apparent OCR irregularities. | Not promoted |
| Muṇḍaka | [Sanskrit Wikisource, Muṇḍaka bhāṣya](https://sa.wikisource.org/wiki/मुण्डकोपनिषद्भाष्यम्?oldid=399676); Adyar edition | Verify three muṇḍakas, two khaṇḍas in each, mūla/śāṅkara-bhāṣya boundary and exact printed verse references. The retrieved page is mixed text, not separated commentary. | Not promoted |
| Śvetāśvatara | [Modern Translation Project Sanskrit edition](https://moderntranslationproject.com/shankara/shvetashvatara-upanishad-commentary/sanskrit/), Anandashrama Series no. 17 (1927); E. Röer, Bibliotheca Indica VII (1850) | Verify six adhyāyas, combined explanation 2.12–13 and alternate 2.6 after 2.7; preserve doubtful [?] readings and parenthetical variants. Treat authorship as traditionally attributed, not established. Confirm exact digital reuse terms and do not copy contemporary editorial matter. | Not promoted |

## Promotion checks (each work / commentator / edition independently)

- [ ] Identify commentator, title, printed edition, publication year, page range, and exact recension; collect facsimile and stable digital version.
- [ ] Record source URL, revision/commit, SHA-256 of raw downloaded bytes, retrieval date, transcription credit, license URI and evidence of redistribution permission; do not transfer GRETIL licensing to a different source.
- [ ] Verify complete inventory of verses/sections against printed edition; explicitly record missing, duplicate, alternate or combined locators.
- [ ] Separate root verses, commentary, subcommentary, editorial notes, apparatus and translations with explicit anchors. Leave ambiguous material as mixed-witness evidence only.
- [ ] Collate Sanskrit against scan, including anusvāra, visarga, avagraha, conjuncts, accent marks, numbered headings and damaged text; retain unverified signs and variants, never fill lacunae from another edition.
- [ ] Verify extracted spans against source bytes and record hashes. Provenance includes witness and line/page or anchored identifier; do not align automatically to another edition.
- [ ] Create a source-specific directory with its own ATTRIBUTION.md, license and manifest, commentary-only shard and stable IDs. Keep noncommercial and share-alike terms attached to their actual data.
- [ ] Independently verify posting counts, strict native projections, exact word lookup, verse search and preservation of barriers; ensure mixed material cannot appear as verified commentary-only evidence.
- [ ] Run Python and native codec regressions and verify protected base IDs, masks, archive frames and Khagola files remain unchanged. Only then publish and mark as promoted.

The Sanskrit Wikisource versions inspected have unstructured mixed verses and commentary. They are leads, not validated commentary-only shards. The Śvetāśvatara edition describes computer-assisted transcription and warns of possible residual errors; this is a useful second witness, not facsimile collation.

Inspected Kena HTML SHA-256: `e0e789ed63e2c40bd498eec3135be7ad7f2c5e296a9c8ab38de8c8303bd6904b`. This is the retrieved rendered HTML, not an approved text extraction.

Inspected Muṇḍaka HTML SHA-256: `f883b71f9c8ca451b4d32562e3588503ea1f215e91941550f94b39b9f0f8cbfc`. This is the retrieved rendered HTML, not an approved text extraction.

## Digital witness update (2026-12-31)

The three original Sanskrit digital editions on the Modern Translation Project have now been inspected at HTML-block level. Their source copyright records explicitly identify ancient Sanskrit as public domain. The [isolated edition search](../reader/knowledge/edition-witnesses/index.html) preserves Sanskrit prose blocks (including embedded quotations and colophons) and stores separate verse context with source-supplied locators. Modern translations, transliterations, notes and scan images are not redistributed.

| Work | printed edition | numbered anchors | prose/marker blocks | written search occurrences |
|---|---|---:|---:|---:|
| [Kena](https://moderntranslationproject.com/shankara/kena-upanishad-commentary/sanskrit/) | Anandashrama 6, Agashe 1909 | 35 | 46 | 3,162 |
| [Muṇḍaka](https://moderntranslationproject.com/shankara/mundaka-upanishad-commentary/sanskrit/) | Anandashrama 9, Apate 1909, pp. 1–47 | 64 | 84 | 4,479 |
| [Śvetāśvatara](https://moderntranslationproject.com/shankara/shvetashvatara-upanishad-commentary/sanskrit/) | Anandashrama 17, 1927 | 113 | 198 | 10,200 |

The Kena source divides the printed combined verse 3 into two navigation anchors; numbering is edition-specific, not silently standardized. Śvetāśvatara has 2 uncertain prose blocks retained verbatim; the source reports incomplete computer-assisted collation. A shared explanation can follow multiple verses; the stored preceding anchor is only a navigation locator. All three are **digital edition witnesses**, not fully verified commentary-only corpus shards. Full printed-page collation, identification of every combined explanation, Kena alternate bhāṣya witnesses and exact verse-level links to the root corpus remain pending. Software license stays unconfirmed.

## All-work commentary catalogue and new mixed editions (2026-12-31)

The [Brahmayogin source register](../reader/knowledge/commentary-register/index.html) now maps all 108 VARṆA works to 109 separately fetched Pramāṇa catalogue pages (one work has two linked records). 107 report partial digitization, two report complete digital text. The register exposes 3,763 visible source passage locators, not inferred verse alignment. The external Sanskrit text is not harvested into the local index or represented as fully collated: the provider's full open-data download returned HTTP 429, and the partial OCR/edition-specific rights and collation remain unresolved.

A further 14 Muktabodha files were verified against their pinned Git blob hashes. 13 are clean enough to publish as **mixed mūla/commentary witnesses**, containing 3,239 source paragraphs and 34,714 written search occurrences. Mahāvākya has 1,210 U+FFFD replacement characters and is quarantined, not silently repaired. The [supplemental Sanskrit editions](../reader/knowledge/mukta-supplement/index.html) remain under their own CC BY-NC 4.0 attribution. 47 distinct works now have local searchable commentary-containing material (8 GRETIL + 23 previous mixed + 3 digital editions + 13 new mixed); 61 are external-source-only in the current register. No claim that all bhāṣyas are complete or facsimile-collated. Software licensing remains unconfirmed.
