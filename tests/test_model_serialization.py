"""
Tests for Pydantic model serialization with camelCase aliases

Validates that models correctly serialize to API-compatible camelCase payloads.
"""

import pytest
from agei_sdk.models import (
    ReceiptCreateRequest,
    GateEvaluationRequest,
    AuditPackCreateRequest,
)


def test_receipt_create_request_serialization():
    """Test ReceiptCreateRequest serializes with camelCase aliases"""
    request = ReceiptCreateRequest(
        organization_id="org-123",
        receipt_type="model_training",
        receipt_payload={"accuracy": 0.95},
        resource_type="model",
        resource_id="model-001",
        link_type="derives_from",
    )

    # Serialize with aliases (camelCase for API)
    payload = request.model_dump(by_alias=True, exclude_none=True)

    # Check camelCase keys
    assert payload["organizationId"] == "org-123"
    assert payload["receiptType"] == "model_training"
    assert payload["receiptPayload"] == {"accuracy": 0.95}
    assert payload["resourceType"] == "model"
    assert payload["resourceId"] == "model-001"
    assert payload["linkType"] == "derives_from"

    # Check snake_case keys NOT present
    assert "organization_id" not in payload
    assert "receipt_type" not in payload


def test_gate_evaluation_request_serialization():
    """Test GateEvaluationRequest serializes with camelCase aliases"""
    request = GateEvaluationRequest(
        organization_id="org-123",
        gate_definition_id="gate-456",
        policy_version_id="policy-789",
        resource_type="model",
        resource_id="model-001",
        event_type="training_complete",
        event_payload={"accuracy": 0.95},
        link_type="derives_from",
    )

    # Serialize with aliases
    payload = request.model_dump(by_alias=True, exclude_none=True)

    # Check camelCase keys
    assert payload["organizationId"] == "org-123"
    assert payload["gateDefinitionId"] == "gate-456"
    assert payload["policyVersionId"] == "policy-789"
    assert payload["resourceType"] == "model"
    assert payload["resourceId"] == "model-001"
    assert payload["eventType"] == "training_complete"
    assert payload["eventPayload"] == {"accuracy": 0.95}
    assert payload["linkType"] == "derives_from"

    # Check snake_case keys NOT present
    assert "organization_id" not in payload
    assert "gate_definition_id" not in payload
    assert "policy_version_id" not in payload


def test_audit_pack_create_request_serialization():
    """Test AuditPackCreateRequest serializes with camelCase aliases"""
    request = AuditPackCreateRequest(
        organization_id="org-123",
        pack_name="Q2 2026 Review",
        pack_type="ai_text_interface",
        description="Quarterly audit",
        start_date="2026-04-01",
        end_date="2026-06-30",
        scope_filter={"resource_type": "model"},
        tags={"quarter": "Q2"},
    )

    # Serialize with aliases
    payload = request.model_dump(by_alias=True, exclude_none=True)

    # Check camelCase keys
    assert payload["organizationId"] == "org-123"
    assert payload["packName"] == "Q2 2026 Review"
    assert payload["packType"] == "ai_text_interface"
    assert payload["description"] == "Quarterly audit"
    assert payload["startDate"] == "2026-04-01"
    assert payload["endDate"] == "2026-06-30"
    assert payload["scopeFilter"] == {"resource_type": "model"}
    assert payload["tags"] == {"quarter": "Q2"}

    # Check snake_case keys NOT present
    assert "organization_id" not in payload
    assert "pack_name" not in payload
    assert "start_date" not in payload


def test_model_exclude_none():
    """Test that None values are excluded from serialization"""
    request = AuditPackCreateRequest(
        organization_id="org-123",
        pack_name="Test Pack",
        pack_type="custom",
        description=None,  # Explicitly None
        start_date=None,
    )

    # Serialize excluding None values
    payload = request.model_dump(by_alias=True, exclude_none=True)

    assert "organizationId" in payload
    assert "packName" in payload
    assert "packType" in payload
    assert "description" not in payload  # Excluded
    assert "startDate" not in payload  # Excluded


def test_model_with_optional_upstream_receipts():
    """Test that optional upstream receipts work correctly"""
    # Without upstream receipts
    request1 = ReceiptCreateRequest(
        organization_id="org-123",
        receipt_type="test",
        receipt_payload={},
        resource_type="test",
        resource_id="test-001",
    )

    payload1 = request1.model_dump(by_alias=True, exclude_none=True)
    assert "upstreamReceiptIds" not in payload1

    # With upstream receipts
    request2 = ReceiptCreateRequest(
        organization_id="org-123",
        receipt_type="test",
        receipt_payload={},
        resource_type="test",
        resource_id="test-001",
        upstream_receipt_ids=["receipt-1", "receipt-2"],
    )

    payload2 = request2.model_dump(by_alias=True, exclude_none=True)
    assert payload2["upstreamReceiptIds"] == ["receipt-1", "receipt-2"]


def test_model_populate_by_name():
    """Test that models accept both camelCase and snake_case input"""
    # Using snake_case (Python style)
    request1 = GateEvaluationRequest(
        organization_id="org-123",
        gate_definition_id="gate-456",
        policy_version_id="policy-789",
        resource_type="model",
        resource_id="model-001",
        event_type="test",
        event_payload={},
    )

    # Using camelCase (API style) - should also work with populate_by_name=True
    request2 = GateEvaluationRequest(
        organizationId="org-123",
        gateDefinitionId="gate-456",
        policyVersionId="policy-789",
        resourceType="model",
        resourceId="model-001",
        eventType="test",
        eventPayload={},
    )

    # Both should produce the same output
    payload1 = request1.model_dump(by_alias=True)
    payload2 = request2.model_dump(by_alias=True)

    assert payload1 == payload2
