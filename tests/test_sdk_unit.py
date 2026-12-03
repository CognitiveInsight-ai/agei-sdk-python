"""
Comprehensive test suite for AGEI Python SDK - Unit Tests

Tests client initialization, request/response handling, and SDK correctness.
"""

import pytest
import os
from unittest.mock import Mock, patch, MagicMock
from agei_sdk import AGEIClient, AGEIClientError
from agei_sdk.version import __version__


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture
def mock_response():
    """Create a mock response object"""
    response = Mock()
    response.ok = True
    response.status_code = 200
    response.json.return_value = {"success": True}
    response.headers = {}
    return response


@pytest.fixture
def client():
    """Create a test client instance"""
    return AGEIClient(
        base_url="https://test.agei.dev",
        api_key="test_key_12345",
        organization_id="org-test-123",
    )


@pytest.fixture
def env_vars():
    """Set up environment variables for testing"""
    os.environ["AGEI_BASE_URL"] = "https://test.agei.dev"
    os.environ["AGEI_API_KEY"] = "test_key_12345"
    os.environ["AGEI_ORGANIZATION_ID"] = "org-test-123"
    yield
    # Cleanup
    os.environ.pop("AGEI_BASE_URL", None)
    os.environ.pop("AGEI_API_KEY", None)
    os.environ.pop("AGEI_ORGANIZATION_ID", None)


# =============================================================================
# CLIENT INITIALIZATION TESTS
# =============================================================================


def test_client_initialization():
    """Test basic client initialization"""
    client = AGEIClient(
        base_url="https://test.agei.dev",
        api_key="test_key",
        organization_id="org-123",
    )

    assert client.base_url == "https://test.agei.dev"
    assert client.api_key == "test_key"
    assert client.organization_id == "org-123"
    assert client.timeout == 30
    assert client.verify_ssl == True
    assert client.max_retries == 3


def test_client_from_env(env_vars):
    """Test client creation from environment variables"""
    client = AGEIClient.from_env()

    assert client.base_url == "https://test.agei.dev"
    assert client.api_key == "test_key_12345"
    assert client.organization_id == "org-test-123"


def test_client_from_env_missing_base_url():
    """Test that missing AGEI_BASE_URL raises error"""
    with pytest.raises(ValueError, match="AGEI_BASE_URL"):
        AGEIClient.from_env()


def test_client_from_env_missing_api_key():
    """Test that missing AGEI_API_KEY raises error"""
    os.environ["AGEI_BASE_URL"] = "https://test.agei.dev"
    try:
        with pytest.raises(ValueError, match="AGEI_API_KEY"):
            AGEIClient.from_env()
    finally:
        os.environ.pop("AGEI_BASE_URL", None)


def test_client_url_trailing_slash():
    """Test that trailing slash is removed from base_url"""
    client = AGEIClient(base_url="https://test.agei.dev/", api_key="test_key")

    assert client.base_url == "https://test.agei.dev"


def test_client_user_agent_uses_version():
    """Test that User-Agent header uses __version__ dynamically"""
    client = AGEIClient(base_url="https://test.agei.dev", api_key="test_key")

    user_agent = client.session.headers.get("User-Agent")
    assert user_agent == f"AGEI-Python-SDK/{__version__}"
    assert "2.1.0" in user_agent


def test_version_consistency():
    """Test that __version__ matches expected version"""
    assert __version__ == "2.1.0"


# =============================================================================
# ORGANIZATION ID RESOLUTION TESTS
# =============================================================================


def test_resolve_organization_id_from_parameter():
    """Test _resolve_organization_id prefers parameter over default"""
    client = AGEIClient(
        base_url="https://test.agei.dev",
        api_key="test_key",
        organization_id="default-org-123",
    )

    resolved = client._resolve_organization_id("override-org-456")
    assert resolved == "override-org-456"


def test_resolve_organization_id_from_default():
    """Test _resolve_organization_id uses default when parameter is None"""
    client = AGEIClient(
        base_url="https://test.agei.dev",
        api_key="test_key",
        organization_id="default-org-123",
    )

    resolved = client._resolve_organization_id(None)
    assert resolved == "default-org-123"


def test_resolve_organization_id_raises_when_both_missing():
    """Test _resolve_organization_id raises ValueError when both are None"""
    client = AGEIClient(
        base_url="https://test.agei.dev",
        api_key="test_key",
        organization_id=None,
    )

    with pytest.raises(ValueError, match="organization_id is required"):
        client._resolve_organization_id(None)


# =============================================================================
# RESPONSE NORMALIZATION TESTS
# =============================================================================


def test_normalize_response_camelcase_to_snake_case():
    """Test _normalize_response converts camelCase to snake_case"""
    client = AGEIClient(base_url="https://test.agei.dev", api_key="test_key")

    camel_response = {
        "gateOutcome": "approve",
        "evaluationStatus": "pass",
        "decisionReasonCode": "policy_passed",
        "receiptId": "receipt-123",
        "receiptHash": "sha256:abc123",
    }

    normalized = client._normalize_response(camel_response)

    # Check snake_case keys exist
    assert normalized["gate_outcome"] == "approve"
    assert normalized["evaluation_status"] == "pass"
    assert normalized["decision_reason_code"] == "policy_passed"
    assert normalized["receipt_id"] == "receipt-123"
    assert normalized["receipt_hash"] == "sha256:abc123"

    # Check camelCase keys still exist for backward compatibility
    assert normalized["gateOutcome"] == "approve"
    assert normalized["evaluationStatus"] == "pass"


def test_normalize_response_preserves_unmapped_keys():
    """Test _normalize_response preserves keys not in mapping"""
    client = AGEIClient(base_url="https://test.agei.dev", api_key="test_key")

    response = {
        "customKey": "customValue",
        "anotherField": 123,
    }

    normalized = client._normalize_response(response)

    assert normalized["customKey"] == "customValue"
    assert normalized["anotherField"] == 123


# =============================================================================
# GATE EVALUATION TESTS
# =============================================================================


@patch("requests.Session.request")
def test_evaluate_gate_success(mock_request, client):
    """Test successful gate evaluation"""
    mock_request.return_value.ok = True
    mock_request.return_value.json.return_value = {
        "gateOutcome": "approve",
        "decisionReasonCode": "model_quality_passed",
        "receiptId": "receipt-123",
        "receiptHash": "sha256:abc123",
    }

    result = client.evaluate_gate(
        gate_definition_id="gate-456",
        policy_version_id="policy-789",
        resource_type="model",
        resource_id="model-001",
        event_payload={"accuracy": 0.95},
        organization_id="org-123",
    )

    # Check normalized keys
    assert result["gate_outcome"] == "approve"
    assert result["decision_reason_code"] == "model_quality_passed"
    assert result["receipt_id"] == "receipt-123"

    # Check backward compatibility with camelCase
    assert result["gateOutcome"] == "approve"


@patch("requests.Session.request")
def test_evaluate_gate_validates_outcome(mock_request, client):
    """Test that invalid gate outcomes are rejected"""
    mock_request.return_value.ok = True
    mock_request.return_value.json.return_value = {
        "gateOutcome": "invalid_outcome",  # Not in approve|deny|escalate|inspect
    }

    with pytest.raises(AGEIClientError, match="Invalid gate outcome"):
        client.evaluate_gate(
            gate_definition_id="gate-456",
            policy_version_id="policy-789",
            resource_type="model",
            resource_id="model-001",
            event_payload={},
            organization_id="org-123",
        )


@patch("requests.Session.request")
def test_evaluate_gate_accepts_all_valid_outcomes(mock_request, client):
    """Test that all four valid gate outcomes are accepted"""
    valid_outcomes = ["approve", "deny", "escalate", "inspect"]

    for outcome in valid_outcomes:
        mock_request.return_value.ok = True
        mock_request.return_value.json.return_value = {
            "gateOutcome": outcome,
            "decisionReasonCode": "test",
            "receiptId": "receipt-123",
        }

        result = client.evaluate_gate(
            gate_definition_id="gate-456",
            policy_version_id="policy-789",
            resource_type="model",
            resource_id="model-001",
            event_payload={},
            organization_id="org-123",
        )

        assert result["gate_outcome"] == outcome


# =============================================================================
# RECEIPT VERIFICATION TESTS
# =============================================================================


@patch("requests.Session.request")
def test_verify_receipt_uses_correct_endpoint(mock_request, client):
    """Test that verify_receipt uses /api/v1/receipts/{id}/verify"""
    mock_request.return_value.ok = True
    mock_request.return_value.json.return_value = {
        "verified": True,
        "signatureValid": True,
    }

    client.verify_receipt("receipt-123")

    # Check that the correct endpoint was called
    mock_request.assert_called_once()
    args, kwargs = mock_request.call_args
    assert kwargs["method"] == "POST"
    assert kwargs["url"] == "https://test.agei.dev/api/v1/receipts/receipt-123/verify"


# =============================================================================
# AUDIT PACK TESTS
# =============================================================================


@patch("requests.Session.request")
def test_create_audit_pack_uses_correct_payload(mock_request, client):
    """Test that create_audit_pack sends correct payload shape"""
    mock_request.return_value.ok = True
    mock_request.return_value.json.return_value = {
        "auditPackId": "pack-123",
        "packName": "Test Pack",
    }

    client.create_audit_pack(
        pack_name="Test Pack",
        pack_type="ai_text_interface",
        description="Test description",
        start_date="2026-01-01",
        end_date="2026-12-31",
    )

    # Check the payload sent
    args, kwargs = mock_request.call_args
    payload = kwargs["json"]

    assert payload["organizationId"] == "org-test-123"  # Should include org ID
    assert payload["packName"] == "Test Pack"
    assert payload["packType"] == "ai_text_interface"
    assert payload["description"] == "Test description"
    assert payload["startDate"] == "2026-01-01"
    assert payload["endDate"] == "2026-12-31"

    # Old fields should NOT be present
    assert "packDefinitionId" not in payload
    assert "resourceType" not in payload
    assert "timeRange" not in payload


@patch("requests.Session.request")
def test_create_audit_pack_uses_org_id_fallback(mock_request, client):
    """Test that create_audit_pack uses default organization_id"""
    mock_request.return_value.ok = True
    mock_request.return_value.json.return_value = {"auditPackId": "pack-123"}

    # Don't pass organization_id - should use client default
    client.create_audit_pack(
        pack_name="Test Pack",
        pack_type="ai_text_interface",
    )

    # Should not raise an error
    mock_request.assert_called_once()


# =============================================================================
# SDK AUTHORITY TESTS (Server decides, not client)
# =============================================================================


def test_sdk_does_not_send_gate_outcome_in_request():
    """Test that SDK never sends gate_outcome in request payload"""
    client = AGEIClient(base_url="https://test.agei.dev", api_key="test_key")

    # Gate evaluation request should NOT contain gate_outcome
    with patch("requests.Session.request") as mock_request:
        mock_request.return_value.ok = True
        mock_request.return_value.json.return_value = {
            "gateOutcome": "approve",
            "receiptId": "receipt-123",
        }

        client.evaluate_gate(
            gate_definition_id="gate-456",
            policy_version_id="policy-789",
            resource_type="model",
            resource_id="model-001",
            event_payload={},
            organization_id="org-123",
        )

        args, kwargs = mock_request.call_args
        payload = kwargs.get("json") or kwargs.get("data")

        # Server-controlled fields must NOT be in request
        assert "gateOutcome" not in payload
        assert "gate_outcome" not in payload
        assert "evaluationStatus" not in payload
        assert "evaluation_status" not in payload
        assert "decisionReasonCode" not in payload
        assert "decision_reason_code" not in payload
        assert "contentHash" not in payload
        assert "content_hash" not in payload
        assert "signature" not in payload
        assert "signingKeyId" not in payload
        assert "signing_key_id" not in payload
        assert "signedBy" not in payload
        assert "signed_by" not in payload
        assert "signedAt" not in payload
        assert "signed_at" not in payload
        assert "receiptId" not in payload
        assert "receipt_id" not in payload


# =============================================================================
# NOT IMPLEMENTED ENDPOINT TESTS
# =============================================================================


def test_get_receipt_lineage_raises_not_implemented():
    """Test that get_receipt_lineage raises NotImplementedError with endpoint name"""
    client = AGEIClient(base_url="https://test.agei.dev", api_key="test_key")

    with pytest.raises(NotImplementedError) as exc_info:
        client.get_receipt_lineage("receipt-123")

    assert "GET /api/v1/receipts/{receipt_id}/lineage" in str(exc_info.value)


def test_get_gate_raises_not_implemented():
    """Test that get_gate raises NotImplementedError with endpoint name"""
    client = AGEIClient(base_url="https://test.agei.dev", api_key="test_key")

    with pytest.raises(NotImplementedError) as exc_info:
        client.get_gate("gate-123")

    assert "GET /api/v1/gates/{gate_id}" in str(exc_info.value)


def test_end_agent_session_raises_not_implemented():
    """Test that end_agent_session raises NotImplementedError with endpoint name"""
    client = AGEIClient(base_url="https://test.agei.dev", api_key="test_key")

    with pytest.raises(NotImplementedError) as exc_info:
        client.end_agent_session("session-123")

    assert "POST /api/v1/agents/sessions/{session_id}/end" in str(exc_info.value)


def test_register_artifact_release_raises_not_implemented():
    """Test that register_artifact_release raises NotImplementedError"""
    client = AGEIClient(base_url="https://test.agei.dev", api_key="test_key")

    with pytest.raises(NotImplementedError) as exc_info:
        client.register_artifact_release(
            artifact_type="model",
            artifact_identifier="model-v1",
            artifact_version="1.0.0",
            release_context={},
            cryptographic_evidence={},
        )

    assert "POST /api/v1/provenance/artifact-release" in str(exc_info.value)


# =============================================================================
# ERROR HANDLING TESTS
# =============================================================================


@patch("requests.Session.request")
def test_client_error_handling(mock_request, client):
    """Test AGEIClientError is raised on API errors"""
    mock_request.return_value.ok = False
    mock_request.return_value.status_code = 400
    mock_request.return_value.json.return_value = {
        "error": "Invalid request",
        "details": {"field": "missing"},
    }

    with pytest.raises(AGEIClientError) as exc_info:
        client.evaluate_gate(
            organization_id="org-123",
            gate_definition_id="gate-456",
            policy_version_id="policy-789",
            resource_type="model",
            resource_id="model-001",
            event_payload={},
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.message == "Invalid request"


@patch("requests.Session.request")
def test_retry_on_rate_limit(mock_request, client):
    """Test that client retries on 429 rate limit"""
    # First call returns 429, second succeeds
    mock_request.return_value.ok = False
    mock_request.return_value.status_code = 429
    mock_request.return_value.headers = {"Retry-After": "1"}

    with pytest.raises(AGEIClientError) as exc_info:
        client.evaluate_gate(
            organization_id="org-123",
            gate_definition_id="gate-456",
            policy_version_id="policy-789",
            resource_type="model",
            resource_id="model-001",
            event_payload={},
        )

    # Should have retried
    assert mock_request.call_count >= 2


# =============================================================================
# METHOD WRAPPER TESTS (Endpoints that exist)
# =============================================================================


@patch("requests.Session.request")
def test_list_policies_wrapper(mock_request, client):
    """Test that list_policies wrapper exists and calls correct endpoint"""
    mock_request.return_value.ok = True
    mock_request.return_value.json.return_value = {"policies": []}

    client.list_policies()

    args, kwargs = mock_request.call_args
    assert kwargs["method"] == "GET"
    assert "/api/v1/policies" in kwargs["url"]


@patch("requests.Session.request")
def test_list_gates_wrapper(mock_request, client):
    """Test that list_gates wrapper exists and calls correct endpoint"""
    mock_request.return_value.ok = True
    mock_request.return_value.json.return_value = {"gates": []}

    client.list_gates()

    args, kwargs = mock_request.call_args
    assert kwargs["method"] == "GET"
    assert "/api/v1/gates" in kwargs["url"]


@patch("requests.Session.request")
def test_seal_audit_pack_wrapper(mock_request, client):
    """Test that seal_audit_pack wrapper exists and calls correct endpoint"""
    mock_request.return_value.ok = True
    mock_request.return_value.json.return_value = {
        "success": True,
        "packHash": "sha256:abc123",
    }

    client.seal_audit_pack("pack-123")

    args, kwargs = mock_request.call_args
    assert kwargs["method"] == "POST"
    assert "/api/v1/audit-packs/pack-123/seal" in kwargs["url"]


# =============================================================================
# COMPILATION TEST
# =============================================================================


def test_sdk_files_compile():
    """Test that all SDK Python files compile without errors"""
    import agei_sdk
    import agei_sdk.client
    import agei_sdk.models
    import agei_sdk.version

    # If we got here, files compiled successfully
    assert True


def test_models_import():
    """Test that models can be imported"""
    from agei_sdk.models import (
        GateOutcome,
        EvaluationStatus,
        ReceiptCreateRequest,
        GateEvaluationRequest,
        GateEvaluationResponse,
    )

    # Check type definitions
    assert "approve" in GateOutcome.__args__
    assert "deny" in GateOutcome.__args__
    assert "escalate" in GateOutcome.__args__
    assert "inspect" in GateOutcome.__args__
