"""
AGEI SDK Example 01: Create Receipt

Demonstrates:
- Basic receipt creation for non-governed events
- Server-computed hash and signature
- Receipt payload structure
"""

from agei_sdk import AGEIClient, AGEIClientError
from datetime import datetime, timezone
import os


def main():
    # Initialize client from environment
    try:
        client = AGEIClient.from_env()
    except ValueError as e:
        print(f"Configuration error: {e}")
        print("\nSet environment variables:")
        print("  AGEI_BASE_URL=https://your-instance.com")
        print("  AGEI_API_KEY=your_api_key")
        print("  AGEI_ORGANIZATION_ID=your_org_uuid")
        return

    print("=" * 60)
    print("AGEI SDK Example: Create Receipt")
    print("=" * 60)

    # Create a simple lifecycle receipt
    try:
        receipt = client.create_receipt(
            organization_id=client.organization_id,
            receipt_type="dataset_ingestion_completed",
            receipt_payload={
                "dataset_name": "customer_feedback_q2_2026",
                "source": "customer_portal_api",
                "record_count": 15420,
                "ingestion_started_at": "2026-05-22T08:00:00Z",
                "ingestion_completed_at": datetime.now(timezone.utc).isoformat(),
                "data_quality_checks": {
                    "missing_values": "0.02%",
                    "duplicate_records": 3,
                    "schema_valid": True,
                },
                "ingested_by": "data_pipeline_v3",
            },
            resource_type="dataset",
            resource_id="dataset_customer_feedback_q2",
        )

        print("\n✓ Receipt Created Successfully\n")
        print(f"Receipt ID:   {receipt['receiptId']}")
        print(f"Receipt Hash: {receipt['receiptHash']}")
        print(f"Created At:   {receipt.get('createdAt', 'N/A')}")

        print("\nWhat AGEI Did:")
        print("  1. Canonicalized the receipt payload using agei-json-v1")
        print("  2. Computed SHA-256 hash of canonical form")
        print("  3. Signed the receipt with server signing key")
        print("  4. Stored receipt in evidence vault")
        print("  5. Made receipt available for audit packs and verification")

        print("\nWhat This Proves:")
        print("  ✓ Dataset ingestion occurred at specific timestamp")
        print("  ✓ 15,420 records were processed")
        print("  ✓ Data quality metrics were recorded")
        print("  ✓ Evidence is cryptographically tamper-proof")
        print("  ✓ Receipt can be independently verified")

        # Verify the receipt (optional)
        print("\n" + "-" * 60)
        print("Verifying Receipt...")
        print("-" * 60)

        verification = client.verify_receipt(receipt["receiptId"])

        if verification.get("verified") or verification.get("is_valid"):
            print("✓ Receipt verification PASSED")
            print("  - Hash matches canonical payload")
            print("  - Signature is valid")
            print("  - Receipt has not been tampered with")
        else:
            print("✗ Receipt verification FAILED")

    except AGEIClientError as e:
        print(f"\n✗ Error: {e.message}")
        if e.status_code == 401:
            print("  → Check AGEI_API_KEY is valid")
        elif e.status_code == 403:
            print("  → API key may lack receipts.create permission")
        elif e.status_code:
            print(f"  → HTTP {e.status_code}")
        if e.details:
            print(f"  → Details: {e.details}")
        return

    print("\n" + "=" * 60)
    print("Key Takeaways:")
    print("=" * 60)
    print("1. SDK submits receipt payload")
    print("2. Server computes authoritative hash (sha256:...)")
    print("3. Server signs receipt with cryptographic signature")
    print("4. SDK receives back receipt_id, hash, signature")
    print("5. Receipt becomes immutable evidence")
    print("\nThis is NOT a log entry. This is cryptographic proof.")
    print("=" * 60)


if __name__ == "__main__":
    main()
