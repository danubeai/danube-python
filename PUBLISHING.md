# Publishing the Danube Python SDK to PyPI

This guide covers how to publish the `danube` package to PyPI (Python Package Index).

## Prerequisites

1. **PyPI Account**: Create accounts on both:
   - [PyPI](https://pypi.org/account/register/) (production)
   - [TestPyPI](https://test.pypi.org/account/register/) (testing)

2. **API Tokens**: Generate API tokens for authentication:
   - Go to Account Settings → API tokens
   - Create a token with "Entire account" scope (first time) or project-scoped (after first publish)

3. **Build Tools**: Install the required tools:
   ```bash
   pip install build twine
   ```

## Step 1: Prepare for Release

### Update Version Number

Edit `pyproject.toml` and update the version:
```toml
[project]
version = "0.1.0"  # Change to new version
```

Also update `src/danube/__init__.py`:
```python
__version__ = "0.1.0"  # Match pyproject.toml
```

### Verify Package Metadata

Review `pyproject.toml` to ensure all metadata is correct:
- `name`: Package name on PyPI
- `description`: Short description
- `authors`: Your name and email
- `license`: License type
- `classifiers`: Python versions supported
- `dependencies`: Required packages

### Run Tests

```bash
cd danube-python
pip install -e ".[dev]"
pytest tests/ -v
```

### Check Types (Optional)

```bash
mypy src/danube
```

## Step 2: Build the Package

```bash
cd danube-python

# Clean previous builds
rm -rf dist/ build/ *.egg-info src/*.egg-info

# Build source distribution and wheel
python -m build
```

This creates:
- `dist/danube-0.1.0.tar.gz` (source distribution)
- `dist/danube-0.1.0-py3-none-any.whl` (wheel)

### Verify the Build

```bash
# Check the contents
tar -tzf dist/danube-*.tar.gz
unzip -l dist/danube-*.whl

# Verify package metadata
twine check dist/*
```

## Step 3: Test on TestPyPI (Recommended)

Before publishing to production PyPI, test on TestPyPI:

```bash
# Upload to TestPyPI
twine upload --repository testpypi dist/*
```

You'll be prompted for:
- Username: `__token__`
- Password: Your TestPyPI API token (starts with `pypi-`)

### Test Installation from TestPyPI

```bash
# Create a fresh virtual environment
python -m venv test-env
source test-env/bin/activate  # On Windows: test-env\Scripts\activate

# Install from TestPyPI
pip install --index-url https://test.pypi.org/simple/ \
    --extra-index-url https://pypi.org/simple/ \
    danube

# Test it works
python -c "from danube import DanubeClient; print('Success!')"

# Clean up
deactivate
rm -rf test-env
```

## Step 4: Publish to PyPI (Production)

Once verified on TestPyPI:

```bash
# Upload to production PyPI
twine upload dist/*
```

You'll be prompted for:
- Username: `__token__`
- Password: Your PyPI API token (starts with `pypi-`)

### Verify Installation

```bash
pip install danube
python -c "from danube import DanubeClient, __version__; print(f'Installed v{__version__}')"
```

## Step 5: Create GitHub Release (Optional)

1. Tag the release:
   ```bash
   git tag -a v0.1.0 -m "Release v0.1.0"
   git push origin v0.1.0
   ```

2. Create a release on GitHub with:
   - Release notes
   - Link to PyPI package
   - Changelog

## Automated Publishing with GitHub Actions

For automated releases, create `.github/workflows/publish.yml`:

```yaml
name: Publish to PyPI

on:
  release:
    types: [published]

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install build tools
        run: pip install build twine

      - name: Build package
        run: |
          cd danube-python
          python -m build

      - name: Publish to PyPI
        env:
          TWINE_USERNAME: __token__
          TWINE_PASSWORD: ${{ secrets.PYPI_API_TOKEN }}
        run: |
          cd danube-python
          twine upload dist/*
```

Add `PYPI_API_TOKEN` to your GitHub repository secrets.

## Using `.pypirc` for Convenience

Create `~/.pypirc` for easier authentication:

```ini
[distutils]
index-servers =
    pypi
    testpypi

[pypi]
username = __token__
password = pypi-YOUR_PYPI_TOKEN

[testpypi]
repository = https://test.pypi.org/legacy/
username = __token__
password = pypi-YOUR_TESTPYPI_TOKEN
```

**Important**: Secure this file:
```bash
chmod 600 ~/.pypirc
```

## Versioning Guidelines

Follow [Semantic Versioning](https://semver.org/):
- **MAJOR** (1.0.0): Breaking changes
- **MINOR** (0.2.0): New features, backwards compatible
- **PATCH** (0.1.1): Bug fixes, backwards compatible

## Troubleshooting

### "File already exists" Error
- You cannot overwrite an existing version on PyPI
- Increment the version number and rebuild

### Invalid Classifier
- Check classifiers against [PyPI classifiers list](https://pypi.org/classifiers/)

### Missing Dependencies
- Ensure all dependencies are listed in `pyproject.toml`
- Test in a fresh virtual environment

### Build Fails
- Ensure `hatchling` is installed: `pip install hatchling`
- Check `pyproject.toml` syntax

## Quick Reference

```bash
# Full release process
cd danube-python

# 1. Update version in pyproject.toml and __init__.py

# 2. Run tests
pip install -e ".[dev]"
pytest tests/ -v

# 3. Build
rm -rf dist/ build/
python -m build

# 4. Check
twine check dist/*

# 5. Test upload (optional)
twine upload --repository testpypi dist/*

# 6. Production upload
twine upload dist/*

# 7. Tag release
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin v0.1.0
```

## Links

- [PyPI](https://pypi.org/)
- [TestPyPI](https://test.pypi.org/)
- [Python Packaging Guide](https://packaging.python.org/)
- [Twine Documentation](https://twine.readthedocs.io/)
