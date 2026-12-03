# AGEI Python SDK - Quick Start Guide

**Get started with the AGEI Python SDK in 5 minutes**

---

## Installation

```bash
# Install directly from GitHub
pip install "git+https://github.com/CognitiveInsight-ai/agei-sdk-python.git"

# Or clone and install in development mode
git clone https://github.com/CognitiveInsight-ai/agei-sdk-python.git
cd agei-sdk-python
pip install -e .
```

**Requirements**: Python 3.8+, requests, pydantic

---

## 1. Configure Environment

Create `.env` file in your project root:

```bash
AGEI_BASE_URL=https://your-agei-instance.com
AGEI_API_KEY=your_api_key_here
AGEI_ORGANIZATION_ID=your_org_uuid
```

Or set environment variables directly:

```bash
export AGEI_BASE_URL=https://your-agei-instance.com
export AGEI_API_KEY=your_api_key
export AGEI_ORGANIZATION_ID=your_org_uuid
```

---

## 2. Initialize Client

```python
from agei_sdk import AGEIClient

# Load from environment
client = AGEIClient.from_env()

# Or configure explicitly
client = AGEIClient(
    base_url="https://your-instance.com",
    api_key="your_key",
    organization_id="org_uuid"
)
```

---

## 3. Submit Governed AI Event

```python
# Submit evidence for server-side policy evaluation
result = client.evaluate_gate(
    organization_id=client.organization_id,
    gate_definition_id="gate_uuid",
    policy_version_id="policy_version_uuid",
    resource_type="ai_interaction",
    resource_id="interaction_001",
    event_type="prompt_evaluation",
    event_payload={
        "user_prompt": "Explain this medical test result",
        "requested_model": "gemini-2.0-flash",
        "risk_indicators": ["medical_content", "patient_data"]
    }
)

# Server evaluates policy and returns outcome
gate_outcome = result["gateOutcome"]  # approve|deny|escalate|inspect
decision_code = result["decisionReasonCode"]
receipt_id = result["receiptId"]

print(f"Outcome: {gate_outcome}")
print(f"Reason: {decision_code}")
print(f"Receipt: {receipt_id}")
```

---

## 4. Handle Outcomes

```python
# Server determines outcome - SDK handles response
if result["gateOutcome"] == "approve":
    # ✓ Policy allows action - proceed
    print("✓ Approved - proceeding with AI interaction")
    # Execute your AI call here
    
elif result["gateOutcome"] == "deny":
    # ✗ Policy blocks action
    print(f"✗ Denied: {result['decisionReasonCode']}")
    # Show user why action was blocked
    
elif result["gateOutcome"] == "escalate":
    # ⚠ Requires human review
    hitl_id = result.get("hitlRequestId")
    print(f"⚠ Escalated for human review: {hitl_id}")
    # Notify reviewer, wait for decision
    
elif result["gateOutcome"] == "inspect":
    # ⚠ Allow but flag for audit
    print("⚠ Allowed with inspection - flagged for review")
    # Proceed but mark for compliance audit
```

---

## 5. Create Custom Receipt

```python
# For non-governed events (no gate evaluation)
receipt = client.create_receipt(
    organization_id=client.organization_id,
    receipt_type="dataset_upload_completed",
    receipt_payload={
        "dataset_name": "customer_churn_q2_2026",
        "file_count": 1250,
        "total_rows": 500000,
        "upload_completed_at": "2026-05-22T14:30:00Z",
        "uploader": "data_eng_team"
    },
    resource_type="dataset",
    resource_id="dataset_churn_v2"
)

print(f"Receipt ID: {receipt['receiptId']}")
print(f"Hash: {receipt['receiptHash']}")  # Server-computed sha256:...
```

---

## 6. Agent Session with Tool Evaluation

```python
# Start governed agent session
session = client.start_agent_session(
    organization_id=client.organization_id,
    session_key="support_agent_20260522_001",
    agent_principal_id="agent_uuid",
    workflow_name="customer_support",
    workflow_role="tier1_support",
    policy_version_id="policy_version_uuid"
)

session_id = session["session"]["id"]
print(f"Session started: {session_id}")

# Evaluate tool use (may trigger HITL)
tool_eval = client.evaluate_tool_request(
    organization_id=client.organization_id,
    agent_session_id=session_id,
    tool_definition_id="refund_tool_uuid",
    policy_version_id="policy_version_uuid",
    tool_key="process_refund",
    tool_params={
        "customer_id": "cust_789",
        "amount": 250.00,
        "reason": "damaged_goods"
    },
    agent_principal_id="agent_uuid"
)

if tool_eval["evaluation"]["outcome"] == "approve":
    # Execute refund
    print("✓ Refund approved - processing")
elif tool_eval["evaluation"]["outcome"] == "escalate":
    # Human must approve
    hitl_id = tool_eval.get("hitlRequestId")
    print(f"⚠ Escalated to manager: {hitl_id}")
```

---

## 7. Create Audit Pack

```python
# Package evidence for compliance review
pack = client.create_audit_pack(
    organization_id=client.organization_id,
    pack_name="Q2 2026 Healthcare AI Audit",
    pack_type="ai_text_interface",
    description="Evidence package for SOC 2 Type II review",
    start_date="2026-04-01",
    end_date="2026-06-30"
)

pack_id = pack["auditPackId"]
print(f"Audit pack created: {pack_id}")
```

---

## Important Concepts

### Server Authority

**The SDK submits evidence. The server decides outcomes.**

SDK **CANNOT** set:
- `gate_outcome` (approve/deny/escalate/inspect)
- `decision_reason_code`
- `content_hash` (server computes)
- `signature` (server signs)
- `receipt_id` (server generates)

Server **CONTROLS**:
- Policy evaluation
- Outcome determination
- Cryptographic hashing
- Digital signatures
- Receipt lineage

### Evaluation Status vs Gate Outcome

**`evaluation_status`** = Technical result
- `pass` / `fail` / `warning` / `error`

**`gate_outcome`** = Governance action
- `approve` / `deny` / `escalate` / `inspect`

A `pass` evaluation may still `escalate` if policy requires human review for high-risk actions.

### Canonical Hashing

All hashes use:
```
sha256:<64 lowercase hex>
```

Server computes authoritative hashes. SDK can verify but not create evidence-grade hashes.

---

## Next Steps

1. **Examples**: See [`examples/`](../examples/) for complete runnable scenarios
2. **Full Reference**: See [`README.md`](../README.md) for all client methods and retry behavior
3. **Issues & Feedback**: Open an issue at [CognitiveInsight-ai/agei-sdk-python/issues](https://github.com/CognitiveInsight-ai/agei-sdk-python/issues)

---

## Error Handling

```python
from agei_sdk import AGEIClientError

try:
    result = client.evaluate_gate(...)
except AGEIClientError as e:
    if e.status_code == 401:
        print("Invalid API key")
    elif e.status_code == 403:
        print("Insufficient permissions")
    elif e.status_code == 429:
        print("Rate limit exceeded")
    else:
        print(f"Error: {e.message}")
        print(f"Details: {e.details}")
```

SDK automatically retries on:
- 429 (rate limit) - respects `Retry-After` header
- 500-504 (server errors) - exponential backoff

SDK does **NOT** retry on:
- 400-404 (client errors)
- 401/403 (auth errors)

---

## Testing

```bash
# Run tests
pytest tests/

# Integration tests (requires AGEI instance)
RUN_INTEGRATION_TESTS=1 pytest tests/test_integration.py
```

---

## Support

- **Quick Start**: [`docs/PYTHON_SDK_QUICKSTART.md`](PYTHON_SDK_QUICKSTART.md)
- **Examples**: [`examples/`](../examples/)
- **Issues**: [GitHub Issues](https://github.com/CognitiveInsight-ai/agei-sdk-python/issues)
