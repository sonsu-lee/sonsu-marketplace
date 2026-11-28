# Draw plugin boundaries by purpose and change cadence

- Date: 2026-11-29
- Status: accepted
- Decision-makers: sonsu-lee

## Context

The marketplace has been re-split twice: workflow plugins into six packages
([#108](https://github.com/sonsu-lee/sonsu-marketplace/pull/108)) and product
and interview skills into topic packages
([#122](https://github.com/sonsu-lee/sonsu-marketplace/pull/122)). Each split
sent installed users through the
[package migration](../../README.md#migrating-existing-installations). The
next additions are prose work beyond copy editing: a logic and structure
check, and writing rules per genre and reader. They could join `writing`,
form one package per language, or form their own package, and no record says
which.

`writing` holds three language skills that are adaptations of fixed upstream
revisions and change when upstream changes. The planned skills are authored
here and change with this repository's own review results.

## Decision

Propose drawing a plugin boundary where purpose or change cadence differs. A
plugin groups skills that serve one purpose and change for the same reason; a
locally authored workflow and an upstream adaptation are separate plugins even
when they handle the same material. A skill is one unit that a user or another
skill invokes. A genre, document type, or similar variant of one skill is a
conditional reference inside that skill. Language is not a plugin boundary.

`writing` therefore stays the copy-editing package and keeps its name. Logic
and structure checks and writing rules go to a separate package, `authoring`,
created when its first skill is accepted. The current rules are in the
[plugin-authoring procedure](../../CONTRIBUTING.md#adding-a-plugin).

## Rejected alternatives

- **One plugin per language:** installs would match a reader's language, but
  every shared rule would be copied into three packages, and one pass over a
  mixed-language document would need several packages.
- **Put every prose skill in `writing`:** one install, but upstream refreshes
  and locally authored rules would share one version and one provenance
  record, and a check that must leave the text unchanged would sit beside
  editors that rewrite it.

## Consequences

Users who want both prose packages install two. Skills call across packages
only as optional dependencies and state what happens when the other package
is absent. Moving a skill between packages later is still a migration for
installed users, so the boundary is checked before a package is created.
