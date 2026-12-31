# VARṆA · वर्ण

ASCII-independent six-bit Sanskrit phonetic encoding, with Vedic pronunciation and source-preserving extensions.

**Status:** v0.2 research candidate, not a frozen standard or released encoder/decoder. Base IDs 0–63 remain unchanged from the v0.2 candidate. The earlier v0.1 draft is wire-incompatible.

## Documentation

- [Static documentation site](https://jayakumarpommala.github.io/VARNA/#overview) (GitHub Pages once configured)
- [v0.2 candidate specification](docs/VARNA_v0.2_Candidate_Specification.md)
- [v0.2 design review](docs/VARNA_v0.2_Design_Review.md)
- [v0.2 validation and phonetic audit](docs/VARNA_v0.2_Validation_and_Phonetic_Audit.md)
- [v0.1 historical draft](docs/VARNA_Binary_Encoding_v0.1.md)

All four documents are retained verbatim. The latest candidate takes precedence over the older proposals. The evidence register distinguishes verified passages from pending sources; targeted packing/framing assertions are not a full conformance suite.

## Static site

`index.html` is a standalone static file with embedded CSS and JavaScript. No server, external libraries, or build is needed to read it. The layout follows the project's ResearchPapers navigation style. To regenerate from the Markdown sources, install Pandoc and run `python3 build_site.py`. GitHub Pages can publish the root of the `varna-v0.2` branch.

Khagola's astronomical wire format is unchanged. Proposed Apache-2.0 licensing is still pending confirmation; no license grant or codec release is implied by the documentation publication.
