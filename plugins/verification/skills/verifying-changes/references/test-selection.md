# Test selection

Read this while listing changed behaviors, before writing a test.

## From scenarios, not branches

A case earns a test when you can state: in this situation, when this caller
does this, this result must follow, because this requirement says so. The
contract decides why; the implementation decides where.

Write the case in that form before writing any code:

> Given a blank email, submitting the form returns `Email required` under
> validation rule 2. The break this catches is accepting an empty address.

The expected value comes from the contract, or is derived by hand. An
expectation computed by the code under test, or by its helpers, passes however
that code behaves.

## Levels

- **Unit:** one module's contract, meaning the inputs and states its callers
  can pass and the result, error, or invariant they rely on. Cover each
  condition and boundary where the result changes, plus one representative per
  rule. The module's role is enough; the whole user story is not required.
- **Integration:** failures that appear only when parts connect, such as two
  components reading the same value differently, or handling an error the
  dependency really returns.
- **End to end:** the happy path of a core journey. Add a failure case only
  when it needs the real app, permissions, or session and the impact is high.

The same story at two levels is not duplication when each level catches a
different failure. Do not restate a unit rule through a database or a UI.

## Cases to leave out

- A value no caller can produce: X1. Test the boundary's rejection once and
  test valid states inside. A branch that exists only for such a value is a
  deletion candidate.
- A situation with no agreed result: escalation 3. Do not freeze the current
  output as the answer.
- An input that follows a rule already covered: cite the existing case.
- A surface the contract leaves open: X5.
- A general no-crash sweep. It asserts nothing a wrong result would fail.
  Prefer one structured case that reaches the branch that can break.

## Choosing the level

Use the smallest level that can expose the failure:

- the result is a function of inputs and state: unit;
- the failure needs two components to disagree: integration;
- the failure needs the real app, permissions, or session: end to end, happy
  path first.

A static check, a type, or a schema that makes the break impossible is cheaper
than a test and counts as the answer. A test is the fallback, not the default.

## Existing coverage

Name the check that already catches the break and extend it, rather than adding
a second test for the same rule. When the existing check lives in another
module or another level, prefer citing it over duplicating it.
