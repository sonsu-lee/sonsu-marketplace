# Decision catalog details

The table in [the skill](../SKILL.md#classify-each-behavior) is the policy.
This file adds examples, repository deltas, and the wording for the four
escalations. Read it when a row is ambiguous, when a repository defines its
own classes, or when you are about to escalate.

## Examples

### T1: contract fixes the result

- "A blank email is rejected with `Email required`." The contract fixes the
  input, the result, and the message.
- "Retry stops after three attempts." The count is contract; the interval is
  X2.
- A bug fix carries the pre-fix failure as evidence. The failing assertion
  names the wrong result, not a missing symbol or a changed signature.

### X1: the boundary already rejects it

- A parser branch for `None` that no caller reaches, because the entry point
  converts it first. The branch is a deletion candidate, not a test candidate.
- A value from an old client that the domain rejects is still a legitimate API
  case: that boundary is reachable, so it is T1.

### X2: the exact value is not stable

- Retry interval, timeout duration, generated identifier, current timestamp.
- If the clock or source is injectable, the invariant is stable: "three
  attempts, each after the configured interval" is T1. Keep X2 for the raw
  value only.
- "No stable value" is not "no test". State the invariant you did assert, or
  why even that is not worth pinning.

### X3: delegation without a decision

- A wrapper that forwards a call unchanged: no branch, no default, no
  transformation.
- A wrapper that validates, normalizes, defaults, derives, or enforces becomes
  T1.

### X4: not logic

- Migration data, fixture JSON, environment defaults, prose for people.
- A configuration value the code interprets is behavior: the interpretation is
  T1 and the value is X4.
- A skill, prompt, or hook that an agent consumes is behavior, not X4: verify
  it at the consumer boundary, as
  [writing good tests](writing-good-tests.md) describes.

### X5: the contract does not fix it

- Log wording, error phrasing the contract does not quote, JSON key order,
  internal field names, stack-trace shape.
- X5 exceptions that are really T1: an audit-log format, a parser's input
  format, a published API schema, a CLI's documented output.

### X6: the suite cannot run it

- Platform keyboard behavior, a browser API, real hardware timing.
- Record what was performed: the manual run, the device or browser, the
  observed result. "Not tested" is not a manual check.

## Repository deltas

A repository applies this catalog and adds its own classes in `AGENTS.md`:

```md
## Test decisions

Apply the `verification` decision catalog. Deltas:

- X4 covers `assets/` and `config/`.
- Tighten X1: name the rejecting check and its line.
- X2 n/a under `runner/`: timing is injected, use the fake clock.
```

A delta may add a class, tighten the required evidence, or mark a class `n/a`
with a reason. It may not silently loosen an evidence requirement; a looser
rule stays visible in the reviewed file. When a repository class and this
catalog disagree, the repository wins and the record cites the repository
entry.

## Escalation wording

Ask for the decision only, and include what you already know:

```text
Behavior: <what callers observe differently>
Why no class fits: <the closest class, and why it does not apply>
Needed: <the expected value, or the contract decision>
Tried: <existing checks, and what they do not cover>
```

Ask one row at a time. Do not bundle unrelated rows, and do not ask again once
the answer covers the row.
