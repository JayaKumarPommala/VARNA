# VRC Engine — Vedic Recitation and Chandas (VARṆA v0.2)

**Additive development module, not certified oral recitation.** The numeric RC2 core, all 64 slots, nine Pāṇinian masks, archive frames, TLV registry and Khagola wire are unchanged. No licensing decision is made. All outputs are read-only projections; no audio, fixed pitch intervals or unverified śākhā mapping is generated.

## 1. Evidence register

| Source and original Sanskrit | Computational use | Evidence boundary |
|---|---|---|
| Traditional enumeration: जटा माला शिखा रेखा ध्वजो दण्डो रथो घनः। अष्टौ विकृतयः प्रोक्ताः क्रमपूर्वा महर्षिभिः॥ | Eight vikṛtis alongside saṃhitā, pada, krama | [IGNOU, मन्त्रपाठ परिचय, unit 24, pp. 437–439](https://www.egyankosh.ac.in/bitstream/123456789/110674/1/Unit-24.pdf); traditional verse quoted there; primary treatise witness still to be collated. |
| जटा: अनुलोमविलोमाभ्यां त्रिवारं हि पठेत् क्रमम्। | Forward/reverse/forward pairs | [Abhyankar, Dictionary of Sanskrit Grammar, p. 149 (scan page 163)](https://sa.wikisource.org/wiki/पृष्ठम्:ADictionaryOfSanskritGrammarByMahamahopadhyayaKashinathVasudevAbhyankar.djvu/१६३); Sanskrit definition via secondary witness. |
| Śikhā, mālā, rekhā, dhvaja, daṇḍa, ratha, ghana | Numeric schedules, pausing and track structure | [Achari, Introduction to Vedic Chanting, pp. 7–8](https://sanskrit.uohyd.ac.in/faculty/amba/PUBLICATIONS/Lectures/UoHyd/Material/Vedic_chanting/introduction_to_vedic_chanting.pdf); cross-check against IGNOU unit 24. Both are modern instructional descriptions, not definitive branch-specific recitation manuals. |
| Bṛhadāraṇyaka 5.14.1: अष्टाक्षरं ह वा एकं गायत्र्यै पदम्। | Eight syllables per regular Gāyatrī pāda | [Mūla](https://heritage.iitk.ac.in/BRU/5.14.1); [Śaṅkara bhāṣya, chapter 5](https://www.advaitasharada.sringeri.net/read/brihadaranyaka-bhashya/5/). |
| Piṅgala 3.2: इयादिपूरणः। 3.3: गायत्र्या वसवः। 3.59: ऊनाधिकेनैकेन निचृद्भुरिजौ। | Deficient feet; regular eight; one-syllable difference | [Sūtra edition](https://prakrit.info/meter/pingala); [Halāyudha, Mṛtasañjīvanī 3.2](https://sarvaveda.info/chandas/), unproofread OCR from 1931 printing. The commentary explicitly cites तत् सवितुर्वरेण्यम्. The 1874 facsimile cited in the social-media description has not been checked; restoration is a separate witness, never an automatic text edit. |
| RV 3.62.10, Śākala | Actual marked text, syllable count and corruption test | [Saṃhitā and pada, Sāyaṇa](https://rigveda.sanatana.in/describe/rikMandala/003.062.010); [cross-check displayed text](https://vedshala.org/rigveda/3/62/10?b=); [metrical restoration](https://lrc.la.utexas.edu/books/rigveda/RV03), research-use edition. The displays need not derive from independent printed witnesses. |
| Pāṇini 1.2.29–31: उच्चैरुदात्तः। नीचैरनुदात्तः। समाहारः स्वरितः। | Three lexical classes, existing bit 0 | [Kāśikā and related commentaries, 1.2.29](https://ashtadhyayi.com/sutraani/1/2/29); [1.2.30](https://ashtadhyayi.com/sutraani/1/2/30); [1.2.31](https://ashtadhyayi.com/sutraani/1/2/31). |
| Ṛgvedaprātiśākhya III.1–4: उदात्तश्चानुदात्तश्च स्वरितश्च त्रयः स्वराः। / एकाक्षरसमावेशे पूर्वयोः स्वरितः स्वरः। | Svarita can depend on phonetic joining; lexical and surface readings must not be equated | [Mūla III](https://sa.wikisource.org/wiki/ऋग्वेदप्रातिशाख्यम्); [MIU Sanskrit edition](https://vedicreserve.miu.edu/pratishakhyas/rk_veda_pratishakhya.pdf). Uvaṭa’s supplied edition has now been collated for 8.54–57; see the scoped accent projection below. |

## 2. Eleven selectable word-order plans

All positions are zero-based in the Python API; examples below are one-based. These are schedules for **already explicitly segmented pada inputs**. A group is an abstract unit, not always an audible pause. No stored tokens or accent coordinates are reordered in place.

| Method | Example or algorithm | Scope |
|---|---|---|
| संहिता saṃhitā | 1 2 3 4 | Forward order only; no automatic boundary sandhi |
| पद pada | 1 / 2 / 3 / 4 | Individual supplied padas, not automatic grammatical splitting |
| क्रम krama | 12 / 23 / 34 | Overlapping adjacent pairs |
| जटा jaṭā | 12 / 21 / 12; 23 / 32 / 23 | Three pair passes, internal group markers |
| माला mālā | 12 / 21 / 12 with pauses | Paused jaṭā-like variant described in both instructional sources. Puṣpamālā / kramamālā variants require separate collation; opposite-end alternation is not asserted as this variant. |
| शिखा śikhā | 12 / 21 / 123; 23 / 32 / 234 | Complete triple windows only |
| रेखा rekhā | 12 / 21 / 12; 234 / 432 / 23; 3456 / 6543 / 34 | Start advances one, width increases one; normal reverse interpreted from prose (Achari has an apparent typo in one printed numeric sequence). Incomplete final window omitted, with coverage flag. |
| ध्वज dhvaja | 12 / 34 / 23 / 23 / 34 / 12 | Opposite ends, each adjacent pair internally forward; complete two scans are the selected research convention |
| दण्ड daṇḍa | 12 / 21; 12 / 23 / 321; 12 / 23 / 34 / 4321 | Forward pair chain then reversed prefix; no arbitrary appended plain line |
| रथ ratha | 12 / 45 / 21 / 54; … | Interleave the staff schedules of explicitly equal tracks (2, 3, or 4). Two-track pattern modeled from Achari, higher-track extension is structural only; not verified branch-specific ratha. |
| घन ghana | 12 / 21 / 123 / 321 / 123 | 13 positions per complete three-word window |

The 1940 Sātavaḷekar/other edition alluded to in the captions is not yet collated. No universal termination, pañcavṛddhi, individual śākhā avasāna, or reverse-sandhi tradition is claimed. Plans contain coverage and a non-certification flag. In particular 7-word rekhā covers six positions under the complete-window convention; it must not be narrated as a complete traditional pāṭha.

## 3. Chandas

The seven supported **regular count shapes** are Gāyatrī 8+8+8, Uṣṇih 8+8+12, Anuṣṭubh 8×4, Bṛhatī 8+8+12+8, Paṅkti 8×5, Triṣṭubh 11×4 and Jagatī 12×4. These are representative shapes, not an exhaustive Piṅgala classifier. Scan a deliberately selected metrical pāda (not a grammatical pada). Each native vowel counts as one syllable; long vowels, closure and clusters give regular guru; pluta remains one syllable with its explicit duration. Final laghu is not automatically made guru; fractional/epenthetic timing is blocked pending a verified extent. Weight is a regular written-form projection, not a complete acoustic measurement. For the total difference of one, report a nicṛt/bhurij count candidate only, never imply an authoritative metrical classification.

| RV 3.62.10 | Received | Separate restored reading |
|---|---:|---:|
| तत्सवितुर्वरेण्यं / तत्सवितुर्वरेणियं | 7 | 8 |
| भर्गो देवस्य धीमहि | 8 | 8 |
| धियो यो नः प्रचोदयात् | 8 | 8 |
| Total | 23 | 24 |

Restoration does not rewrite the archival frame. No avagraha restoration, remote vowel insertion or unmarked accent is inferred. Opaque and ambiguous source tokens block a strict scan.

## 4. Accent validation

Reuse the existing RC2 validator with its bit-0 class/subtype, bit-1 duration, TLV 7 pitch contour and TLV 15 source/recitation-state separation. On aligned identical native token sequences, compare explicitly stored accent values from the same asserted school and **same caller-selected notation basis**. Missing and undecoded accents remain unresolved; explicit unmarked matches are matches of notation only. Comparisons cannot characterize actual pitch, and different source conventions cannot be mixed. Original vowel positions, not guessed accent assignments, are returned.

RV 3.62.10 (as displayed with Rigvedic bars): 23 vowel nuclei, 6 upper and 5 lower explicit marks, 12 unspecified. Same-source comparison returns 11 matches and 12 unresolved. A deliberately changed first upper mark yields one mismatch. The bar adapter records surface annotation; it does not certify a lexical udātta on every unmarked vowel. Source digest/bytes are preserved. This is a synthetic corruption experiment on attested text, not a second attested reading.

Pāṇini and Ṛgvedaprātiśākhya explain why accent relations must be re-evaluated across a changed word join. Complete school-specific accent resynthesis, kampa and śākhā pitch mapping, full school-specific sandhi and phonetics, remaining commentary collation, and oral validation remain separate gates. The subsequent section describes the new bounded implementation. No new TLV or pitch registry ID is allocated.

## 5. Use the reference module

From the repository root, in Python:

```python
from reference.adapters import ingest
from vrc_engine import (
    schedule, plan_frame, assess_metre, accent_inventory, compare_accents,
    verify_order, packed_word,
)

# Presegmented padapāṭha tokens, not automatic pada recovery.
raw = ingest("तत् सवितुः वरेण्यम्", "devanagari").wire
plan, groups = plan_frame(raw, "shikha")
assert verify_order(plan, plan.groups)[0]
count, packed = packed_word(raw, 0)   # existing BitEngine-compatible numeric view
padas = [ingest(p, "devanagari").wire for p in
         ("तत्सवितुर्वरेण्यं", "भर्गो देवस्य धीमहि", "धियो यो नः प्रचोदयात्")]
print(assess_metre(padas, "gayatri"))
# 7, 8, 8; nicrt count candidate. No source changes.
```

The implementation is now in [vrc_engine/](../vrc_engine/); [integration/varna_recitation.py](../integration/varna_recitation.py) is the backwards-compatible import shim. The [test suite](../tests/test_recitation.py) tests all 11 orders, 671 method/count combinations, all seven regular metrical shapes, pluta and cluster weight, source/frame immutability, accent-state separation, changed-mark detection, bounds and fail-closed opaque/ambiguous positions, and 2/3/4-track ratha conventions. No compiled- or acoustic-performance benchmark is claimed for this Python research module.

Run `python -m unittest tests.test_recitation -v`. Existing codec and integration regression tests remain unchanged.

## 6. Dedicated VRC Engine and source-scoped implementation

The VRC Engine now owns the recitation implementation. Its five modules are
[recitation](../vrc_engine/recitation.py), [chandas](../vrc_engine/chandas.py),
[accents](../vrc_engine/accents.py), [sandhi](../vrc_engine/sandhi.py),
and [variants](../vrc_engine/variants.py). [engine](../vrc_engine/engine.py)
connects a positional plan to a pairwise boundary audit. No original RC2
frame is rewritten; every join is a separate, conditional projection.
The legacy import returns the same functions, and the existing count and
packed-word interfaces remain unchanged. The eleven generic schedules in
§2 remain educational conventions, not newly attested traditional variants.

### Primary text and commentary gates

| Witness | Evidence | Implementation / limit |
|---|---|---|
| Taittirīya Prātiśākhya X.2–6, X.10, Whitney 1871, proofread Sanskrit pp. 34–35 ([text](https://sanskritweb.net/yajurveda/tp-comb.pdf)) | दीर्घः समानाक्षरे सवर्णे; इवर्णपर एकारम्; उवर्णपर ओकारम्; एकारैकारपर ऐकारम्; उदात्तमुदात्तवति | Conditional vowel merger for a/i/u same-quality pairs; a/ā + i/ī, u/ū, e/ai. Explicit lexical udātta + udātta/anudātta (either order) yields udātta on an authorized merger. Other accents remain unresolved. |
| TP X.7–17 | X.7 digital Sanskrit and English disagree on o/au; X.8–9 requires preverb analysis; X.12–17 distinguish other accent combinations and lexical exceptions. | X.7 and restricted X.12 subsequently collated and enabled (see §8). Remaining rules not executed; no automatic nasal or pitch transformations. |
| Taittirīya Saṃhitā 1.1.1 ([pada with sentence](https://vedavms.in/docs/TS1-Padam/TS%201.1%20Sanskrit%20Pada%20Paatam%20with%20Vaakyam.pdf), [saṃhitā](https://vedavms.in/docs/TS/TS%201%20Sanskrit.pdf)) | त्वा + ऊर्जे → त्वोर्जे | Actual textual segment witness, independently compared with the conditional projection. Accent not inferred. |
| Ṛgvedaprātiśākhya III.6 (digital numbering), [mūla](https://sa.wikisource.org/wiki/ऋग्वेदप्रातिशाख्यम्); Uvaṭa 8.54–57, supplied Mangal Deva Shastri edition, pp. 71–72 of the Pramāṇa PDF | Uvaṭa cites 3.11 in his edition: udāttavatyekībhāva udāttaṃ saṃdhyakṣaram; discusses RV 9.86.24 and loss of context in pair recitation, including bahukrama. | An explicitly eligible lexical U/A merger can be assessed separately from phonetic joining. Śākalya i+i and other exceptions must already be excluded; surface bars are not accepted as lexical pitch. No automatic bahukrama or svarita rules. |
| Vājasaneyi Prātiśākhya, [mūla with Uvvaṭa and Anantabhaṭṭa](https://vishvasa.github.io/sanskrit/shixA/granthAH/yajur-vedaH/shuklaH/vAjasaneyiprAtishAkyam/) | Separate witnesses; numbering and school conditions require collation. | No generalized Mādhyandina or Kāṇva rule enabled from a neighboring branch. |
| R. Suresha, [IGNCA seminar paper](https://vedicheritage.gov.in/pdf/Continuity_oral_textual_traditions_vedas_Dr_R_Suresha.pdf), pp. 7–11 | Traditional lakṣaṇas and numeric/textual RV 1.1.1 examples. | Six explicitly scoped positional replays below. Modern publication of traditional material; not proof of universal Śākala execution or an independently collated manuscript. |

### Witness-specific pāṭha variants

The RV 1.1.1 example has eight indexed padas. The VRC witness API requires that
exact segmentation and asserted profile 1. Its typed events distinguish word
groups, iti-pause, and parigraha. Parigraha stands for a source-specific closure
requiring separate wording, not a claim that repeating a pada twice reproduces it.

| Replay ID | Scope |
|---|---|
| kramamala-rv-1.1.1 | Numeric order pp. 7–8; terminal text and numeric diagram disagree in the extracted witness, so only the numeric demonstration is reproduced, not certified. |
| puspamala-rv-1.1.1 | Six three-pass groups with iti-pause and three parigraha events, pp. 8–9. |
| shikha-rv-1.1.1 | Demonstration with final pair passes and closures, p. 9, not generic sliding triples. |
| rekha-half-rv-1.1.1 | Full-width reiterations and final two-pada sequence, pp. 9–10. |
| rekha-whole-rv-1.1.1 | Alternate whole-mantra final five-pada sequence, pp. 9–10. |
| dhvaja-rv-1.1.1 | Textual demonstration with parigraha, pp. 10–11, rather than two generic scans. |

The paper also documents dvi-/tri-/catuścakra ratha, with structural
conditions attached to half-verses, equal-pada Gāyatrī, or individual
pādas; arbitrary equal-length tracks alone do not establish those
conditions. Full daṇḍa/ratha/ghana endings and school-specific variants are
not generalized. No “plain line” is automatically appended.

### Śākhā coverage and remaining gates

| Profile | Sandhi / accent / variants |
|---|---|
| 1 Śākala | Bounded lexical ekībhāva relation; six numeric/textual replays, not full branch rules. |
| 2 Mādhyandina | VP mūla and commentary available; full rule collation pending. |
| 3 Kāṇva | Separate verification pending; no profile 2 inheritance. |
| 4 Taittirīya | Scoped X.2–7, X.10 and restricted X.12; TS 1.1.1 segment witness; exceptions and context remain explicit. |
| 5 Maitrāyaṇī | Pending independent witness mapping. |
| 6 Kāṭhaka | Pending independent witness mapping. |
| 7 Kapiṣṭhala | Pending independent witness mapping. |
| 8 Kauthuma | Pending independent witness mapping. |
| 9 Rāṇāyanīya | Pending independent witness mapping. |
| 10 Jaiminīya | Pending independent witness mapping. |
| 11 Śaunaka | Pending independent recitation/sandhi mapping; existing core rule 5 unchanged. |
| 12 Paippalāda | Pending independent witness mapping. |
| 128 no asserted śākhā | Strict projections blocked. |

### Wiring and reproducibility

Use the VRC package rather than manipulating packed frames:

```python
from reference.adapters import ingest
from vrc_engine import audit_schedule, compare_join_witness, compare_bundles
x = ingest("त्वा", "devanagari", profile=4)
y = ingest("ऊर्जे", "devanagari", profile=4)
w = ingest("त्वोर्जे", "devanagari", profile=4)
plan, boundaries = audit_schedule([x.wire, y.wire], "jata",
                                  eligible_edges={(0,1)})
assert compare_join_witness(boundaries[0].projection, w.wire)
assert boundaries[1].blocked_status == 19  # reverse requires own evidence
```

Eligibility is an explicit caller assertion of independently established
context and exclusions, not verification by the API; the output is always
conditional. Unregistered school/rule returns status 14; unresolved
eligibility or additional merged-nucleus features returns 19. Pairwise
audits do not concatenate an entire woven recitation because overlapping
joins can interact. The strict bundle comparison checks identical explicit
notation basis before aligned accent comparison. No changes to the 64
IDs, nine Pāṇinian masks, Khagola, wire version or licensing.

Run `python -m unittest discover -s tests -p 'test_vrc_engine.py' -v`
for structural and source-witness checks. The original recitation tests
remain intact and run through the compatibility import.

## 7. Diagnostic logging and adversarial regression

VRC diagnostics are opt-in and silent by default. They use ordinary Python
logging with a dedicated `varna.vrc` logger and JSON-lines formatter.
Each top-level call receives its own trace ID, which is shared by nested
calls. Logs contain operation, event, severity, latency, rule/profile,
group or token coordinates, and codec status/validation level where relevant.
No raw frame bytes, source text, caller arguments, exception locals or
uncontrolled exception messages are serialized. Known codec error details
come from the fixed validator messages. Unknown faults retain exception type
and code location; they are re-raised rather than swallowed. Expected blocked
boundary projections are recorded separately from unexpected exceptions.
Handlers and rotation policy belong to the caller. Enabling logs never changes
the canonical stream or the selected rule.

```python
import logging
from logging.handlers import RotatingFileHandler
from vrc_engine import LOGGER, JSONFormatter
LOGGER.setLevel(logging.DEBUG)
handler = RotatingFileHandler("vrc-errors.jsonl", maxBytes=5_000_000,
                              backupCount=3, encoding="utf-8")
handler.setFormatter(JSONFormatter())
LOGGER.addHandler(handler)
# Call schedule, audit_schedule, scan_pada, compare_bundles, etc.
# Close/remove the handler at application shutdown.
```

| Event | Interpretation |
|---|---|
| start / complete | Call lifecycle; elapsed_ns at completion |
| rejected | Expected CodecError with status, level, offset/index and reason |
| invalid_input | Invalid argument type/value/index, with exception class |
| unexpected_error | Unexpected exception type and code location; re-raised |
| plan_summary / projection_summary | Word/group/position totals and bounded projected tokens |
| boundary_blocked / boundary_summary | Conditional join blocked; directed-edge totals and status counts |
| accent_mismatch / accent_unresolved | Explicit stored accent difference or unavailable evidence |
| order_mismatch / witness_event_mismatch | First incorrect group/event position |
| metre_summary / join_witness_mismatch | Metrical shape count or segment-witness disagreement |

### Correctness and resource corrections

- Accent comparisons now include kampa (bit 3) and simple pitch (bit 5), including the difference between absent and explicit zero. Aligned lexical/surface basis remains required; contour-only or unspecified lexical states are still unresolved.
- Strict bundle comparison verifies the pinned adapter envelope/parse before trusting notation labels. Invalid or forged labels cannot silently pass as evidence.
- Order and event verifiers reject Boolean and floating-point aliases of integer positions. Word access is explicitly zero-based and rejects negative/non-integer/out-of-range indices.
- Frame projection checks the total expanded token count, not only the number of word positions, and stores each word slice once.
- The boundary audit decodes each input once, caches each directed edge result, rejects malformed/out-of-bounds eligibility edges and enforces separate input byte, token and projected-token budgets. A denied reverse edge is still independently denied; duplicate forward edges reuse the immutable result. No partial rows on budget rejection.
- Unknown accent-basis strings and invalid lexical svara values are rejected instead of quietly treated as missing information.
- Order verification streams groups without materializing arbitrarily long observed groups. Witness verification stops at the first mismatch.

### Reproducible executed test results

| Suite | Result |
|---|---:|
| Python regression | 115 run; 105 passed; 10 skipped; 0 failures |
| VRC stress (seed 20261231) | 12,160 checks; 0 failures |
| Independent Python/C++ codec differential | 12,993 checks; 0 mismatches; all statuses 0–22 |
| Valid byte-exact codec round trips (within differential checks) | 1,668 |
| Diagnostic JSON-lines in stress run | 26,945 events |

The 10 skips require externally pinned Pāṇini, DCS, Heritage XML,
Sanskrit-engine or Khagola binary dependencies; the archived historical results
are not represented as a fresh external run. The in-repository Khagola
256-byte-domain bridge identity test is part of the passing regression.

| VRC stress category | Checks |
|---|---:|
| Independent schedule oracle (11 methods, including 2/3/4-track Ratha) | 1,415 |
| Order mutation and controls | 992 |
| All 53 × 53 phonetic boundary combinations under profile 4 | 2,809 |
| School isolation | 312 |
| Accent-class/basis combinations | 48 |
| Generated syllable-weight/count oracle | 1,000 |
| Exact codec error propagation through VRC | 4,998 |
| Structurally valid mutations (not claimed detectable) | 474 |
| Input byte identity checks | 4 |
| Typed witness-event deletions | 108 |

The 24 positive merger pairs are synthetic tests of scoped rules, not 24
attested Vedic passages. The mutation audit does not assert all bit-flips
are detectable: valid mutated frames remain structurally valid, especially
because the RC2 CRC-32C protects the header rather than the entire payload.
No new scholarly or acoustic conformance claim follows from structural tests.

Run from the repository root:

```sh
python -m unittest discover -s tests
python -m tests.vrc_stress --log /tmp/vrc-errors.jsonl
python -m compiled.check
python -m tests.vrc_corpus
```

[Stress report](vrc-stress-results.json) · [Stress harness](../tests/vrc_stress.py)
· [Diagnostic regression tests](../tests/test_vrc_diagnostics.py)
· [Logger implementation](../vrc_engine/diagnostics.py).

### Published Upaniṣad corpus audit

A separate read-only audit of all 108 static reader work shards re-ingested
the original Sanskrit `sa` fields with profile 128 and unresolved notation,
without inventing branch identity, pāda divisions or vowel accents.

| Result | Records |
|---|---:|
| Sanskrit source byte recovery | 8,328 / 8,328 |
| Strict accent inventory passed without opaque positions | 286 |
| Correctly blocked by opaque/ambiguous positions, status 19 | 8,042 |
| Formal single-pāda-shaped scans (within the 286) | 18 |
| Scan not applicable (verse delimiter or no vowel, within the 286) | 268 |
| Unexpected failures | 0 |

The high blocked-record count is a deliberate strictness outcome, not loss
of source text, nor proof that these passages cannot be read via the
existing reader/positional audit. No source text or earlier evidence ledger
has been altered. A structural scan does not establish actual metre or
recitation tradition. [Per-work report](vrc-corpus-results.json) ·
[Corpus audit harness](../tests/vrc_corpus.py).

The same harness also tests the 21 source-backed Vedic excerpts separately:
21/21 source-byte recovery, 14 admissible self-comparisons (88 explicit
matching accent positions and 111 unresolved positions), and seven expected
status-19 blocks. Self-comparison checks determinism and marker retention;
it is not independent pitch attestation.

## 8. External regression, full-frame integrity and source collation

This update supersedes the execution counts and X.7/X.12 pending status in §7
and the earlier coverage table, but does not rewrite the historical results.

### External dependencies: zero skipped

All **122/122** test methods passed; **zero skips, failures or errors**.
All ten formerly skipped external methods ran. Pāṇini was checked out at
aba3c2da1f81c2dd813bb7a90798413067a68b8c with no tracked changes.
DCS source witness tests checked the recorded file hashes and token ranges.
Heritage SL_morph.xml.gz matches the pinned SHA-256
b47f05f5f91552284e71caf7d808415b9b1776087aeb778cddf001bf10f07955.
The original Khagola 9f2374e0941c2aef6fdf3e1dc76dc5d9fc8aae17
compiler and kernel sources were retrieved and checked against their Git blob
IDs, then built using Node, C11 and strict floating-point options. The
grid verifier passed; **648/648** actual direct-versus-bridge calls returned
identical bytes. No upstream code is redistributed here.

[Full regression report](vrc-full-regression-results.json) includes the ten
method names, source blob IDs, library digest and differential results.
[Dependency-required runner](../tests/run_full_regression.py) requires
VARNA_PANINI_PATH, VARNA_DCS_PATH, VARNA_HERITAGE_XML, VARNA_KHAGOLA_LIB;
it rejects missing dependencies, pin mismatches and any skipped method.
The caller must supply a Khagola library constructed from the named pin
(the runner reports its digest, but cannot prove its provenance itself).

### Complete-frame receipt (additive, outside RC2)

[Integrity API](../vrc_engine/integrity.py) implements a detached receipt
containing byte length and SHA-256 of the *whole canonical frame*, optionally
HMAC-SHA-256 authenticating the versioned domain, length, digest and
caller-supplied context. A tagged receipt must have its key; a key supplied to
verification requires a tagged receipt, preventing a downgrade. Verify
before parsing or feeding the returned identical immutable bytes to another
engine. A valid receipt does not resolve accents, verify scholarship, prove
freshness, or make opaque records uniquely readable. No new wire status:
IntegrityError is distinct from the existing codec errors 0–22. The
unmodified reference and compiled codecs still only validate the RC2 wire;
receipt validation is opt-in at the Python integration boundary.

With SHA-256 alone, the expected receipt must be trusted independently.
With HMAC use independent cryptographically random secret key material
(at least 32 bytes); do not store the key with untrusted frames or publish it.
Supply a unique expected record/version context and track freshness externally
if replay matters. HMAC authenticates bytes, not a recitation or manuscript.
No raw text, digest, tag or key appears in diagnostic events. The 16 MB
per-frame bound and 4 KiB context bound are provisional application limits,
not wire restrictions.

```python
from vrc_engine import seal_frame, verify_frame, accent_inventory
receipt = seal_frame(raw)  # create only at a trusted producer
verified = verify_frame(raw, receipt)  # expected receipt must be trusted
accent_inventory(verified)
```

### Scholarly advances, not blanket school activation

| Source | Verified result and scope |
|---|---|
| Taittirīya Prātiśākhya X.7, Whitney 1871, printed p.227 / supplied PDF p.196, Tribhāṣyaratna | ओकारौकारपर औकारम्। The final au is clear in the facsimile and commentary; the digital Sanskrit o reading is a transcription error. Conditional a/ā + o/au → au (native ID 38), with the existing explicit boundary eligibility gate. |
| Commentary example at the same locator | brahma + odanam → brahmaudanam matches the cited example. Whitney notes it is not found in the Taittirīya text; fixture is a commentary example, not a Saṃhitā attestation. |
| TP X.12, Whitney printed p.231 / supplied PDF p.198, Tribhāṣyaratna | स्वरितानुदात्तसन्निपाते स्वरितम्। Commentary restricts svarita to nitya. With explicit lexical independent svarita (encoded class/subtype 7) and anudātta, either input order produces a conditional svarita overlay retaining independent subtype 1. Unknown, generic/dependent svarita, surface bars and blocked recitation states do not acquire an accent. |
| Vājasaneyi Prātiśākhya IV.101, Madras pp.214–215 / supplied PDF pp.218–219 | Both commentaries collated; see [Gate 1 register](VARNA_v0.2_Gate1_Evidence_Register.md). Dvirvacana antecedent verified, but not generalized yama permission across a pada. Rule 06 remains unallocated. |

The supplied Whitney scan SHA-256 is
e74cc1d3953e6440bc38f4721e8d436a1ecf662df23718e479ed477b883bc003.
The [digital TP](https://sanskritweb.net/yajurveda/tp-comb.pdf) is retained as a
cross-check, not as the authority for the disputed X.7 glyph. No X.8–9,
X.11, residual accent exceptions, Kāṇva nāsikya, school pitch scales,
or slot-63 allocations are inferred. All other branch isolation remains
strict. These are conditional textual projections, not oral certification.

### Latest results

| Check | Result |
|---|---:|
| Full Python regression, all dependencies | 122/122; zero skips |
| VRC stress (seed 20261231) | 18,162; zero failures |
| Profile-4 segment matrix | 2,809: 28 accepted, 2,781 blocked |
| Other school isolation checks | 364 |
| Detached receipt mutation rejections | 5,472/5,472 |
| RC2-valid altered frames detected by receipt (subset) | 474/474 |
| Diagnostic JSON-lines | 43,493 |
| Python/C++ differential checks | 12,993; zero mismatches |
| Actual pinned Khagola comparisons | 648/648 byte identical |

The full integrity stress harness can be rerun via
`python -m tests.vrc_stress --log /tmp/vrc-errors.jsonl`.
[Current stress report](vrc-stress-results.json) and
[receipt tests](../tests/test_vrc_integrity.py) are reproducible synthetic
coverage, not Vedic textual attestations. The former 12,160-check report is
preserved at commit bcf1fa5. No source or archived corpus frame changed; all 64
IDs, nine masks, core registry, compiled codecs and Khagola bytes are unchanged.

## Śrutisvara (श्रुतिस्वर) — phonetic realization

The new source-scoped realization layer and recording-audit interface are documented in [Śrutisvara](VARNA_v0.2_Srutisvara.md). Existing schedules and codecs remain unchanged.
