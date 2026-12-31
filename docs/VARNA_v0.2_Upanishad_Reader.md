# Upaniṣad chapter-and-passage reader and varna_locus

[Open the research reader](reader/index.html). All 108 works, 8,328 numbered records, Sanskrit and upstream IAST, source subdivision navigation, permanent work/passage fragment links, UTF-8 source download, and read-only corpus search. A numbered source record may contain several verses; the interface preserves its original numbering rather than inventing subdivisions.

## Provenance and source integrity

The public source snapshot is [vedicscriptures/upanishads at 61dcc7340fbca31b2cd5b386f9f3db879f342fe8](https://github.com/vedicscriptures/upanishads/tree/61dcc7340fbca31b2cd5b386f9f3db879f342fe8). The reader includes the upstream license separately under reader/data; the VARṆA license remains unconfirmed. Exact upstream text is stored unmodified with per-record SHA-256. The prior archive is **not replaced** or claimed byte-identical: its published length-prefixed stream digest is `1c3b3e50216ac116bb24fd388c01a06a108606cf8f1c4524fc3255ed2c4a06ca`, versus `f1a2d8c3fe97b751c97831a9e9e06e50c46a3711f2b3a79d3c91d23a49a1e424` for the public source snapshot. A distinct whitespace-collapsed projection reproduces the existing marker and guard ledger exactly; its digest is `ae01ff630c2661e76caeb53d332d3f5903ed42835a72e6665653a6c5ffc1f0e5`. Every glyph, byte offset, reason, ambiguity flag, slot, and guard is compared before carrying over positional evidence.

| Coverage | Count |
|---|---:|
| Works | 108 |
| Numbered source records | 8,328 |
| Native positions | 1,313,523 |
| Marker positions | 18,709 |
| Suppressed inherent-vowel guards | 38 |
| Searchable positions | 1,294,776 |
| Final audit evidence rows | 1,557 |

## Research layers

- Sanskrit source and upstream IAST are displayed without rewriting. Projection text, packed native stream, markers, guards and final audit annotations are separate. Coordinates use zero-based work/record/position; byte offsets are into the UTF-8 projection. The reader does not claim per-token byte alignment for ordinary unmarked tokens.
- Search supports Sanskrit literal, IAST literal, native ID sequence, existing Pāṇinian masks, and evidence roles/states/IDs. The native search uses an out-of-band barrier sentinel in a temporary search view only; no native IDs change and no phrase can bridge an unresolved or suppressed position.
- Vedic accent-state features are displayed as encoded. The 34 verified duration marks, two parallel kampa witnesses and other final evidence rows remain annotations, not automatically promoted accents. Missing source accents and unresolved signs are not interpreted as a recitation state.
- The [complete 108-work commentary register](VARNA_v0.2_Upanishad_Commentary_Register.md) adds 111 original printed start-page locators across eight Adyar Library volumes of Upaniṣadbrahmayogin’s Sanskrit commentary. Every passage displays its work-level edition separately; `LocusIndex.commentary_references(slug, n=None)` exposes the same metadata. Locus-specific commentary and parallel source references are drawn from the existing final evidence audit, including Śrīnivāsatīrtha, Madhva and Śaṅkara. A reference without a collated full commentary is explicitly labeled as a link. No full commentary corpus is claimed, no commentary text is invented, and no missing accents are inferred.
- `integration.varna_locus.LocusIndex` provides hash-checked read-only work and locus lookup and literal, native, mask and evidence search. Native bytes and existing masks are taken from the unchanged reference adapter and bridge. Neither Khagola code nor its astronomical wire is touched.

To rebuild from a clean checkout of the pinned public source, run `python -m integration.varna_locus /path/to/upanishads`. The builder fails closed on marker or guard mismatches. The static reader uses deterministic gzip shards (browser DecompressionStream) and can be served directly by GitHub Pages; local testing uses `python -m http.server` from the repository root. The generated `reader/catalog.json` contains per-shard gzip hashes, exact counts, and the existing masks.

## Edition-scoped reading slices

The [additive slice and citation index](VARNA_v0.2_Locus_Slices.md) now provides 8,604 ordered reading units, including 19 intact printed ranges, isolated audited headings and unnumbered prose. Exact raw source and projection ranges are separate. The SQLite API and browser slice navigation use the same generated manifest, while existing whole-record links remain unchanged.
