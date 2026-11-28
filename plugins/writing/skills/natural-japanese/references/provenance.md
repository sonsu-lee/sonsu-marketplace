# Provenance and adaptation record

Read when auditing, updating, or explaining this adaptation of
[coji/natural-japanese][source] at commit
`e30330541d94dd8c93b298d883d25c49826923f6`, under the exact upstream
[MIT license](../LICENSE), copyright 2026 coji. It is not needed to edit prose.

Instructions and supporting guides are translated into English while keeping
Japanese examples and linguistic distinctions. The runtime retains upstream
detectors, Japanese diagnostic text, and dependency ranges. Local fixes exclude
fenced examples from structural statistics and keep document-wide findings
stable across baseline comparisons without changing detector thresholds.
This adaptation removes client-specific metadata, resolves resources relative
to the installed skill, makes runner failures explicit, and preserves technical
prose eligibility. It omits upstream `semantic.py` and `exp` diagnosis (an
optional approximately 1 GB model download), corpus calibration, development
checks, release/install scaffolding, and benchmark fixtures. No remaining
workflow invokes those omitted components.

[source]: https://github.com/coji/natural-japanese/tree/e30330541d94dd8c93b298d883d25c49826923f6/skills/natural-japanese

## Sync record: 2026-11-29

Every upstream commit that touched this skill between
`03bc944a0c4a9f0b2a66eab065b30de5c529bf08` and
`e30330541d94dd8c93b298d883d25c49826923f6` (19 commits, merge included) was
reviewed and given one decision. The pin advances to the newer commit; the
exclusions below are part of this record, so the pin does not claim that every
upstream change was adopted.

- `e303305` (2026-11-04) — Merge of v1.6.5; the content arrives through the
    commits below
- `81eb228` (2026-11-04) — Adopted: `scripts/lint.py` (wago nominalization),
    `references/paragraph-review.md`, `references/finishing.md` (apply the
    concrete-meaning check to the reply given to the user), and the
    `test_japanese_nominalization.py` case under the plugin-root `tests/`
- `614cead` (2026-10-31) — Excluded: the `critical-thinking` delegation
    sentence. This marketplace ships no such skill, and
    the layer-1 review skill planned in §3-2 will own that request
- `94f8d16` (2026-10-28) — Adopted: `references/paragraph-review.md` (bracket
    content moves into the preceding sentence)
- `5e3fe13` (2026-10-28) — Adopted: `references/paragraph-review.md` keeps an
    essay's aside bracketed as part of the narrator's voice
- `699ba6f` (2026-10-28) — Adopted: `scripts/lint.py` (sentence-in-parenthesis
    reading load), `references/readability.md`
    (90-character threshold),
    `tests/test_japanese_sentence_in_paren.py`
- `8d5a5be` (2026-10-28) — Covered: `references/writing-principles.md` forbids
    inventing a relation when unpacking
- `56b8b53` (2026-10-28) — Adopted: `references/paragraph-review.md`
    (parentheses holding a sentence, a list, or a naming decision),
    `references/writing-principles.md` (comma-free parenthesis),
    `references/doctypes/guide.md` (comma-free reason, glossary condition),
    `references/doctypes/memo.md`
- `86cca92` (2026-10-27) — Adopted: `references/paragraph-review.md` (keep
    common loanwords)
- `8c1e88e` (2026-10-27) — Adopted: `references/paragraph-review.md` (wago over-
    opening direction)
- `842a946` (2026-10-27) — Adopted: `scripts/lint.py`, `scripts/paragraphs.py`;
    wording through the English adaptation
- `9d3fd3b` (2026-10-24) — Adopted: `references/paragraph-review.md` (never
    reword for taste; fix unresolved wording outside
    lint)
- `1796f15` (2026-10-24) — Adopted: `references/diagnose.md`
    (重大/警告/情報 severity labels), `references/doctypes/guide.md`
    (lookup headings, glossary condition), `references/doctypes/memo.md`
    (a name must convey its content), `references/manual-checklist.md`
    (translation-like candidates when the script is unavailable). Its
    repository-wide prose cleanup is not reflected
- `ee007f5` (2026-10-22) — Adopted: `references/writing-principles.md` (name
    things as the field names them; keep working names and coined names out of
    the reader's view)
- `193b608` (2026-10-22) — Adopted: `scripts/*` descriptions. The style
    profile template already carried the conditional "only when the user asks"
    wording in this English adaptation, so it is Covered, not changed.
    `scripts/calques.py` arrives with `b2d1d34`
- `717d8e0` (2026-10-22) — Adopted: `references/paragraph-review.md` (deviation
    from the field's term, not "literal English")
- `10bea80` (2026-10-22) — Excluded: removes an upstream reader-check subagent
    role that this adaptation never had
- `70e6e6a` (2026-10-21) — Adopted: `references/writing-principles.md` (field
    names in principle 4)
- `b2d1d34` (2026-10-21) — Adopted: `scripts/calques.py`,
    `references/finishing.md`, `references/runtime.md`, and the
    `test_japanese_calques.py` case under the plugin-root `tests/`

Deviations from upstream code in this sync: `scripts/calques.py` keeps the
upstream detector but tracks fences by character and run length, so an example
inside a longer fence counts as code and mermaid diagrams are still scanned;
`scripts/lint.py`'s `detect_sentence_in_paren` reads the fenced-and-comment
masked text instead of toggling on any fence line, so nested fences and unclosed
comments inside fences behave like the rest of this adaptation.

Local adaptations kept during the sync: English instructions with Japanese
examples, fenced examples excluded from structural statistics with stable
baseline identity, installed-relative script paths, explicit runner failures,
technical-prose eligibility, and the omitted components listed above.
`scripts/textcore.py` keeps this adaptation's added masked-character count and
English docstrings; the only upstream edit in this range is one Japanese
docstring line, which is applied here for parity.
`scripts/lint.py` keeps two local behaviours the upstream file does not have:
the structural detector masks fenced code and comments itself and divides by
visible characters, and the extra baseline-identity categories.
