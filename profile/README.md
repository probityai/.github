# probityai

Open source tools to test AI agents, approve what they do, and check what they did. Each one is a small package that runs on your own machine.

They're for teams that let agents touch money, accounts or tickets, and for the auditors who check the work afterwards.

| You want to | Use | What it can't do |
| --- | --- | --- |
| Test an agent before it touches real accounts | [`probity-ratchet-cases`](https://github.com/probityai/probity/blob/main/packages/probity-ratchet-cases/README.md): 52 tasks in a simulated company, graded on what the agent changed | It tests in that company, not in your own systems |
| Approve one exact action, and be able to withdraw the permission | [`probity-records`](https://github.com/probityai/probity/blob/main/packages/probity-records/README.md): signed approvals, permissions that can only narrow when handed on, and withdrawals, all checkable offline | It records and checks. It doesn't stop a call by itself |
| Avoid a second email or payment when a reply is lost | [`probity-effects`](https://github.com/probityai/probity/blob/main/packages/probity-effects/README.md): asks the receiving service before anything is sent again | You write the lookup, and that service must be able to answer it. Copies on different machines also need it to refuse a repeated reference |
| Check what an agent says it did | [`agent-evidence-verify`](https://github.com/probityai/probity/blob/main/packages/agent-evidence-verify/README.md): compares the claim with files you hold, and answers supported, contradicted or not established | It can't tell you about something nobody recorded, and checking your own files takes setup |
| Keep a failure from coming back | [`probity-ratchet`](https://github.com/probityai/probity/blob/main/packages/probity-ratchet/README.md): turns the failure into a rule, kept only if ordinary work still passes | It changes the rules around a model, not the model |
| Give an assistant a checker | [`agent-evidence-mcp`](https://github.com/probityai/probity/blob/main/packages/agent-evidence-mcp/README.md): comes with a sample to try | Checking your own files still takes expert setup |
| Check the signature on an A2A agent card | [`agent-evidence-a2a`](https://github.com/probityai/probity/blob/main/packages/agent-evidence-a2a/README.md) | A valid signature doesn't make the agent trustworthy |
| Test your own record checker | [`agent-evidence-vectors`](https://github.com/probityai/agent-evidence-vectors): 288 records with known answers | It doesn't judge an agent. It's for people who write checkers |

Install any of them with `pip install` and its name.

## Try one: find the missing passage

Is a passage you care about in the report? Both files ship with the verifier. Use Python 3.12 or later in a virtual environment.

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

**Status** · The [Python CLI](https://pypi.org/project/probityai/) is in alpha. Current releases include `probityai==0.1.3`, `agent-evidence-vectors==0.41.0` and `probity-ratchet==0.4.0`.

[Browse all tools by task and language](https://probityai.org/tools/).

<a name="three-verbs"></a>

## More

[Every package](https://github.com/probityai/probity#status), with its version. A [starter project](https://github.com/probityai/evidence-starter) to copy. Retained runs you can check or add to, in the [Open Evidence Lab](https://probityai.org/agent-evidence-atlas/lab.html). The catalog in [HTML](https://probityai.org/agent-evidence-atlas/start.html) or [Markdown](https://probityai.org/agent-evidence-atlas/start.md), and a [guide for AI assistants](https://probityai.org/agent-evidence-atlas/llms.txt).

## Prove an agent harness change

Ratchet tests a proposed guard against past failures and fresh cases before accepting it. It signs each decision using the
[agent change admission predicate](https://github.com/probityai/agent-evidence-vectors/blob/main/packages/vocabulary/docs/predicates/agent-change-admission-v1.md).
Install it with `pip install probity-ratchet`. Its
[README](https://github.com/probityai/probity/blob/main/packages/probity-ratchet/README.md)
gives the commands and the recorded results.

## The standard

Agent Evidence defines shared tests and formats. The tools here use them to check records. [probityai/agent-evidence-vectors](https://github.com/probityai/agent-evidence-vectors) holds the conformance corpus, the vocabulary (`agent-evidence-vocabulary==0.9.0`), admission rules (`agent-evidence-admission==0.3.0`), the `dsse` (0.1.7) and `jcs-admit` (0.1.5) crates. [The Atlas](https://probityai.org/agent-evidence-atlas/start.html) links to the conformance board. [probityai/probity](https://github.com/probityai/probity) holds the verifier, the `probityai` command, Ratchet, the observer (`agent-evidence-observer==0.2.0`) and the MCP server (`agent-evidence-mcp==0.2.10`). Packages named `agent-evidence-*` are the shared formats and checks. Packages named `probity*` are the tools built on it. Each package keeps its own version and release tag.

<details>
<summary>See a different check for a sealed archive</summary>

<p align="center"><picture><source media="(min-width: 1012px)" srcset="https://raw.githubusercontent.com/probityai/probityai.github.io/main/figures/f1-four-verdicts/1/wide-auto.svg"><img src="https://raw.githubusercontent.com/probityai/probityai.github.io/main/figures/f1-four-verdicts/1/narrow-auto.svg" alt="A sealed archive of three files travels to a verifier. Intact, it is verified, exit 0. A byte changed on the way breaks the seal: failed, exit 2. A required file lost on the way: not-established, exit 3. A changed verifier: the old and the changed verifier both read the archive and both say verified, exit 0, and both receipts are kept."></picture></p>

</details>
