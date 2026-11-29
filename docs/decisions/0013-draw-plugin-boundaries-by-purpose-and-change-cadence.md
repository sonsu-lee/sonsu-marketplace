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

`writing` holds three language skills that adapt fixed upstream revisions;
they change mainly with those revisions, plus the local fixes recorded during
syncs. The planned skills are authored here and change with this repository's
own review results.

## Decision

Draw a plugin boundary where purpose or change cadence differs. A plugin
groups skills that serve one purpose and change for the same reason; a
locally authored workflow and an upstream adaptation are separate plugins even
when they handle the same material. A skill is one unit that a user or another
skill invokes. A genre, document type, or similar variant of one skill is a
conditional reference inside that skill. Language is not a plugin boundary.

`writing` therefore stays the language-editing and language-authoring
adaptation package and keeps its name. Existing genre references inside a
language skill stay in that skill's `references/`. Logic and structure checks
and the planned writing rules for genres and readers form new skills in a
separate package, `authoring`, created when its first skill is accepted. The
current rules are in the
[plugin-authoring procedure](../../CONTRIBUTING.md#adding-a-plugin).

## Rejected alternatives

- **One plugin per language:** installs would match a reader's language, but
  every shared rule would be copied into three packages, and one pass over a
  mixed-language document would need several packages.
- **Put every prose skill in `writing`:** one install, but upstream refreshes
  and locally authored rules would share one version and one provenance
  record, and a check that must leave the text unchanged would follow the
  adaptation's upstream cadence instead of this repository's review results.

## Consequences

Users who want both prose packages install two. Skills call across packages
only as optional dependencies and state what happens when the other package
is absent. Moving a skill between packages later is still a migration for
installed users, so the boundary is checked before a package is created. This
record governs new packages and new skills; it does not require re-splitting
an existing package.
