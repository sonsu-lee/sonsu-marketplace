# Sources

## Reused text

[Writing Good Tests][good] is adapted from `obra/superpowers` at revision
`22f0b463e7a5e579904dd6211a520321035526f7`. See
[THIRD-PARTY-LICENSES](THIRD-PARTY-LICENSES) for Jesse Vincent's MIT notice.

Changes from upstream: the test-cycle framing is removed and replaced by the
[red proof](skills/verifying-changes/references/red-proof.md) requirement; the
mutation paragraph keeps the mental check as a fallback and defers the
executable probe to red proof; section headings are descriptive rather than
repeating two gate functions.

[Test selection](skills/verifying-changes/references/test-selection.md),
[red proof](skills/verifying-changes/references/red-proof.md), the
[decision catalog](skills/verifying-changes/references/decision-catalog.md),
and the [skill](skills/verifying-changes/SKILL.md) are original to this
repository.

## Design references

These informed the catalog, the red-proof procedure, and the decision to
require no per-case approval. They are evidence and design input, not
authority over a consuming project.

- Birgitta Böckeler, [TDD inside the agent loop: theater or actual
  value?][fowler]. Small blind comparison: no quality advantage for TDD inside
  the agent loop, weaker design in the TDD runs, three to eight times the
  tokens, and agents skipping or faking the red step. Basis for replacing a
  process requirement with an outcome check.
- Dan Luu, [How well do agents use test and verification
  techniques?][luu]. Instructing an agent to apply a named technique mostly
  produces superficial use, while outcome checks and risk-area targeting
  perform better. Basis for keeping the catalog short and evidence-bound.
- Mohammadali Charoosaei, Cedric Richter, Mike Papadakis, [On the Risks of
  using LLM-Generated Tests for Regression Testing][arxiv]. Tests derived from
  the implementation enforce faults more often than they reveal them, and those
  tests persist. Basis for deriving expected values from the contract and for
  keeping exemption decisions explicit.
- Paul Hammant, [Red-Green-Refactor Moves Into the Harness][hammant]. Proposal
  to recover the red step as a harness check. Basis for the red-proof
  procedure, including the refactor exemption and the weak-red caveat.
- Ivett Ördög, [Approved Scenarios][approved]. Approval files reviewed as a
  diff. An alternative for teams that want a human-readable oracle; out of
  scope here.

[fowler]: https://martinfowler.com/articles/exploring-gen-ai/tdd-in-the-agent-loop.html
[luu]: https://danluu.com/agentic-testing/
[arxiv]: https://arxiv.org/html/2610.11835v1
[hammant]: https://paulhammant.com/2026/10/14/red-green-refactor-moves-into-the-harness/
[approved]: https://lexler.github.io/augmented-coding-patterns/patterns/approved-scenarios/
[good]: skills/verifying-changes/references/writing-good-tests.md
