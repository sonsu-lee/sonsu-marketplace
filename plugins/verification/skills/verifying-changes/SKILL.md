---
name: verifying-changes
description: >-
  Use before editing code or tests that change behavior or refactor it:
  declare the change kind, classify each changed behavior, and prove new
  tests can fail. Also use when a plan must classify its changed behaviors,
  or when adding or changing a test. Not for choosing a design, reviewing a
  diff, or investigation.
license: MIT
---

# Verifying changes

Ship the checks a change needs, and no more. Two decisions settle it:

1. Does this changed behavior get a test, or a recorded exemption?
2. Can each new test fail against the code it is meant to protect?

Record both at completion. This skill fixes no implementation order: design
first, code first, and test first are all allowed.

## Declare the change kind

Write this line before classifying anything:

```text
change-kind: behavior | refactor | tests | non-code
```

- `behavior`: a caller-visible result, error, side effect, ordering, or timing
  rule changes. Run the whole procedure.
- `refactor`: identical observable results on every reachable path. Add no
  tests, and show the suite green before and after. A test edited during a
  refactor is contract drift: justify it or escalate.
- `tests`: only a check is added or corrected for an existing contract. No
  production code changes; red proof breaks the covered lines instead.
- `non-code`: human prose, data, configuration, or assets. Record the reason
  and stop; the rest of this skill does not apply. Instructions an agent
  consumes are not human prose: a skill, prompt, or hook change is `behavior`,
  verified at the consumer boundary.

A change that mixes kinds is split, or declared `behavior` and classified as
one.

## List the changed behaviors

Read the diff to find what callers can now observe differently: results,
errors, side effects, ordering, timing. Read the approved plan, specification,
or existing contract to decide what each result must be. A result only the
implementation reveals is not a behavior yet; it is escalation 3 below.

## Classify each behavior

The decision catalog is the whole policy. Apply it; do not invent a reason
outside it.

- **T1: the contract fixes the result.** An observable result is new or
  different, a bug fix included. Test required. Evidence: the contract clause;
  for a bug, the pre-fix failure.
- **X1: the boundary already rejects it.** An entry boundary rejects the input.
  Exempt. Evidence: the rejecting check and its location.
- **X2: the value is not stable.** The exact value depends on the clock,
  randomness, or an external service. Exempt, exact value only. Evidence: the
  invariant asserted instead, or why none is.
- **X3: delegation without a decision.** Pure delegation adds no branch,
  default, or transformation. Exempt. Evidence: the callee's existing test.
- **X4: not logic.** Human prose, data, configuration, or assets. Exempt.
  Evidence: the path contains no executed logic. Agent-facing instructions are
  behavior, not X4: verify them at the consumer boundary as X6.
- **X5: outside the contract.** Log wording, output format, internal fields.
  Exempt, and do not assert it. Evidence: proof the contract leaves it open.
- **X6: the suite cannot run it.** An OS, browser, hardware, or agent-host
  surface. Exempt. Evidence: the manual check performed; in a plan, the check
  you will perform.

Three rules keep the catalog honest:

- **Evidence, not labels.** A row without its evidence cell fails the record;
  an exemption is a claim someone can verify in seconds.
- **X5 yields to the contract.** When approved material fixes a format, such as
  an audit log or a downstream parser's input, that row is T1.
- **Reuse before adding.** When an existing check already catches the break,
  cite it under T1 instead of writing another. X2 exempts an exact value, never
  an invariant that an injected clock, source, or fixed seed makes stable.

## Escalate only four situations

Ask once, before proceeding, when:

1. no row describes the situation;
2. a test would be weakened or deleted;
3. an expected value is absent from approved material;
4. the contract itself must change.

Ask for one row at a time. Everything else is applied and recorded, not
approved case by case. Approved material, such as a plan, a specification, an
existing contract, or a reported expected result, supplies the values its rows
cite.

## Prove the new tests bite

For each new or changed test on a `behavior` change, accept either an
assertion failure observed before the implementation, with its command and
message, or the run below. Prefer the observation where the host cannot
create a worktree, such as a sandbox that protects `.git`; it is cheaper proof,
not a fallback. Run red proof once for the change, before the
independent review, against the revision the change started from, and report
the result with the change: a reviewer who cannot see it cannot check it. A
new interface may fail there only because it is absent; record that as
interface red, and prefer a consumer-level check where one exists.
[Red proof][red] gives the commands and the remaining verdicts.

Red proof uses Git. Creating or removing the worktree needs the same authority
as any other Git action: ask before the first one when the host or project
does not already allow it, and report `unverified` when it cannot run.

A test that still passes with the production change removed protects nothing,
however it was written. Mutation testing, where the project already has it, is
a probe on changed files only; [red proof][red] says how to read a survivor.
Never turn a mutation score or a coverage number into a pass threshold.

## Record the result

The completion report or pull request carries:

```text
change-kind: behavior

| behavior | class | decision | evidence |
|----------|-------|----------|----------|
| ...      | ...   | ...      | ...      |

red proof: <command> → failed before the change, passed after
```

Keep the table to the behaviors the change touches. The record reports each
exemption's evidence and the red-proof result, not whether every branch has a
test.

## Plan-only requests

Stop after the classification: deliver the table with each class and its
evidence, and report any escalation. Red proof and the completion record
belong to implementation. Approval of a plan that carries this table covers
its classified rows.

## Constraints

- Never edit an expected value so a check passes. A wrong expectation is a
  contract question, not a test question.
- Assert only what the contract fixes. Extra precision is a future failure, not
  extra safety.
- Keep test-only helpers in test utilities, never on production types.
- A skipped behavior is a finding, not a silent omission: report it.
- This skill grants no permission to edit, run, delete, or commit. Host,
  project, and user permissions still apply.

## References

- [Decision catalog][catalog]: examples per class, repository deltas, and the
  escalation wording. Read it when a row is ambiguous, when a repository
  defines its own classes, or when you are about to escalate.
- [Test selection][selection]: which inputs, which level, and what to leave
  out. Read it while listing behaviors.
- [Red proof][red]: reddening, verdicts, mutation. Read it before the
  independent review.
- [Writing good tests][good]: oracle, mock, and assertion rules. Read it before
  writing or changing a test.

[red]: references/red-proof.md
[selection]: references/test-selection.md
[good]: references/writing-good-tests.md
[catalog]: references/decision-catalog.md
