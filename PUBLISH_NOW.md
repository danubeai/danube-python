# Quick Guide: Publish Danube SDK v0.1.0 to PyPI (First Release)

## Pre-Publishing Checklist

✅ Version set to 0.1.0 in:
- `pyproject.toml`
- `src/danube/__init__.py`

✅ CHANGELOG.md created with release notes
✅ README.md complete with examples
✅ All tests passing

## Step-by-Step Publishing Process

### 1. Install Publishing Tools

```bash
pip install build twine
```

### 2. Navigate to SDK Directory

```bash
cd /Users/prestonthiele/Desktop/Danube\ -\ All/danube/danube-python
```

### 3. Run Tests (Optional but Recommended)

```bash
# Install in dev mode
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# If tests fail, fix issues before publishing
```

### 4. Clean Previous Builds

```bash
rm -rf dist/ build/ *.egg-info src/*.egg-info
```

### 5. Build the Package

```bash
python -m build
```

This creates:
- `dist/danube-0.1.0.tar.gz` (source distribution)
- `dist/danube-0.1.0-py3-none-any.whl` (wheel)

### 6. Verify the Build

```bash
# Check package metadata
twine check dist/*

# Should output: "Checking dist/danube-0.1.0.tar.gz: PASSED"
#                "Checking dist/danube-0.1.0-py3-none-any.whl: PASSED"
```

### 7. Test Upload to TestPyPI (Optional)

```bash
# Upload to TestPyPI
twine upload --repository testpypi dist/*

# You'll be prompted for:
# Username: __token__
# Password: [Your TestPyPI API token]
```

Test installation from TestPyPI:
```bash
# Create test environment
python -m venv test-env
source test-env/bin/activate

# Install from TestPyPI
pip install --index-url https://test.pypi.org/simple/ \
    --extra-index-url https://pypi.org/simple/ \
    danube

# Test it works
python -c "from danube import DanubeClient, __version__; print(f'Installed v{__version__}')"

# Clean up
deactivate
rm -rf test-env
```

### 8. Publish to Production PyPI

```bash
# Upload to PyPI
twine upload dist/*

# You'll be prompted for:
# Username: __token__
# Password: [Your PyPI API token]
```

### 9. Verify Installation

```bash
# In a new terminal/environment
pip install --upgrade danube

# Test
python -c "from danube import DanubeClient, __version__; print(f'Successfully installed v{__version__}')"
```

### 10. Tag the Release in Git

```bash
cd /Users/prestonthiele/Desktop/Danube\ -\ All/danube

# Tag the release
git add danube-python/
git commit -m "Release danube-python v0.1.0"
git tag -a python-sdk-v0.1.0 -m "Python SDK v0.1.0 - Updated pricing tiers and limits"
git push origin main
git push origin python-sdk-v0.1.0
```

## Getting PyPI API Tokens

### First Time Setup

1. **Create PyPI Account**: https://pypi.org/account/register/

2. **Generate API Token**:
   - Go to Account Settings: https://pypi.org/manage/account/
   - Scroll to "API tokens"
   - Click "Add API token"
   - Name: "danube-sdk"
   - Scope: "Entire account" (for first publish) or "Project: danube" (after first publish)
   - Click "Add token"
   - **COPY THE TOKEN NOW** - you won't see it again!

3. **Save Token Securely**:
   ```bash
   # Create .pypirc file (optional, for convenience)
   nano ~/.pypirc
   ```

   Add:
   ```ini
   [pypi]
   username = __token__
   password = pypi-YOUR_COPIED_TOKEN_HERE
   ```

   Secure it:
   ```bash
   chmod 600 ~/.pypirc
   ```

### For TestPyPI (Optional)

1. Create account: https://test.pypi.org/account/register/
2. Generate token same as above
3. Add to `~/.pypirc`:
   ```ini
   [testpypi]
   repository = https://test.pypi.org/legacy/
   username = __token__
   password = pypi-YOUR_TESTPYPI_TOKEN_HERE
   ```

## Troubleshooting

### "File already exists" Error
- You cannot overwrite versions on PyPI
- Increment version number, rebuild, and re-upload

### Authentication Failed
- Make sure username is exactly `__token__` (with two underscores)
- Check that your API token starts with `pypi-`
- Verify the token hasn't expired

### Import Errors After Install
- Check `pyproject.toml` dependencies are correct
- Ensure `packages = ["src/danube"]` in `[tool.hatch.build.targets.wheel]`

### Build Fails
- Install hatchling: `pip install hatchling`
- Check `pyproject.toml` syntax with a TOML validator

## Quick Command Reference

```bash
# Complete publishing flow
cd /Users/prestonthiele/Desktop/Danube\ -\ All/danube/danube-python
rm -rf dist/ build/
python -m build
twine check dist/*
twine upload dist/*  # Add --repository testpypi for testing first
```

## What's New in v0.1.0

This is the **first public release** of the Danube Python SDK!

See CHANGELOG.md for full details:
- Complete SDK for Danube AI API
- Synchronous and async client support
- Services, Tools, Skills, and Identity resources
- Full type safety with Pydantic models
- Comprehensive error handling
- Production-ready with retries, timeouts, connection pooling
- Extensive documentation and examples

## After Publishing

1. **Verify on PyPI**: https://pypi.org/project/danube/
2. **Update documentation**: Ensure docs.danubeai.com references latest version
3. **Announce**: Share release notes with users
4. **Monitor**: Watch for any issues in the first few hours

## Support

- PyPI Package: https://pypi.org/project/danube/
- Documentation: https://docs.danubeai.com/sdk/python
- Issues: https://github.com/preston-thiele/danube/issues
