# VARṆA RC2 — engine integration and master registry

**Baseline:** RC2, commit [e759805](https://github.com/JayaKumarPommala/VARNA/commit/e7598055f8459e0fe92b4897eef4ace512acd717). This is an additive integration layer, not a revised codec, a frozen standard, or a license grant. All 64 native IDs, nine raw Pāṇinian masks, the Python reference, C++ codec and C ABI remain unchanged. No Khagola astronomical constants, calculations or bytes have been changed.

## Master TLV registry

The [machine-readable master registry](rc2-registry.json) now lists the complete live RC2 payload field order. Type and payload length are canonical uint64 ULEB128; odd types are mandatory, unknown mandatory types return 21, unknown even types are retained verbatim when rewriting; zero is reserved, and 1 and 9 are unassigned. Values below describe the implemented candidate, not new allocations.

| Type | Purpose | RC2 fields after type and length | Scope |
|---|---|---|---|
| 3 | Rational timing | kind, relation, flags, numerator, denominator, scope, component count, ordered region and rational pairs | Exact reduced positive uint32 fractions; bounded parsing; component sum equals total |
| 5 | Ambiguity | cause, span, policy, candidate count, length-delimited candidate bodies with authority, packed IDs, nested records | Explicit alternatives or zero candidates; never invent readings |
| 7 | Pitch contour | pitch profile, count, signed step and movement pairs | 1–8 unbound (14); 127 synthetic only; 129 named textual rank inventory (0–6, movement 0 only) |
| 11 | Yama / Nāsikya | kind, relation, source byte, following-token delta, authority, rule, provenance | Rules 1, 2, 4, 5 only; 06 unallocated |
| 13 | Derivation origin | origin, flags, ULEB128 citation length, UTF-8 bytes | Does not by itself establish independently authorized doubling |
| 15 | Accent state | mark byte, recitation byte | Independent of fixed lexical svara; absent, undecoded, explicitly unmarked, decoded, ekaśruti and pracaya remain distinct |

Nāradīyā Śikṣā names three ārcika svaras; interval vocabulary does not establish the scale cardinality. The named seven-rank inventory of profile 129 is textual, not an acoustic or śākhā mapping. No new positive pitch, Kāṇva nāsikya, dvirvacana or slot-63 allocations are asserted.

## Shared pipeline

Source bytes and explicit format/profile → existing VARṆA adapter → RC2 validated frame → typed engine view. The full frame is authoritative, including Vedic annotations, ambiguity, source map, and original archive bytes. Legacy consumers receive an explicit projection, not a reinterpretation of numerical IDs. A caller demanding a unique analysis receives the existing error 19 for a blocking ambiguity; opaque source tokens are also excluded from semantic views (integration policy 19). Unrepresentable legacy features return 15 unless an explicit base-only projection is requested. No automatic grammar transformations occur.

| Consumer | Added interface | Evidence |
|---|---|---|
| BitEngine | Counted MSB-first packed Java view, numeric native C ABI adapter, named 64-bit membership masks | 133,120 Java membership checks and 4,153 native checks; actual Java BitEngine repository was not available in the connection. Consumer-ready interfaces, not a linked BitEngine deployment. |
| Pāṇini | Native mask membership and explicit IAST phoneme tuple, without joining and re-parsing text | All nine masks matched the pinned upstream Māheśvara expander; actual upstream vowel sandhi a + i → e; six words matched the upstream phonology parser |
| Sanskrit Search | SQLite token-position postings, exact source recovery, base or feature-exact phrase matching; explicit legacy ID remap | Six words compared against the existing index alphabet, plus real upstream SQLite ingest, numeric postings and recovery. Native index never searches padding or flattens ambiguities; unresolved spans remain explicit positional barriers. |
| Khagola | Exact Sanskrit label dispatch to caller-selected existing binary transport | All 256 one-byte patterns passed through unchanged; 648 real upstream native kernel requests (108 pādas × 6 policy IDs) produced identical direct/routed 1,032-byte results. No modified astronomy wire or input schema. |

The pinned Sanskrit engine source is [khagola-panini at aba3c2d](https://github.com/JayaKumarPommala/khagola-panini/tree/aba3c2da1f81c2dd813bb7a90798413067a68b8c/sanskrit-engine), using its original pratyāhāra, phonology, sandhi and text-index routines. The existing legacy SLP1 alphabet has different ID order; the bridge maps explicitly, and does not make ASCII a dependency of VARṆA. For unsupported grammar units or annotations, the bridge rejects a complete projection rather than hiding information. The caller may explicitly request a base-only tuple while retaining the full frame; this is not a fully Vedic grammar derivation.

The pinned Khagola source is [engine/svm at 9f2374e](https://github.com/JayaKumarPommala/khagola/tree/9f2374e0941c2aef6fdf3e1dc76dc5d9fc8aae17). Its unchanged [binary v1 ABI](https://github.com/JayaKumarPommala/khagola/blob/9f2374e0941c2aef6fdf3e1dc76dc5d9fc8aae17/docs/ABI.md) takes 32 little-endian signed 64-bit input words and returns status plus 128 output words. The test builds the upstream compiler-generated native kernel, calls its existing kh_eval symbol, and routes the identical bytes through a VARṆA label. The astronomical one-byte pāda convention is not redefined: the exhaustive 256-byte transport identity test checks byte preservation only, not the legality of all patterns as astronomical values.

## Integration APIs and execution

- [Python integration](../integration/bridge.py): Frame, SearchIndex, khagola_call.
- [Native numeric bridge](../integration/bitengine.h): varna_bitengine_view and varna_mask_contains; discard output on any error. No new container format.
- [Java packed view](../integration/BitEngineView.java): counted validated primary stream from RC2; standalone source-mode self-test using Java 21.
- [Integration tests](../tests/test_integration.py) and [native test](../integration/check_native.c).
- [Search corpus audit](../integration/check_corpus.py). Search stores complete frames and indexes only known, non-opaque token positions. Opaque units and all TLV 5 ambiguity spans are barriers: search hits cannot cross them, but other known spans in the same record remain searchable. Feature-exact matching compares the annotations anchored within a hit, rejects a hit intersecting an unresolved adjacent accent mark, and requires both endpoints of a registered cross-token feature inside the hit. It is not an assertion of full external recitation context or an acoustic match. Use exact_profile=True independently to require the same stored śākhā profile.

Run from repository root: python -m unittest discover -v; python -m compiled.check; java integration/BitEngineView.java. Build the RC2 shared library using compiled.binding.build, and link integration/check_native.c against that library. Run Python integration with VARNA_UPSTREAM=1 and PYTHONPATH pointing to the pinned Sanskrit package; VARNA_KHAGOLA_LIB points to the compiled pinned Khagola library. The external check tests are skipped by default if those prerequisites are absent. Upstream files were used locally for tests, not copied or redistributed into this repository; downstream repositories themselves are unchanged.

## Verification and open scope

- [Machine-readable integration report](../integration/results.json): complete run results and core digests.
- All 21 source-backed excerpts and 8,328 external corpus records recovered byte-for-byte from stored frames. Excerpts: 19 fully searchable, 2 partially searchable, 766/768 positions indexed. External 108-Upaniṣad corpus: 286 fully searchable, 8,042 partially searchable, 1,294,814/1,313,523 positions indexed; 18,709 unresolved positions excluded, with original source retained. The external corpus is workspace-supplied, not independently collated; source recovery is not a claim of full phonetic decipherment.
- 12,993 existing Python–C++ differential checks, zero mismatches, 22/22 nonzero statuses covered again.
- All seven integration test methods executed with both pinned upstream implementations available; 26 pre-existing unit methods pass.
- Native core and adapter files SHA-256 verified unchanged; no new code point or mask, no wire-version bump.
- Four scholarly gates remain fail-closed: Kāṇva Nāsikya, Dvirvacana Rule 06, school-specific pitch, permanent materialized slot-63 mapping. The license remains unconfirmed. This is downstream-ready development integration, not a frozen release.

### Corpus resolution follow-up

See [the complete corpus resolution audit](VARNA_v0.2_Corpus_Resolution_Audit.md) for the additive exact-source marker index and all 18,709 barrier positions. Native phrase-search semantics remain strict; the additive projection guard removes 38 false inherent-a postings without rewriting RC2 frames.

## Search precision and immutable historical projections

The live Python SearchIndex blocks historical phantom dependent vowels at insert and query time. Besides the original inherent-a guard, explicitly conflicting Devanāgarī dependent vowel signs or a dependent vowel plus virāma in a historical source span suppress the disputed vowel posting. This also protects already-persisted stale postings without migrating the SQLite schema or changing the source frame. It does not assert a replacement vowel or apply an undocumented equivalent rule to other scripts.

Feature-exact search now refuses an unresolved accent attachment immediately after a vowel or its coda. It uses the explicit cause-2 ambiguity TLV where present, or direct source-cluster evidence of an opaque combining mark (including overlapping NFD clusters). A separated marker or an unrelated punctuation cluster is not treated as an attached vowel accent. Base-only search can still find known vowels; these are not claims about their accent.

For TLV 11 nasal realizations and TLV 3 relation-1 inter-segment timing, feature-exact hits must contain both endpoints. A hit only on the dependent token is not annotation-exact. Complete annotated spans remain searchable; base-only searches remain available. Exact-feature matching is structural, not acoustic or a substitute for independent textual collation. An empty feature tuple does not prove an explicitly unmarked accent; use explicit TLV 15 states for that distinction. The exact-profile option remains independent.

Regression tests: [search precision](../tests/test_search_precision.py). The full historical corpus comparison in [projection precision](../tests/projection_precision.py) checks the legacy guard set against the independently stored guard ledger in every record, not only the number of removed positions.
