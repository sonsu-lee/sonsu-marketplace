# authoring

Check a document's logic and structure before someone reviews, signs, or
publishes it. The review is read-only: the document is never edited.

## Table of Contents

- [Install](#install)
- [Skills](#skills)
- [Usage](#usage)
- [Contributing](#contributing)
- [License](#license)

## Install

Register the marketplace using the [root guide](../../README.md#install), then:

```sh
omp plugin install authoring@sonsu-marketplace
codex plugin add authoring@sonsu-marketplace
claude plugin install authoring@sonsu-marketplace
```

No other package is required. When [development](../development/README.md) is
installed, its
[routing table](../development/skills/working-on-tasks/references/routing.md)
lists this package's skill and decides when it loads. Without it, invoke the
skill directly. Document types that have their own workflow keep it: when a
request also produces a decision record, plan, or PRD, that workflow runs first
and this review runs over the result. A review-only request reviews the
document as given.

Version 0.1.1 ships no agents. Package boundaries and the criteria for adding
an agent are in
[ADR-0013](../../docs/decisions/0013-draw-plugin-boundaries-by-purpose-and-change-cadence.md).

## Skills

| Skill | Use when |
| --- | --- |
| [`doc-review`](skills/doc-review/SKILL.md) | A decision record, plan, runbook, meeting note, release note, or essay needs its argument, order, and completeness checked without edits |

`doc-review` reports findings only. It does not rewrite passages, create files,
or apply copy-editing or genre rules; those belong to other passes.

## Usage

Ask for a logic and structure review of a specific document and say who reads
it. The reply carries a verdict, findings with line references and quotations,
and the checks that ran. Expect the document to stay unchanged.

This is not
[skill authoring](../development/skills/authoring-skills/SKILL.md): the
reviewer judges a document's argument, not an agent skill's instructions.

## Contributing

Pull requests are welcome; ask questions in
[GitHub Issues](https://github.com/sonsu-lee/sonsu-marketplace/issues). Follow
[the contributor guide](../../CONTRIBUTING.md), including plugin checks and the
routing table row every skill needs.

## License

[MIT](../../LICENSE) © sonsu-lee.
