# VARṆA RC2 — production hardening and release gates

**Status: bounded production candidate.** Neither a complete scholarly standard nor a general production certification. The 64 native IDs, nine raw Pāṇinian masks, binary RC2 format, stored reader corpus and Khagola wire are unchanged. Software licensing remains unconfirmed at the owner's instruction.

## Native full-frame integrity (additive C ABI)

`compiled/integrity.h` and `compiled/integrity.cpp` implement the existing Python detached receipt contract with OpenSSL SHA-256, HMAC-SHA256 and constant-time digest comparison. The new entry points are `varna_seal_frame_v1` and `varna_verify_frame_v1`. Link both `compiled/codec.cpp` and `compiled/integrity.cpp` with libcrypto using C++17. The original codec ABI and error codes 0–22 are unaffected.

- Receipt fields: byte length, 32 digest bytes, 32 authentication bytes, and authenticated flag. Struct memory layout is **not** a portable serialization format. Python's hexadecimal digests map directly to these raw 32-byte arrays.
- HMAC domain and message: existing NUL-terminated domain `VARNA-RC2-frame-receipt-v1`, 64-bit big-endian frame length, 32-bit big-endian context length, context bytes, digest bytes. Use at least 32 secret random key bytes. Context max 4096 bytes, frame max 16 MB, default codec ceilings. An unkeyed receipt must come from independently trusted storage.
- Receipt return values: 0 success; 1 invalid argument or receipt mismatch; 2 cryptographic API failure; 3 codec failure (original codec Result with status and level). No receipt publication on failure. When verifying, receipt authentication and entire-frame digest are checked before structural validation; no silent downgrade from HMAC.
- Buffer ownership remains with caller. Keep frame, receipt and key immutable during calls, avoid aliasing input/output, and use a distinct result/receipt per concurrent invocation. This API does not provide a key store, key rotation, freshness, or replay database; bind expected unique record/version in context and independently enforce freshness. Authenticity does not establish scholarly correctness.
- Existing decoders can still process unsealed RC2 frames. Production consumers must explicitly call verification before accepting untrusted input. No changes to archived bytes or the wire header.

## Native bridge atomicity

The prior C numeric bridge decoded straight into caller output and only then rejected an opaque token (57). The new bridge queries capacity, decodes into private bounded scratch storage, checks barriers, and only then publishes the output. Insufficient capacity and opaque barriers leave the caller buffer untouched; successful results retain the same numeric output. This adds a validation pass and allocation, so the historical codec timing is not a measurement of the revised bridge. The independently tested Java view and C ABI still are not an in-tree BitEngine integration: the repository connector returned 404.

## Regression automation and compatibility

- `tests/run_full_regression.py` resolves either the Pāṇini checkout root or package parent before validating the pinned revision. It requires all four dependency paths, rejects skips, and reports exact dependency hashes. The initial invocation with a checkout root exposed a package-path defect and two errors; the runner was fixed before the final run.
- `tests/run_public_regression.py` names the ten external tests excluded from hosted CI. Every other test must run; unexpected skips, errors or missing exclusion IDs fail. This is deliberately a public subset, not a substitute for the complete dependency-required release gate.
- `tests/frozen-baseline.json` pins unchanged public reader data, code and registry bytes to the previous verified tree. `tests/test_frozen_baseline.py` verifies this; native differential tests independently verify wire identities and all status codes.
- `tests/production_stress.py` builds a native eight-thread harness; mutation iterations include random bytes, truncations, bit flips, multi-byte corruption and repaired header CRC. For every frame it checks agreement between validation and re-encoding, exact valid-frame output, and atomic failure. It also seals, authenticates, and tampers with 10,000-token frames in each thread. This is a finite deterministic stress run, not exhaustive fuzzing or a long-duration service test.
- The proposed hosted CI workflow runs the public subset, differential tests, C bridge, and ASan/UBSan/LeakSanitizer. Local LeakSanitizer failed to initialize due to ptrace restrictions; ASan/UBSan was rerun with leak detection disabled. No leak-free claim or hosted CI pass is made without actual execution.

## Scholarly gate disposition

See the [Sanskrit and facsimile register](VARNA_v0.2_Gate1_Evidence_Register.md), latest production review. Direct reinspection confirms the Kāṇva non-exclusion, not positive authorization. Taittirīya XXI.12 original commentary confirms stop-column ordering; XXI.14 remains analytically divergent and the supplied scan omits printed p.390. Rule 06 requires the complete cross-rule exception and branch-specific authorization; the school-specific pitch profiles must be checked against actual notation systems. Permanent extension IDs remain unallocated where phonetic independence is not established. No synthetic matrix is represented as an attested chant.

The morphology and commentary evidence layers still have open candidate counts, rather than silently resolving all written occurrences. Existing 108-work source coverage is not equivalent to fully transcribed original commentaries or selected morphological readings. No files or citations were invented to close these items. The user can evaluate new evidence through the separate research register without migrating the wire.

## Executed production-hardening run

| Verification | Result |
|---|---|
| Dependency-required regression (all external tests included) | 126/126, zero skips/errors/failures |
| Frozen baseline test (run separately after discovery) | 1/1; 117 protected files identical |
| Python/C++ differential | 12,993, zero mismatches; statuses 0–22 |
| C bridge numeric and atomic failure checks | 4,155 |
| Actual pinned Khagola direct-versus-bridge | 648/648 |
| Optimized native stress | 160,000 mutation iterations; 8,000 receipt cycles; eight threads |
| ASan/UBSan stress | same counts, no ASan/UBSan findings; leak detection disabled due to ptrace |
| Native Python receipt interoperability | all four tests passed (included in full suite) |

[Machine-readable executed results](production-hardening-results.json). Optimized stress took 740 ms and ASan/UBSan 11,470 ms in this particular bounded harness (not a sustained service benchmark). A receipt cycle seals, verifies, then verifies a tampered frame and restores the original. Each cycle uses 10,000 tokens. No new core codec implementation change or regression status reassignment was necessary.

## 2027-01-01 — hosted evidence, Java boundary and corpus integrity

The dependency-required regression was rerun in full: **127/127 passed**,
zero skips, errors or failures (including the 117-file frozen baseline test).

The original hosted [workflow run 53097300632](https://github.com/JayaKumarPommala/VARNA/actions/runs/53097300632)
on commit `58836e92a6af68697b694c12eef586b0b4040c2d` completed successfully.
Job 164422078990 explicitly passed the public 117-test subset, 12,993
differential comparisons, 4,155 C bridge checks, and the eight-thread
ASan/UBSan/**LeakSanitizer** stage (160,000 mutation iterations, 8,000
receipt cycles, 6,320 ms on that hosted runner). This closes the
previous hosted leak-check blocker for that bounded harness; it does
not establish absence of all memory errors under every workload. The
first hosted run failed due to an undeclared lxml test dependency, which
was corrected before this successful run.

The standalone Java packed view now clones the input before inspecting
padding, so its accepted immutable snapshot is the same object validated.
It explicitly rejects null, impossible count/length combinations,
reserved/non-semantic slots, and invalid indices. New tests cover all
64 IDs at each of four packing offsets, every padding position for lengths
one through seven, length mismatch, integer bounds, and defensive copying.
Concurrent mutation of the caller's source during construction is outside
the API contract. OpenJDK 21 source-launch execution passed **133,120**
membership and **303** boundary/snapshot checks. The same Java invocation
is added to hosted CI. The GitHub repository inventory still contains
no accessible BitEngine repository; the standalone bridge is not a
claim of live BitEngine integration.

A new [corpus receipt audit](../tests/corpus_integrity.py) reconstructs
each published reader projection in profile 128 and checks source SHA-256,
stored token bytes, packed bytes, and decoded projection recovery. It
then seals each frame with a public deterministic **test-only** key,
compares the complete native receipt with the independent Python receipt,
verifies it natively, rejects a one-bit mutated frame and rejects an
incorrect locus context. All 8,328 records from 108 works passed every
check; 1,313,523 positions, 3,419,521 original UTF-8 bytes and 3,416,749
projection bytes were reconciled. This authenticates the reconstructed
projection frames, not a new edition or scholarly interpretation.
The SHA-256 of the ordered length-prefixed reconstructed stream is
`6ba9df57318a4a3971fec242c0585b60042d77500f971536ab3f9a1614692045`.
No original reader shard, archive source, corpus projection, registry,
native ID, mask or astronomical byte was changed. The full audit is now
also a hosted-CI step and has a fixed stream digest regression guard.

[Source acquisition follow-up](VARNA_v0.2_Gate1_Evidence_Register.md)
records an alternate 1906 Taittirīya commentary edition and 1858 Weber
volume for direct page collation. Remaining gates are not waived:
Kāṇva Nāsikya positive authorization; Dvirvacana Rule 06; independent
branch pitch/notation evidence; permanent extension segment inventory;
and VRC's unverified school transformations. Of 122,058 written
occurrences, 107,828 have grammatical candidates (not necessarily
selected correct parses), 14,230 lack strict candidates. The 108-work
commentary reference register is complete at work level, but only 47
works have local searchable commentary-containing text; 61 have external
references. A full verse-aligned, licensed commentary transcription is
not yet established. The owner's software license remains unconfirmed.

## Implementation audit remediation (2027-01-01)

Audited baseline: `8853960e4f26599ec2b766aee025c4ac27ad89c4`. No changes to the 6-bit IDs, nine Pāṇinian masks, TLV IDs, header layout, existing reader shards, or Khagola. This is an engineering hardening revision, not a scholarly release freeze.

| Audit finding | Corrective contract |
| --- | --- |
| Native binding integer wrap and field-order mismatch | Check uint64 and fixed-width domains, ordered unique fields, mode and resource ceilings before ctypes conversion. Independent C++ serialization retained. |
| Contradictory TLV 3 | At most one timing assertion per segment/kind/relation; incompatible inherent durations reject 20. Distinct anchored events and explicitly enumerated TLV 5 alternatives remain possible. |
| Duplicate TLV 11 | Identity is (anchor, kind, relation, authority, rule), not provenance; duplicate asserted events reject 20. |
| Phantom inherent a | New adapter-rc2 suppresses the implicit vowel before an unrecognized dependent vowel sign; retains the sign as opaque with explicit ambiguity. Historical adapter-rc1 replay remains available for immutable archive/reader coordinates. |
| Opaque-map quadratic scan | Sort intervals and sweep once; O(M log M + N) instead of O(NM). Empty or overlapping token ranges reject 13; byte starts are monotone, shared byte extents remain legal for Unicode combining clusters. Raw archive mapping is not a phonetic attestation. |
| Nested resource growth | Aggregate token, grouped record and TLV budgets across all alternatives; retain per-record component/point and depth limits. |
| Profile-sensitive search | Opt-in exact_profile; legacy phantom-a positions suppressed at ingestion and lookup, even for pre-existing posting stores. |
| Integrity / adapter binding | SearchIndex(require_receipt=True) requires a trusted receipt; HMAC requires caller key/context and replay policy. verified_bundle verifies the pinned adapter reconstruction when source-to-token correspondence is asserted. Neither option changes frame layout. |

The historical adapter replay in corpus integrity, locus rebuild and corpus triage is intentionally pinned to adapter-rc1. Existing corpus positions and guard rows are not rewritten by the new default. The public reader remains read-only. The four edited implementation hashes in the frozen manifest are explicitly advanced while keeping the original hashes and all other protected hashes.

Local execution: the original 12,993 differential cases passed at zero mismatches; 64 focused codec/adapter/VRC/integrity tests passed including nine new audit methods; two targeted corpus guard tests passed. C bridge: 4,155 checks. Java: 133,120 membership plus 303 boundary/snapshot checks. Native ASan/UBSan stress: 160,000 mutations and 8,000 receipt cycles (local leak checking disabled; hosted CI retains leak checking). These are local results; the hosted full public suite and dependency-required release gate are tracked separately.

One 8,000-position archive validation measurement changed from 3,457.95 ms to 364.48 ms in Python (single local runs; not a production latency SLA). C++ measured 1.70 ms after the correction. The interval sweep removes the quadratic operation independently of timing noise.

Outstanding non-engineering gates remain failed closed: Kāṇva nāsikya, Rule 06, school pitch mappings, slot-63 mapping and unresolved textual analysis. External BitEngine repository verification and dependency-required tests must be independently rerun before release certification. License remains unconfirmed.

**Corpus replay:** all 108 works and 8,328 records passed native receipt sealing, Python receipt matching, native verification, mutation rejection and wrong-locus rejection. All packed positions matched. Ordered frame digest remains `6ba9df57318a4a3971fec242c0585b60042d77500f971536ab3f9a1614692045`; projection digest remains `ae01ff630c2661e76caeb53d332d3f5903ed42835a72e6665653a6c5ffc1f0e5`. The local full dependency-required command stopped at preflight (the external pinned inputs are not present); no zero-skip claim for that suite. See the machine-readable [results](production-hardening-results.json).

**Self-contained public release regression:** 127/127 passed, zero errors, failures or skips (85.456 s). The runner explicitly excludes 10 external-data methods; those are not represented as tested. The 117-file baseline guard passed (113 preserved hashes and four explicitly advanced code hashes).

## Accuracy and precision audit — 2027-01-01

Accuracy takes precedence over coverage and benchmark speed. A successful round trip alone is not proof that the phonetic interpretation is right: two converters may share the same mistake.

- New adapter-rc3: conflicting dependent vowel signs, or repeated/conflicting virāmas, produce an opaque ambiguity barrier rather than asserting the first vowel. For example, काॊ previously exposed ID 26; the new projection is (0, 57), with the disputed suffix retained exactly. Seven malformed examples passed strict-output rejection, exact recovery and legacy replay checks. adapter-rc1 and adapter-rc2 remain supported for pinned archive replay.
- Literal native-ID expectation tests: 1,386 consonant–vowel combinations, 99 isolated consonants and 42 independent vowels across Devanāgarī, IAST and SLP1; 14 explicit coda, nasalization and accent checks; and one source-backed Ṛgveda 1.1.1 fixture, with all 63 positions and 12 written accent marks checked against literal expectations. These are specification oracles, not an independent scholarly collation of all Vedic accents. Unmarked lexical udātta is not inferred.
- Whole-corpus comparison (fresh adapter-rc3 versus frozen historical projection and the audited 38-guard ledger): 108 works, 8,328 records, 8,296 exactly identical token sequences; 32 records differ only by the documented 38 phantom inherent-a positions. Positions 1,313,523 → 1,313,485; all 18,709 opaque markers remain present; 8,328/8,328 exact projection-byte recoveries. The archived frames and published search indexes are not rewritten. [Machine-readable report](projection-precision-results.json).
- The precision comparison is an additional hosted CI step. It asserts the entire expected sequence per record, not just aggregate totals.

Limits: these checks demonstrate native-ID and explicit-mark correctness for the stated fixtures and equivalence to the audited corpus baseline, not a measured corpus-wide lexical/morphological precision rate. Unsupported script distinctions, unresolved śākhā accents and scholarly rule gates remain blocked. No changes to the 64 native IDs, Pāṇinian masks, Khagola wire, historical corpus frames or unconfirmed license.

### Strict search follow-up

Historical stale vowel postings, adjacent unresolved marks and clipped registered feature spans are covered by three new regression methods. The historical corpus gate now replays adapter-rc1 and asserts the exact bridge guard positions for every record against the existing guard ledger; fresh projection must still equal the audited corrected sequence. See [search precision](VARNA_v0.2_Engine_Integration.md#search-precision-and-immutable-historical-projections).

Executed corpus check: 8,328/8,328 historical guard sets agree exactly with the ledger, totaling 38 suppressed positions in 32 records; 0 additional or missing guards, 18,709 opaque markers retained, 8,328 exact projection recoveries. [Machine-readable results](projection-precision-results.json).

### Derivational precision — 2027-01-02

The public workflow adds a complete independent compound candidate replay gate: 76,221 trees, 46,179 ordered groups and 213,652 junctions. Four conditional tal candidates at two actual Mahopaniṣad occurrences were checked against exact upstream DCS token/lemma witnesses and their pinned file digests. [More details](VARNA_v0.2_Attested_Analysis.md#independent-compound-and-scoped-taddhita-precision--2027-01-02). No source archives, base IDs, masks, Khagola wire or scholarly coverage counts were changed.

The scoped contextual derivation gate checks the unresolved queue digest, exact work/record/byte coordinates, native replay, audited source context and the Nādabindu commentary shard; it reproduces the public review report and HTML without changing any baseline analysis shard. It rejects unreviewed cvi inputs and incorrect source anchors. Eight ktvā spellings are retained as lyap blockers, not normalized or accepted through suffix matching. Run `python -m integration.contextual_derivation` from the repository root.

### Residual occurrence receipt gate

The public regression includes exact archive span coverage, contextual rejection, native replay and published evidence digest checks for the additive residual review. Scope and counts are in [the searchable ledger](../reader/knowledge/residual-review/index.html). This is not a claim of complete Sanskrit analysis or a change to the production scholarly gates.

### Residual witness replay gate

The additive [witness/replay audit](../reader/knowledge/residual-witness-review/index.html) adds an independent native-ID marked-junction oracle, whole-written-unit comparison with eight-token same-work context, and complete occurrence receipts. Unknown glyphs and undecoded accents remain barriers. New tests cover archive partition, exact scoped replay, avagraha preconditions, accent barriers, witness byte spans, conditional path replay and generated HTML. The external dependency-required release runner remains unavailable unless its pinned Pāṇini checkout, DCS corpus, Heritage XML and Khagola library are supplied; public CI is not a substitute for that gate.

### Recursive evidence regression

The native chart adds six focused tests (both branchings, lexical roles, forbidden single-vowel leaves, candidate/resource truncation, negative evidence checks, and fused vowel replay). Local public regression: 170/170, including these tests. The shared reverse-engine package independently passed 10/10 tests. Python/C++ differential: 12,993 checks, zero mismatches; 8,328 archive records recovered; 38 projection guards preserved; 76,221 compound trees (213,652 junctions); 4,155 C bridge checks; 133,120 Java membership plus 303 boundary/snapshot checks; ASan/UBSan 160,000 mutations and 8,000 receipt cycles (eight threads, local leak detection disabled due to environment). The dependency-required full regression remains blocked at preflight by the missing exact Pāṇini checkout, complete DCS, pinned Heritage XML and independently built Khagola library. The shared bounded Pāṇini bundle does not satisfy that preflight. No upstream engine, Khagola bytes or frozen records were changed.
