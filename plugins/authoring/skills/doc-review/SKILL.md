---
name: doc-review
description: >-
  Review a document's logic and structure without editing it. Use for a
  decision record, plan, runbook, meeting note, release note, essay, or other
  prose whose argument, order, or completeness needs checking. Not for code,
  copy editing, or writing a document.
license: MIT
---

# Document logic review

Layer 1 of prose work: does the argument hold, and does the structure serve
its reader? The document is evidence. Report findings; never change it.

## First screen

- **Purpose:** find where a document's reasoning or shape fails its reader.
- **Scope:** claims and their support, contradictions, unstated premises,
  order, redundancy, conclusion placement, and reader fit.
- **Output:** a verdict and line-referenced findings in the reply.
- **Layer:** 1 (logic and structure). Layer 2 genre rules and layer 3 copy
  editing are other skills; this one does not perform them.

## Scope

In scope: whether each claim has support in the document, whether claims
contradict each other, whether a conclusion rests on a premise the document
never states, whether a reader can follow the order, whether material repeats
or arrives too late, and whether the stated reader can act on what the
document says.

Out of scope: wording, tone, style, register, translation, length, formatting,
template or field compliance, and whether the decision itself is right. Do not
restate a rejected finding as a style complaint.

## Procedure

1. Name the document type, the reader or decision-maker, and what that reader
   must accept or do after reading it. Keep this to one line; do not ask the
   user for the answer.
2. Read the whole document before reporting. Take line numbers from the file
   as it is, counted from 1, and keep them stable across the report.
3. Apply the checks in [rules.md](references/rules.md). Record each finding
   with its severity, the line or line range, an exact quotation from that
   line, and the effect on the reader.
4. Report with the format below, in the language of the request. The document's
   language does not decide the report language.

Do not load a language skill, a style skill, or a genre workflow. Content
review is not copy editing, and a finding about wording belongs to another
pass. When the document's type has its own artifact skill, that skill runs
first: it produces or assesses the document, and this skill reviews the result
last. The same order applies when only a review is requested.

## Invariants

- The document is unchanged: no edits, no rewritten passages, no suggested
  replacement text beyond the finding.
- No files are created, and no state is written beside the document. The reply
  is the whole output.
- Every finding cites at least one line, and the quotation is text that occurs
  on a cited line. A finding you cannot cite is dropped, not softened.
- Do not invent document content. If the document only implies a premise, say
  that it is unstated and cite the line that depends on it.
- Cover the document: name the sections you examined and any section you
  skipped, with the reason. A review that silently reads one part is not a
  review.
- No question to the user, no offer to fix, no follow-up task. Report and
  stop.

## Report format

```markdown
## Verdict
Sound, sound with fixes, or unsound, in one line, with the reason.

## Findings
1. [High|Medium|Low] lines 42-43: "exact quoted text"
   What fails and what the reader loses.

## Checked
Which checks ran, how many findings were confirmed against the document, the
sections examined or skipped, and any premise you supplied that the document
does not state. Say what was out of scope.
```

Order findings by effect on the reader. A document with no finding gets the
verdict line and the checked line, not invented findings.
