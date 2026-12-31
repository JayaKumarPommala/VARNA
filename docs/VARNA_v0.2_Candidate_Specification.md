# VARṆA v0.2 — Candidate specification and Yama/Nāsikya audit

> **RC2 update:** This document records the earlier candidate/RC1 state. See the [RC2 report](VARNA_v0.2_RC2_Closure.md) for additive registry, corpus and current validation results. The 6-bit core is unchanged.

**Status:** updated research candidate with an executable RC1 numeric codec; not a frozen standard; a provisional 25-format adapter subset is now executable. Intended Apache-2.0 release; license not yet confirmed. Native IDs 0–63 unchanged from v0.2; v0.1 remains wire-incompatible. ASCII, Unicode and SLP1 are optional adapters, never core dependencies. Khagola's astronomical wire and rules are unchanged.

## 1. Architecture and unchanged inventory

| IDs | Meaning |
|---|---|
| 0–24 | ka kha ga gha ṅa; ca cha ja jha ña; ṭa ṭha ḍa ḍha ṇa; ta tha da dha na; pa pha ba bha ma |
| 25–38 | a ā i ī u ū ṛ ṝ ḷ ḹ e ai o au (34 structural symmetry, not an assertion of attestation) |
| 39–46 | ya ra la va śa ṣa sa ha |
| 47–52 | anusvāra, visarga, jihvāmūlīya, upadhmānīya, retroflex lateral, aspirated retroflex lateral |
| 53–57 | standalone EOS; grammatical pada boundary; avagraha; verse/sūtra boundary; opaque source reference |
| 58–62 | reserved; reject |
| 63 | extended segment escape, with required feature reference |

Separate (a) canonical segment stream, (b) grammatical interpretation, (c) explicitly asserted surface recitation events, (d) source script/edition and raw archive bytes. A recitation rule is not a silent normalization rule. No claim of recovering absent source details. Archive reconstructs original bytes, while semantic rendering is a distinct operation. No forced global conversion between traditions.

### Grammatical order retained

Māheśvara positions by sūtra: 25,27,29 (ṇ); 31,33 (k); 35,37 (ṅ); 36,38 (c); 46,39,42,40 (ṭ); 41 (ṇ); 9,24,4,14,19 (m); 8,23 (ñ); 3,13,18 (ṣ); 7,22,2,12,17 (ś); 1,21,6,11,16,5,10,15 (v); 0,20 (y); 43,44,45 (r); 46 (l). The 43 positional entries, 14 marker occurrences and 42 distinct raw sounds are distinct tables, including both ha and both marker ṇ occurrences.

| Raw upadeśa class | Mask (hex) | Count |
|---|---|---:|
| ac | 0000007AAA000000 | 9 |
| hal | 00007F8001FFFFFF | 33 |
| al | 00007FFAABFFFFFF | 42 |
| haś | 0000478001CE739C | 20 |
| khar | 0000380000318C63 | 13 |
| śal | 0000780000000000 | 4 |
| yaṇ | 0000078000000000 | 4 |
| jaś | 0000000000421084 | 5 |
| jhaṣ | 0000000000842108 | 5 |

Contextual savarṇa expansion (Aṣṭādhyāyī 1.1.69) is separate. Traditional derived bāhya-prayatna classes are 5, 8, 14, 6, without new per-token bits. Pluta folds to the hrasva pair ID in every mode; original spelling retained separately. Anusvāra and anunāsika never merge; parasavarṇa is a grammar operation.

## 2. Original Sanskrit evidence register

Direct digital reading is not a printed-critical-edition collation. Sanskrit snippets are locator keys; edition spelling and commentary provenance matter. No assertion of exhaustive coverage. References below are reproducible URLs and edition locators.

### Vājasaneyi Prātiśākhya — Kātyāyana, Uvaṭa, Anantabhaṭṭa
Source: https://vishvasa.github.io/sanskrit/shixA/granthAH/yajur-vedaH/shuklaH/vAjasaneyiprAtishAkyam/
- IV.163: **अन्तः पदेऽपञ्चमः पञ्चमेषु विच्छेदम्**. Within a word, a non-fifth stop before a fifth has the viccheda realization. Uvaṭa and Anantabhaṭṭa explain it as the yama of the second member of a doubled stop, with rukma and yajña examples. Anantabhaṭṭa explicitly excludes the example tmanyā where doubling does not occur. IV.164 treats yama after a spirant before a fifth-column stop as a fault, and Anantabhaṭṭa gives praśna. Not a blanket nasality rule.
- VIII.23: **हूँ इति नासिक्यः**. Uvaṭa identifies it as known in the Ṛg tradition.
- VIII.24: **कुँ खुँ गुँ घुँ इति यमाः**. Uvaṭa says these are twenty varṇas (विंशतिसंख्याका), referring to the fourth chapter. Four ordinal families and five places account for twenty combinations. This is a representational reconciliation, not independent acoustic measurement.
- VIII.35: **न सन्ति माध्यन्दिनानाम्**: explicitly excludes nāsikya, the retroflex laterals and certain other sounds from the Mādhyandina inventory. Anantabhaṭṭa explains that this restriction does not apply to Kāṇva and others; this is not positive proof of identical usage in all those schools. Modern recordings not evaluated.
- Consequence: profile-specific trigger/doubling constraints and negative inventory assertions are essential; distinguish normative absence from unattested.

### Ṛkprātiśākhya — Śaunaka
Source: https://vishvasa.github.io/sanskrit/shixA/granthAH/Rg-vedaH/prAtishAkhyam/
- I.10: **नासिक्यान् नासिक्ययमानुस्वारान्** groups nasal sounds, while distinguishing named members. I.11–12 describe intervocalic ḍ/ḍh lateralization (examples इळा, साळ्हा).
- VI.8: oral stops before nasal stops take their corresponding yamas. VI.9–10 qualify the relationship to the original sound, audible realization and variants. Digital text has transcription irregularities; do not equate the grammatical substitution terminology with measured acoustic replacement. Its context is consonant doubling and cluster rules.
- Uvaṭa's narrow nose-only definition is quoted in the secondary Abhyankar grammar dictionary (https://sa.wikisource.org/wiki/संस्कृतव्याकरणकोशः); printed commentary not independently collated here. Neither that secondary citation nor Vāj VIII.23 establishes a universal Ṛg post-h trigger.
- Consequence: model a realization targeting an existing or derived stop position; preserve source authority. Do not freeze a universal Ṛg insertion policy.

### Taittirīya Prātiśākhya
Source: https://sanskritweb.net/yajurveda/tp-comb.pdf (Whitney edition, p.54 in combined digital witness).
- XXI.12: **स्पर्शादनुत्तमादुत्तमपरादानुत्व्यां नासिक्याः** (digital spelling as displayed).
- XXI.13: **तान्यमानेकै**: some authorities call these yamas.
- XXI.14: **हकारानणमपरान्नासिक्यम्**: distinct post-h nāsikya before n, ṇ, m. Do not widen to all five nasals or semivowels.
- XXI.15–16 concern svarabhakti and krama; not evidence for a generalized yama mapping.
- Consequence: represent inserted transition carrying source-stop class, plus distinct post-h nasal event. Tribhāṣyaratna commentary still requires direct collation.

### Śaunakīyā Caturādhyāyikā — Atharvaveda
Source: https://vishvasa.github.io/sanskrit/shixA/granthAH/atharva-vedaH/shaunakIya-chaturadhyAyikA/
- I.4.8 = Whitney I.99: **समानपदेऽनुत्तमात्स्पर्शादुत्तमे यमैर्यथासंख्यम्**: corresponding yama after oral stop before nasal within the same word.
- I.4.9: separately describes post-h nāsikya. I.4.10–11 discuss svarabhakti.
- The edited text/commentary and editorial notes discuss four ordinal classes vs twenty, and the absence of explicit yama notation in manuscripts; manuscript notation is not a measure of recitation presence. Do not universalize the inferred acoustic account.
- Consequence: insert when this profile applies and the same-word condition is confirmed; no silent cross-pada insertion.

### Śikṣā witnesses (direct selected passages)

| Text | Locator | Evidence and encoding implication |
|---|---|---|
| Pāṇinīya | 3–5, 9–11, 16, 26–28 | Four yamas; separate phonetic dimensions; v.16 h articulation in clusters, not a universal separate nāsikya unit. Raṅga 2 mātrās as ordered 1, 1/2, 1/2 regional components; v.27 uses nāsikya in that context. |
| Śaunaka | 5–8 | Four nasalized yamas; broad nāsikya term includes fifth stops and anusvāra; duḥspṛṣṭa of intervocalic ḍ/ḍh. |
| Śaiśirīya | opening inventory; subsequent yama/raṅga discussion | Four classes; nāsikya used also for raṅga; preserve semantic scope rather than mapping every mention to one token. |
| Yājñavalkya | 202–204 | Yama and nāsikya distinct cluster classes; a particular semivowel/yama discussion calls yama aśarīra; not a general independent phoneme assertion. Examples for nāsikya include brahma and gṛhṇāmi. |
| Cārāyaṇīya | 32–37 | Stop/nasal clusters, same-word example, four per group; v.34 additionally describes sibilant-related cases, requiring a distinct registry rule rather than blanket exclusion or unconditional generalization. |
| Gautamīya (Sāmaveda) | I.2; II.1–2 | Four classes, prior oral stop followed immediately by nasal; actual chant examples agni, yajña, and unmarked/no-yama clusters. II.1 describes doubled-stop-plus-yama sequences, requiring general surface-event mapping. |

Original locator phrases: Śaunaka 7, **चत्वारश्च यमाः प्रोक्ता अव्यक्तास्सानुनासिकाः**; Śaiśirīya opening, **नासिक्यं रङ्गमुच्यते**; Yājñavalkya 204, **ज्वालापिण्डान्सनासिक्यान्**; Cārāyaṇīya 35, **वर्गवर्गचतुर्भिः स्युःपरस्मिन्पञ्चमे यमाः**; Gautamīya I.2, **अथानन्त्याश्चत्वारस्ते सयमाः**; Pāṇinīya 28, **हृदये चैकमात्रस्तु अर्धमात्रस्तु मूर्धनि / नासिकायां त्वथार्धं च रङ्गस्यैव द्विमात्रता**.

Sources:
- https://vedicreserve.miu.edu/shiksha/paniniya_shiksha.html
- https://vishvasa.github.io/sanskrit/shixA/granthAH/Rg-vedaH/shaunaka_shiksha/
- https://vishvasa.github.io/sanskrit/shixA/granthAH/Rg-vedaH/shaishiriya_shiksha/
- https://vedicreserve.miu.edu/shiksha/yagyavalkya_shiksha.html
- https://vedicreserve.miu.edu/shiksha/carayaniya_shiksha.html
- https://vedicreserve.miu.edu/shiksha/gautami_shiksha.html

### Coverage and remaining checks
Ṛk, Vājasaneyi, Taittirīya and Śaunakīyā relevant primary passages inspected; all five Vedic groups represented only if the Sāmavedic Gautamīya Śikṣā is counted. Ṛktantra and Puṣpasūtra remain unverified directly at the relevant phonetic passage level, not proven silent. Printed Uvaṭa (Ṛk) and Tribhāṣyaratna (Taittirīya) remain open. Vāj commentaries directly inspected digitally. CA edition commentary/notes inspected selectively, not manuscript collation.

The MIU catalogue lists 36 Śikṣā entries including variants; six named texts above have selected directly checked passages, not full-text negative searches. Remaining catalogue entries/schools are not certified absent or complete. Corpus catalogues: https://vedicreserve.miu.edu/shiksha/shiksha.html and https://vedicheritage.gov.in/vedangas/shiksha/. Remaining catalogue witnesses include Śāmāna, Svaravyañjana, Vāsiṣṭha, Lakṣmīkānta, Kauhalīya, Śambhu, Pārāśarīya, Varṇaratnapradīpikā, Kātyāyana, Laghu-Mādhyandinīya, Keśavī, Amoghanandinī, Kauśikī, Māṇḍavya, Māṇḍukī, Nāradīyā, Lomaśīya, Ātreya, Pāri, Vyāsa, Bhāradvāja, Kauṇḍinya variants, Āraṇya, Laugākṣi, Āpiśali, Kālanirṇaya, Siddhānta, Vararuci, Śyāmāyanīya. This is a queue, not an inventory of all extant manuscripts. Other Śikṣā collections may expand it. Duḥspṛṣṭa is not assigned a new independent extension; the contextual descriptions above do not settle every school.

## 3. Provisional exact phonetic data model

Encode what the authority asserts, including relation and anchor; do not invent a global IPA transcription, duration, pitch or universal voicing for a nasal release.

For ordinary oral stop Yama, use native source-stop ID s in 0–24 excluding s mod 5 = 4. Derived class c = 1 + s mod 5; place v = floor(s/5). Twenty possibilities, four ordinal classes:

| Varga | Class 1 | Class 2 | Class 3 | Class 4 |
|---|---:|---:|---:|---:|
| ka | 0 | 1 | 2 | 3 |
| ca | 5 | 6 | 7 | 8 |
| ṭa | 10 | 11 | 12 | 13 |
| ta | 15 | 16 | 17 | 18 |
| pa | 20 | 21 | 22 | 23 |

This parameter records the source class/position, not a universal acoustic equivalence. Nasal stop follows in the confirmed ordinary trigger; it need not share the same place. Cārāyaṇīya non-stop cases are pending audit and must not be forced into this 20-element table. Nāsikya in the narrow post-h sense is different from the general nāsikya class and raṅga. Distinct ID 47, ordinary nasal stop IDs, nasalization bit, raṅga TLV 3 all remain unchanged.

### Candidate TLV 11 — surface nasal realization (mandatory)

Type 11 is a provisional addition to the extension namespace, not a new primary ID. Type 9 stays unassigned for the existing negative test. Canonical payload in order:
1. Kind byte: 1 ordinary stop Yama, 2 narrow post-h Nāsikya. Other values reserved.
2. Relation byte: 0 annotation of keyed base position; 1 insert after keyed position before following token; 2 replace keyed surface occurrence; 3 retain base occurrence and replace a derived duplicate (surface doubling interpretation). Relation 3 is a representation of explicit textual analysis; not an acoustic assertion.
3. Origin byte: ordinary Yama oral-stop native ID; narrow Nāsikya must be 46.
4. Next nasal index delta (positive ULEB128 from the anchor i), ordinarily 1. Any intervening boundary or token requires a named profile rule and evidence. Native target must be one of 4,9,14,19,24 for ordinary Yama, and 14,19,24 for Taittirīya narrow Nāsikya.
5. Authority profile ID (ULEB128 nonzero) and rule/edition reference ID (ULEB128 nonzero) resolved through a versioned profile registry.
6. Provenance byte: 0 explicitly transcribed source mark, 1 derived from named source rule at caller request, 2 observed/annotated pronunciation. No implied duration or quality; attach separate TLV 3 if applicable and supported. Reserve future kinds for broader/non-stop uses.

One record describes one asserted surface event at a base index; multiple events require distinct relation and registry rule entries, canonical order by complete payload bytes, no duplicates. Confirm origin equals anchor base ID or a documented derivative of it under the named rule; absent justification reject 11. Validate profile, same-pada/doubling, school constraints (including Vāj VIII.35). Unknown or partial profile cannot create a derived event. Separate notation absence/ambiguity from explicit negative evidence. Preserve competing readings with TLV 5.

### Escape 63
The canonical base remains unchanged for grammar. When exporting a *materialized surface stream* as a separate view/container, reserve provisional extended-segment registry identifiers 1 = YAMA, 2 = NASIKYA (independent namespace from TLV types). Each 63 requires the bit-6 extended segment reference plus a TLV 11 recording origin and relation to the original base; the surface view also requires a verified mapping to base indices. Do not interpret a surface stream as input lexical text. Surface mapping binary format is a release gate; do not claim materialized-view interoperability yet. Canonical base + TLV 11 is the preferred model. Do not duplicate an event in both an implicit derivation and an explicit surface stream as two different sounds.

### Worked semantic cases
| Base sequence (IDs) | Evidence/profile | Surface event |
|---|---|---|
| agni = 25,2,19,27 | TP XXI.12–13 | after ga (2), Yama class 3, ka-varga; before na |
| agni | Gautamīya II.1 | preserve documented doubled ga plus Yama sequence separately from the Taittiriya analysis |
| brahma = 22,40,25,46,24,25 | TP XXI.14 | after ha (46) before ma (24), narrow nāsikya |
| same brahma | Vāj VIII.35 Mādhyandina | do not infer narrow nāsikya |
| rukma = 40,29,0,24,25 | Vāj IV.163 commentary | explicit analysis of second/doubled ka as Yama class 1; not same as unconditional insertion |
| agni, unknown profile | no mark | do not assert Yama absence or presence from text alone |

No universal mapping of historical school names to acoustic values. The exact encoding is a faithful symbolic relation, not sampled audio.

## 4. Framing and existing TLVs

52 bytes, little-endian: magic 0–3 (provisional D6 56 4E 01 retained from prior draft); version 4–5 = 00 02; mode/flags 6–7; N 8–15; base offset 16–23; feature offset 24–31; profile offset 32–39; source offset 40–47; CRC-32C 48–51 over bytes 0–47. Candidate flags require exact allocation before freeze. CRC test 123456789 -> E3069283. Pack six-bit IDs MSB first; B(N)=3 floor(N/4)+(N mod 4); pad N mod4 0,1,2,3 maps to 0,2,4,6 zero bits. Framed count authoritative; EOS 53 only standalone unframed, never in framed N. Section order contiguous, bounded, no unexplained gaps and exact parser consumption. Compute has no source payload; Archive has raw source and digest; Interchange has explicit profile. SHA-256 integrity not authenticity.

Grouped features: one record per increasing index, canonical uint64 ULEB128 delta (first index, subsequent index-prev-1); uint32 section record count. Fixed mask bits 0–6 retain svara, whole pluta, nasalization, kampa, svarabhakti, pitch, extended ID; conflicting legacy/simple and extended representations must not assert differing values. Separate unspecified, undecoded and unmarked accent; ekaśruti and pracaya are independent recitation state, not svarita subtype. Bit 15 indicates a length-delimited extension block, not a bare appended mask: candidate block length ULEB128 then complete TLVs; exact consumption. Bits 7–14 reserved until defined. Standalone record framing, profile registry, base-feature conflicts and opaque maps require final codec schema. Unknown optional even TLVs may be skipped for interpretation but their raw bytes are retained for lossless rewriting. Unknown odd type -> 21. Type zero reserved. ULEB128 max ten bytes; tenth final byte <=1. Reject overlong or truncated values.

| Type | Payload candidate |
|---|---|
| 3 mandatory rational timing | kind (1 svarabhakti, 2 raṅga); relation (0 inherent,1 inserted between i/i+1,2 leading); timbre/nasal byte; p,q ULEB128 positive <=2^32−1, coprime; authority scope 0 inherited/1 override; component count C then region byte (1 heart/uras,2 throat,3 head,4 nasal) and p_k,q_k. Exact sum equals p/q. If C=0 no component assertion. Raṅga requires nasal flag or explicit scoped ambiguity. |
| 5 mandatory ambiguity | cause 1 script,2 accent,3 cross-profile analysis,4 damage,5 grammar; span L>=1 <=N-i; policy 0 retained,1 blocking; M candidate count; length-delimited candidates, sorted by complete payload, no duplicates. Candidate contains authority ID (0 unresolved/not school-specific), token count, packed tokens, **mandatory** nested feature count even when zero, feature records. Each nested 63 needs its own reference; bounded depth/resource. Permit M=0 for any genuinely non-enumerable ambiguity with explicit no-candidates state (proposed correction); do not fabricate two choices. M=1 invalid. A candidate with alternative grammar but identical tokens requires analysis metadata to distinguish it. A base placeholder for unresolved symbols is still a separate release gate; Archive can use 57 with source map, pure Compute cannot. |
| 7 mandatory pitch contour | profile ID, K>=1, K pairs signed step and movement byte; validate step range and movement semantics against exact profile version. Distinguish lexical accents, contour, notation and tonal families. No universal semitone or pitch-frequency interpretation. |
| 11 mandatory surface nasal | Section 3; live RC2 order: kind, relation, source (bytes), following token delta, authority, registry rule (ULEB128), provenance (byte). Rules 1, 2, 4, 5 scoped; Rule 06 unallocated. |
| 13 mandatory origin | origin (0 unknown, 1 primary sparśa, 2 spirant-derived), flags (bit 0 asserted doubling antecedent, bit 1 post-spirant exclusion), ULEB128 citation byte count + UTF-8 bytes. Assertion is not independent proof or Rule 06 authorization. |
| 15 mandatory accent state | Two bytes: mark (0 unspecified, 1 absent, 2 undecoded, 3 explicitly unmarked, 4 decoded and requires nonzero fixed svara); recitation (0 unspecified, 1 ekaśruti, 2 pracaya). The lexical svara remains separate. |

For rational sums use exact arithmetic with bounded resources (22 if exceeded); only encoded-value bound violations are 17. Aṇu fractions and regional labels are profile-scoped. Nāradīyā source https://vedicreserve.miu.edu/shiksha/naradiya_shiksha.html supports separating tonal contexts; the supplied 1–8 pitch-profile names/ranges are candidate placeholders, not audited school mappings. Nāradīyā Śikṣā names three ārcika svaras; interval terminology is not scale cardinality. Profile 129 binds only its seven named textual ranks (0–6, movement 0); 127 is synthetic only; 1–8 remain unbound (status 14). Do not assign ārcika to all Ṛg recitation, or assume one Śatapatha or Kṛṣṇa Yajurveda system. Sāmavedic numerical notation and named scale order require separate verification. TLV 7 provided 0-based Kauthuma vector is structural only until the registry explicitly defines those steps and movement meanings.

## 5. Validation precedence and vectors

Use the prior audit status registry 0–22; stages consolidated: (1) header length/signature/version; (2) CRC; (3) mode/flags; (4) header arithmetic/resources; (5) bounds/offsets; (6) pad/EOS; (7) reserved primary; (8) bounded feature framing/indices; (9) required metadata/mandatory extensions/attachments; (10) reserved/canonical fields; (11) profiles/archive integrity; (12) requested unique analysis and target representability. Within each stage use stable field order, then byte offset. Nested integer overflow/truncation is checked at point of safe parse, not magically before framing; resource caps at point of allocation. RC1 executes all 22 statuses and nine multi-fault cases; see the [reference codec supplement](VARNA_v0.2_Reference_Codec.md) for precise safe-read exceptions and allocation decisions.

Statuses: 0 OK; 1 BAD_SIGNATURE; 2 UNSUPPORTED_VERSION; 3 HEADER_CHECKSUM; 4 INVALID_MODE; 5 SECTION_BOUNDS; 6 NONZERO_PADDING; 7 TERMINATOR_RULE; 8 RESERVED_SEGMENT; 9 FEATURE_ORDER; 10 RESERVED_FEATURE; 11 ILLEGAL_ATTACHMENT; 12 NONCANONICAL_PLUTA; 13 ARCHIVE_MISMATCH; 14 MISSING_PROFILE; 15 LOSSY_TARGET; 16 TRUNCATED; 17 OVERFLOW; 18 MISSING_REQUIRED_FEATURE; 19 AMBIGUOUS_ANALYSIS; 20 NONCANONICAL_RECORD; 21 UNSUPPORTED_EXTENSION; 22 RESOURCE_LIMIT (ERR_ prefix for nonzero status).

| Vector | Hex | Expected unit-level result |
|---|---|---|
| kama (4 IDs) | 01 96 19 | 0 |
| kam (3 IDs) | 01 96 00 | N prevents phantom ka |
| synthetic sáṁyāḥ | B5 9B E7 6B 00 | four pad bits, no phantom whole token |
| type 3 raṅga | 03 10 02 00 20 02 01 00 03 01 01 01 03 01 02 04 01 02 | 0; 2/1 exact |
| type 3 unreduced 2/4 | 03 07 01 01 04 02 04 00 00 | 20 |
| type 3 component mismatch | 03 10 02 00 20 02 01 00 03 01 01 01 03 01 04 04 01 04 | 20 |
| type 3 missing nasal assertion | 03 07 02 00 00 02 01 00 00 | 18 absent scoped ambiguity |
| original type 5 | 05 0F 03 01 01 02 04 04 01 00 00 05 0B 02 03 F0 00 | **18, not 19**: candidate 2 contains 63 without extension metadata |
| corrected synthetic type 5, two stop readings | 05 0E 01 01 01 02 04 00 01 00 00 04 00 01 08 00 | structurally valid; 19 if evaluated as blocking in otherwise valid unique-analysis request |
| original type 7 | 07 08 04 03 02 00 01 01 00 02 | framing valid; 0 only if fully validated registry permits these points |
| TLV11 Yama, synthetic profile/rule IDs 1/1 | 0B 07 01 01 02 01 01 01 01 | valid framing for ga before na, not a production profile ID |
| TLV11 narrow Nāsikya synthetic profile/rule 1/2 | 0B 07 02 01 2E 01 01 02 01 | valid framing for ha before ma |
| unknown mandatory 9 | 09 00 | 21 |
| unknown optional 8 | 08 00 | skip semantic interpretation, retain bytes |

The supplied type 5 example also incorrectly suggests a Taittirīya/Śaunaka difference merely from these two insertion rules; neither hypothetical vector is textual evidence. The corrected ambiguity vector is a TLV unit test, not a complete valid ambiguous-source container. The RC1 suite executes 22 full-container error fixtures and 100 Yama origin/nasal combinations; the supplement records exact fixture results. The materialized slot-63 vector with only bit 6 still fails 18 until surface mapping is defined. Do not mix source/target representability errors with invalid data or claim unsupported version 0.1 is compatible.

## 6. Release decision

Native IDs are frozen for this research candidate. Proposed nasal event TLV schema and ext-ID namespace remain provisional, pending all remaining witnesses, edition/profile registry, full surface mapping, production source/profile schemas, independent implementation, expanded fuzz tests and script round-trip checks. RC1 defines provisional executable flags and raw archive framing. No musical or acoustic waveform reconstruction asserted. No public license grant or Khagola edits made.

Historical pre-codec checks: five packing assertions, twenty unique source-stop pairs, eleven TLV length assertions, two exact rational sums, one old ambiguity missing-metadata inspection (20 assertions/groups total). All passed. This is a targeted arithmetic/framing check, not a reference decoder.


**Executable RC1:** see the [reference codec and regression supplement](VARNA_v0.2_Reference_Codec.md) for the tested wire subset, limits, status registry, and remaining gates.


**Adapter RC1:** see [Script and transliteration adapters](VARNA_v0.2_Adapter_Specification.md) for the exact source recovery/strict projection distinction, explicit accent conventions, executed 25-format matrix, TV-V2-01–06 cross-check, and remaining release gates.

**Gate 1 evidence update:** [Śākhā-specific Nāsikya and Dvirvacana Yama matrix](VARNA_v0.2_Gate1_Evidence_Register.md) tracks 52 separate profile/rule rows and explicitly distinguishes scholarly evidence from the RC1 executable registry (additive Śaunaka Nāsikya rule 5; no wire changes). No profile 128 wire change or inferred Kāṇva permission.

**Gate 1 follow-up:** Uvaṭa direct digital commentary distinguishes four Yama classes from twenty conditioned origins. The restricted Śaunaka Nāsikya rule 5 is executable; all remaining unsupported relations fail closed. See the [evidence matrix](VARNA_v0.2_Gate1_Evidence_Register.md).
