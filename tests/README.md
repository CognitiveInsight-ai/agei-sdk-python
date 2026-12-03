# AGEI Python SDK Test Suite

Comprehensive test suite for the AGEI Python SDK.

## Test Structure

```
tests/
├── test_sdk_unit.py         # Unit tests for client functionality
├── test_models.py            # Pydantic model validation tests
├── test_integration.py       # Integration tests against live API
├── test_examples.py          # Example file compilation tests
└── requirements-test.txt     # Test dependencies
```

## Running Tests

### All Unit Tests

```bash
pytest tests/
```

### With Coverage

```bash
pytest tests/ --cov=agei_sdk --cov-report=html
```

### Unit Tests Only (Skip Integration)

```bash
pytest tests/ -m "not integration"
```

### Integration Tests Only

**Requires live AGEI instance and environment variables:**

```bash
export RUN_INTEGRATION_TESTS=1
export AGEI_BASE_URL=https://your-test-instance.com
export AGEI_API_KEY=your_test_api_key
export AGEI_ORGANIZATION_ID=your_org_uuid
export TEST_ORG_ID=your_org_uuid
export TEST_GATE_ID=your_gate_uuid  # Optional for full gate tests
export TEST_POLICY_VERSION_ID=your_policy_uuid  # Optional

pytest tests/ -m integration
```

### Specific Test Files

```bash
pytest tests/test_sdk_unit.py -v
pytest tests/test_models.py -v
pytest tests/test_examples.py -v
```

## Test Coverage

The test suite covers:

### ✅ Client Initialization
- Environment variable loading
- User-Agent with dynamic version
- Organization ID resolution
- URL normalization

### ✅ Server Authority
- SDK never sends `gate_outcome`, `evaluation_status`, `decision_reason_code`
- SDK never sends `content_hash`, `signature`, `signing_key_id`, `signed_by`, `signed_at`
- SDK never sends `receipt_id` (server generates)

### ✅ Response Normalization
- camelCase → snake_case conversion
- Backward compatibility with camelCase keys
- Gate outcome validation (approve|deny|escalate|inspect)

### ✅ Endpoint Correctness
- `verify_receipt` uses `/api/v1/receipts/{id}/verify`
- `create_audit_pack` uses correct payload shape
- All method wrappers call correct endpoints

### ✅ Not Implemented Stubs
- `get_receipt_lineage` raises NotImplementedError with endpoint name
- `get_gate` raises NotImplementedError with endpoint name
- `end_agent_session` raises NotImplementedError with endpoint name
- All provenance methods raise NotImplementedError

### ✅ Model Validation
- GateOutcome literal accepts only valid values
- EvaluationStatus literal accepts only valid values
- Required fields validation
- Optional fields handling
- Serialization with `exclude_none`

### ✅ Integration Tests
- Health check
- Receipt creation and verification
- Gate evaluation workflow
- Audit pack creation
- Policy and gate listing

### ✅ Example Compilation
- All examples compile without syntax errors
- Examples import AGEIClient correctly
- Examples use `from_env()` pattern

## Test Requirements

Install test dependencies:

```bash
pip install -r tests/requirements-test.txt
```

Or install SDK with test extras:

```bash
pip install -e ".[test]"
```

## CI/CD Integration

Example GitHub Actions workflow:

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install -e ".[test]"
      - run: pytest tests/ -m "not integration" --cov
```

## Writing New Tests

### Unit Test Pattern

```python
@patch("requests.Session.request")
def test_my_method(mock_request, client):
    """Test description"""
    mock_request.return_value.ok = True
    mock_request.return_value.json.return_value = {
        "gateOutcome": "approve",
    }
    
    result = client.my_method(...)
    
    # Check normalized response
    assert result["gate_outcome"] == "approve"
    
    # Check request payload doesn't contain server-controlled fields
    args, kwargs = mock_request.call_args
    payload = kwargs.get("json")
    assert "gateOutcome" not in payload
```

### Model Test Pattern

```python
def test_my_model_validation():
    """Test model validation"""
    valid_model = MyModel(
        required_field="value",
        optional_field=None,
    )
    
    assert valid_model.required_field == "value"
    
    with pytest.raises(ValidationError):
        MyModel()  # Missing required field
```

## Common Issues

### ImportError: No module named 'agei_sdk'

Install SDK in development mode:
```bash
cd sdk/python
pip install -e .
```

### Integration tests skipped

Set `RUN_INTEGRATION_TESTS=1`:
```bash
export RUN_INTEGRATION_TESTS=1
```

### Coverage not generated

Install pytest-cov:
```bash
pip install pytest-cov
```

## Test Metrics

Current test coverage:
- **Unit tests**: 35+ tests
- **Model tests**: 15+ tests
- **Integration tests**: 10+ tests
- **Example tests**: 4+ tests

**Total**: 64+ tests

Target coverage: >90% for `agei_sdk/` package
