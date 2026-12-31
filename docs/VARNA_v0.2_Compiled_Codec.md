# Independent compiled RC1 codec and performance report

> **RC2 update:** This document records the earlier candidate/RC1 state. See the [RC2 report](VARNA_v0.2_RC2_Closure.md) for additive registry, corpus and current validation results. The 6-bit core is unchanged.

**Research candidate — independent C++17 implementation of the current v0.2 RC1 wire, not a release freeze.** The existing Python reference and adapters are byte-identical to commit a011c19. All 64 native IDs, Pāṇinian masks and Khagola's astronomy wire/rules remain unchanged. Neither the phonetic registry nor licensing changed.

## Implementation and interface

The compiled [codec](../compiled/codec.cpp) has its own bit packing, header/CRC-32C, uint64 ULEB128 parser, feature framing, known TLV validation (3, 5, 7, 11), recursive candidates, SHA-256 Archive integrity and source-map checks. It uses OpenSSL libcrypto for SHA-256 and arbitrary-precision rational sums; no Python runtime or transliteration dependency for the C++ library. C++17 was chosen because GCC was available; Rust was not installed. The library is portable to environments with a compatible C++ compiler and libcrypto; only this Linux x86-64 build was exercised.

The [C ABI](../compiled/codec.h) accepts normalized native documents or framed bytes. Encode validates before returning, permits preserved ambiguity like Python encode, and emits all sections itself; validate parses the entire bounded structure and applies semantic precedence. Decode internally represents all parsed structures, with public token extraction and lossless full-frame re-encoding (including unknown even TLVs and Archive bytes). The C ABI does not yet expose every decoded metadata field as a structured object to callers. Standalone EOS packing and decoding are implemented separately. This is not a second script adapter, Pāṇinian engine, or Khagola implementation. The Python FFI wrapper is a test harness, not the codec; it reuses Python document objects only for inputs and comparison.

Build: `g++ -std=c++17 -O3 -DNDEBUG -fPIC -shared compiled/codec.cpp -lcrypto -o /tmp/libvarna.so`.

Run: `python -m compiled.check /tmp/libvarna.so` and `python -m compiled.benchmark /tmp/libvarna.so`. Without a library path the check script compiles into a temporary directory. The C ABI requires valid caller-owned pointers and sizes; output buffers have explicit capacities. Its insufficient-output-buffer status 22 is an API resource failure, not a wire fault.

## Differential verification

[Machine-readable results](../compiled/conformance.json). **12,826 differential probes, zero mismatches**, including 9,786 framed checks and 3,040 standalone encode/decode probes. All 23 statuses (0–22) match, including Level 9 vs. Level 11 vs. Level 12 precedence in saved fixtures. 1,648 accepted framed cases independently encode and re-encode to the exact original bytes and yield the same primary token sequence.

| Group | Cases |
|---|---:|
| Executable status vectors and saved status goldens | 44 |
| Yama origin × nasal coverage | 100 |
| Gate 1 exact frames (Śaunaka and Dvirvacana) | 13 |
| Worked vectors | 10 |
| School/rule representative probes | 52 |
| Śaunaka nasal × relation × provenance | 45 |
| Provisional TLV 13 rejection | 4 |
| All 64 IDs at selected padding lengths | 704 |
| Seeded valid documents | 400 |
| Feature/Archive/nested examples | 20 |
| Truncations | 736 |
| Single-bit mutations | 5,888 |
| Existing adapter archives (25 common + 19 accent + 125 byte-recovery + 1 attested verse) | 170 |
| Seeded random TLVs | 1,300 |
| Header mutations with repaired CRC | 300 |
| Standalone encode/decode | 3,040 |

The 25 existing Python unittest methods also pass. The differential test checks status *and level* on framed wire inputs. On accepted frames it checks native token extraction, native re-encoding and encoding from the Python-decoded normalized document. Input structs are normalized; malformed high-level document objects, exact diagnostic strings/offsets, other machine architectures and exhaustive adversarial inputs are not certified. These seeded tests and one hardware environment are not a proof of binary equivalence for every possible frame. The adapter archive cases use the existing Python adapters and therefore neither independently prove transliteration nor expand the corpus.

## Proposed TLV 13 — explicitly not active

The suggested mandatory derivation-origin metadata is a design candidate only. Existing registered TLV types remain 3, 5, 7 and 11. Type 13 currently rejects with status 21, including payloads 01 01 00, 01 00 00, 02 00 00 and 00 00 00. The test checks all four. Rule 06 stays unallocated, origin metadata is not silently inferred; a caller-supplied authorization flag alone cannot establish a valid dvirvacana derivation. Future schema needs explicit branch/authority binding, canonical derivation evidence, and reviewed validation precedence. No positive Śākala or Dvirvacana permission changed.

## Performance measurements


Measured on AMD EPYC 9V74 80-Core Processor, Linux-6.18.64-x86_64-with-glibc2.41, Python 3.12.16, g++ (Debian 14.2.0-19) 14.2.0. Build: `-std=c++17 -O3 -DNDEBUG -fPIC -shared -lcrypto`. Median of 5 batches per row. One process, one calling thread; same documents; prepared native buffers exclude marshalling except binding operation; no subprocess or disk I/O timed. Timings include the work named in the operation; prepared buffers exclude Python-to-native marshalling and output conversion. This is a single-machine measurement, not a cross-platform guarantee.

| Workload | Tokens | Operation | Python (µs) | Compiled (µs) | Speedup |
|---|---:|---|---:|---:|---:|
| plain | 100 | validated_encode_prepared | 540.223 | 2.188 | 246.9× |
| plain | 100 | validated_encode_binding | 493.775 | 24.326 | 20.3× |
| plain | 100 | validate_prepared | 336.677 | 4.447 | 75.7× |
| plain | 100 | decode_tokens_tuple | 261.896 | 15.832 | 16.5× |
| plain | 100 | pack_bytes | 31.104 | 2.067 | 15.1× |
| plain | 10,000 | validated_encode_prepared | 15,697.922 | 121.640 | 129.1× |
| plain | 10,000 | validated_encode_binding | 29,531.020 | 364.326 | 81.1× |
| plain | 10,000 | validate_prepared | 20,929.754 | 146.217 | 143.1× |
| plain | 10,000 | decode_tokens_tuple | 15,710.521 | 1,145.591 | 13.7× |
| plain | 10,000 | pack_bytes | 2,134.656 | 21.124 | 101.0× |
| plain | 100,000 | validated_encode_prepared | 202,053.386 | 877.272 | 230.3× |
| plain | 100,000 | validated_encode_binding | 205,598.866 | 31,761.761 | 6.5× |
| plain | 100,000 | validate_prepared | 163,519.686 | 1,177.398 | 138.9× |
| plain | 100,000 | decode_tokens_tuple | 155,089.025 | 11,765.763 | 13.2× |
| plain | 100,000 | pack_bytes | 28,369.300 | 244.720 | 115.9× |
| accent | 10,000 | validated_encode_prepared | 50,549.705 | 519.499 | 97.3× |
| accent | 10,000 | validated_encode_binding | 30,597.695 | 3,929.859 | 7.8× |
| accent | 10,000 | validate_prepared | 31,159.162 | 94.607 | 329.4× |
| accent | 10,000 | decode_tokens_tuple | 32,370.467 | 2,084.989 | 15.5× |
| accent | 10,000 | pack_bytes | 3,264.030 | 10.324 | 316.2× |
| archive | 10,000 | validated_encode_prepared | 16,818.555 | 182.425 | 92.2× |
| archive | 10,000 | validated_encode_binding | 26,825.828 | 1,454.434 | 18.4× |
| archive | 10,000 | validate_prepared | 12,198.046 | 86.319 | 141.3× |
| archive | 10,000 | decode_tokens_tuple | 15,910.585 | 1,410.640 | 11.3× |
| archive | 10,000 | pack_bytes | 4,459.351 | 16.092 | 277.1× |

Raw measurements (including each sample and frame size) are in `compiled/benchmark-results.json`; the differential summary is in `compiled/conformance.json`. The binding measurement includes Python conversion costs; use it rather than prepared encode to estimate Python-client latency. No Khagola benchmark or wire change is implied.
