# Red proof

Read this after the tests exist and before the independent review.

## What it answers

"It passes" is not evidence that a test protects the change. This procedure
answers the question a failing-test-first step used to answer, without
trusting how the test was written.

## Procedure

The delivered working tree is not modified: the check runs in a temporary
worktree under the system temporary directory, at a path unique to this run.
Creating or removing it needs the authority of any other Git action; ask
before the first one when the host or project does not allow it.

1. Confirm the changed tests pass on the delivered revision.
2. Create the worktree at the base revision:

   ```sh
   tmp="$(mktemp -d)/red-proof"
   git worktree add --detach "$tmp" <base>
   ```

   `<base>` is where the change started: `HEAD` when it is uncommitted, or
   the merge base with the target branch when it is committed.
3. Copy the changed test files, and the fixtures or helpers they read, into
   that worktree, keeping their relative paths:

   ```sh
   rsync -R <changed test paths> "$tmp"/
   ```

   Use the path printed by the previous step when the host does not keep the
   variable between calls.

4. Run the changed tests in that worktree. Require a failure.
5. Remove the worktree with `--force`, because the copied tests leave it
   dirty, then run the same tests in the delivered tree and require green:

   ```sh
   git worktree remove --force "$tmp"
   ```

Paths matter. Copying the production code in, or leaving a test out, proves
nothing. A `tests` change has no production edit, so the base revision runs the
same code and the check passes there. Prove it instead by breaking the covered
production lines **in that worktree**: check those files out from a revision
before the behavior existed, or apply one targeted mutation there. Require an
assertion failure. Record the
covered contract as a T1 row with its clause, and leave no break, commit, or
stash anywhere else.

## When the copy cannot run

Some projects run tests only from their own checkout: editable installs, path
mappings, generated code. A copied worktree then imports the original
production code, so its result proves nothing; never record `No dependency`
from such a run. Use the project's own container or environment for the same
procedure, or, with explicit authorization, run in place:

1. Copy the delivered production paths outside the tree, so uncommitted work
   survives the next step.
2. Revert only those paths, and move any production file the change added out
   of the tree.
3. Run the tests and require a failure.
4. Restore the files and the added files from the copies, then confirm
   `git status` and the diff match the state before step 2.

When neither is possible, report `unverified`.

A sandbox that protects `.git`, such as Codex `workspace-write`, cannot create
a worktree or revert paths. Report `unverified` rather than substituting an
unauthorized in-place run.

## Verdicts

- **Proven:** it failed on an assertion and passed after restore.
- **Interface red:** at the base revision it failed only because the new
  interface does not exist. Acceptable for a new module or interface when its
  assertions come from approved material; record it as interface red, and
  prefer a consumer-level check when one exists.
- **Weak red:** it failed only on an unrelated compile or import error. Record
  it, and keep looking for an assertion that fails.
- **Broken test:** it failed before and after. Not evidence.
- **No dependency:** it passed with the production change removed. Fix the
  assertion, or classify the behavior X2 or X5.
- **`unverified`:** it could not run for an environment, service, or fixture
  reason. Say what is missing, and never report `pass`.

A test that fails for the wrong reason is worse than a missing one, because it
will survive a real regression. Read the failure message, not only the exit
code.

## Refactor changes

`change-kind: refactor` skips the procedure. Require the suite green before
and after instead. A test edited during a refactor is either contract drift,
fixed in the record and the test together, or escalation 2.

## Flakiness

Red proof on a flaky surface is noise, and a flaky test in the suite is a
future false alarm. Make the surface deterministic first: inject the clock,
seed the generator, replace the network with a local double. If the exact
value stays unstable, the behavior belongs to X2 with its invariant asserted,
not to a retry loop.

## Mutation

Use it only where the project already has the tool, and only on the changed
files or the lines a `tests` change covers. A surviving mutant is a lead, never
a score:

- a reachable, contract-defined result survives: add the case that catches it;
- inputs give the same result either way: nothing to test, and simplify the
  condition if it is redundant;
- the agreed answer is missing: escalation 3.

Record survivors with their class. Do not gate on a mutation percentage, and do
not run a full mutation analysis for one change.

## Record

```text
red proof: <command> → <changed tests> failed before the change
(<assertion>), passed after
```

State the reverted paths when they are not obvious, and report a weak red or a
skipped run as what it is.
