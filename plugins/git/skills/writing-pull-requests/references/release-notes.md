# Release notes in a pull request

Read when the repository requires a release note, changelog fragment, or
changelog entry with the PR, or when the user asks for the PR's release-note
content.

This covers what one PR contributes. Notes for a whole release — a version
section or announcement covering many PRs — are separate work; do not assemble
them from inside one PR's body.

## Follow the repository first

- Find the mechanism: a PR template section, a `changeset`, a `changelog.d/`
  or news fragment, a `CHANGELOG.md` `Unreleased` entry, labels, or a bot check.
- Match its format, category names, tense, and label values. Existing entries
  are the authority; this reference supplies defaults, not a replacement.
- When the repository has no convention, use the Keep a Changelog categories
  `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, and `Security`; write
  one imperative sentence per change and prefix incompatible changes with
  `**Breaking:**`.
- Generation tools group entries by labels or commit types. Fix the label or
  type instead of regrouping free text.

Writing a fragment or changelog file, setting a label, or changing a commit
type is more than the description. Do it only when the request or an existing
approval covers it; otherwise report what the repository still requires.

## Decide whether the PR needs an entry

Needs an entry: user-visible behavior; CLI, API, UI, or configuration changes;
output format changes; deprecations or removals; metrics changes; dependency
changes that affect users; security fixes; warnings; a fix to a known issue.

Needs none: tests, build infrastructure, development-only dependency bumps,
fixes to unreleased bugs, and documentation-only changes unless the repository
requires them.

When the repository provides an explicit no-note marker such as `NONE`, a
`release-note-none` label, or a skip label, use it. Do not leave the required
block empty.

## Write the entry

One entry per user-visible change. State:

- what changed, in the tense and mood the repository uses (Kubernetes asks for
  past tense; Common Changelog asks for the imperative mood);
- who is affected and whether action is required;
- the affected API, flag, command, field, or feature by name;
- a link to upgrade or reference documentation when action is required;
- breaking changes and deprecations explicitly, even when the entry is short.

Do not narrate implementation, files, or review history. Do not claim behavior
the diff does not contain. Do not repeat the ticket's motivation.

## Breaking changes and deprecations

- Name what becomes incompatible and for whom.
- Link the upgrade guide or announcement the repository already has; do not
  write one here. When none exists, report the gap instead of inventing a link.
- Classify the entry by what the diff does. Report a removal without a prior
  deprecation to the user instead of writing a deprecation the diff did not
  make.

## Verify

- The entry matches the user-visible effect of the diff, not its title.
- Breaking changes and deprecations are present.
- Named identifiers match the code.
- Links resolve.
- The repository's check accepts the entry: fragment or changelog entry
  present, label set, or block not empty.

## Gotchas

- With squash merges and commit-derived tools, the PR title or commit message
  becomes the generated entry. Fix the title, or use the tool's override
  mechanism, instead of writing a second copy.
- GitHub generated notes list merged PRs, and `.github/release.yml` decides the
  categories from labels. Adding the right label can be the whole fix.
