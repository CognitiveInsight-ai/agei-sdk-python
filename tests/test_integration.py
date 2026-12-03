"""
Integration tests for AGEI SDK against live API

Run these tests against a test AGEI instance with RUN_INTEGRATION_TESTS=1 environment variable.

Example:
    RUN_INTEGRATION_TESTS=1 pytest tests/test_integration.py -m integration
"""

import pytest
import os
from agei_sdk import AGEIClient, AGEIClientError
from datetime import datetime, timezone

# Skip these tests unless explicitly enabled
pytestmark = pytest.mark.skipif(
    not os.getenv("RUN_INTEGRATION_TESTS"),
    reason="Integration tests disabled. Set RUN_INTEGRATION_TESTS=1 to enable",
)


@pytest.fixture
def client():
    """Create client from environment variables"""
    return AGEIClient.from_env()


@pytest.fixture
def test_org_id():
    """Get test organization ID from environment"""
    org_id = os.getenv("TEST_ORG_ID")
    if not org_id:
        pytest.skip("TEST_ORG_ID not set")
    return org_id


@pytest.fixture
def test_gate_id():
    """Get test gate definition ID from environment"""
    gate_id = os.getenv("TEST_GATE_ID")
    if not gate_id:
        pytest.skip("TEST_GATE_ID not set")
    return gate_id


@pytest.fixture
def test_policy_version_id():
    """Get test policy version ID from environment"""
    policy_version_id = os.getenv("TEST_POLICY_VERSION_ID")
    if not policy_version_id:
        pytest.skip("TEST_POLICY_VERSION_ID not set")
    return policy_version_id


@pytest.mark.integration
def test_health_check_integration(client):
    """Test actual health check against API"""
    result = client.health_check()

    # Health check should return some success indicator
    assert result is not None
    # Common health check patterns
    assert "status" in result or "ok" in result or "success" in result


@pytest.mark.integration
def test_create_receipt_integration(client, test_org_id):
    """Test actual receipt creation against API"""
    result = client.create_receipt(
        organization_id=test_org_id,
        receipt_type="test_sdk_integration",
        receipt_payload={
            "test_run": "integration_test",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "sdk_version": "2.1.0",
        },
        resource_type="test",
        resource_id=f"test_integration_{int(datetime.now().timestamp())}",
    )

    # Check response has expected fields (normalized to snake_case)
    assert "receipt_id" in result or "receiptId" in result
    assert "receipt_hash" in result or "receiptHash" in result

    # Hash should be sha256 format
    receipt_hash = result.get("receipt_hash") or result.get("receiptHash")
    assert receipt_hash.startswith("sha256:")


@pytest.mark.integration
def test_verify_receipt_integration(client, test_org_id):
    """Test receipt creation and verification flow"""
    # Create a receipt
    create_result = client.create_receipt(
        organization_id=test_org_id,
        receipt_type="test_verification",
        receipt_payload={"test": "verification_flow"},
        resource_type="test",
        resource_id=f"test_verify_{int(datetime.now().timestamp())}",
    )

    receipt_id = create_result.get("receipt_id") or create_result.get("receiptId")
    assert receipt_id, "Receipt ID not returned"

    # Verify the receipt
    verify_result = client.verify_receipt(receipt_id)

    # Should return verification status
    assert verify_result is not None
    # Common verification result patterns
    verified = (
        verify_result.get("verified")
        or verify_result.get("is_valid")
        or verify_result.get("success")
    )
    assert verified is not None


@pytest.mark.integration
def test_list_policies_integration(client):
    """Test listing policies"""
    result = client.list_policies()

    assert result is not None
    # Should return a list or dict with policies
    assert isinstance(result, dict)


@pytest.mark.integration
def test_list_gates_integration(client):
    """Test listing gates"""
    result = client.list_gates()

    assert result is not None
    assert isinstance(result, dict)


@pytest.mark.integration
def test_gate_evaluation_integration(
    client, test_org_id, test_gate_id, test_policy_version_id
):
    """Test complete gate evaluation workflow"""
    result = client.evaluate_gate(
        organization_id=test_org_id,
        gate_definition_id=test_gate_id,
        policy_version_id=test_policy_version_id,
        resource_type="test_interaction",
        resource_id=f"test_gate_{int(datetime.now().timestamp())}",
        event_type="test_evaluation",
        event_payload={
            "test": "gate_evaluation",
            "risk_level": "low",
            "content_type": "general",
        },
    )

    # Check that server returned an outcome
    gate_outcome = result.get("gate_outcome") or result.get("gateOutcome")
    assert gate_outcome in ["approve", "deny", "escalate", "inspect"]

    # Should have a receipt
    receipt_id = result.get("receipt_id") or result.get("receiptId")
    assert receipt_id is not None

    # Should have a decision reason
    decision_code = result.get("decision_reason_code") or result.get(
        "decisionReasonCode"
    )
    assert decision_code is not None


@pytest.mark.integration
def test_audit_pack_workflow_integration(client, test_org_id):
    """Test audit pack creation workflow"""
    # Create audit pack
    create_result = client.create_audit_pack(
        pack_name=f"SDK Integration Test {datetime.now().isoformat()}",
        pack_type="custom",
        organization_id=test_org_id,
        description="SDK integration test pack",
        tags={"test": "integration", "sdk_version": "2.1.0"},
    )

    pack_id = create_result.get("audit_pack_id") or create_result.get("auditPackId")
    assert pack_id is not None

    # List audit packs (should include our new pack)
    list_result = client.list_audit_packs()
    assert list_result is not None


@pytest.mark.integration
def test_not_implemented_methods_raise_errors(client):
    """Test that NotImplementedError stubs work correctly"""
    with pytest.raises(NotImplementedError, match="lineage"):
        client.get_receipt_lineage("test-receipt-id")

    with pytest.raises(NotImplementedError, match="gate"):
        client.get_gate("test-gate-id")

    with pytest.raises(NotImplementedError, match="session"):
        client.end_agent_session("test-session-id")


@pytest.mark.integration
def test_invalid_api_key_returns_401(client):
    """Test that invalid API key results in 401 error"""
    bad_client = AGEIClient(
        base_url=client.base_url,
        api_key="invalid_key_12345",
        organization_id=client.organization_id,
    )

    with pytest.raises(AGEIClientError) as exc_info:
        bad_client.list_gates()

    # Should be 401 unauthorized
    assert exc_info.value.status_code == 401
