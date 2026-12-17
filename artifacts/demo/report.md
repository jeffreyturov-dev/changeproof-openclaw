# ChangeProof release-impact report

Generated: 2026-12-17T08:28:10.470379Z

> Scope: deterministic checks against declared consumer usage. `no_used_contract_impact` is not a guarantee of runtime compatibility.

| Release | Used-contract verdict | Findings | Source |
|---|---|---:|---|
| @acme/invoices 3.0.0 | action_required | 3 | [release](https://example.com/acme/invoices/releases/3.0.0) |

## @acme/invoices 3.0.0

Release source: https://example.com/acme/invoices/releases/3.0.0

Evidence SHA-256 (before): `99a6b73d6f27ab024da4f68538dd1ac2822d50a4cbf9adb6ef02693d496fcf9a`  
Evidence SHA-256 (after): `0844194fe2e983112ea81c1dab7a00abf92165d32cb93fd5e712274900db8e55`

### 1. CP001_USED_OPERATION_REMOVED — critical

Used operation GET /v1/invoices/{id}/pdf was removed.

**Recommendation:** Keep the old operation available or migrate the caller before upgrading.

```json
{
  "before": "/opt/data/projet/changeproof-openclaw/demo/before.openapi.json",
  "after": "/opt/data/projet/changeproof-openclaw/demo/after.openapi.json",
  "operation": "GET /v1/invoices/{id}/pdf"
}
```

### 2. CP003_USED_REQUEST_NOW_REQUIRED — high

Request property 'idempotency_key' is newly required by POST /v1/invoices.

**Recommendation:** Send a valid value or pin the previous version until the caller is updated.

```json
{
  "operation": "POST /v1/invoices",
  "property": "idempotency_key",
  "before_required": [
    "customer_id"
  ],
  "after_required": [
    "customer_id",
    "idempotency_key"
  ]
}
```

### 3. CP002_USED_RESPONSE_PROPERTY_REMOVED — high

Used response property at /properties/amount no longer exists.

**Recommendation:** Map the replacement explicitly and add a consumer contract test before upgrading.

```json
{
  "operation": "POST /v1/invoices",
  "json_pointer": "/paths/~1v1~1invoices/post/responses/200/content/application/json/schema/properties/amount",
  "before": {
    "type": "number"
  },
  "after": null
}
```

## Required next step

Review each `action_required` release. ChangeProof does not upgrade dependencies, modify application code, or publish anything. Record a triage decision only after reading this report.
