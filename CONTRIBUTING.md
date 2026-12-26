# 🤝 Contributing to DWY Tool

Thank you for wanting to contribute! Please read these guidelines before submitting changes.

---

## 🛡️ Safety First

DWY Tool handles **private conversation data**. All contributions must follow these rules:

1. **Never add code that scrapes, automates, or logs into WhatsApp / Instagram / Messenger.** This violates Meta's Terms of Service and puts users' accounts at risk.
2. **Never commit real conversation data, config files with owner IDs, or secrets.**
3. **All processing must be local.** No network calls to Meta's servers.
4. **All outputs must use atomic writes** to prevent data corruption.

---

## 📋 How to Contribute

### 1. Fork the Repository

Fork `dwy-tool` on GitHub, then clone your fork:

```powershell
git clone https://github.com/YOURUSERNAME/dwy-tool.git
cd dwy-tool
```

### 2. Create a Feature Branch

```powershell
git checkout -b feature/your-feature-name
```

### 3. Set Up Development Environment

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install pytest pytest-cov
```

### 4. Make Your Changes

- Follow the existing code style (PEP 8, type hints where possible)
- Add tests for new features in `tests/`
- Update `README.md` if you change user-facing behavior
- Update `SECURITY.md` if you change security-related code

### 5. Run Tests

```powershell
pytest tests/ -v
```

All tests must pass before submitting.

### 6. Commit and Push

```powershell
git add .
git commit -m "feat: describe your change"
git push origin feature/your-feature-name
```

### 7. Open a Pull Request

Go to your fork on GitHub and open a Pull Request against `main`.

---

## 🧪 Testing Requirements

- All new features must have unit tests
- Arabic/multilingual test cases are required for text processing changes
- Security-related changes must include tests for path traversal, ZIP slip, etc.
- Run `pytest tests/ -v` and ensure 100% pass rate

---

## 📝 Code Style

- Python 3.10+
- Type hints on function signatures
- Docstrings for public functions
- f-strings for string formatting
- Path objects from `pathlib` for file paths

---

## 🚫 What NOT to Contribute

- WhatsApp Web scraping code (Selenium, Playwright, wppconnect, etc.)
- Private API endpoints for Meta platforms
- Hardcoded credentials or API keys
- Real conversation samples (use anonymized test data only)

---

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.
