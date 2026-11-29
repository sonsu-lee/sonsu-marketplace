# Provenance and adaptation record

Read when auditing, updating, or explaining this adaptation of
[im-not-ai][upstream] at commit `745ee8c0892208153b7ce83ff678a25c7dd34fd2`,
under the bundled [MIT license](../LICENSE). It is not needed to edit prose.

The portable workflow comes from `codex/skills/humanize-korean/SKILL.md` and its
roles; actual helpers come from root `scripts/`, not Codex wrapper scripts.

Adaptations: English instructions with Korean examples; all Korean prose is
eligible, including technical documents; exact span and terminology protections;
caller-owned temporary runs; installed-relative runtime imports. The complete
85-pattern diagnostic index and its operational taxonomy conditions are
consolidated in `diagnosis-rules.md`; quick rules retain the upstream selected
subset. Research history, release/build tooling, client configuration, web
service specifications, and development experiments are not runtime resources.

The adaptation also distinguishes numbered procedures from referenced `N)` and
`[N]` footnote definitions in preparation and fidelity checks, so runbook steps
remain editable. Fidelity retains signed numeric values and attribution for
all supported quote delimiters. Summary exclusion is shared by the gates and
limited to complete terminal metadata outside code examples. Unit expressions
remain part of direct semantic review rather than a new unit-parsing subsystem.

[upstream]: https://github.com/epoko77-ai/im-not-ai/tree/745ee8c0892208153b7ce83ff678a25c7dd34fd2

## Sync record: 2026-11-29

Reviewed the upstream commits after `b37e0206` that touch the workflow or the
shared rule documents. `codex/skills/humanize-korean/references` is a symlink to
`skills/humanize-korean/references`, so rule edits arrive through that path.

- `1dff4c71` gate fix (하였체 false positive): adopted in `scripts/checks.py` and
  `tests/test_korean_hayeot.py`.
- `745ee8c0` F-5 prescription: adopted in `references/quick-rules.md` and
  `references/diagnosis-rules.md`.
- `289f9bb` E-5 prescription: excluded **by the decision-maker's choice on
  2026-11-29**, not by oversight. Upstream withdrew "compress into a shorter
  modifier" because it creates A-18 long left modifiers; the local E-5 keeps
  that sentence, so a long comma segment can still trigger an A-18 pattern.
  Revisit when A-18 handling is decided.
- `b84282a3` rewriting-playbook example: **outside this pin** (two commits
  after `745ee8c0`); not reviewed here, and this adaptation ships no
  `rewriting-playbook.md`.
- `f825a366` lexicon layer (`lexical_layer.py`, `prepare_monolith_input.py`):
  excluded; the lexicon layer is a new gate contract, deferred to a separate
  decision.
- other taxonomy edits and `humanize-scan`: excluded. The taxonomy content this
  adaptation carries lives in `diagnosis-rules.md`; only its F-5 prescription
  was taken, and `humanize-scan` is not shipped.

The pin names the last reflected commit, not a claim that every upstream change
was adopted; the exclusions above are part of this record.
