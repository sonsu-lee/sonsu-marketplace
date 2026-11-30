# Release notes practices

This record covers how open source projects write release notes and changelog
entries, and the decision model behind the PR guidance. The sources are primary
documentation read on 2026-12-01. Process details for Node.js, React, and Vite
were confirmed only from their public pages.

## Two layers

<!-- markdownlint-disable MD013 -->
| Layer | Unit | Audience | Source |
| --- | --- | --- | --- |
| PR-time entry | A single change | Reviewers and release tooling | This PR |
| Release-time notes | The set of changes since the previous tag | Users | Fragments, merged PRs, or commits |
<!-- markdownlint-enable MD013 -->

One repository can use both layers: entries written at PR time become the input
for notes assembled at release time.

## How projects do it

### Kubernetes

The [PR
template](https://github.com/kubernetes/kubernetes/blob/master/.github/PULL_REQUEST_TEMPLATE.md)
contains a release-note block that is required for user-visible changes;
`/release-note-none` or `NONE` exempts a PR. The release-notes team classifies
entries by labels such as `kind/`, `release/api_change`, `release/deprecation`,
and `release/urgent`
([guide](https://www.kubernetes.dev/docs/guide/release-notes/)). `krel
release-notes` aggregates the PR blocks into JSON and markdown and feeds
relnotes.k8s.io ([KEP-1733](https://www.kubernetes.dev/resources/keps/1733)).
The [writing guidance](https://www.kubernetes.dev/docs/guide/release-notes/)
asks for past tense, an "action required" marker, the affected API, flag, or
feature, and a documentation link. Review has explicit criteria for asking a
rephrase: a missing purpose, no stated user impact, or grammar problems.

### Rust

Labels `relnotes`, `relnotes-perf`, and `finished-final-comment-period` make
triagebot open a tracking issue, where the PR author or team proposes the
release-note text ([Rust
Forge](https://forge.rust-lang.org/release/release-notes.html)). The release
team runs the `relnotes` tool, which groups entries under fixed headers:
Compatibility Notes, Library, Stabilized APIs, Const Stabilized APIs, Rustdoc,
Language, Compiler, Platform Support, Internal Changes, and Other. The result
goes into `RELEASES.md` through a PR. The blog post is a separate process, and
the release team decides on it.

### Curated, blog-first projects

Node.js release posts lead with a `Notable Changes` section
([example](https://nodejs.org/en/blog/release/v26.13.1)), and the [release
working group](https://github.com/nodejs/Release) owns the process. The [React
blog](https://react.dev/blog) is the official source for release notes and
deprecations, and the repository keeps a `CHANGELOG.md`. Vite publishes a
CHANGELOG ([releases](https://vite.dev/releases)) and announcement posts such as
[Vite 8](https://vite.dev/blog/announcing-vite8). That announcements are written
for notable releases is an inference from the published posts, not a stated
rule.

## Tool families

<!-- markdownlint-disable MD013 -->
| Tool | Source of truth | Where the author writes | Notable constraint |
| --- | --- | --- | --- |
| [Changesets](https://changesets.dev/guide/technical-decisions) | Human-written Markdown change-intent file committed with the PR | Changeset file with explicit major, minor, or patch | Survives squash and history rewrites; focused on monorepos |
| [Towncrier](https://towncrier.readthedocs.io/en/stable/tutorial.html) | News fragment file per PR | Fragment file | Configuration and CI can require it; [aiogram's workflow](https://github.com/aiogram/aiogram/blob/dev-3.x/.github/workflows/pull_request_changelog.yml) skips only with a `skip news` label; the changelog is rendered at release time |
| [release-please](https://github.com/googleapis/release-please) | Conventional Commits | Commit messages; `BEGIN_COMMIT_OVERRIDE` in a merged PR body replaces its generated entry | Maintains a Release PR that accumulates changes; merging it writes the changelog, tags, and creates the GitHub Release; squash merges recommended |
| [semantic-release](https://semantic-release.org/foundation/how-it-works) | Commit types | Commit messages | `fix` gives patch, `feat` gives minor, a `BREAKING CHANGE` footer gives major; runs fully in CI |
| [git-cliff](https://git-cliff.org/docs/configuration/git) | Commit messages | Commit messages | Configurable regex `commit_parsers` and templates |
| [GitHub generated release notes](https://docs.github.com/en/repositories/releasing-projects-on-github/automatically-generated-release-notes) | Merged PRs since the previous tag | PR titles and labels | Lists contributors and a full-changelog link; `.github/release.yml` creates categories by label and excludes labels or authors |
<!-- markdownlint-enable MD013 -->

## Recurring rules

- Keep surfaces separate. A changelog is a curated list of notable changes;
  upgrade guides and announcements are separate documents. [Common
  Changelog](https://common-changelog.org/) says a changelog is not a blog or a
  detailed upgrade guide, and [Keep a
  Changelog](https://keepachangelog.com/en/1.1.0/) warns against using
  commit-log diffs.
- Capture user-visible changes at PR time when the repository has a fragment or
  block mechanism, because the context is lost by release time.
- Classify with fixed labels or commit types instead of free-text grouping, so
  generation is reproducible.
- Remove noise by documented rules. Kubernetes needs no note for tests, build
  infrastructure, or fixes to unreleased bugs; Common Changelog excludes
  dotfiles, development-only dependencies, and formatting, but keeps refactors
  and supported-runtime changes.
- State impact: what changed, who is affected, whether action is required, the
  affected API, flag, or feature, and a link to further information.
- Treat publishing as a separate authority from writing or merging a PR.

## Decision model

<!-- markdownlint-disable MD013 -->
| Axis | Options |
| --- | --- |
| Authoring time | PR time; release time |
| Source of truth | Human summary; commit or PR metadata |
| Surface | CHANGELOG; GitHub Release; announcement and upgrade guide |
| Publish authority | PR merge; release publication |
<!-- markdownlint-enable MD013 -->

1. Detect the repository mechanism.
2. Classify whether the change is user-visible.
3. Choose the surface.
4. Write at the earliest point the repository supports.
5. Verify against the diff or tag range.
6. Publish only with separate authority.

Prefer the repository's existing mechanism and conventions over any default in
this record.

## Adoption in this marketplace

`writing-pull-requests` gains a conditional reference for PR-time entries only.
Release-level notes are not implemented: this repository has no release process,
with no tags, no changelog file, and no release workflow. This research record
is not an operational rule.

## Limits

Process details for Node.js, React, and Vite were confirmed only from public
pages. The record includes no maintainer interviews or quality measurements, and
it is not an exhaustive survey of the ecosystem.

## Sources

- [GitHub: Automatically generated release
  notes](https://docs.github.com/en/repositories/releasing-projects-on-github/automatically-generated-release-notes)
- [Kubernetes: Release notes
  guide](https://www.kubernetes.dev/docs/guide/release-notes/)
- [Kubernetes: KEP-1733](https://www.kubernetes.dev/resources/keps/1733)
- [Kubernetes: PR
  template](https://github.com/kubernetes/kubernetes/blob/master/.github/PULL_REQUEST_TEMPLATE.md)
- [Rust Forge: Release
  notes](https://forge.rust-lang.org/release/release-notes.html)
- [Node.js release working group](https://github.com/nodejs/Release)
- [Node.js v26.13.1 release post](https://nodejs.org/en/blog/release/v26.13.1)
- [React blog](https://react.dev/blog)
- [Vite releases](https://vite.dev/releases)
- [Announcing Vite 8](https://vite.dev/blog/announcing-vite8)
- [Changesets: Technical
  decisions](https://changesets.dev/guide/technical-decisions)
- [Towncrier tutorial](https://towncrier.readthedocs.io/en/stable/tutorial.html)
- [aiogram: Changelog fragment
  workflow](https://github.com/aiogram/aiogram/blob/dev-3.x/.github/workflows/pull_request_changelog.yml)
- [release-please](https://github.com/googleapis/release-please)
- [semantic-release: How it
  works](https://semantic-release.org/foundation/how-it-works)
- [git-cliff: Git configuration](https://git-cliff.org/docs/configuration/git)
- [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/)
- [Common Changelog](https://common-changelog.org/)
