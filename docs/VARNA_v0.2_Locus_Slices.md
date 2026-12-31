# Edition-scoped reading slices and citation index

[Open the chapter-and-verse reader](../reader/index.html) · [SQLite builder and read-only API](../integration/locus_slices.py) · [Compressed reading manifest](../reader/loci.json.gz) · [Conformance tests](../tests/test_locus_slices.py).

This is an additive research index on the **published RC2 reader snapshot**. It does not edit the 64 native IDs, masks, corpus shards, existing codec, or Khagola. It is not a replacement for the archived database used in the earlier audit. The prior archive and frame digests were not available as files for this run; the snapshot's existing 108 shard hashes and exact source hashes are verified instead.

## Counts and coordinate systems

| Check | Result |
|---|---:|
| Works | 108 |
| Source records | 8,328 |
| Original public UTF-8 bytes, including whitespace | 3,419,521 |
| Whitespace-projected UTF-8 bytes | 3,416,749 |
| Reading slices | 8,604 |
| Explicit single printed references | 8,004 |
| Explicit printed ranges | 19 |
| Heading-only slices | 22 |
| Unnumbered slices | 559 |
| Original R01 marker positions attached to reference anchors | 14,584 |
| Original R02 marker positions attached to reference anchors | 1,486 |
| Audited range digit positions | 66 |
| Residual reference-number positions | 19 (11 terminal Bṛhadāraṇyaka positions anchor slices; eight internal Tripurātāpinī positions remain annotations) |
| Audited section-number positions | 64 (42 attached to heading slices; 22 retained as annotations) |
| Audited heading colon positions attached to heading slices | 37 |
| Native postings | 1,294,776 |
| Exact markers | 18,709 |
| Projection guards | 38 |
| Final evidence annotations | 1,557 |

The 66 audited range positions represent **19 printed ranges**, not 66 separate verses. All are kept intact, even where numbering is unusual. Bounded headings are isolated only when supported by the already-audited marker ledger; other structural markers remain annotations. A printed reference may label prose, a mantra, or a section, so explicit_single does not assert metrical structure. Neither reference ranges nor missing verse numbers are expanded.

Provenance: public raw length-prefixed SHA-256 `f1a2d8c3fe97b751c97831a9e9e06e50c46a3711f2b3a79d3c91d23a49a1e424`; whitespace projection `ae01ff630c2661e76caeb53d332d3f5903ed42835a72e6665653a6c5ffc1f0e5`; unavailable prior archive `1c3b3e50216ac116bb24fd388c01a06a108606cf8f1c4524fc3255ed2c4a06ca`. The original corpus audit input hash `edc968729f4598d9f3f290032eb2c020cca023c4f78bc080086b7ad47edf1a94` describes a different artifact and is not substituted for the current raw snapshot digest.

Every raw byte and every projection byte belongs to exactly one slice, in reading order. The original UTF-8 range and projection range are stored separately; marker offsets are projection offsets. No Unicode normalization, guessing or character loss is permitted. Raw and projected per-slice SHA-256 digests are validated on lookup.

## Read-only SQLite API

Build a fresh database with `python -m integration.locus_slices /path/to/new.sqlite --manifest /path/to/loci.json.gz`. The builder refuses to overwrite an existing DB. SQLite contains source metadata and reconstructed read-only postings from the published shards, with a dedicated `varna_locus` table keyed by `(work_index,record_index,slice_seq)`. The existing public shard and prior archive files are not modified. The database is generated locally (not redistributed); the static site uses the compressed slice manifest.

| Method | Behavior |
|---|---|
| list_works(volume_name, search_prefix, offset, limit) | All 108 works in catalogue order; edition-scoped division templates and Adyar volume/page references. |
| get_toc(work, level_1, level_2) | Ordered slice records with explicit hierarchy labels, raw references, separate upstream numbering, byte ranges, marker coordinates and overlay counts. |
| read_locus(slice_id, include_overlays) | Exact raw and projected UTF-8, work-level commentary, record-level IAST and packed/native view, overlapping marker/guard/residual/evidence rows. |
| step_locus(slice_id, direction, skip_headings) | Traverses in order within the same work, across records and chapters; returns a null target at work boundaries. |
| find(tokens) | Strict adjacent native postings; opaque and guarded positions remain barriers. |
| find_marker(glyph) | Exact archived marker match with original work/record/token and projection-byte coordinates. |

The `SliceIndex` connection opens SQLite in read-only mode with query_only enabled. Invalid coordinates fail closed. IAST, packed tokens, feature records, and existing locus commentary links refer to the whole *source record*, because ordinary tokens and IAST do not have proven slice-level alignment. Only exact source bytes and byte-anchored overlays are sliced. Commentary remains a work-level edition reference, not a verse collation.

The browser supports a whole-record view (compatible existing links), a slice dropdown, exact printed citation and exact marker searches, and next/previous navigation over citation slices. A stable slice URL uses `#slug/record/slice_seq` where record is one-based and slice_seq is zero-based. New work navigation opens the first slice; search results retain whole records unless an exact citation was requested.

## Guard conformance

The test suite executes PG-POS-01/02 over all 37 short-o (U+094A) and one short-e (U+0946) exact marker postings, PG-POS-03/04 against an actual adjacent consonant/inherent-a control, and PG-NEG-01/02/03 at every guarded location. The negative phrase check is scoped to the offending position rather than falsely requiring the same valid phrase to be absent everywhere in the corpus. Zero postings overlap the 38 guard positions or 18,709 marker positions.

All 8,328 source record hashes and 108 shard hashes are verified. The earlier RC2 archive frame hashes cannot be independently rechecked without that archive; unchanged repository codec, shards, catalogue, masks and Khagola files are verified by the additive diff. No claim of byte identity to that different archive is made.
