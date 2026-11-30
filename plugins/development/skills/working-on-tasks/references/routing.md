# Routing table

Read this for prose work, document review, or when no entry in the router's
skill priority list fits the request. It is the single index of this
marketplace's skills: a marketplace skill without a row here is treated as
unused, and the `routing` check enforces that. Other skills, including a
project's own and ones the user names, are chosen by their descriptions. The
router's priority list decides order and authority; this table decides which
skill.

`auto` loads when the request matches. `request` loads only when the user asks
for it by name or by a phrase in its description. `via` loads where a skill's
procedure names it, under that procedure's conditions, including this router's
priority list, or when the user asks for it by name. A skill from a package
that is not installed is unavailable: say so and continue only independent
work.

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
| `doc-review` | authoring | Logic and structure of a doc, not a skill | auto |
| `reviewing-code` | review | Reviewing code, tests, a diff, or a PR | auto |
| `writing-prd` | prd | An agreed discussion becomes a PRD draft | auto |
| `writing-adrs` | decisions | Assessing, drafting, or reviewing an ADR | auto |
| `writing-tickets` | tickets | Drafting or updating an issue or ticket | auto |
| `ponytail` | ponytail | Before code changes and investigations | auto |
| `ponytail-review` | ponytail | Change-review criteria in a review | via |
| `ponytail-audit` | ponytail | A whole-repository quality audit | via |
| `ponytail-debt` | ponytail | Listing `shortcut:` comments as debt | request |
| `ponytail-gain` | ponytail | Showing benchmark savings | request |
| `ponytail-help` | ponytail | Levels, skills, and commands | request |
| `grill-me` | grill | A plan or draft needs its purpose clarified | auto |
| `grilling` | grill | A stress test over dependent decisions | via |
| `grill-with-docs` | grill | An interview where repository docs matter | auto |
| `verifying-changes` | verification | Feature, fix, refactor, or test | auto |
| `test-driven-development` | tdd | Deprecated; see verification | request |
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

## Prose

- **Select by output language.** Use the language of the passage being
  written or edited, not the language of the request: Korean
  `humanize-korean`, English `ce-noslop`, Japanese `natural-japanese`. No
  language skill covers any other language; say so.
- **When.** Drafting, editing, or diagnosing prose in a document, or in an
  artifact whose skill tells you to read the matching language skill: pull
  requests, tickets, and review comments. Not for chat replies, commit
  messages, code, or merely answering in that language.
- **Order.** For a writing or editing request, the document or artifact
  workflow first decides content, structure, required sections, and validated
  fields, and produces the complete draft. The language skill then edits that
  draft once, last, even when it was read earlier. It never changes template
  markers, validated titles, code, identifiers, commands, quotations, or
  numbers. A diagnosis-only request reports findings only: it does not rewrite
  or produce a revised draft.
- **Mixed-language documents.** Apply each language skill only to passages in
  its language and leave the others unchanged unless asked. One language
  skill and one pass per passage; never stack two language skills on a
  passage.
- **Delegation.** When a worker that applies the language skill receives the
  prose, the delegating session does not apply the skill to it again.
- **Missing package.** If `writing` is not installed, say that no language
  skill ran and do not edit the prose in its place.

## Document review

`doc-review` reviews a document that exists; it does not produce one. Run it
when the request asks for a logic or structure review. When the same request
also produces or edits the document, that work runs first and `doc-review`
reviews the result.

- **Decision record.** When `decisions` is installed, `writing-adrs`
  assessment runs first and reports; it does not edit the record for a
  review-only request. `doc-review` then reviews the record as given, and the
  assessment score does not block that review. Without `decisions`, say the
  assessment did not run.
- **Plan or PRD.** `writing-plans` and `writing-prd` have no review-only
  assessment mode, so review the document as given. When the request also
  produces or revises the plan or PRD, that workflow runs first and
  `doc-review` reviews the result.
- **Language editing.** The language skill remains the last editing pass. When
  a request asks for both, edit the prose first and run `doc-review` on that
  revision, so its line references describe the document it read.
  `doc-review` does not load a language skill.
- **Missing package.** If `authoring` is not installed, say that no logic
  review ran; do not substitute an ad-hoc review or read the skill from
  another package, checkout, or path.
