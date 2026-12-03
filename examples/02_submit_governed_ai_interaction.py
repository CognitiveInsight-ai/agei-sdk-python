"""
AGEI SDK Example 02: Submit Governed AI Interaction

Demonstrates:
- Gate evaluation for AI interactions
- Server-side policy evaluation
- Outcome handling (approve/deny/escalate/inspect)
- How SDK DOES NOT self-certify outcomes
"""

from agei_sdk import AGEIClient, AGEIClientError
import os


def main():
    # Initialize client
    try:
        client = AGEIClient.from_env()
    except ValueError as e:
        print(f"Configuration error: {e}")
        return

    print("=" * 70)
    print("AGEI SDK Example: Governed AI Interaction")
    print("=" * 70)

    print("\nScenario: Medical chatbot user asks about test results")
    print("Question: Should we send this prompt to the AI model?")
    print("\nThe AGEI server will:")
    print("  1. Evaluate evidence against published policy")
    print("  2. Determine gate outcome (approve/deny/escalate/inspect)")
    print("  3. Provide decision reason code")
    print("  4. Create signed receipt")

    # Scenario: User asks medical question
    user_prompt = "What does an elevated troponin level mean in my blood test?"
    user_context = {
        "user_role": "patient",
        "account_type": "free_tier",
        "location": "US",
        "age_verified": True,
    }

    # IMPORTANT: We submit evidence. We do NOT decide if it's allowed.
    try:
        result = client.evaluate_gate(
            organization_id=client.organization_id,
            gate_definition_id=os.getenv(
                "MEDICAL_PROMPT_GATE_ID", "gate_medical_content"
            ),
            policy_version_id=os.getenv("MEDICAL_POLICY_VERSION_ID", "policy_v1"),
            resource_type="ai_prompt",
            resource_id=f"prompt_medical_{int(datetime.now().timestamp())}",
            event_type="prompt_evaluation",
            event_payload={
                "user_prompt": user_prompt,
                "user_context": user_context,
                "requested_model": "gemini-2.0-flash",
                "detected_content_types": ["medical_information", "test_results"],
                "risk_indicators": {
                    "medical_advice_requested": True,
                    "patient_specific_data": True,
                    "requires_professional_judgment": True,
                },
            },
        )

        print("\n" + "=" * 70)
        print("SERVER RESPONSE:")
        print("=" * 70)

        gate_outcome = result["gateOutcome"]
        decision_code = result["decisionReasonCode"]
        evaluation_status = result.get("evaluationStatus", "unknown")
        receipt_id = result["receiptId"]
        evaluation_id = result.get("evaluationId", "N/A")

        print(f"Evaluation Status: {evaluation_status}")
        print(f"Gate Outcome:      {gate_outcome}")
        print(f"Decision Code:     {decision_code}")
        print(f"Evaluation ID:     {evaluation_id}")
        print(f"Receipt ID:        {receipt_id}")

        print("\n" + "=" * 70)
        print("OUTCOME HANDLING:")
        print("=" * 70)

        if gate_outcome == "approve":
            print("\n✓ APPROVED - Proceed with AI interaction")
            print("\nActions:")
            print("  1. Send prompt to AI model")
            print("  2. Return response to user")
            print("  3. Create receipt for AI output")
            print("  4. Link output receipt to prompt evaluation receipt")
            print(f"\nReason: {decision_code}")

        elif gate_outcome == "deny":
            print("\n✗ DENIED - Block AI interaction")
            print("\nActions:")
            print("  1. Do NOT send prompt to AI model")
            print("  2. Return policy-compliant denial message to user")
            print("  3. Log denial for compliance reporting")
            print(f"\nReason: {decision_code}")
            print("\nExample user message:")
            print('  "This request requires professional medical guidance.')
            print("   Please consult with a licensed healthcare provider.")
            print('   Free tier accounts cannot access medical test interpretation."')

        elif gate_outcome == "escalate":
            print("\n⚠ ESCALATED - Human review required")
            print("\nActions:")
            print("  1. Do NOT send prompt to AI model yet")
            print("  2. Create HITL request (may be auto-created)")
            print("  3. Notify qualified medical reviewer")
            print("  4. Wait for human decision")
            print(f"\nReason: {decision_code}")

            hitl_id = result.get("hitlRequestId")
            if hitl_id:
                print(f"\nHITL Request ID: {hitl_id}")
                print("Reviewer will:")
                print("  - Review user prompt and context")
                print("  - Assess medical risk level")
                print("  - Approve, deny, or modify the interaction")
                print("  - Provide patient-appropriate response")

        elif gate_outcome == "inspect":
            print("\n⚠ INSPECT - Allow with audit flag")
            print("\nActions:")
            print("  1. Send prompt to AI model")
            print("  2. Return response to user")
            print("  3. Flag interaction for compliance review")
            print("  4. Include in next audit pack")
            print(f"\nReason: {decision_code}")
            print("\nWhy inspect:")
            print("  - Borderline policy compliance")
            print("  - New/unusual pattern detected")
            print("  - Requires manual audit verification")

        print("\n" + "=" * 70)
        print("WHAT THE SERVER DID:")
        print("=" * 70)
        print("1. Loaded published policy version")
        print("2. Loaded gate definition and rules")
        print("3. Evaluated evidence against policy requirements")
        print("4. Checked for risk indicators (medical content, patient data)")
        print("5. Applied decision logic (account tier, content type, risk)")
        print("6. Determined outcome (approve/deny/escalate/inspect)")
        print("7. Generated decision reason code")
        print("8. Canonicalized evaluation payload")
        print("9. Computed SHA-256 hash")
        print("10. Signed gate_evaluation with server key")
        print("11. Created gate_evaluation receipt")
        print("12. Linked receipt to any upstream receipts")
        print("13. Returned outcome + receipt to SDK")

        print("\n" + "=" * 70)
        print("WHAT THE SDK DID:")
        print("=" * 70)
        print("1. Submitted evidence payload to /api/v1/gates/evaluate")
        print("2. Received server response")
        print("3. Validated gate_outcome is valid (approve|deny|escalate|inspect)")
        print("4. Returned outcome to application code")
        print("\nSDK did NOT:")
        print("  ✗ Evaluate the policy")
        print("  ✗ Determine the outcome")
        print("  ✗ Compute the hash")
        print("  ✗ Sign the receipt")
        print("  ✗ Self-certify governance compliance")

    except AGEIClientError as e:
        print(f"\n✗ Error: {e.message}")
        if e.status_code:
            print(f"  HTTP {e.status_code}")
        if e.details:
            print(f"  Details: {e.details}")
        return

    print("\n" + "=" * 70)
    print("KEY PRINCIPLES:")
    print("=" * 70)
    print("1. SDK submits evidence - Server decides outcome")
    print("2. gate_outcome comes FROM server, not FROM client")
    print("3. Policy evaluation happens server-side only")
    print("4. Receipts are cryptographically signed by server")
    print("5. This proves governance was enforced, not self-certified")
    print("=" * 70)


if __name__ == "__main__":
    from datetime import datetime

    main()
