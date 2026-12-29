# Probity

Probity checks claims about AI agents against records you can inspect offline.

Developers, security teams and auditors can replay the same decision from the same files.

## Find the missing passage

Does the report include every passage from the source document? Both files ship with the verifier. Use Python 3.12 or later in a virtual environment.

```sh
pip install probityai
samples="$(python -c 'from importlib.resources import files; print(files("agent_evidence_verify.samples"))')"
probityai verify "$samples/case.json" --policy "$samples/policy-june.json"
```

The decision begins with

```text
Probity decision packet v1
Case: "source-coverage-demo"
Claim: source_text_coverage/v1
Decision: contradicted
Reason: selected_span_missing_from_record
```

The second passage is cut off in the report, so the claim is contradicted. To see a supported claim, try `case-complete.json` with `policy-complete.json`. Both verdicts exit 0. In CI, read the `decision` field with `--json`.

**Status** · The [Python CLI](https://pypi.org/project/probityai/) is in alpha. Current releases include `probityai==0.1.2`, `agent-evidence-vectors==0.41.0` and `probity-ratchet==0.4.0`.

[Browse all tools by task and language](https://probityai.org/tools/).

<a name="three-verbs"></a>

## Start with a task

| I want to | Start with | Install or run |
| --- | --- | --- |
| Check a claim against a record | [Verifier](https://github.com/probityai/probity/blob/main/packages/agent-evidence-verify/README.md) | `pip install probityai` |
| Compare a verifier with shared test cases | [Conformance vectors](https://github.com/probityai/agent-evidence-vectors) | `uvx agent-evidence-vectors` |
| Test a guard against past failures and new cases | [Ratchet](https://github.com/probityai/probity/blob/main/packages/probity-ratchet/README.md) | `pip install probity-ratchet` |

For current tools, see [Probity packages](https://github.com/probityai/probity#status). To follow a complete example, use [Evidence Starter](https://github.com/probityai/evidence-starter).

Explore retained runs or contribute one in the [Open Evidence Lab](https://probityai.org/agent-evidence-atlas/lab.html). Browse the task catalog in [HTML](https://probityai.org/agent-evidence-atlas/start.html) or [Markdown](https://probityai.org/agent-evidence-atlas/start.md). Read the [agent guide](https://probityai.org/agent-evidence-atlas/llms.txt) for commands and pinned sources.

## Choose a tool

These Atlas references point to the source revisions used in the catalog. For new Python projects, install `agent-evidence-verify`. The older `probity-verify` name remains for compatibility.

| Task | Project |
| --- | --- |
| Choose a tool or inspect recorded claims and retained runs | [Agent Evidence Conformance Board](https://github.com/probityai/agent-evidence-vectors/blob/c25bf904877985625655595a905542282e069868/site/README.md) |
| Sign and verify DSSE envelopes in Rust | [dsse](https://github.com/probityai/agent-evidence-vectors/blob/c25bf904877985625655595a905542282e069868/crates/dsse/README.md) |
| Reject duplicate JSON keys and canonicalize in Rust | [jcs-admit](https://github.com/probityai/agent-evidence-vectors/blob/c25bf904877985625655595a905542282e069868/crates/jcs-admit/README.md) |
| Record file actions or check native delegation evidence | [Probity Observer](https://github.com/probityai/probity/blob/e2164379c19cf17a00356dfbdf625a998272ac58/packages/observer/README.md) |
| Test a verifier against conformance cases | [Agent Evidence Vectors](https://github.com/probityai/agent-evidence-vectors/blob/9e596fbff7bb29809d38319aebb56f2141923eb2/README.md) |
| Install a pinned verifier and check an evidence claim | [Probity Verify](https://github.com/probityai/probity/blob/08a27efd567a754ce72a4c789e23f28924f49754/packages/probity-verify/README.md) |
| Use shared definitions for agent evidence claims | [Probity Vocabulary](https://github.com/probityai/agent-evidence-vectors/blob/c25bf904877985625655595a905542282e069868/packages/vocabulary/README.md) |
| Run a checkout composition and replay its retained claims | [Checkout composition reference](https://github.com/probityai/probity/blob/e2164379c19cf17a00356dfbdf625a998272ac58/examples/checkout-runner/README.md) |
| Check artifact digests or evaluate admission policies | [Probity Admission](https://github.com/probityai/agent-evidence-vectors/blob/c25bf904877985625655595a905542282e069868/packages/admission/README.md) |
| Check an agent guard against replay and regression cases | [Probity Ratchet](https://github.com/probityai/probity/blob/e2164379c19cf17a00356dfbdf625a998272ac58/packages/ratchet/README.md) |

## Prove an agent harness change

Ratchet tests a proposed guard against past failures and fresh cases before accepting it. It signs each decision using the
[agent change admission predicate](https://github.com/probityai/agent-evidence-vectors/blob/main/packages/vocabulary/docs/predicates/agent-change-admission-v1.md).
Install it with `pip install probity-ratchet`. Its
[README](https://github.com/probityai/probity/blob/main/packages/probity-ratchet/README.md)
gives the commands and the recorded results.

## The standard

Agent Evidence defines shared tests and formats. Probity uses them to check records. [probityai/agent-evidence-vectors](https://github.com/probityai/agent-evidence-vectors) holds the conformance corpus, the vocabulary (`agent-evidence-vocabulary==0.9.0`), admission rules (`agent-evidence-admission==0.3.0`), the `dsse` (0.1.7) and `jcs-admit` (0.1.5) crates. [The Atlas](https://probityai.org/agent-evidence-atlas/start.html) links to the conformance board. [probityai/probity](https://github.com/probityai/probity) holds the verifier, the `probityai` command, Ratchet, the observer (`agent-evidence-observer==0.2.0`) and the MCP server (`agent-evidence-mcp==0.2.10`). Packages named `agent-evidence-*` are the neutral layer any tool can pin. Packages named `probity*` are the checks built on it. Each package keeps its own version and release tag.

<details>
<summary>See a different check for a sealed archive</summary>

<p align="center"><picture><source media="(min-width: 1012px)" srcset="https://raw.githubusercontent.com/probityai/probityai.github.io/main/figures/f1-four-verdicts/1/wide-auto.svg"><img src="https://raw.githubusercontent.com/probityai/probityai.github.io/main/figures/f1-four-verdicts/1/narrow-auto.svg" alt="A sealed archive of three files travels to a verifier. Intact, it is verified, exit 0. A byte changed on the way breaks the seal: failed, exit 2. A required file lost on the way: not-established, exit 3. A changed verifier: the old and the changed verifier both read the archive and both say verified, exit 0, and both receipts are kept."></picture></p>

</details>
