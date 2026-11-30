# Writing good tests

**Load this reference when:** writing or changing tests, adding mocks, or
adding cleanup and helper methods for tests.

## Overview

A test exists to catch a specific break. Two principles govern everything here:

```text
1. Every test names the break it catches
2. Every test exercises the real thing
```

A test written before the code and watched failing has already proven it can
fail; report that observation with its command and message instead of
repeating red proof. A test written afterwards earns that proof through
[red proof](red-proof.md). Either way, the mock rule is the same: a mock is
earned only by a slow or external dependency, never by convenience.

## Principle 1: Name the break

Before writing the test body, answer: **what production change should make this
test fail, and is that change a bug or a decision?** A test earns its place by
catching a wrong branch, a missing side effect, a wrong argument, a boundary
case, or a broken contract.

**Derive expectations independently.** Use literals and hand-checked fixtures;
table-driven tests with literal `want` values are the preferred shape. An
expectation computed by the code under test, or by its helpers, passes no
matter what that code does:

```typescript
// Mirror assertion: the same builder computes both sides, always true
const expected = buildSearchQuery({ tag: 'urgent' });
expect(buildSearchQuery({ tag: 'urgent' })).toBe(expected);

// Hand-derived literal
expect(buildSearchQuery({ tag: 'urgent' })).toBe('tag:"urgent"');
```

**No change detectors.** If only an intentional decision can fail a test, such
as a constant's value, exact message wording, or private structure, the test
fires on redesign and sleeps through bugs. Test the behavior that depends on
the decision: not `expect(MAX_RETRIES).toBe(5)` but "a failing call is retried
five times and the sixth attempt never happens."

**Behavior, not text.** Asserting that a script, skill, or config contains an
exact line proves only that the source is the source. Run scripts against
controlled inputs and assert outputs, side effects, or exit codes. Documents
that instruct agents are tested by the consuming agent's behavior in the host
that consumes them (X6 when the suite cannot run that host); prose for humans
earns no automated behavior test.

**Your code, not the framework.** Test the contract your code makes at its
boundaries: the route you register, the query you emit, the payload you
produce. Upstream mechanics are their maintainers' tests to write. When
upstream behavior genuinely surprised you, write one narrow characterization
test naming the assumption.

### Gate: name the break

```text
BEFORE writing the test body:
  Name the production change that would make this test fail.

  Cannot name one            -> redesign around an observable behavior
  "The source text changed"  -> run the artifact and assert its effects
  Only intentional decisions -> change detector; test the behavior
                                that depends on the decision

  Confirm the expected value is derived without the code under test.
  IF it reuses the code's logic or helpers:
    Replace it with a literal or hand-checked fixture
```

## Principle 2: Exercise the real thing

**The mock earns no assertions.** A mock assertion passes when the mock is
present and fails when it is absent; it says nothing about the component.
Assert the real component's behavior. If the mock is what you are checking,
unmock it or delete the assertion.

**Mock at the right level.** Learn every side effect of the real method before
replacing it; mock the slow or external operation and keep what the test
depends on real. When unsure and permitted, run the test against the real
implementation first and observe what actually needs to happen.

```typescript
// The mock swallows the config write that duplicate detection reads
vi.mock('ToolCatalog', () => ({
  discoverAndCacheTools: vi.fn().mockResolvedValue(undefined)
}));

// Mock only the slow server startup; the config write stays real
vi.mock('MCPServerManager');
```

**Make doubles specific.** When arguments, call counts, or ordering are part of
the contract, assert them; a fake that accepts anything verifies nothing. Give
each branch its own fixture or spy, so the wrong branch cannot satisfy the
expectation.

**Mirror real data completely.** Mock the complete structure as it exists in
reality, all documented fields, not only the ones the test reads. Partial mocks
fail silently when downstream code reads an omitted field: the test passes
while integration breaks.

**Production classes carry production methods only.** Cleanup that only tests
need lives in test utilities, never as a `destroy()` on the production class.
Ask: is this method called only from tests, and does this class own this
resource's lifecycle?

**Prefer real components over complex mocks.** When mock setup outgrows the
test logic, mocks miss methods the real components have, or tests break when
the mock changes, switch to an integration test with real components.

### Gate: exercise the real thing

```text
BEFORE adding a mock or test helper:
  List the real method's side effects; keep the ones the test
  depends on real, and mock the slow or external level below them.

  Mock responses mirror the complete real structure.

  A method only tests call lives in test utilities, not production.

  About to assert on the mock itself?
    Unmock it or delete the assertion.
```

## Tests ship with the change

Ship the tests the contract needs and only those. Trivial code and human prose
earn none, and a test written to satisfy a process costs maintenance forever.
An exempt behavior carries its evidence instead, as the
[decision catalog](decision-catalog.md) requires.

## The mental mutation check

When red proof cannot run, at least mutate the production code in your head:
each realistic mutation should fail some test.

- wrong constant or argument;
- wrong branch handler;
- missing state change or side effect;
- empty or default return;
- missing validation for zero, empty, nil, unauthorized, or malformed input.

A mutation nothing catches marks the behavior as unprotected, or the test as
tautological. If it changes the agreed behavior, check existing coverage before
proposing another test.

## Quick reference

- **Write any test:** name the break it catches, a bug and not a decision.
- **Build an expected value:** derive it by hand, never with the code under
  test.
- **Test a script or document:** run it, or pressure-test its consumer; never
  grep its text.
- **Reach for a dependency test:** test your boundary contract, not their
  documented mechanics.
- **Want to assert on a mocked element:** test the real component, or unmock
  it.
- **About to mock a method:** learn its side effects and mock the slow or
  external level.
- **Build a mock response:** mirror the real structure completely.
- **Need cleanup only tests use:** put it in test utilities.
- **Watch mock setup balloon:** switch to an integration test.
- **Finish a test file:** run red proof, or record the failure you observed
  before implementing.

## Warning signs

- setup and assertion share the same object, guaranteeing equality;
- the test can fail only through a panic, crash, or missing selector;
- the test fails on every intentional change and never on accidental breakage;
- expected values hide behind loops, builders, or helpers;
- the test greps source text, or asserts that a removed symbol stays removed;
- the test would still matter if only the framework remained;
- the test exists for coverage, checking no side effect or outcome;
- an assertion checks a `*-mock` test ID, or fails if you remove the mock;
- a method is called only from test files;
- mock setup is more than half the test, or you cannot explain why it exists;
- mocking "just to be safe".
