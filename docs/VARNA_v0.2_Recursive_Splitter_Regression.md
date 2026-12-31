# Three-member recursive splitter regression

The following executable synthetic tests are in [test_recursive_splitter.py](../tests/test_recursive_splitter.py). These are structural test fixtures, not claims of Vedic attestations. A, B and C are licensed synthetic native sequences (three segments each). Each join must reproduce the exact native surface; the candidate layer never modifies RC2.

| Test | Input / condition | Assertions |
|---|---|---|
| RS-01 Left branching | (A+B)+C | One member group, left-branch tree kept, ordered A/B/C |
| RS-02 Right branching | A+(B+C) | One member group, right-branch witness kept, ordered A/B/C |
| RS-03 Dual-branch deduplication | left tree, right tree, duplicate left | One ordered-member hypothesis, two different bracket witnesses, no duplicate |
| RS-04 Single-vowel rejection | A leaf of native ID 25 alone | Not eligible as a recursive compound leaf; no synthetic phantom member. This is a scoped conservative parser restriction, not a general Sanskrit phonetic rule. |
| RS-05 Over-cap ambiguity | Nine distinct ordered member analyses for the same surface | At most eight groups returned in canonical order; explicit overflow / incomplete flag, not a selected parse. Exactly eight groups alone do not overflow the grouping unit. |

The parser itself separately caps search at eight tree witnesses per intermediate node, depth four and 48 native tokens. A cap reached during recursive search is marked conservatively; retained candidates may be incomplete even when fewer than eight member groups remain. No candidate set is asserted exhaustive. The five cases verify grouping, eligibility and limit logic; corpus traversal and exact tree replay are validated separately.
