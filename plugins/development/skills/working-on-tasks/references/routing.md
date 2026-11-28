# Routing table

Read this for prose work, or when no entry in the router's skill priority
list fits the request. It is the single index of this marketplace's skills: a
marketplace skill without a row here is treated as unused, and the `routing`
check enforces that. Other skills, including a project's own and ones the user
names, are chosen by their descriptions. The router's priority list decides
order and authority; this table decides which skill.

`auto` loads when the request matches. `request` loads only when the user asks
for it by name or by a phrase in its description. `via` loads from the skill
whose procedure names it, and also on request. A skill from a package that is
not installed is unavailable: say so and continue only independent work.

| Skill | Plugin | Use when | Loads |
| --- | --- | --- | --- |
| `working-on-tasks` | development | Starting or reclassifying work | auto |
| `brainstorming` | development | A feature or change needs a design | auto |
| `writing-plans` | development | Settled requirements, or a plan | auto |
| `executing-work` | development | Authorized implementation | auto |
| `debugging-code` | development | A bug, failure, or odd behavior | auto |
| `improving-codebase-architecture` | development | Architecture rework | auto |
| `domain-modeling` | development | Sharpening domain terms or an ADR | auto |
| `authoring-skills` | development | Creating or revising a skill | auto |
| `reviewing-code` | review | Reviewing code, tests, a diff, or a PR | auto |
| `writing-prd` | prd | An agreed discussion becomes a PRD draft | auto |
| `writing-adrs` | decisions | Assessing, drafting, or reviewing an ADR | auto |
| `writing-tickets` | tickets | Drafting or updating an issue or ticket | auto |
| `ponytail` | ponytail | Before inspecting code for a fix or review | auto |
| `ponytail-review` | ponytail | Change-review criteria in a review | via |
| `ponytail-audit` | ponytail | A whole-repository quality audit | via |
| `ponytail-debt` | ponytail | Listing `shortcut:` comments as debt | request |
| `ponytail-gain` | ponytail | Showing benchmark savings | request |
| `ponytail-help` | ponytail | Levels, skills, and commands | request |
| `grill-me` | grill | A plan or draft needs its purpose clarified | auto |
| `grilling` | grill | A stress test over dependent decisions | via |
| `grill-with-docs` | grill | An interview where repository docs matter | auto |
| `test-driven-development` | tdd | A feature, fix, or new test | auto |
| `designing-interfaces` | design | Designing or improving an interface | auto |
| `reviewing-designs` | design | Evaluating an existing design | auto |
| `designing-graphics` | design | Icons, illustration, visual identity | auto |
| `humanize-korean` | writing | Korean prose; see [Prose](#prose) | auto |
| `ce-noslop` | writing | English prose; see [Prose](#prose) | auto |
| `natural-japanese` | writing | Japanese prose; see [Prose](#prose) | auto |
| `managing-worktrees` | git | A requested isolated workspace | request |
| `naming-branches` | git | Choosing or checking a branch name | auto |
| `writing-commits` | git | Writing or amending a commit message | auto |
| `writing-pull-requests` | git | PR title, body, or publishing | auto |

Loaders from other skills, at this revision. A `via` row still loads from any
procedure that names it, so treat this list as a snapshot, not a gate:

- `domain-modeling`: also from `grill-with-docs` and
  `improving-codebase-architecture`.
- `grilling`: from `brainstorming`, `improving-codebase-architecture`,
  `grill-me`, `grill-with-docs`, or `writing-prd`.
- `ponytail-audit`: from `reviewing-code`.
- `ponytail-review`: from `reviewing-code`.

## Prose

- **Select by output language.** Use the language of the passage being
  written or edited, not the language of the request: Korean
  `humanize-korean`, English `ce-noslop`, Japanese `natural-japanese`. No
  language skill covers any other language; say so.
- **When.** Drafting, editing, or diagnosing prose in a document, or in an
  artifact whose skill tells you to read the matching language skill: pull
  requests, tickets, and review comments. Not for chat replies, commit
  messages, code, or merely answering in that language.
- **Order.** The document or artifact workflow first decides content,
  structure, required sections, and validated fields, and produces the
  complete draft. The language skill then edits that draft once, last, even
  when it was read earlier. It never changes template markers, validated
  titles, code, identifiers, commands, quotations, or numbers.
- **Mixed-language documents.** Apply each language skill only to passages in
  its language and leave the others unchanged unless asked. One language
  skill and one pass per passage; never stack two language skills on a
  passage.
- **Delegation.** When a worker that applies the language skill receives the
  prose, the delegating session does not apply the skill to it again.
- **Missing package.** If `writing` is not installed, say that no language
  skill ran and do not edit the prose in its place.
