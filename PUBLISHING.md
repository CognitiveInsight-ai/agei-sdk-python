# AGEI Python SDK - PyPI Publishing Guide

This guide explains how to package and publish the AGEI Python SDK to PyPI.

## Prerequisites

1. **PyPI Account**: Create accounts on [PyPI](https://pypi.org) and [Test PyPI](https://test.pypi.org)
2. **API Tokens**: Generate API tokens from your PyPI account settings
3. **Build Tools**: Install required packaging tools

```bash
pip install build twine
```

## Local Testing

### 1. Install in Development Mode

```bash
git clone https://github.com/CognitiveInsight-ai/agei-sdk-python.git
cd agei-sdk-python
pip install -e ".[dev]"
```

### 2. Run Tests

```bash
# Unit tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=agei_sdk --cov-report=html

# Integration tests (requires test instance)
RUN_INTEGRATION_TESTS=1 pytest tests/test_integration.py
```

### 3. Code Quality Checks

```bash
# Format code
black agei_sdk/ tests/

# Lint
flake8 agei_sdk/ tests/

# Type check
mypy agei_sdk/
```

## Building the Package

### 1. Clean Previous Builds

```bash
rm -rf dist/ build/ *.egg-info
```

### 2. Build Distribution Files

```bash
python -m build
```

This creates:
- `dist/agei_sdk-2.0.0.tar.gz` (source distribution)
- `dist/agei_sdk-2.0.0-py3-none-any.whl` (wheel distribution)

### 3. Check Package

```bash
twine check dist/*
```

## Publishing to Test PyPI

Test your package on Test PyPI first:

```bash
# Upload to Test PyPI
twine upload --repository testpypi dist/*

# Install from Test PyPI to verify
pip install --index-url https://test.pypi.org/simple/ agei-sdk
```

## Publishing to PyPI

Once verified on Test PyPI:

```bash
# Upload to PyPI
twine upload dist/*
```

You'll be prompted for your API token.

## Using API Tokens

For automated publishing (CI/CD), use API tokens:

### Create `.pypirc` File

```ini
[pypi]
username = __token__
password = pypi-AgEIbGF0ZXN0... # Your PyPI API token

[testpypi]
username = __token__
password = pypi-AgENdGVzdC5weXBp... # Your Test PyPI API token
```

Store this file at `~/.pypirc` with permissions `600`.

### Or Use Environment Variables

```bash
export TWINE_USERNAME=__token__
export TWINE_PASSWORD=pypi-AgEIbGF0ZXN0...

twine upload dist/*
```

## GitHub Actions CI/CD

Create `.github/workflows/publish.yml`:

```yaml
name: Publish to PyPI

on:
  release:
    types: [published]

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install build twine
      
      - name: Build package
        run: python -m build
        
      - name: Publish to PyPI
        env:
          TWINE_USERNAME: __token__
          TWINE_PASSWORD: ${{ secrets.PYPI_API_TOKEN }}
        run: twine upload dist/*
```

Store `PYPI_API_TOKEN` in GitHub repository secrets.

## Version Management

Update version in `agei_sdk/version.py`:

```python
__version__ = "2.1.0"  # Increment version
```

Follow [Semantic Versioning](https://semver.org/):
- **MAJOR**: Breaking changes
- **MINOR**: New features (backward compatible)
- **PATCH**: Bug fixes

## Pre-Release Checklist

Before publishing a new version:

- [ ] Update `__version__` in `agei_sdk/version.py`
- [ ] Update `CHANGELOG.md` with release notes
- [ ] Run full test suite: `pytest tests/ -v`
- [ ] Run code quality checks: `black`, `flake8`, `mypy`
- [ ] Update `README.md` if needed
- [ ] Build and test on Test PyPI
- [ ] Create Git tag: `git tag v2.0.0`
- [ ] Push tag: `git push origin v2.0.0`

## Post-Release

After publishing:

1. **Verify Installation**
   ```bash
   pip install --upgrade agei-sdk
   python -c "from agei_sdk import __version__; print(__version__)"
   ```

2. **Update Documentation**
   - Update website with new version
   - Update examples if API changed
   - Announce on community channels

3. **Monitor Issues**
   - Watch GitHub issues for bug reports
   - Monitor PyPI download stats
   - Check user feedback

## Troubleshooting

### Upload Failed - "File Already Exists"

PyPI does not allow re-uploading the same version. You must:
1. Delete dist files: `rm -rf dist/`
2. Increment version number
3. Rebuild and upload

### Import Errors After Install

Ensure package structure is correct:
```
agei_sdk/
├── __init__.py
├── client.py
└── version.py
```

### Missing Dependencies

Verify `setup.py` includes all required packages in `install_requires`.

## Support

For publishing issues:
- Email: founder@cognitiveinsight.ai
- GitHub: Create an issue in the repository
- Slack: #sdk-support channel

## Resources

- [Python Packaging Guide](https://packaging.python.org/)
- [PyPI Help](https://pypi.org/help/)
- [Twine Documentation](https://twine.readthedocs.io/)
