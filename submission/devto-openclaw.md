---
title: "ChangeProof: I taught OpenClaw to prove which dependency releases break you"
published: true
description: "An evidence-backed OpenClaw skill that scans releases, checks the contracts you actually consume, and preserves triage state."
main_image: "https://raw.githubusercontent.com/jeffreyturov-dev/changeproof-openclaw/main/artifacts/video/changeproof-cover.png"
tags: openclawchallenge, devchallenge, opensource, productivity
---

*This is a submission for the [OpenClaw Challenge: Round 2](https://dev.to/challenges/openclaw-2026-12-16).*

## What it does

ChangeProof answers a question I have repeatedly seen release summaries miss: **does this change affect the API surface my application actually consumes?**

A major version number is not evidence. Neither is a confident changelog summary. ChangeProof gives OpenClaw a deterministic workflow that turns a release feed and before/after OpenAPI documents into:

- a deduplicated queue of unprocessed releases;
- exact, rule-identified consumer impacts;
- a human-readable report with SHA-256-pinned evidence;
- persistent triage decisions that survive the agent run.

It is built for maintainers and engineering teams who need release triage they can inspect and reproduce. The agent coordinates the workflow; the deterministic checker makes the compatibility claims. OpenClaw does not get to declare a release safe just because the changelog sounds harmless.

## How it works

The workspace contains an OpenClaw skill and a zero-runtime-dependency Python CLI. The workflow is:

```text
release feed + consumer usage
           │
           ▼
  scan ──► check (once per new release) ──► render
                                             │
                                             ▼
                              record ──► status ──► scan again
```

OpenClaw reads the skill, discovers new releases, runs the checker for each one, reads the generated report, and persists the decision. A second scan proves that the work will not be repeated.

The checker currently detects four bounded conditions:

| Rule | Consumer impact |
|---|---|
| `CP001_USED_OPERATION_REMOVED` | An operation the consumer calls was removed. |
| `CP002_USED_RESPONSE_PROPERTY_REMOVED` | A response property the consumer reads disappeared. |
| `CP003_USED_REQUEST_NOW_REQUIRED` | A previously optional request field is now required. |
| `CP004_USED_RESPONSE_TYPE_CHANGED` | A consumed response property changed type. |

Evidence includes the rule ID, JSON pointers into the old/new contracts, a plain-language summary, and a migration recommendation. Spec references are constrained to the input directory, state writes are atomic, and rendering fails closed if expected evidence is missing.

The separation matters: **OpenClaw supplies orchestration and context; deterministic code supplies the verdict.** The skill also refuses to upgrade dependencies or modify consumer code as a side effect of triage.

## Demo

The 26-second demo video is recorded from the **actual generated artifacts**, not a mocked UI. The release data itself is deliberately labelled MOCK.

**[Watch the 26-second MP4 demo](https://github.com/jeffreyturov-dev/changeproof-openclaw/blob/main/artifacts/video/changeproof-demo.mp4).**

[![ChangeProof demo: actual OpenClaw run, seven tool calls, three findings](https://raw.githubusercontent.com/jeffreyturov-dev/changeproof-openclaw/main/artifacts/video/changeproof-cover.png)](https://github.com/jeffreyturov-dev/changeproof-openclaw/blob/main/artifacts/video/changeproof-demo.mp4)

For `@acme/invoices@3.0.0`, the real OpenClaw run found:

```text
CP001_USED_OPERATION_REMOVED
GET /v1/invoices/{id}/pdf was removed.

CP002_USED_RESPONSE_PROPERTY_REMOVED
The consumed amount response property disappeared.

CP003_USED_REQUEST_NOW_REQUIRED
idempotency_key became required.
```

The final verdict was `action_required`. The agent recorded `triaged`, then verified this state:

```json
{
  "processed": 2,
  "new_releases_after_triage": 0,
  "duplicates_after_triage": 2
}
```

[Open the demo video and full-resolution cover on GitHub](https://github.com/jeffreyturov-dev/changeproof-openclaw/tree/main/artifacts/video).

## Track

**Workshop Wonders.**

This is a development/operations workflow with a deliberately narrow reliability boundary. It tackles a recurring engineering problem and produces artifacts a teammate can audit after the agent has stopped running. The useful output is not a chat answer; it is the evidence, report, decision, and deduplicated next run.

## Setup

**Public repository:** [jeffreyturov-dev/changeproof-openclaw](https://github.com/jeffreyturov-dev/changeproof-openclaw)

**Published skill:** [ChangeProof on ClawHub](https://clawhub.ai/jeffreyturov-dev/changeproof) — install with `clawhub install changeproof`.

No login, private dataset, API key, or hosted service is needed for the deterministic demo. You need Python 3.10+.

```bash
git clone https://github.com/jeffreyturov-dev/changeproof-openclaw.git
cd changeproof-openclaw
cp demo/state.initial.json demo/work/state.json

python3 skills/changeproof/scripts/changeproof.py scan \
  --releases demo/releases.json --state demo/work/state.json --out demo/work/scan.json

python3 skills/changeproof/scripts/changeproof.py check \
  --scan demo/work/scan.json --release-id '@acme/invoices@3.0.0' \
  --out-dir demo/work/evidence

python3 skills/changeproof/scripts/changeproof.py render \
  --scan demo/work/scan.json --evidence-dir demo/work/evidence \
  --out demo/work/report.md
```

To reproduce the agent orchestration, install OpenClaw 2026.12.14, point its workspace at the repository, and run `demo/prompt.md`. The README includes the exact command and workspace config. My run used Claude Sonnet 4.6 through Anthropic's paid API; OpenClaw supports other configured providers.

### Verification already run

- **6/6 offline integration tests passing**, including persistence, deduplication, path traversal rejection, type changes, and fail-closed reporting.
- **0 Pyright errors** for the checker and its tests.
- **7 assistant turns and 7 OpenClaw tool calls**, with zero tool failures in the recorded run.
- **0 npm audit vulnerabilities** in the repository package (the checker itself uses only Python's standard library).
- Exact source and evidence digests are committed with the artifacts.

## Agent Session

The [committed OpenClaw run receipt](https://github.com/jeffreyturov-dev/changeproof-openclaw/blob/main/artifacts/openclaw-run.json) records the session ID, model, turns, tool summary, and final response. The [generated report](https://github.com/jeffreyturov-dev/changeproof-openclaw/blob/main/artifacts/demo/report.md), [evidence artifact](https://github.com/jeffreyturov-dev/changeproof-openclaw/blob/main/artifacts/demo/evidence/acme-invoices-3.0.0-ba220b276a4f.json), and [post-triage state](https://github.com/jeffreyturov-dev/changeproof-openclaw/blob/main/artifacts/demo/state.json) are also public.

## Limits and disclosure

ChangeProof's `no_used_contract_impact` result is **not** a runtime compatibility guarantee. It means none of the four implemented checks found an impact on the declared consumer usage. It currently reads JSON OpenAPI documents and local `$ref` values; it does not fetch remote documents, parse YAML, or execute the consumer application.

The OpenClaw CLI and Claude Sonnet 4.6 are third-party tools/services used for the agent run. The ChangeProof skill, checker, tests, demo page, and mock fixtures were created for this challenge. No private data or credentials are included. The project is MIT licensed.
