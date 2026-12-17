# ChangeProof for OpenClaw

**ChangeProof turns dependency/API release notes into evidence-backed consumer-impact reports.** An OpenClaw agent coordinates a deterministic scan → contract check → report → persistent triage workflow, so it can say *what breaks, where, and what to do next* instead of guessing from semver.

Built for the **OpenClaw Challenge: Round 2 — Workshop Wonders** track.

## Why this is useful

Release triage is repetitive but risky: a model can summarize a changelog while missing the one removed field your application actually consumes. ChangeProof separates responsibilities:

- **OpenClaw** coordinates tools, reads the report, explains findings, and manages the multi-step workflow.
- **The stdlib Python CLI** deduplicates releases, compares before/after OpenAPI contracts against declared consumer usage, emits exact rule IDs and spec digests, and persists decisions atomically.
- **The user stays in control:** no dependency upgrades, code edits, network fetches, or external publication are performed by the skill.

## Real OpenClaw workflow

1. `scan` finds only unprocessed releases.
2. OpenClaw runs `check` once for every new release.
3. `render` fails closed unless all expected evidence artifacts exist.
4. OpenClaw reads the report and returns the verdict with exact evidence.
5. `record` saves a triage decision and evidence SHA-256; `status` and a second `scan` verify persistence and deduplication.

The included MOCK demo detects three concrete impacts in `@acme/invoices@3.0.0`:

| Rule | Detected consumer impact |
|---|---|
| `CP001_USED_OPERATION_REMOVED` | `GET /v1/invoices/{id}/pdf` is removed. |
| `CP002_USED_RESPONSE_PROPERTY_REMOVED` | The consumed `amount` response property disappears. |
| `CP003_USED_REQUEST_NOW_REQUIRED` | `idempotency_key` becomes required. |

## Repository layout

```text
skills/changeproof/
  SKILL.md                    # OpenClaw instructions and safety boundaries
  scripts/changeproof.py      # Deterministic CLI, Python standard library only
  references/rules.md         # Detection rules and explicit limitations
  evals/evals.json            # Evaluation prompts and assertions
demo/
  releases.json              # Clearly labelled mock release feed
  before.openapi.json        # Mock old contract
  after.openapi.json         # Mock new contract
  state.initial.json         # One prior release proves deduplication
  prompt.md                  # End-to-end OpenClaw task
artifacts/                    # Actual generated evidence and OpenClaw run receipt
 tests/test_changeproof.py    # Offline CLI/integration tests
```

## Quick start: deterministic CLI

Requirements: Python 3.10+.

```bash
cp demo/state.initial.json demo/work/state.json
python3 skills/changeproof/scripts/changeproof.py scan \
  --releases demo/releases.json --state demo/work/state.json --out demo/work/scan.json
python3 skills/changeproof/scripts/changeproof.py check \
  --scan demo/work/scan.json --release-id '@acme/invoices@3.0.0' --out-dir demo/work/evidence
python3 skills/changeproof/scripts/changeproof.py render \
  --scan demo/work/scan.json --evidence-dir demo/work/evidence --out demo/work/report.md
cat demo/work/report.md
```

The demo uses only local mock data. Its `example.com` release links are identifiers, not fetched resources.

## Run with OpenClaw

Requirements: Node 22.12+, Python 3.10+, and an Anthropic API key (or adapt the model option to your configured provider).

```bash
export ANTHROPIC_API_KEY='…'
npx --yes openclaw@2026.12.14 agent exec \
  --model anthropic/claude-sonnet-4-6 \
  --thinking low \
  --config /path/to/openclaw-workspace-config.json \
  --message-file demo/prompt.md \
  --json
```

The config file only needs to point OpenClaw at this repository:

```json
{ "agents": { "defaults": { "workspace": "/absolute/path/to/changeproof-openclaw" } } }
```

OpenClaw discovers `skills/changeproof/SKILL.md` from the workspace. The run uses real OpenClaw agent/tool execution; the deterministic evidence remains independently reproducible with the CLI above.

## Actual run evidence

The committed [`artifacts/openclaw-run.json`](artifacts/openclaw-run.json) is the receipt of a real OpenClaw 2026.12.14 run using Claude Sonnet 4.6: **7 assistant turns, 7 tool calls, 0 tool failures**. The agent discovered the workspace skill, completed scan → check → render → record, and verified **2 processed releases, 0 new releases, and 2 duplicates** on the second scan.

- [26-second WebM demo](artifacts/video/changeproof-demo.webm), recorded from the actual run artifacts
- [Generated report](artifacts/demo/report.md)
- [Evidence artifact](artifacts/demo/evidence/acme-invoices-3.0.0-ba220b276a4f.json)
- [Persistent state](artifacts/demo/state.json) and [second scan](artifacts/demo/scan-after.json)
- **Offline verification:** 6/6 tests passing; Pyright: 0 errors; `npm audit`: 0 vulnerabilities

## Tests

```bash
python3 -m unittest discover -s tests -v
# or
npm test
```

Tests cover exact findings, report generation, state persistence, deduplication, duplicate-record rejection, fail-closed missing evidence, spec path traversal rejection, response type changes, and empty scans.

## Detection scope and limitations

ChangeProof currently checks four used-contract conditions: removed operations, removed response properties, newly required request properties, and changed response property types. It supports JSON OpenAPI documents and local `$ref` values. It does **not** fetch remote documents, parse YAML, or run the consumer application.

`no_used_contract_impact` is intentionally narrower than “compatible”: it means none of the implemented checks found an impact on the declared usage. Production users should provide a bounded release feed and an accurate usage manifest from systems they trust.

## ClawHub

**Published:** [ChangeProof v1.0.2](https://clawhub.ai/jeffreyturov-dev/changeproof). The ClawHub moderation and ClawScan/AIG checks completed clean.

```bash
clawhub install changeproof
```

The publishable source is [`skills/changeproof`](skills/changeproof).

## License

MIT — see [LICENSE](LICENSE).
