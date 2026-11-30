# verification

Decide which changed behaviors need tests, prove the tests bite, and record
both. No implementation order is prescribed.

## Install

Register the marketplace using the [root guide](../../README.md#install), then
run the command for your client:

```sh
omp plugin install verification@sonsu-marketplace
codex plugin add verification@sonsu-marketplace
claude plugin install verification@sonsu-marketplace
```

The package has one skill and no hooks, agents, or test runner. It uses the
target project's existing checks; it does not require the development plugin.

## Usage

Ask for the change and let the skill classify it:

```text
Reject an empty email on form submission. Classify what needs a test, write
the ones that do, and prove they fail without my change.
```

The [verifying-changes skill](skills/verifying-changes/SKILL.md) assigns every
changed observable behavior to one of three outcomes: a test, a recorded
exemption with evidence, or one of four escalations. Rows that match the
catalog need no separate approval; an approved plan or specification supplies
their expected values. At completion it requires each new test to fail against
the pre-change production code and records that result.

Behaviors that need no test stay visible. An exemption names its reason from a
fixed list, such as a rejecting boundary that already covers the input, or a
value that depends on the clock. "Too complex" is not on that list, and a
skipped behavior is a reported finding rather than a silent omission.

### CLI

```text
omp:         Read skill://verifying-changes and apply it to this change.
Codex:       $verification:verifying-changes
Claude Code: /verification:verifying-changes
```

These are session prompts. The skill does not bypass client permission checks,
sandboxing, assigned verification roles, or limits on reproducing failures.

## Contributing

Pull requests are welcome. Ask questions in
[GitHub Issues](https://github.com/sonsu-lee/sonsu-marketplace/issues) and
follow the [contributor guide](../../CONTRIBUTING.md).

## License

[MIT](../../LICENSE) © sonsu-lee. The adapted Superpowers test-writing text is
MIT © Jesse Vincent. See the [source revision](SOURCES.md) and
[full upstream notice](THIRD-PARTY-LICENSES).
