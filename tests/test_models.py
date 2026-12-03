"""
Model validation tests for AGEI SDK

Tests Pydantic models, field validation, and serialization.
"""

import pytest
from pydantic import ValidationError
from agei_sdk.models import (
    GateOutcome,
    EvaluationStatus,
    ReceiptCreateRequest,
    ReceiptResponse,
    GateEvaluationRequest,
    GateEvaluationResponse,
    AuditPackCreateRequest,
    HITLRequestCreate,
)


# =============================================================================
# GATE OUTCOME AND STATUS TESTS
# =============================================================================


def test_gate_outcome_literal():
    """Test that GateOutcome only accepts valid values"""
    valid_outcomes = ["approve", "deny", "escalate", "inspect"]

    for outcome in valid_outcomes:
        assert outcome in GateOutcome.__args__


def test_evaluation_status_literal():
    """Test that EvaluationStatus only accepts valid values"""
    valid_statuses = ["pass", "fail", "warning", "error"]

    for status in valid_statuses:
        assert status in EvaluationStatus.__args__


# =============================================================================
# RECEIPT MODEL TESTS
# =============================================================================


def test_receipt_create_request_validation():
    """Test ReceiptCreateRequest model validation"""
    valid_request = ReceiptCreateRequest(
        organization_id="org-123",
        receipt_type="test_receipt",
        receipt_payload={"test": "data"},
        resource_type="test",
        resource_id="test-001",
    )

    assert valid_request.organization_id == "org-123"
    assert valid_request.receipt_type == "test_receipt"
    assert valid_request.link_type == "derives_from"  # Default value


def test_receipt_create_request_missing_required_fields():
    """Test that missing required fields raises validation error"""
    with pytest.raises(ValidationError):
        ReceiptCreateRequest(
            organization_id="org-123",
            # Missing receipt_type
            receipt_payload={"test": "data"},
            resource_type="test",
            resource_id="test-001",
        )


def test_receipt_response_validation():
    """Test ReceiptResponse model validation"""
    valid_response = ReceiptResponse(
        success=True,
        receipt_id="receipt-123",
        receipt_hash="sha256:abc123def456",
        signature="sig-xyz",
        created_at="2026-05-22T10:00:00Z",
    )

    assert valid_response.success is True
    assert valid_response.receipt_hash.startswith("sha256:")


# =============================================================================
# GATE EVALUATION MODEL TESTS
# =============================================================================


def test_gate_evaluation_request_validation():
    """Test GateEvaluationRequest model validation"""
    valid_request = GateEvaluationRequest(
        organization_id="org-123",
        gate_definition_id="gate-456",
        policy_version_id="policy-789",
        resource_type="model",
        resource_id="model-001",
        event_type="training_complete",
        event_payload={"accuracy": 0.95},
    )

    assert valid_request.organization_id == "org-123"
    assert valid_request.link_type == "derives_from"  # Default


def test_gate_evaluation_response_validation():
    """Test GateEvaluationResponse model validation"""
    valid_response = GateEvaluationResponse(
        success=True,
        evaluation_id="eval-123",
        receipt_id="receipt-456",
        gate_outcome="approve",
        evaluation_status="pass",
        decision_reason_code="model_quality_passed",
    )

    assert valid_response.gate_outcome == "approve"
    assert valid_response.evaluation_status == "pass"


def test_gate_evaluation_response_invalid_outcome():
    """Test that invalid gate outcomes are rejected by model"""
    with pytest.raises(ValidationError):
        GateEvaluationResponse(
            success=True,
            evaluation_id="eval-123",
            receipt_id="receipt-456",
            gate_outcome="invalid",  # Not in valid set
            evaluation_status="pass",
            decision_reason_code="test",
        )


# =============================================================================
# AUDIT PACK MODEL TESTS
# =============================================================================


def test_audit_pack_create_request_validation():
    """Test AuditPackCreateRequest model validation"""
    valid_request = AuditPackCreateRequest(
        organization_id="org-123",
        pack_name="Q2 2026 Review",
        pack_type="ai_text_interface",
        description="Quarterly review",
        start_date="2026-04-01",
        end_date="2026-06-30",
    )

    assert valid_request.pack_name == "Q2 2026 Review"
    assert valid_request.pack_type == "ai_text_interface"


def test_audit_pack_create_optional_fields():
    """Test that audit pack create works with minimal fields"""
    minimal_request = AuditPackCreateRequest(
        organization_id="org-123",
        pack_name="Minimal Pack",
        pack_type="custom",
    )

    assert minimal_request.description is None
    assert minimal_request.start_date is None


# =============================================================================
# HITL MODEL TESTS
# =============================================================================


def test_hitl_request_create_validation():
    """Test HITLRequestCreate model validation"""
    valid_request = HITLRequestCreate(
        organization_id="org-123",
        request_type="refund_approval",
        policy_reason_code="high_risk_transaction",
        required_reviewer_role="manager",
        evidence_summary={"amount": 1500, "reason": "defective_product"},
        resource_type="transaction",
        resource_id="txn-001",
        risk_classification="high",
    )

    assert valid_request.organization_id == "org-123"
    assert valid_request.risk_classification == "high"
    assert valid_request.dual_approval_required is False  # Default


def test_hitl_request_with_customer_context():
    """Test HITL request with customer-facing context"""
    request_with_customer = HITLRequestCreate(
        organization_id="org-123",
        request_type="customer_data_request",
        policy_reason_code="gdpr_right_to_access",
        required_reviewer_role="privacy_officer",
        evidence_summary={"request_type": "data_export"},
        resource_type="privacy_request",
        resource_id="pr-001",
        risk_classification="moderate",
        customer_facing=True,
        customer_context={"customer_id": "cust-123"},
        proposed_customer_message="We will process your request within 30 days.",
    )

    assert request_with_customer.customer_facing is True
    assert request_with_customer.customer_context is not None


# =============================================================================
# MODEL SERIALIZATION TESTS
# =============================================================================


def test_model_to_dict():
    """Test that models can be serialized to dict"""
    request = GateEvaluationRequest(
        organization_id="org-123",
        gate_definition_id="gate-456",
        policy_version_id="policy-789",
        resource_type="model",
        resource_id="model-001",
        event_type="test",
        event_payload={"test": "data"},
    )

    request_dict = request.model_dump()

    assert isinstance(request_dict, dict)
    assert request_dict["organization_id"] == "org-123"
    assert request_dict["event_payload"] == {"test": "data"}


def test_model_exclude_none():
    """Test that None values can be excluded from serialization"""
    request = AuditPackCreateRequest(
        organization_id="org-123",
        pack_name="Test Pack",
        pack_type="custom",
        description=None,  # Explicitly None
        start_date=None,
    )

    # Exclude None values
    request_dict = request.model_dump(exclude_none=True)

    assert "pack_name" in request_dict
    assert "description" not in request_dict
    assert "start_date" not in request_dict
