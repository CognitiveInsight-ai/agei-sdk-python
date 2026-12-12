# AGEI Python SDK

Official Python client library for **AI Governance Evidence Infrastructure (AGEI)**.

[![Python Version](https://img.shields.io/pypi/pyversions/agei-sdk)](https://pypi.org/project/agei-sdk/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

## What is AGEI?

AGEI is an AI Governance Evidence Infrastructure that provides:
- **Server-side policy gate evaluation** - Platform makes governance decisions, not your code
- **Cryptographic receipts** - Canonicalized, hashed, and signed evidence
- **Provenance tracking** - Complete lineage from dataset to deployment to inference
- **Lazy capsule materialization** - Evidence available when auditors need it
- **HITL integration** - Human-in-the-loop review for critical decisions

## Installation

### From GitHub (pip)
```bash
pip install "git+https://github.com/CognitiveInsight-ai/agei-sdk-python.git"
```

### From source
```bash
git clone https://github.com/CognitiveInsight-ai/agei-sdk-python.git
cd agei-sdk-python
pip install -e .
```

### From PyPI (once published)
```bash
pip install agei-sdk
```

### Direct download
Download from your AGEI instance dashboard at `/documentation/sdk-dashboard/download`

## Quick Start

```python
from agei_sdk import AGEIClient

# Initialize client
client = AGEIClient(
    base_url="https://your-agei-instance.com",
    api_key="your_api_key_here"
)

# Evaluate a policy gate
result = client.evaluate_gate(
    organization_id="your-org-id",
    gate_definition_id="training-quality-gate",
    policy_version_id="ml-policy-v1",
    resource_type="model",
    resource_id="fraud-detector-v2",
    event_payload={
        "accuracy": 0.94,
        "precision": 0.92,
        "recall": 0.91,
    }
)

# Platform returns its decision
if result['gateOutcome'] == 'approve':
    print("✓ Approved for deployment")
    deploy_model()
elif result['gateOutcome'] == 'deny':
    print(f"✗ Denied: {result['decisionReasonCode']}")
elif result['gateOutcome'] == 'escalate':
    print(f"⚠ Escalated to HITL review: {result.get('hitl', {}).get('requestNumber')}")
```

## Configuration

### Environment Variables
```bash
export AGEI_BASE_URL="https://your-agei-instance.com"
export AGEI_API_KEY="your_api_key_here"
```

```python
from agei_sdk import AGEIClient

# Load from environment
client = AGEIClient.from_env()
```

### `.env` File
```env
AGEI_BASE_URL=https://your-agei-instance.com
AGEI_API_KEY=your_api_key_here
AGEI_VERIFY_SSL=true
```

## Core Features

### 1. Policy Gate Evaluation
Submit evidence for server-side governance decisions:

```python
result = client.evaluate_gate(
    organization_id="org-123",
    gate_definition_id="deployment-gate",
    policy_version_id="prod-ready-v1",
    resource_type="deployment",
    resource_id="deploy-456",
    event_payload={
        "model_accuracy": 0.95,
        "security_scan": "passed",
        "performance_benchmark": "meets_sla"
    }
)

print(f"Outcome: {result['gateOutcome']}")
print(f"Receipt Hash: {result['receiptHash']}")
```

### 2. Agent Session Management
Track agent sessions with governance:

```python
# Start session
session = client.start_agent_session(
    organization_id="org-123",
    session_key="support-session-001",
    agent_principal_id="agent-789",
    workflow_name="customer_support",
    session_context={
        "customer_id": "cust-456",
        "issue_type": "billing"
    }
)

print(f"Session ID: {session['session']['id']}")
print(f"Receipt: {session['receipt']['hash']}")
```

### 3. Agent Tool Evaluation (Pre-Action Proof)
Evaluate tool requests with automatic HITL escalation:

```python
result = client.evaluate_tool_request(
    organization_id="org-123",
    agent_session_id=session['session']['id'],
    tool_definition_id="tool-send-message",
    policy_version_id="agent-policy-v1",
    tool_key="send_customer_message",
    tool_params={
        "message": "Your refund has been processed",
        "customer_id": "cust-456"
    },
    agent_principal_id="agent-789"
)

# Check for HITL escalation
if 'hitl' in result:
    print(f"⚠ Escalated: {result['hitl']['requestNumber']}")
    print(f"Review at: {result['hitl']['approvalLink']}")
else:
    print(f"Outcome: {result['gateEvaluation']['outcome']}")
```

### 4. HITL (Human-in-the-Loop)
Create manual review requests:

```python
hitl = client.create_hitl_request(
    organization_id="org-123",
    request_type="model_deployment",
    resource_type="ai_model",
    resource_id="model-credit-risk-v3",
    risk_classification="high",
    required_reviewer_role="model_risk_reviewer",
    policy_reason_code="HIGH_RISK_MODEL_DEPLOYMENT",
    evidence_summary={
        "model_name": "credit-risk-v3",
        "accuracy": 0.94,
        "bias_score": 0.03
    },
    expiration_hours=48
)

print(f"Request #{hitl['requestNumber']}")
print(f"Expires: {hitl['expiresAt']}")
print(f"Review URL: {hitl['approvalLink']}")
```

### 5. Agent Security Monitoring
Monitor agent behavior anomalies:

```python
# List anomaly alerts
alerts = client.list_anomaly_alerts(
    organization_id="org-123",
    status="open",
    severity="critical"
)

for alert in alerts['alerts']:
    print(f"{alert['anomaly_type']}: {alert['description']}")
    print(f"  Severity: {alert['severity']}")
    print(f"  Deviation: {alert['deviation_score']}σ")

# Create behavior baseline
baseline = client.create_behavior_baseline(
    organization_id="org-123",
    agent_principal_id="agent-789",
    typical_tools_used=["lookup_customer", "send_email", "create_ticket"],
    typical_request_volume_per_hour=45,
    max_requests_per_minute=100
)
```

### 6. Receipt Management
Create and verify cryptographic receipts:

```python
# Create receipt
receipt = client.create_receipt(
    organization_id="org-123",
    receipt_type="model_inference",
    receipt_payload={
        "model_id": "fraud-detector-v2",
        "prediction": "approved",
        "confidence": 0.92
    },
    resource_type="inference",
    resource_id="inf-001"
)

# Verify receipt integrity
verification = client.verify_receipt(receipt['receiptId'])
print(f"Valid: {verification['valid']}")
```

### 7. Audit Pack Materialization
Generate compliance-ready audit packs:

```python
pack = client.create_audit_pack(
    organization_id="org-123",
    pack_definition_id="quarterly-ml-audit",
    resource_type="model",
    resource_id="fraud-detector-v2",
    time_range={
        "start": "2026-01-01T00:00:00Z",
        "end": "2026-03-31T23:59:59Z"
    }
)

print(f"Audit Pack ID: {pack['id']}")
print(f"Download URL: {pack['downloadUrl']}")
```

## Error Handling

The SDK includes comprehensive error handling with automatic retry:

```python
from agei_sdk import AGEIClient, AGEIClientError

client = AGEIClient(base_url="...", api_key="...")

try:
    result = client.evaluate_gate(...)
except AGEIClientError as e:
    print(f"Error: {e.message}")
    print(f"Status Code: {e.status_code}")
    print(f"Details: {e.details}")
```

### Automatic Retry
- **Rate Limits (429)**: Respects `Retry-After` header
- **Server Errors (500+)**: Exponential backoff
- **Network Errors**: Configurable retries
- **Client Errors (400s)**: No retry (fix request)

## Advanced Configuration

```python
client = AGEIClient(
    base_url="https://your-instance.com",
    api_key="your_key",
    timeout=60,  # Request timeout in seconds
    verify_ssl=True,  # SSL verification (disable for testing only)
    max_retries=5,  # Maximum retry attempts
    retry_backoff=2.0,  # Backoff multiplier
)
```

## Getting Help

### Documentation
- [Quick Start Guide](docs/PYTHON_SDK_QUICKSTART.md)
- [Examples](examples/)
- [Platform Website](https://agei.cognitiveinsight.ai)

### Support
- **SDK Issues**: Use the "Report SDK Issue" button in your AGEI dashboard
- **Email**: founder@cognitiveinsight.ai
- **GitHub Discussions**: [CognitiveInsight-ai/agei-sdk-python/discussions](https://github.com/CognitiveInsight-ai/agei-sdk-python/discussions)
- **GitHub Issues**: [CognitiveInsight-ai/agei-sdk-python/issues](https://github.com/CognitiveInsight-ai/agei-sdk-python/issues)


### Quick Support Form
Submit issues directly from your code:
```python
# Available in your AGEI instance dashboard
# Navigate to: /dashboard/sdk-support
```

## Development

### Running Tests
```bash
pip install -e ".[dev]"
pytest tests/ -v
pytest tests/ --cov=agei_sdk
```

### Code Quality
```bash
black agei_sdk/
flake8 agei_sdk/
mypy agei_sdk/
```

## Examples

See the [examples](examples/) directory for runnable demos:
- `01_create_receipt.py` — Create and verify cryptographic evidence receipts
- `02_submit_governed_ai_interaction.py` — Evaluate AI interactions through server-side policy gates

## License

Apache License 2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE) for details.

## Contributing

Contributions are welcome via GitHub issues and pull requests at [CognitiveInsight-ai/agei-sdk-python](https://github.com/CognitiveInsight-ai/agei-sdk-python).

---

**Built with ❤️ for AI Governance**
