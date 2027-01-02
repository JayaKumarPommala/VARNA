# Śrutisvara — श्रुतिस्वर

**Source-scoped Sanskrit phonetic realization and acoustic validation, within
the existing VRC Engine.** Śruti (श्रुति) is that which is heard; svara (स्वर)
is voice/accent. The name is a project label, not a claim of historical usage
or trademark clearance.

The new layer is a read-only projection over RC2. It uses `vrc_engine.realize`
or `realize_bundle`, returns immutable segment and surface-event records with
source positions, and never allocates an extra native ID. Existing pāṭha
schedulers, chandas, accent inventory, sandhi joins and integrity receipts
remain separate and unchanged. It is not a waveform synthesizer and is not
a complete or certified repertoire of Vedic phonetic rules.

## Primary Sanskrit authority

Taittirīya Upaniṣad, Śīkṣāvallī 1.2:

> ॐ शीक्षां व्याख्यास्यामः । वर्णः स्वरः । मात्रा बलम् । साम सन्तानः । इत्युक्तः शीक्षाध्यायः ॥

[Original text](https://upanishads.org.in/u/taittiriya/p/1.2);
[Śaṅkara's commentary and text](https://akshara.ru/upanishads/taittiriyopanishat/1/2).
Śaṅkara explains the six categories as phonetic sounds, accents, quantities,
articulatory effort, evenness of pronunciation and connected utterance. Sāma
does not itself specify a fixed number of milliseconds.

Primary rule references below use the Sanskrit sūtras in
[Whitney's Taittirīya Prātiśākhya (1871)](https://sanskritweb.net/yajurveda/tp-comb.pdf)
(abbreviated TP). The [VedaVMS manual, v1.0, 28 February 2026](https://vedavms.in/docs/articles/01ABasics%20of%20Veda%20Recital.pdf)
is a modern teaching witness, not a universal primary law. OCR variants and
teacher alternatives cannot be activated merely on the basis of a numerical
ID. Where an exact acoustic quantity is not established the event remains
unresolved.

| Pillar | Implementation | Evidence / scope |
|---|---|---|
| वर्ण | 53 native phonetic IDs (0–52) classified by articulatory place and manner. Structural IDs remain structural. | TP II.12–48; modern phonetic descriptors are engineering labels, not measurements from the text. |
| स्वर | Lexical, derived dependent svarita, pracaya, explicit surface and unknown labels; adapter notation provenance checked; no fixed Hz or semitone scale. | TP I.38–47, XIV.29–31, XXI.10–11. Lexical-to-surface derivation scoped to explicitly connected saṃhitā. Kampa and unresolved contour remain blocked. |
| मात्रा | Exact rational short/long/pluta and consonantal quantities, explicit pause classification; separate metrical scanner. | TP I.31–37, XXII.13. Acoustic realization needs a calibrated clock. |
| बल | Place, manner, nasal resonance, voiced/unvoiced and aspirated/unaspirated distinctions plus optional reviewed acoustic comparisons. | TP II.4–11, 32–48. No fabricated VOT, formants or breath-pressure values. |
| साम | User-supplied tempo, optional aligned vowel-unit estimation and leave-one-out relative timing diagnostics. | TU 1.2 and bhāṣya. Equal clock units are not equal syllable durations. |
| सन्तान | Explicit connected boundaries, immutable conditional allophone sidecars, pañca-varga nasal relations, existing VRC join API. | TP V, IX, X, XXI; caller must first establish sandhi/recitation context. No unverified word reorder sandhi. |

## Executable and gated rules

- **Mātrā (TP 1.34–37):** अनुस्वारश्च । द्विस्तावान्दीर्घः ।
  त्रिः प्लुतः । ह्रस्वार्धकालं व्यञ्जनम् । The model represents the nominal
  quantities 1, 2, 3, ½ as exact rational numbers. Anusvāra quantity is one
  except where a realized nasal candidate demands separate calibration.
  Pluta is taken from an explicit RC2 length, never inferred from punctuation.
- **Svara (TP 1.38–40):** उच्चैरुदात्तः । नीचैरनुदात्तः ।
  समाहारः स्वरितः । TP 14.29–31 conditions dependent svarita and TP 21.10–11
  conditions pracaya. Explicit unknown or conflicting notation cannot supply
  lexical accents. A terminal accent lookahead is only complete when confirmed;
  guru-dependent contours and absolute pitch remain unassigned.
- **Bala:** TP 2.8–11 distinguishes voiced, voiceless and sonant aspirate
  emissions. The five rows each have four oral-stop positions and a nasal.
  Numerical closure times, aspiration intervals, voicing strength and
  phoneme-specific resonances require aligned acoustic evidence.
- **Svarabhakti (TP 21.15–16):** रेफोष्मसंयोगे रेफस्वरभक्तिः ।
  न क्रमे प्रथमपरे प्रथमपरे । Model an r + ūṣman transition; suppress it in
  Krama when a first mute follows the spirant. If lookahead is missing the
  exception stays unresolved. A vocalic fragment is not a new full vowel ID;
  no universal fractional duration or time-stealing rule is asserted.
  VedaVMS §5.2 l + ś/h candidate is opt-in and remains unresolved as to
  lexical exceptions and timing.
- **Nasal (TP 5.27–30):** final m before a following stop at explicitly
  connected boundaries becomes a homorganic nasal. TP 5.28–30 describes
  semivowel assimilation, excludes r and records teacher alternatives
  for y/v. `nasal_glides` must declare the chosen teacher alternative or
  leave it unresolved. Written anusvāra is distinct from m. VedaVMS §§2.3,
  4.1, 4.4 offers opt-in anusvāra, gm/gg candidates; duration, accent,
  exceptions and exact nasal sound remain unresolved. gm/gg are sidecar
  labels, not English sounds or literal new tokens. No universal short/long
  vowel gm/g rule.
- **Visarga (TP 9.1–6):** अघोषपरस्तस्य सस्थानेमूष्माणम् ।
  न क्षपरः । Conditional homorganic spirant candidate before unvoiced
  sounds, excluding kṣ; 9.4–6 names authorities differing in scope.
  `visarga_clear` requires independently established eligibility including
  exclusion of lexical and teacher exceptions. Native 49/50 are used only
  as sidecar values; explicit native visarga is not modified. TP 2.46–48
  describes place including preceding-vowel relation; VedaVMS §§5.3–5.5
  gives contextual terminal lengthening. Terminal coloration is a candidate,
  not an invented extra vowel sound. No universal terminal pluta.
- **Virāma (TP 22.13):** four named pause quantities **3, 2, 1, ½ mātrā**
  respectively for ṛgvirāma, padavirāma, external hiatus and same-word
  hiatus. Pause maps name categories explicitly; signs and word boundaries
  do not automatically imply all four types. A pause cannot contradict an
  explicitly connected word edge or be labelled hiatus without vowel nuclei.
- Other school-specific rules and exceptions (including full dvirvacana,
  nasal variants, kampa, school-specific pitch realization, rarer pāṭha
  endings and VedaVMS teacher variants) are not globally authorized by these
  citations. Existing restricted VRC projections are retained.

## API and source evidence

```python
from reference.adapters import ingest
from vrc_engine import realize_bundle, compare_aligned, Observation

# TS 1.3.14.1, cited example agnir.hotā, VedaVMS §5.2.
# No guessed lexical accents for the unaccented excerpt.
b = ingest("अग्निर्होता", "devanagari", profile=4)
plan = realize_bundle(b, profile="taittiriya")
# A conditional r-svarabhakti sidecar; mātrā and accent remain unresolved.
print(plan.events, plan.unresolved)

# Classical (Bhāgavata 12.4.38) — no blanket Taittirīya rules.
b = ingest("नित्यो नैमित्तिकश्चैव तथा प्राकृतिको लयः", "devanagari")
edges = [i for i, t in enumerate(b.document().tokens) if t == 54]
plan = realize_bundle(b, profile="classical", connected_words=edges)
assert not plan.certified
```

[Bhāgavata Purāṇa 12.4.38, original Sanskrit](https://www.wisdomlib.org/hinduism/book/bhagavata-purana-sanskrit/d/doc1253785.html):
the full śloka is tested as two half-verses of 16 nuclei each. No unsupported
Vedic pitch marks are inserted. `classical` is a caller-asserted realization
policy over a no-school compute or archive frame, not a new śākhā ID.

`Realization.segments` preserves original positions, native IDs and nominal
quantities. `SurfaceEvent` describes conditional realizations, not canonical
rewrites. `Realization.unresolved` blocks an unqualified duration/recitation
claim. `nominal_matra` is a symbolic sum only; it is not an acoustic timeline.
No code sets `certified=True`. Callers must use `realize_bundle` for adapter
notation checking and `realize` only with an independently established basis.

## Recording and alignment validation

The optional offline tool `python -m vrc_engine.acoustic_reference --inputs
FILE1 FILE2 ... --output PRIVATE_DIR` uses FFmpeg, NumPy and SciPy; these are
not mandatory runtime dependencies for the deterministic engine. Run it only
on authorized audio. It preserves source digests, estimates F0 from raw and
low-pass paths (related algorithms, not independent ground truth), and
tracks spectral/LPC resonance candidates, MFCCs, RMS, voiced runs and
low-energy intervals. The resulting records are **UNALIGNED** until reviewed
Sanskrit transcripts, śākhā and time-mapped phonetic/lexical accent labels are
available. No acoustic model or recording is distributed in this repository. Run
`python -m vrc_engine.reference_validation PRIVATE_DIR --inputs FILE1 FILE2 ...`
to verify recording digests, frame timing, pitch-consensus math, summary values
and candidate intervals without assigning linguistic labels.

`compare_aligned` requires source and recording digest, explicit annotation
witness, ordered nonoverlapping native-ID observations and time bounds;
validates reviewed place/voicing/aspiration/nasal features where supplied,
reports label-conditioned F0, median short/long vowel unit timing,
leave-one-out relative timing error, and explicitly categorized pause
measurements. The caller's annotations are not themselves certified.
Unobserved or unaligned features never count as matches. Two pitch paths
agreeing does not prove the correct fundamental, or assign Vedic accents.

Six authorized reference recordings were reprocessed locally. The generated
profile JSON, frame-level and segment-level CSVs matched the earlier private
extraction byte-for-byte. The measurements are **acoustic reproducibility**,
not verified pronunciation accuracy. No private recordings, filenames, voice
profiles, or per-speaker data are committed to Git.

## Test boundaries

See [Śrutisvara tests](../tests/test_srutisvara.py), [realization code](../vrc_engine/srutisvara.py)
and [alignment code](../vrc_engine/calibration.py). Synthetic pair coverage,
rule oracles and source excerpts test structural consistency, not an actual
reciter. Full external release regression requires pinned independently
available Pāṇini, DCS, Heritage and Khagola resources.

Frozen: all 64 IDs, Pāṇinian masks, codec and archive bytes, registry, Khagola
integration and prior scholarly witness corpus. No modification of the
existing engine interfaces. The new symbolic phonetic layer does not claim
to render synthesized voice.

### Executed regression

| Check | Result |
|---|---:|
| Hosted public test suite, local execution | 145/145 passed; 10 named external tests excluded |
| New Śrutisvara test methods | 10/10 passed, including 5,618 native-pair/profile projections |
| Existing VRC stress harness | 18,162 checks, zero failures |
| Independent C++ differential codec | 12,993 checks, zero mismatches |
| Frozen-file SHA-256 regression | 117/117 |
| Corpus receipt verification / mutation rejection / packed equality | 8,328 each |
| Corpus projection guard | 108 works, 8,328 exact source recoveries |
| Private recording re-extraction | 6/6 digests, byte-identical prior profiles and CSVs; no phoneme/svara alignment |

The full dependency-required release suite and scholarly oral-recitation
gate have not been rerun or certified. The public suite deliberately excludes
10 tests requiring the independent upstream datasets and Khagola library.
