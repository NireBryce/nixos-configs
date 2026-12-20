<!--
Codifies the shape the `ship` skill's own PR-body guidance already asks
for by hand: what changed, why, what was verified, what was deliberately
left alone. Delete a section if it genuinely doesn't apply -- don't leave
placeholder text. Wording: "PR bodies" in
wiki/llm-aided-dev/writing-style-guide.md. "Why" states the problem the
change answers, and every count and claim must match the final diff.

If an agent authored or materially assisted this PR, a disclosure line
goes here at the top, before "What changed". Use the model-agnostic
"🤖 Co-written by an LLM agent" -- an agent can't verify which
model/harness executed it, the same reasoning as the `Co-Authored-By:`
commit trailer. A harness-injected footer at the bottom is fine, but an
agent's email address (some signatures end with one) stays out of the body.
-->

## What changed

## Why

## Verified

<!-- `just check` / `just modules` are enforced by CI on this PR -- this
section is for anything CI can't check: a real `just switch` on a host,
drvPath comparisons against unaffected hosts, a live check against a
running service, etc. -->

## Deliberately left alone

<!-- Anything that looked related but wasn't touched on purpose, and why. -->

<!-- If this PR adds a skill, hook, checker or script, add a line here:
`Extraction: recorded in _loose-ends/extraction-candidates/<folder>/<name>.md`
or `Extraction: none: <reason of at least three words>`. `just agent pr`
refuses the body without it. -->

## Risk and impact

<!-- Scale and examples: wiki/llm-aided-dev/risk-and-impact.md. One line of
reason each. Goes last. -->

- **Risk: N/10** --
- **Impact: N/10** --
