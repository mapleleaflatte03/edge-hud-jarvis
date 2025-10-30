# Contributing to Edge HUD Jarvis

Thank you for your interest in contributing! 🎉

## Quick Start

1. **Fork** the repository
2. **Clone** your fork
3. **Create** a feature branch: `git checkout -b feature/amazing-feature`
4. **Commit** your changes: `git commit -m 'Add amazing feature'`
5. **Push** to the branch: `git push origin feature/amazing-feature`
6. **Open** a Pull Request

## Development Setup

```powershell
# Clone repo
git clone https://github.com/<your-username>/edge-hud-jarvis.git
cd edge-hud-jarvis

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Install dev dependencies
pip install pytest pytest-cov black flake8

# Run tests
pytest -v
```

## Coding Standards

### Python Style

- **PEP 8** compliant
- Use **type hints** where possible
- **Docstrings** for all public functions/classes
- Line length: 100 characters max

### Formatting

```powershell
# Format code
black src/ scripts/ tests/

# Check style
flake8 src/ scripts/ tests/
```

### Testing

- Write **unit tests** for new features
- Maintain **>80% code coverage**
- All tests must **pass on Windows**

```powershell
# Run tests
pytest -v

# With coverage
pytest --cov=src tests/
```

## Pull Request Checklist

Before submitting a PR, ensure:

- [ ] Code passes all tests (`pytest -v`)
- [ ] Code is formatted (`black .`)
- [ ] No linting errors (`flake8`)
- [ ] Documentation updated (README, docs/)
- [ ] CHANGELOG.md updated
- [ ] CI passes on GitHub Actions

## Acceptance Criteria

PRs must meet:

1. **CI Green:** All GitHub Actions workflows pass
2. **Tests Pass:** `pytest` completes without errors
3. **Performance:** FPS >10 @ 720p on AMD Ryzen iGPU
4. **Evidence:** If benchmark changes, update `evidence/bench.json`
5. **Docs:** README and relevant docs updated

## Issue Labels

- `good first issue` - Great for newcomers
- `enhancement` - New features
- `bug` - Bug fixes
- `documentation` - Docs improvements
- `performance` - Speed optimizations

## Getting Help

- 📖 Read the [Architecture](docs/architecture.md)
- 💬 Open a [Discussion](https://github.com/<your-username>/edge-hud-jarvis/discussions)
- 🐛 Report bugs via [Issues](https://github.com/<your-username>/edge-hud-jarvis/issues)

## Code of Conduct

Be respectful and inclusive. We follow the [Contributor Covenant](https://www.contributor-covenant.org/).

---

**Happy coding!** 🚀
