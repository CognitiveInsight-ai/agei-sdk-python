"""
AGEI Python SDK - AI Governance Evidence Infrastructure

Official Python client library for submitting lifecycle evidence to AGEI.

This is NOT a logging library. This SDK submits lifecycle evidence to an
independent governance platform for:
- Server-side policy gate evaluation
- Cryptographic receipt generation (canonicalized, hashed, signed)
- Provenance and lineage tracking
- Evidence preservation
- Audit-pack generation

CRITICAL DESIGN PRINCIPLE:
- SDK submits governed evidence
- AGEI server decides, signs, links, and preserves proof
- SDK does NOT self-certify governance outcomes
"""

import requests
from typing import Dict, List, Optional, Any
import json
from datetime import datetime, timezone
import os
import time
from pathlib import Path

# Import version
try:
    from .version import __version__
except ImportError:
    __version__ = "2.1.0"

# Import models - fail clearly if models cannot be imported
try:
    from .models import (
        GateOutcome,
        EvaluationStatus,
        ReceiptCreateRequest,
        ReceiptResponse,
        GateEvaluationRequest,
        GateEvaluationResponse,
        AgentSessionRequest,
        AgentSessionResponse,
        ToolInvocationRequest,
        ToolInvocationResponse,
        HITLRequestCreate,
        HITLRequestResponse,
        HITLDecisionRequest,
        HITLDecisionResponse,
        AuditPackCreateRequest,
        AuditPackSummary,
        AuditPackItemAdd,
    )
except ImportError as exc:
    raise ImportError(
        "AGEI SDK models could not be imported. Ensure agei_sdk package is properly installed."
    ) from exc

# Optional: Load .env file if python-dotenv is installed
try:
    from dotenv import load_dotenv

    env_path = Path(".env")
    if not env_path.exists():
        env_path = Path(__file__).parent / ".env"
    load_dotenv(dotenv_path=env_path)
except ImportError:
    pass

# Gate outcome constants
VALID_GATE_OUTCOMES = {"approve", "deny", "escalate", "inspect"}


class AGEIClientError(Exception):
    """Exception raised for AGEI API errors"""

    def __init__(self, message: str, status_code: int = None, details: Any = None):
        self.message = message
        self.status_code = status_code
        self.details = details
        super().__init__(self.message)

    def __str__(self):
        """Formatted error message with status code and details"""
        base = self.message
        if self.status_code:
            base += f" (HTTP {self.status_code})"
        if self.details:
            if isinstance(self.details, dict):
                base += f" - {json.dumps(self.details)}"
            else:
                base += f" - {self.details}"
        return base


class AGEIClient:
    """
    AGEI API Client - AI Governance Evidence Infrastructure

    This client submits lifecycle evidence to the AGEI platform for:
    - Policy-based governance gate evaluation
    - Cryptographic receipt generation (canonicalized, hashed, signed)
    - Provenance and lineage tracking
    - Evidence preservation
    - Audit-pack generation

    IMPORTANT: The SDK submits evidence. The server evaluates policies,
    determines outcomes, creates signed receipts, and builds lineage chains.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        organization_id: Optional[str] = None,
        timeout: int = 30,
        verify_ssl: bool = True,
        max_retries: int = 3,
        retry_backoff: float = 1.0,
    ):
        """
        Initialize AGEI client

        Args:
            base_url: Base URL of the AGEI instance (e.g. https://your-instance.com)
            api_key: API key for authentication
            organization_id: Default organization UUID (can be overridden per request)
            timeout: Request timeout in seconds
            verify_ssl: Whether to verify SSL certificates
            max_retries: Maximum retry attempts for transient failures
            retry_backoff: Backoff multiplier for retries (exponential)
        """
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.organization_id = organization_id
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        self.max_retries = max_retries
        self.retry_backoff = retry_backoff

        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": f"AGEI-Python-SDK/{__version__}",
            }
        )

    def _resolve_organization_id(self, organization_id: Optional[str]) -> str:
        """
        Resolve organization ID from parameter or client default.

        Args:
            organization_id: Optional organization ID from method call

        Returns:
            Resolved organization ID

        Raises:
            ValueError: If neither parameter nor default is set
        """
        resolved = organization_id or self.organization_id
        if not resolved:
            raise ValueError(
                "organization_id is required. Either pass it to the method or set AGEI_ORGANIZATION_ID environment variable."
            )
        return resolved

    def _normalize_response(self, response_data):
        """
        Recursively normalize API response from camelCase to snake_case for Python SDK users.

        Args:
            response_data: Raw API response (dict, list, or primitive)

        Returns:
            Normalized response with snake_case keys (recursive)
        """
        # Key mappings from camelCase to snake_case
        key_mappings = {
            "gateOutcome": "gate_outcome",
            "evaluationStatus": "evaluation_status",
            "decisionReasonCode": "decision_reason_code",
            "receiptId": "receipt_id",
            "receiptHash": "receipt_hash",
            "evaluationId": "evaluation_id",
            "hitlRequestId": "hitl_request_id",
            "auditPackId": "audit_pack_id",
            "packHash": "pack_hash",
            "packId": "pack_id",
            "packName": "pack_name",
            "packType": "pack_type",
            "createdAt": "created_at",
            "updatedAt": "updated_at",
            "sealedAt": "sealed_at",
            "decidedAt": "decided_at",
            "signatureValid": "signature_valid",
            "downloadUrl": "download_url",
            "requestNumber": "request_number",
            "approvalLink": "approval_link",
            "gateEvaluation": "gate_evaluation",
            "gateDefinitionId": "gate_definition_id",
            "policyVersionId": "policy_version_id",
            "resourceType": "resource_type",
            "resourceId": "resource_id",
            "eventType": "event_type",
            "eventPayload": "event_payload",
            "upstreamReceiptIds": "upstream_receipt_ids",
            "organizationId": "organization_id",
            "agentSessionId": "agent_session_id",
            "toolDefinitionId": "tool_definition_id",
            "toolKey": "tool_key",
            "toolName": "tool_name",
        }

        # Handle lists recursively
        if isinstance(response_data, list):
            return [self._normalize_response(item) for item in response_data]

        # Handle non-dict primitives
        if not isinstance(response_data, dict):
            return response_data

        # Handle dictionaries recursively
        normalized = {}

        for key, value in response_data.items():
            # Recursively normalize nested structures
            normalized_value = self._normalize_response(value)

            # Check if this key has a snake_case mapping
            normalized_key = key_mappings.get(key, key)

            # Add snake_case version
            normalized[normalized_key] = normalized_value

            # Also keep camelCase for backward compatibility
            if key in key_mappings:
                normalized[key] = normalized_value

        return normalized

    @classmethod
    def from_env(cls, **kwargs) -> "AGEIClient":
        """
        Create an AGEI client from environment variables

        Environment variables:
            AGEI_BASE_URL: Base URL of the AGEI instance (required)
            AGEI_API_KEY: API key for authentication (required)
            AGEI_ORGANIZATION_ID: Default organization UUID (optional)
            AGEI_VERIFY_SSL: Whether to verify SSL certificates (default: true)
            AGEI_TIMEOUT_SECONDS: Request timeout in seconds (default: 30)

        Returns:
            AGEIClient instance
        """
        base_url = os.getenv("AGEI_BASE_URL")
        api_key = os.getenv("AGEI_API_KEY")
        organization_id = os.getenv("AGEI_ORGANIZATION_ID")

        if not base_url:
            raise ValueError("AGEI_BASE_URL environment variable not set")
        if not api_key:
            raise ValueError("AGEI_API_KEY environment variable not set")

        verify_ssl = os.getenv("AGEI_VERIFY_SSL", "true").lower() in (
            "true",
            "1",
            "yes",
        )

        timeout = int(os.getenv("AGEI_TIMEOUT_SECONDS", "30"))

        return cls(
            base_url=base_url,
            api_key=api_key,
            organization_id=organization_id,
            verify_ssl=verify_ssl,
            timeout=timeout,
            **kwargs,
        )

    def _request(
        self,
        method: str,
        path: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
    ) -> Dict:
        """Make HTTP request to API with retry logic for transient failures"""
        url = f"{self.base_url}{path}"
        last_error = None

        for attempt in range(self.max_retries):
            try:
                response = self.session.request(
                    method=method,
                    url=url,
                    json=json_data or data,
                    params=params,
                    timeout=self.timeout,
                    verify=self.verify_ssl,
                )

                # Parse response
                try:
                    response_data = response.json()
                except json.JSONDecodeError:
                    response_data = {"error": "Invalid JSON response"}

                # Check for errors
                if not response.ok:
                    # Handle rate limiting with retry
                    if response.status_code == 429:
                        if attempt < self.max_retries - 1:
                            retry_after = int(response.headers.get("Retry-After", "5"))
                            time.sleep(retry_after)
                            continue

                    # Retry on server errors (500, 502, 503, 504)
                    if response.status_code >= 500 and attempt < self.max_retries - 1:
                        backoff = self.retry_backoff * (2**attempt)
                        time.sleep(backoff)
                        continue

                    # Don't retry client errors (400, 401, 403, 404, etc.)
                    raise AGEIClientError(
                        message=response_data.get("error", "Request failed"),
                        status_code=response.status_code,
                        details=response_data.get("details"),
                    )

                # Validate gate outcome if present (for governance calls)
                # Accept both camelCase and snake_case
                gate_outcome = response_data.get("gate_outcome") or response_data.get(
                    "gateOutcome"
                )
                if gate_outcome:
                    if gate_outcome not in VALID_GATE_OUTCOMES:
                        raise AGEIClientError(
                            message=f"Invalid gate outcome from platform: {gate_outcome}",
                            status_code=response.status_code,
                            details=f"Expected one of {VALID_GATE_OUTCOMES}",
                        )

                # Normalize response to snake_case for Python SDK users
                return self._normalize_response(response_data)

            except requests.RequestException as e:
                last_error = e
                # Retry on connection errors
                if attempt < self.max_retries - 1:
                    backoff = self.retry_backoff * (2**attempt)
                    time.sleep(backoff)
                    continue

                raise AGEIClientError(
                    message=f"Request failed: {str(e)}",
                    details={"attempt": attempt + 1, "max_retries": self.max_retries},
                )

        # Should not reach here, but just in case
        raise AGEIClientError(
            message="Max retries exceeded", details={"last_error": str(last_error)}
        )

    # =========================================================================
    # POLICY GATE EVALUATION
    # =========================================================================

    def evaluate_gate(
        self,
        gate_definition_id: str,
        policy_version_id: str,
        resource_type: str,
        resource_id: str,
        event_payload: Dict[str, Any],
        organization_id: Optional[str] = None,
        event_type: Optional[str] = None,
        upstream_receipt_ids: Optional[List[str]] = None,
        link_type: str = "derives_from",
    ) -> Dict:
        """
        Submit evidence for gate evaluation.

        SDK submits governed evidence. AGEI server decides, signs, links, and preserves proof.

        Args:
            gate_definition_id: Gate UUID
            policy_version_id: Policy version UUID
            resource_type: Type of resource (model|dataset|interaction|tool|artifact)
            resource_id: Resource identifier
            event_payload: Evidence data (JSON)
            organization_id: Organization UUID (uses client default if not provided)
            event_type: Event type (defaults to {resource_type}_evaluation)
            upstream_receipt_ids: Optional parent receipt IDs
            link_type: Link relationship (derives_from|references|supersedes)

        Returns:
            Gate evaluation result with gate_outcome (approve|deny|escalate|inspect)
        """
        organization_id = self._resolve_organization_id(organization_id)

        # Use Pydantic model for validation and serialization
        request = GateEvaluationRequest(
            organization_id=organization_id,
            gate_definition_id=gate_definition_id,
            policy_version_id=policy_version_id,
            resource_type=resource_type,
            resource_id=resource_id,
            event_type=event_type or f"{resource_type}_evaluation",
            event_payload=event_payload,
            upstream_receipt_ids=upstream_receipt_ids,
            link_type=link_type,
        )

        # Serialize with camelCase aliases for API
        data = request.model_dump(by_alias=True, exclude_none=True)

        return self._request("POST", "/api/v1/gates/evaluate", data=data)

    # =========================================================================
    # AGENT SESSIONS & TOOLS
    # =========================================================================

    def start_agent_session(
        self,
        session_key: str,
        agent_principal_id: str,
        organization_id: Optional[str] = None,
        workflow_name: Optional[str] = None,
        workflow_role: Optional[str] = None,
        policy_version_id: Optional[str] = None,
        session_context: Optional[Dict] = None,
    ) -> Dict:
        """Start a new agent session"""
        organization_id = self._resolve_organization_id(organization_id)

        payload = {
            "organizationId": organization_id,
            "sessionKey": session_key,
            "agentPrincipalId": agent_principal_id,
            "workflowName": workflow_name,
            "workflowRole": workflow_role,
            "policyVersionId": policy_version_id,
            "sessionContext": session_context or {},
        }

        return self._request("POST", "/api/v1/agents/sessions", json_data=payload)

    def evaluate_tool_request(
        self,
        agent_session_id: str,
        tool_definition_id: str,
        policy_version_id: str,
        tool_key: str,
        tool_params: Dict,
        agent_principal_id: str,
        organization_id: Optional[str] = None,
    ) -> Dict:
        """Evaluate agent tool request (with automatic HITL escalation if needed)"""
        organization_id = self._resolve_organization_id(organization_id)

        payload = {
            "organizationId": organization_id,
            "agentSessionId": agent_session_id,
            "toolDefinitionId": tool_definition_id,
            "policyVersionId": policy_version_id,
            "toolKey": tool_key,
            "toolParams": tool_params,
            "agentPrincipalId": agent_principal_id,
        }

        return self._request("POST", "/api/v1/agents/tools/evaluate", json_data=payload)

    # =========================================================================
    # HITL (Human-in-the-Loop)
    # =========================================================================

    def create_hitl_request(
        self,
        request_type: str,
        resource_type: str,
        resource_id: str,
        risk_classification: str,
        required_reviewer_role: str,
        policy_reason_code: str,
        evidence_summary: Dict,
        organization_id: Optional[str] = None,
        expiration_hours: int = 24,
    ) -> Dict:
        """Create a HITL review request"""
        organization_id = self._resolve_organization_id(organization_id)

        payload = {
            "organizationId": organization_id,
            "requestType": request_type,
            "resourceType": resource_type,
            "resourceId": resource_id,
            "riskClassification": risk_classification,
            "requiredReviewerRole": required_reviewer_role,
            "policyReasonCode": policy_reason_code,
            "evidenceSummary": evidence_summary,
            "expirationHours": expiration_hours,
        }

        return self._request("POST", "/api/v1/hitl/request", json_data=payload)

    def get_hitl_request(self, request_id: str) -> Dict:
        """Get HITL request by ID"""
        return self._request("GET", f"/api/v1/hitl/{request_id}")

    def list_hitl_queue(
        self,
        organization_id: Optional[str] = None,
        status: Optional[str] = None,
        reviewer_role: Optional[str] = None,
    ) -> Dict:
        """List HITL requests in queue"""
        organization_id = self._resolve_organization_id(organization_id)

        params = {"organizationId": organization_id}
        if status:
            params["status"] = status
        if reviewer_role:
            params["reviewerRole"] = reviewer_role

        return self._request("GET", "/api/v1/hitl/queue", params=params)

    # =========================================================================
    # AGENT SECURITY MONITORING
    # =========================================================================

    def list_anomaly_alerts(
        self,
        organization_id: Optional[str] = None,
        status: Optional[str] = None,
        severity: Optional[str] = None,
    ) -> Dict:
        """List agent behavior anomaly alerts"""
        organization_id = self._resolve_organization_id(organization_id)

        params = {"organizationId": organization_id}
        if status:
            params["status"] = status
        if severity:
            params["severity"] = severity

        return self._request("GET", "/api/v1/agent-security/alerts", params=params)

    def create_behavior_baseline(
        self,
        agent_principal_id: str,
        typical_tools_used: List[str],
        typical_request_volume_per_hour: int,
        organization_id: Optional[str] = None,
        max_requests_per_minute: int = 100,
    ) -> Dict:
        """Create agent behavior baseline for anomaly detection"""
        organization_id = self._resolve_organization_id(organization_id)

        payload = {
            "organizationId": organization_id,
            "agentPrincipalId": agent_principal_id,
            "typicalToolsUsed": typical_tools_used,
            "typicalRequestVolumePerHour": typical_request_volume_per_hour,
            "maxRequestsPerMinute": max_requests_per_minute,
        }

        return self._request(
            "POST", "/api/v1/agent-security/baselines", json_data=payload
        )

    # =========================================================================
    # RECEIPTS
    # =========================================================================

    def create_receipt(
        self,
        receipt_type: str,
        receipt_payload: Dict,
        resource_type: str,
        resource_id: str,
        organization_id: Optional[str] = None,
        upstream_receipt_ids: Optional[List[str]] = None,
        link_type: str = "derives_from",
    ) -> Dict:
        """Create a lightweight lifecycle receipt (non-gated evidence)"""
        organization_id = self._resolve_organization_id(organization_id)

        if "eventTimestamp" not in receipt_payload:
            receipt_payload["eventTimestamp"] = datetime.now(timezone.utc).isoformat()

        # Use Pydantic model for validation and serialization
        request = ReceiptCreateRequest(
            organization_id=organization_id,
            receipt_type=receipt_type,
            receipt_payload=receipt_payload,
            resource_type=resource_type,
            resource_id=resource_id,
            upstream_receipt_ids=upstream_receipt_ids,
            link_type=link_type,
        )

        # Serialize with camelCase aliases for API
        data = request.model_dump(by_alias=True, exclude_none=True)
        data["eventTimestamp"] = receipt_payload.get("eventTimestamp")

        return self._request("POST", "/api/v1/receipts", data=data)

    def get_receipt(self, receipt_id: str) -> Dict:
        """Retrieve a receipt by ID"""
        return self._request("GET", "/api/v1/receipts", params={"id": receipt_id})

    # =========================================================================
    # VERIFICATION
    # =========================================================================

    def verify_receipt(self, receipt_id: str) -> Dict:
        """
        Verify the cryptographic integrity of a receipt.

        Args:
            receipt_id: Receipt UUID to verify

        Returns:
            Verification result with signature and hash validation
        """
        return self._request("POST", f"/api/v1/receipts/{receipt_id}/verify")

    def verify_vault_object(self, vault_object_id: str) -> Dict:
        """
        Verify the cryptographic integrity of a vault object.

        Note: Uses legacy endpoint. Will be updated to /api/v1/vault/{id}/verify when available.

        Args:
            vault_object_id: Vault object UUID

        Returns:
            Verification result
        """
        return self._request(
            "POST", "/api/verify/vault", data={"vaultObjectId": vault_object_id}
        )

    # =========================================================================
    # AUDIT PACKS
    # =========================================================================

    def create_audit_pack(
        self,
        pack_name: str,
        pack_type: str,
        organization_id: Optional[str] = None,
        description: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        scope_filter: Optional[Dict[str, Any]] = None,
        tags: Optional[Dict[str, Any]] = None,
    ) -> Dict:
        """
        Create a new audit pack.

        Args:
            pack_name: Name of the audit pack
            pack_type: Type (ai_text_interface|image_generation|agent_activity|custom)
            organization_id: Optional organization UUID (uses default if not provided)
            description: Optional description
            start_date: Optional start date for evidence scope
            end_date: Optional end date for evidence scope
            scope_filter: Optional filter criteria
            tags: Optional tags

        Returns:
            Created audit pack with audit_pack_id
        """
        organization_id = self._resolve_organization_id(organization_id)

        # Use Pydantic model for validation and serialization
        request = AuditPackCreateRequest(
            organization_id=organization_id,
            pack_name=pack_name,
            pack_type=pack_type,
            description=description,
            start_date=start_date,
            end_date=end_date,
            scope_filter=scope_filter,
            tags=tags,
        )

        # Serialize with camelCase aliases for API
        data = request.model_dump(by_alias=True, exclude_none=True)

        return self._request("POST", "/api/v1/audit-packs", json_data=data)

    # =========================================================================
    # POLICIES
    # =========================================================================

    def list_policies(self, organization_id: Optional[str] = None) -> Dict:
        """
        List all policy sets for organization.

        Returns:
            List of policy sets with current versions
        """
        # Organization is determined server-side from auth token
        return self._request("GET", "/api/v1/policies")

    def get_policy(self, policy_id: str) -> Dict:
        """
        Get single policy set with full details.

        Args:
            policy_id: Policy set UUID

        Returns:
            Policy set with current version and counts
        """
        return self._request("GET", f"/api/v1/policies/{policy_id}")

    def list_policy_versions(self, policy_set_id: str) -> Dict:
        """
        List all versions for a policy set.

        Args:
            policy_set_id: Policy set UUID

        Returns:
            List of policy versions
        """
        return self._request("GET", f"/api/v1/policies/{policy_set_id}/versions")

    # =========================================================================
    # GATES
    # =========================================================================

    def list_gates(self, organization_id: Optional[str] = None) -> Dict:
        """
        List all gates for organization.

        Returns:
            List of gate definitions with policy links
        """
        return self._request("GET", "/api/v1/gates")

    # =========================================================================
    # AGENT TOOLS
    # =========================================================================

    def list_agent_sessions(
        self,
        organization_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Dict:
        """
        List agent sessions.

        Args:
            organization_id: Optional organization UUID (uses default if not provided)
            status: Optional status filter
            limit: Optional result limit

        Returns:
            List of agent sessions
        """
        organization_id = self._resolve_organization_id(organization_id)
        params = {"organizationId": organization_id}
        if status:
            params["status"] = status
        if limit:
            params["limit"] = limit
        return self._request("GET", "/api/v1/agents/sessions", params=params)

    def list_tools(
        self,
        organization_id: Optional[str] = None,
        is_active: Optional[bool] = None,
        risk_class: Optional[str] = None,
    ) -> Dict:
        """
        List agent tools.

        Args:
            organization_id: Optional organization UUID (uses default if not provided)
            is_active: Optional active status filter
            risk_class: Optional risk class filter

        Returns:
            List of tool definitions
        """
        organization_id = self._resolve_organization_id(organization_id)
        params = {"organizationId": organization_id}
        if is_active is not None:
            params["isActive"] = is_active
        if risk_class:
            params["riskClass"] = risk_class
        return self._request("GET", "/api/v1/agents/tools", params=params)

    def register_tool(
        self,
        tool_key: str,
        tool_name: str,
        risk_class: str,
        organization_id: Optional[str] = None,
        tool_version: Optional[str] = None,
        resource_class: Optional[str] = None,
        required_gate_definition_id: Optional[str] = None,
        required_evidence_types: Optional[List[str]] = None,
        allowed_parameters_schema: Optional[Dict] = None,
        description: Optional[str] = None,
    ) -> Dict:
        """
        Register a new agent tool.

        Args:
            tool_key: Tool identifier string
            tool_name: Display name
            risk_class: Risk level (low|moderate|high|critical)
            organization_id: Optional organization UUID
            tool_version: Optional version string
            resource_class: Optional resource class
            required_gate_definition_id: Optional gate UUID for evaluation
            required_evidence_types: Optional evidence types list
            allowed_parameters_schema: Optional JSON schema for parameters
            description: Optional description

        Returns:
            Created tool definition
        """
        organization_id = self._resolve_organization_id(organization_id)

        payload = {
            "organizationId": organization_id,
            "toolKey": tool_key,
            "toolName": tool_name,
            "riskClass": risk_class,
            "toolVersion": tool_version,
            "resourceClass": resource_class,
            "requiredGateDefinitionId": required_gate_definition_id,
            "requiredEvidenceTypes": required_evidence_types or [],
            "allowedParametersSchema": allowed_parameters_schema,
            "description": description,
        }

        return self._request("POST", "/api/v1/agents/tools", json_data=payload)

    # =========================================================================
    # HITL (Additional Methods)
    # =========================================================================

    def submit_hitl_decision(
        self,
        request_id: str,
        reviewer_principal_id: str,
        decision: str,
        decision_reason_code: str,
        reviewer_role: str,
        decision_comment: Optional[str] = None,
        conditions: Optional[List[Dict[str, Any]]] = None,
        conditions_expire_at: Optional[str] = None,
        modified_output: Optional[str] = None,
        modification_rationale: Optional[str] = None,
        customer_response_required: bool = False,
        customer_response_template_id: Optional[str] = None,
        approved_customer_message: Optional[str] = None,
        approval_token: Optional[str] = None,
    ) -> Dict:
        """
        Submit a human decision on a HITL request.

        Args:
            request_id: HITL request UUID
            reviewer_principal_id: Reviewer principal UUID
            decision: Decision (approve|deny|conditional|modify)
            decision_reason_code: Machine-readable reason
            reviewer_role: Reviewer role
            decision_comment: Optional comment
            conditions: Optional conditions list
            conditions_expire_at: Optional conditions expiry
            modified_output: Optional modified output
            modification_rationale: Optional modification reason
            customer_response_required: Whether customer response needed
            customer_response_template_id: Optional template UUID
            approved_customer_message: Optional approved message
            approval_token: Optional approval token

        Returns:
            Decision response with receipt ID
        """
        payload = {
            "reviewerPrincipalId": reviewer_principal_id,
            "decision": decision,
            "decisionReasonCode": decision_reason_code,
            "reviewerRole": reviewer_role,
            "decisionComment": decision_comment,
            "conditions": conditions,
            "conditionsExpireAt": conditions_expire_at,
            "modifiedOutput": modified_output,
            "modificationRationale": modification_rationale,
            "customerResponseRequired": customer_response_required,
            "customerResponseTemplateId": customer_response_template_id,
            "approvedCustomerMessage": approved_customer_message,
            "approvalToken": approval_token,
        }

        return self._request(
            "POST", f"/api/v1/hitl/{request_id}/decision", json_data=payload
        )

    # =========================================================================
    # AUDIT PACKS (Additional Methods)
    # =========================================================================

    def add_audit_pack_item(
        self,
        pack_id: str,
        item_type: str,
        item_id: str,
        item_section: Optional[str] = None,
        item_order: Optional[int] = None,
    ) -> Dict:
        """
        Add an evidence item to an audit pack.

        Args:
            pack_id: Audit pack UUID
            item_type: Item type (receipt|evidence|vault_object|policy_version|gate_evaluation|custom)
            item_id: Evidence object UUID
            item_section: Optional section name
            item_order: Optional order number

        Returns:
            Added item details with hash
        """
        payload = {
            "itemType": item_type,
            "itemId": item_id,
            "itemSection": item_section,
            "itemOrder": item_order,
        }

        return self._request(
            "POST", f"/api/v1/audit-packs/{pack_id}/items", json_data=payload
        )

    def seal_audit_pack(self, pack_id: str) -> Dict:
        """
        Seal an audit pack (compute hash, sign, make immutable).

        Args:
            pack_id: Audit pack UUID

        Returns:
            Sealed pack with hash and signature
        """
        return self._request("POST", f"/api/v1/audit-packs/{pack_id}/seal")

    def list_audit_packs(self, organization_id: Optional[str] = None) -> Dict:
        """
        List audit packs for organization.

        Returns:
            List of audit packs
        """
        return self._request("GET", "/api/v1/audit-packs")

    def export_audit_pack(self, pack_id: str, format: str = "json") -> Dict:
        """
        Export audit pack with complete Merkle proofs.

        Args:
            pack_id: Audit pack UUID
            format: Export format (json|pdf|zip) - only json currently supported

        Returns:
            Exported pack data
        """
        params = {"format": format}
        return self._request(
            "GET", f"/api/v1/audit-packs/{pack_id}/export", params=params
        )

    def verify_audit_pack(self, pack_id: str) -> Dict:
        """
        Verify cryptographic integrity of sealed audit pack.

        Args:
            pack_id: Audit pack UUID

        Returns:
            Verification result
        """
        return self._request("POST", f"/api/v1/audit-packs/{pack_id}/verify")

    # =========================================================================
    # NOT YET IMPLEMENTED - MISSING ENDPOINTS
    # =========================================================================

    def get_receipt_lineage(
        self,
        receipt_id: str,
        depth: int = 5,
        direction: str = "both",
    ) -> Dict:
        """
        Fetch receipt lineage chain.

        NOT YET IMPLEMENTED - Endpoint does not exist yet.

        Args:
            receipt_id: Receipt UUID
            depth: Max traversal depth
            direction: Direction (upstream|downstream|both)

        Raises:
            NotImplementedError: Endpoint not yet implemented
        """
        raise NotImplementedError(
            "Receipt lineage endpoint is not implemented yet. "
            "Required endpoint: GET /api/v1/receipts/{receipt_id}/lineage"
        )

    def get_gate(self, gate_id: str) -> Dict:
        """
        Get single gate definition.

        NOT YET IMPLEMENTED - Endpoint does not exist yet.

        Args:
            gate_id: Gate definition UUID

        Raises:
            NotImplementedError: Endpoint not yet implemented
        """
        raise NotImplementedError(
            "Gate detail endpoint is not implemented yet. "
            "Required endpoint: GET /api/v1/gates/{gate_id}"
        )

    def list_gate_evaluations(
        self,
        gate_id: Optional[str] = None,
        policy_version_id: Optional[str] = None,
        gate_outcome: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Dict:
        """
        List gate evaluations.

        NOT YET IMPLEMENTED - Endpoint does not exist yet.

        Raises:
            NotImplementedError: Endpoint not yet implemented
        """
        raise NotImplementedError(
            "Gate evaluations list endpoint is not implemented yet. "
            "Required endpoint: GET /api/v1/gate-evaluations"
        )

    def get_gate_evaluation(self, evaluation_id: str) -> Dict:
        """
        Get single gate evaluation.

        NOT YET IMPLEMENTED - Endpoint does not exist yet.

        Args:
            evaluation_id: Gate evaluation UUID

        Raises:
            NotImplementedError: Endpoint not yet implemented
        """
        raise NotImplementedError(
            "Gate evaluation detail endpoint is not implemented yet. "
            "Required endpoint: GET /api/v1/gate-evaluations/{evaluation_id}"
        )

    def end_agent_session(
        self,
        session_id: str,
        end_reason: str = "completed",
        session_summary: Optional[Dict[str, Any]] = None,
    ) -> Dict:
        """
        End an agent session.

        NOT YET IMPLEMENTED - Endpoint does not exist yet.

        Args:
            session_id: Agent session UUID
            end_reason: Reason (completed|timeout|error|cancelled)
            session_summary: Optional summary data

        Raises:
            NotImplementedError: Endpoint not yet implemented
        """
        raise NotImplementedError(
            "Agent session end endpoint is not implemented yet. "
            "Required endpoint: POST /api/v1/agents/sessions/{session_id}/end"
        )

    def register_artifact_release(
        self,
        artifact_type: str,
        artifact_identifier: str,
        artifact_version: str,
        release_context: Dict[str, Any],
        cryptographic_evidence: Dict[str, Any],
        organization_id: Optional[str] = None,
        watermark_id: Optional[str] = None,
        forensic_fingerprint_id: Optional[str] = None,
        upstream_receipt_ids: Optional[List[str]] = None,
    ) -> Dict:
        """
        Register artifact release with provenance.

        NOT YET IMPLEMENTED - Endpoint does not exist yet.

        Raises:
            NotImplementedError: Endpoint not yet implemented
        """
        raise NotImplementedError(
            "Artifact release endpoint is not implemented yet. "
            "Required endpoint: POST /api/v1/provenance/artifact-release"
        )

    def verify_artifact(
        self,
        artifact_identifier: str,
        verification_type: str,
        artifact_hash: str,
        organization_id: Optional[str] = None,
        artifact_version: Optional[str] = None,
        watermark_id: Optional[str] = None,
        forensic_fingerprint_id: Optional[str] = None,
    ) -> Dict:
        """
        Verify artifact provenance.

        NOT YET IMPLEMENTED - Endpoint does not exist yet.

        Raises:
            NotImplementedError: Endpoint not yet implemented
        """
        raise NotImplementedError(
            "Artifact verification endpoint is not implemented yet. "
            "Required endpoint: POST /api/v1/provenance/verify"
        )

    def create_watermark_descriptor(
        self,
        artifact_id: str,
        watermark_type: str,
        watermark_payload: Dict[str, Any],
        organization_id: Optional[str] = None,
        watermark_strength: str = "invisible",
        detection_method: str = "pattern",
        upstream_receipt_ids: Optional[List[str]] = None,
    ) -> Dict:
        """
        Create watermark descriptor.

        NOT YET IMPLEMENTED - Dedicated endpoint does not exist yet.
        (Watermarking exists in agentic/interact demo endpoint only)

        Raises:
            NotImplementedError: Endpoint not yet implemented
        """
        raise NotImplementedError(
            "Watermark descriptor endpoint is not implemented yet. "
            "Required endpoint: POST /api/v1/provenance/watermark"
        )

    def anonymize_data(
        self,
        data_type: str,
        anonymization_method: str,
        data_payload: Dict[str, Any],
        organization_id: Optional[str] = None,
        retention_policy_id: Optional[str] = None,
        legal_basis: Optional[str] = None,
    ) -> Dict:
        """
        Request data anonymization.

        NOT YET IMPLEMENTED - Endpoint does not exist yet.

        Raises:
            NotImplementedError: Endpoint not yet implemented
        """
        raise NotImplementedError(
            "Data anonymization endpoint is not implemented yet. "
            "Required endpoint: POST /api/v1/privacy/anonymize"
        )

    # =========================================================================    # HEALTH & UTILITIES
    # =========================================================================

    def health_check(self) -> Dict:
        """Check API health status"""
        # Try health endpoints in order of preference per SDK_API_ALIGNMENT.md
        for path in ["/api/v1/kms/health", "/api/health", "/health"]:
            try:
                return self._request("GET", path)
            except AGEIClientError:
                continue
        raise AGEIClientError(message="No health endpoint available")
