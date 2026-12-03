"""
AGEI SDK Data Models

Pydantic models for request/response payloads aligned to DATABASE.md and API endpoints.

These models represent API payloads, not raw database rows.
Server controls evidence creation, signing, and hashing.
"""

from typing import Dict, List, Optional, Any, Literal
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


# ==============================================================================
# GATE OUTCOMES & EVALUATION STATUS
# ==============================================================================

GateOutcome = Literal["approve", "deny", "escalate", "inspect"]
EvaluationStatus = Literal["pass", "fail", "warning", "error"]


# ==============================================================================
# RECEIPTS
# ==============================================================================


class ReceiptCreateRequest(BaseModel):
    """Request to create a receipt"""

    model_config = ConfigDict(populate_by_name=True)

    organization_id: str = Field(
        ..., alias="organizationId", description="Organization UUID"
    )
    receipt_type: str = Field(
        ..., alias="receiptType", description="Receipt type identifier"
    )
    receipt_payload: Dict[str, Any] = Field(
        ..., alias="receiptPayload", description="Evidence payload"
    )
    resource_type: str = Field(..., alias="resourceType", description="Resource type")
    resource_id: str = Field(..., alias="resourceId", description="Resource identifier")
    upstream_receipt_ids: Optional[List[str]] = Field(
        None, alias="upstreamReceiptIds", description="Parent receipt UUIDs for lineage"
    )
    link_type: str = Field(
        "derives_from", alias="linkType", description="Lineage link type"
    )


class ReceiptResponse(BaseModel):
    """Response from receipt creation"""

    success: bool
    receipt_id: str = Field(..., description="Server-generated receipt UUID")
    receipt_hash: str = Field(
        ..., description="Server-computed content hash (sha256:...)"
    )
    signature: Optional[str] = Field(None, description="Server-generated signature")
    created_at: Optional[str] = None


class ReceiptLineageNode(BaseModel):
    """Node in receipt lineage graph"""

    receipt_id: str
    link_type: str
    depth: int
    receipt_type: str
    created_at: str


class ReceiptLineageResponse(BaseModel):
    """Receipt lineage chain"""

    receipt_id: str
    upstream: List[ReceiptLineageNode]
    downstream: List[ReceiptLineageNode]


# ==============================================================================
# GATE EVALUATIONS
# ==============================================================================


class GateEvaluationRequest(BaseModel):
    """Request for gate evaluation (server-side policy evaluation)"""

    model_config = ConfigDict(populate_by_name=True)

    organization_id: str = Field(
        ..., alias="organizationId", description="Organization UUID"
    )
    gate_definition_id: str = Field(
        ..., alias="gateDefinitionId", description="Gate UUID"
    )
    policy_version_id: str = Field(
        ..., alias="policyVersionId", description="Policy version UUID"
    )
    resource_type: str = Field(..., alias="resourceType", description="Resource type")
    resource_id: str = Field(..., alias="resourceId", description="Resource identifier")
    event_type: str = Field(..., alias="eventType", description="Event type")
    event_payload: Dict[str, Any] = Field(
        ..., alias="eventPayload", description="Evidence data"
    )
    upstream_receipt_ids: Optional[List[str]] = Field(None, alias="upstreamReceiptIds")
    link_type: str = Field("derives_from", alias="linkType")


class GateEvaluationResponse(BaseModel):
    """Response from gate evaluation (server decides outcome)"""

    success: bool
    evaluation_id: str = Field(..., description="Server-generated gate_evaluation UUID")
    receipt_id: str = Field(..., description="Receipt UUID for this evaluation")
    gate_outcome: GateOutcome = Field(
        ..., description="Server-determined outcome: approve|deny|escalate|inspect"
    )
    evaluation_status: EvaluationStatus = Field(
        ..., description="Technical evaluation result"
    )
    decision_reason_code: str = Field(..., description="Machine-readable reason")
    evaluation_details: Optional[Dict[str, Any]] = None
    hitl_request_id: Optional[str] = Field(
        None, description="HITL request ID if escalated"
    )
    approved_at: Optional[str] = None


# ==============================================================================
# POLICIES & GATES
# ==============================================================================


class PolicySummary(BaseModel):
    """Policy set summary"""

    policy_set_id: str
    name: str
    slug: str
    description: Optional[str] = None
    is_active: bool
    current_version: Optional[Dict[str, Any]] = None


class PolicyVersionSummary(BaseModel):
    """Policy version summary"""

    version_id: str
    version_number: int
    policy_set_id: str
    policy_payload: Dict[str, Any]
    payload_hash: str
    is_published: bool
    is_current: bool
    created_at: str


class GateDefinitionSummary(BaseModel):
    """Gate definition summary"""

    gate_id: str
    name: str
    slug: str
    gate_type: str
    description: Optional[str] = None
    policy_set_id: Optional[str] = None
    policy_version_id: Optional[str] = None
    is_active: bool
    is_required: bool


# ==============================================================================
# AGENT SESSIONS
# ==============================================================================


class AgentSessionRequest(BaseModel):
    """Request to create or resume agent session"""

    organization_id: str
    session_key: str = Field(..., description="Human-readable session identifier")
    agent_principal_id: str = Field(..., description="Agent principal UUID")
    workflow_name: Optional[str] = None
    workflow_role: Optional[str] = None
    policy_version_id: Optional[str] = None
    session_context: Optional[Dict[str, Any]] = None


class AgentSessionResponse(BaseModel):
    """Agent session response"""

    success: bool
    session: Dict[str, Any] = Field(
        ..., description="Session object with id (UUID), sessionKey, status"
    )
    receipt: Optional[Dict[str, Any]] = Field(
        None, description="agent_session_start receipt if created"
    )


class ToolInvocationRequest(BaseModel):
    """Request to evaluate tool invocation"""

    organization_id: str
    agent_session_id: str = Field(..., description="Agent session UUID")
    tool_definition_id: str = Field(..., description="Tool definition UUID")
    policy_version_id: str
    tool_key: str = Field(..., description="Tool identifier string")
    tool_params: Dict[str, Any]
    agent_principal_id: str


class ToolInvocationResponse(BaseModel):
    """Tool evaluation response (may include HITL escalation)"""

    success: bool
    evaluation: Dict[str, Any] = Field(
        ..., description="Evaluation result with status, outcome, reason"
    )
    tool_invocation_id: str
    receipt_id: Optional[str] = None
    hitl_request_id: Optional[str] = Field(
        None, description="Present if escalated to human review"
    )


# ==============================================================================
# HITL (HUMAN-IN-THE-LOOP)
# ==============================================================================


class HITLRequestCreate(BaseModel):
    """Request to create HITL escalation"""

    organization_id: str
    request_type: str
    policy_reason_code: str
    required_reviewer_role: str
    evidence_summary: Dict[str, Any]
    gate_evaluation_id: Optional[str] = None
    original_receipt_id: Optional[str] = None
    resource_type: str
    resource_id: str
    policy_version_id: Optional[str] = None
    risk_classification: str
    dual_approval_required: bool = False
    ai_request_details: Optional[Dict[str, Any]] = None
    lineage_context: Optional[Dict[str, Any]] = None
    customer_facing: bool = False
    customer_context: Optional[Dict[str, Any]] = None
    proposed_customer_message: Optional[str] = None


class HITLRequestResponse(BaseModel):
    """HITL request creation response"""

    hitl_request_id: str
    request_number: str
    status: str
    expires_at: str
    approval_link: Optional[str] = None
    receipt_id: Optional[str] = None


class HITLDecisionRequest(BaseModel):
    """Request to record human decision"""

    reviewer_principal_id: str
    decision: Literal["approve", "deny", "conditional", "modify"]
    decision_reason_code: str
    decision_comment: Optional[str] = None
    conditions: Optional[List[Dict[str, Any]]] = None
    conditions_expire_at: Optional[str] = None
    modified_output: Optional[str] = None
    modification_rationale: Optional[str] = None
    customer_response_required: bool = False
    customer_response_template_id: Optional[str] = None
    approved_customer_message: Optional[str] = None
    approval_token: Optional[str] = None
    reviewer_role: str


class HITLDecisionResponse(BaseModel):
    """HITL decision response"""

    success: bool
    decision_id: str
    hitl_request_id: str
    status: str
    decision: str
    decided_at: str
    receipt_id: str = Field(..., description="human_decision_recorded receipt")
    workflow_action: Optional[str] = None


class HITLRequestSummary(BaseModel):
    """HITL request summary for queue listing"""

    hitl_request_id: str
    request_number: str
    request_type: str
    status: str
    risk_classification: str
    required_reviewer_role: str
    customer_facing: bool
    created_at: str
    expires_at: str


# ==============================================================================
# AUDIT PACKS
# ==============================================================================


class AuditPackCreateRequest(BaseModel):
    """Request to create audit pack"""

    model_config = ConfigDict(populate_by_name=True)

    organization_id: str = Field(..., alias="organizationId")
    pack_name: str = Field(..., alias="packName")
    pack_type: str = Field(
        ...,
        alias="packType",
        description="ai_text_interface|image_generation|agent_activity|custom",
    )
    description: Optional[str] = None
    start_date: Optional[str] = Field(None, alias="startDate")
    end_date: Optional[str] = Field(None, alias="endDate")
    scope_filter: Optional[Dict[str, Any]] = Field(None, alias="scopeFilter")
    tags: Optional[Dict[str, Any]] = None


class AuditPackSummary(BaseModel):
    """Audit pack summary"""

    audit_pack_id: str
    pack_name: str
    pack_type: str
    description: Optional[str] = None
    is_sealed: bool
    pack_hash: Optional[str] = None
    signature: Optional[str] = None
    created_at: str
    sealed_at: Optional[str] = None
    item_count: int


class AuditPackItemAdd(BaseModel):
    """Request to add item to audit pack"""

    item_type: Literal[
        "receipt",
        "evidence",
        "vault_object",
        "policy_version",
        "gate_evaluation",
        "custom",
    ]
    item_id: str = Field(..., description="UUID of the evidence object")
    item_section: Optional[str] = None
    item_order: Optional[int] = None


class AuditPackItemSummary(BaseModel):
    """Audit pack item summary"""

    item_id: str
    item_type: str
    item_hash: str
    item_order: int
    added_at: str


class AuditPackExportResponse(BaseModel):
    """Audit pack export response"""

    success: bool
    audit_pack: Dict[str, Any]
    items: List[Dict[str, Any]]
    merkle_proofs: Optional[List[Dict[str, Any]]] = None


# ==============================================================================
# PROVENANCE
# ==============================================================================


class ArtifactReleaseRequest(BaseModel):
    """Request to register artifact release (NOT YET IMPLEMENTED)"""

    organization_id: str
    artifact_type: str
    artifact_identifier: str
    artifact_version: str
    release_context: Dict[str, Any]
    cryptographic_evidence: Dict[str, Any]
    watermark_id: Optional[str] = None
    forensic_fingerprint_id: Optional[str] = None
    upstream_receipt_ids: Optional[List[str]] = None


class ProvenanceVerificationRequest(BaseModel):
    """Request to verify artifact provenance (NOT YET IMPLEMENTED)"""

    organization_id: str
    artifact_identifier: str
    artifact_version: Optional[str] = None
    verification_type: str
    artifact_hash: str
    watermark_id: Optional[str] = None
    forensic_fingerprint_id: Optional[str] = None


class ProvenanceVerificationResponse(BaseModel):
    """Provenance verification response"""

    success: bool
    verification_id: str
    receipt_id: str
    verified: bool
    artifact_identifier: str
    provenance_chain: Dict[str, Any]
    verification_failures: List[str]


# ==============================================================================
# ERROR RESPONSE
# ==============================================================================


class ErrorResponse(BaseModel):
    """Standard error response"""

    error: str
    details: Optional[Any] = None
    status_code: Optional[int] = None
