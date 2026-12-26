# 💬 DWY Tool — Local Chat Export Processor

**Version 0.2.0** | Desktop Application | MIT License

> Process your WhatsApp, Instagram, and Messenger chat exports into ML-ready datasets — safely, privately, and locally.

---

## 📖 Table of Contents

- [What is DWY Tool?](#what-is-dwy-tool)
- [⚠️ Important Safety Notice](#important-safety-notice)
- [✨ Key Features](#key-features)
- [🔒 What Makes DWY Tool Different](#what-makes-dwy-tool-different)
- [📦 Installation](#installation)
- [🚀 Quick Start](#quick-start)
- [📊 Using the GUI](#using-the-gui)
- [🖥️ Using the Command Line](#using-the-command-line)
- [📤 Getting Your Chat Exports](#getting-your-chat-exports)
- [📁 Output Formats](#output-formats)
- [🔐 Security & Privacy](#security--privacy)
- [🧪 Running Tests](#running-tests)
- [🐙 GitHub & Distribution](#github--distribution)
- [📱 APK / Android](#apk--android)
- [🤝 Contributing](#contributing)
- [📄 License](#license)
- [❓ FAQ](#faq)

---

## What is DWY Tool?

DWY Tool is a **desktop application** that helps you process your official WhatsApp, Instagram, and Messenger data exports into datasets ready for machine learning, AI fine-tuning, or personal archival.

It runs entirely on your computer. No data is uploaded. No accounts are automated. No scraping is performed.

---

## ⚠️ Important Safety Notice

**DWY Tool does NOT scrape, automate, or log into WhatsApp, Instagram, or Messenger.**

Meta's Terms of Service prohibit:
- Unauthorized clients
- Browser automation (Selenium, Playwright on WhatsApp Web)
- Scraping or reverse engineering
- Private API usage

**DWY Tool only processes files you have already exported yourself** using Meta's official tools. This keeps your account safe from suspension or ban.

---

## ✨ Key Features

| Category | Feature |
|----------|---------|
| **Privacy** | 100% local processing. Zero network calls. No data leaves your device. |
| **Safety** | No platform automation. Zero account ban risk. |
| **Integrity** | SHA-256 source verification. Atomic writes. Read-only inputs. |
| **PII Protection** | Automatic phone & email redaction (optional strict mode). |
| **ML-Ready** | Assistant-only targets. No future-message leakage. Train/val/test split by conversation. |
| **Languages** | Full UTF-8: Arabic, Egyptian dialect, emoji, diacritics, mixed Arabic-English, every language. |
| **Media** | Text + media placeholders. Media file copying with deduplication. |
| **Export Formats** | JSONL, JSON, CSV, TXT transcript, HTML (colored bubbles). |
| **ML Templates** | One-click export to SFTTrainer, Alpaca, OpenAI chat, ShareGPT. |
| **Consent** | Participant consent tracking & filtering. |
| **Quality** | Per-message quality scoring (0.0–1.0) with filter threshold. |
| **Transparency** | Dataset Nutrition Label (JSON + HTML report). |
| **Provenance** | Cryptographic SHA-256 signing of every record. |

---

## 🔒 What Makes DWY Tool Different

| Feature | DWY Tool | Typical Scrapers | Cloud Export Services |
|---------|----------|-----------------|----------------------|
| Platform automation | ❌ None | ✅ Yes (ban risk) | ❌ None |
| Account ban risk | ✅ Zero | ⚠️ High | ✅ Low |
| Data leaves your device | ❌ No | ⚠️ Sometimes | ✅ Yes |
| Modifies source files | ❌ No | ⚠️ Sometimes | ⚠️ Sometimes |
| SHA-256 integrity check | ✅ Yes | ❌ Rarely | ❌ Rarely |
| Atomic file writes | ✅ Yes | ❌ Rarely | ❌ Rarely |
| PII redaction | ✅ Built-in | ❌ No | ⚠️ Sometimes |
| Assistant-only ML targets | ✅ Yes | ❌ No | ❌ No |
| Conversation split isolation | ✅ Yes | ❌ No | ❌ No |
| Colored bubble preview | ✅ Yes | ❌ No | ❌ No |
| Arabic/dialect support | ✅ Full UTF-8 | ⚠️ Often broken | ⚠️ Often broken |
| ML framework templates | ✅ 4 formats | ❌ No | ❌ No |
| Open source (MIT) | ✅ Yes | ❌ Usually closed | ❌ Closed |

---

## 📦 Installation

### Prerequisites

- Python 3.10 or higher
- Windows, macOS, or Linux

### Step-by-Step

```powershell
# 1. Navigate to the project folder
cd "C:\Users\Youssef\Desktop\DWY APK"

# 2. Create a virtual environment
python -m venv .venv

# 3. Activate it
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# 4. Install dependencies
pip install -r requirements.txt

# 5. Create config file (NEVER commit this)
copy config.example.yaml config.yaml   # Windows
# cp config.example.yaml config.yaml   # macOS/Linux

# 6. Edit config.yaml and set your owner_id (phone number with country code)
#    Example: owner_id: "+201000000000"

# 7. Run the application
python -m wem_export
```

---

## 🚀 Quick Start

### 1. Export Your Chats (Required First)

You must export your chats using Meta's official tools before using DWY Tool:

**WhatsApp:**
1. Open WhatsApp → the chat → ⋮ More → **Export chat**
2. Choose **"Without Media"** (`.txt`) or "Include Media" (`.txt` + media folder)
3. Send the file to your computer

**Instagram / Messenger / Facebook:**
1. Go to **Accounts Center** → **Your information and permissions** → **Download your information**
2. Choose **Messages** and request download
3. Extract the `.zip` when ready

### 2. Run DWY Tool

```powershell
python -m wem_export
```

### 3. Configure in GUI

1. **Select export file or folder** — Browse to your exported `.txt` or extracted Meta folder
2. **Identify yourself** — Enter your phone number (e.g. `+201000000000`) as the owner ID
3. **Choose output folder** — Where results will be saved
4. **Pick export formats** — JSONL, JSON, CSV, TXT, HTML
5. **Enable privacy options** — PII redaction (recommended)
6. **Click Process**

### 4. Review in Preview Tab

Every message appears as a colored bubble:
- 🟢 **Green** = YOUR messages (assistant training targets)
- ⚪ **White** = other participants
- ⚪ **Gray** = system notifications

Verify your messages are highlighted correctly before exporting.

---

## 📊 Using the GUI

### Process Tab
- Select input file/folder
- Set owner ID (your phone/username)
- Choose output folder
- Select export formats (JSONL, JSON, CSV, TXT, HTML)
- Optional ML templates: SFTTrainer, Alpaca, OpenAI chat, ShareGPT
- Privacy: PII redaction, nutrition label, provenance signing, consent, quality filter, Arabic dialect detection
- Click **Process**

### Preview & Approve Tab
- Review every parsed message chronologically
- Each message shows quality score (Q:0.0–1.0) and level (high/medium/low)
- Checkbox to approve/reject individual messages
- Filter by: All / Approved / Rejected / Low Quality

### Consent Manager Tab
- Add participants with ID and name
- Mark as consented (verbal/written/documented) or not consented
- Enable "Require participant consent" to auto-filter records

### Logs Tab
- View processing logs (file paths, counts — **never** message content)

---

## 🖥️ Using the Command Line

```powershell
# Process exports into dataset
python -m wem_export.cli process --config config.yaml --owner-id "+201000000000"

# Validate a dataset against schema
python -m wem_export.cli validate --input ./dataset/dataset.jsonl

# Manage participant consent
python -m wem_export.cli consent --participant "Ahmed" --consent --method written
python -m wem_export.cli consent --participant "Sarah" --no-consent

# Redact PII in exports (dry-run first)
python -m wem_export.cli redact --input ./exports --dry-run
python -m wem_export.cli redact --input ./exports          # actually redact
```

---

## 📤 Getting Your Chat Exports

### WhatsApp (per conversation)
1. Open WhatsApp on your phone
2. Open the chat you want to export
3. Tap ⋮ (More) → **Export chat**
4. Choose **"Without Media"** or "Include Media"
5. Transfer the `.txt` file to your computer

### Instagram / Messenger / Facebook
1. Go to **Accounts Center** → **Your information and permissions** → **Download your information**
2. Select **Messages** and other data types
3. Request download
4. When ready, download the `.zip` and extract it
5. Point DWY Tool at the extracted folder

---

## 📁 Output Formats

| Format | File | Best For |
|--------|------|----------|
| **JSONL** | `dataset.jsonl` | Hugging Face datasets, TRL SFTTrainer, streaming |
| **JSON** | `dataset.json` | Full array, easy inspection |
| **CSV** | `dataset.csv` | Spreadsheets, pandas analysis |
| **TXT** | `chat_transcript.txt` | Human-readable chronological transcript |
| **HTML** | `chat_transcript.html` | Colored bubbles, visual review in browser |
| **SFTTrainer** | `dataset_sfttrainer.json` | Hugging Face TRL SFTTrainer |
| **Alpaca** | `dataset_alpaca.json` | Instruction-tuning format |
| **OpenAI** | `dataset_openai_chat.json` | OpenAI chat-completion format |
| **ShareGPT** | `dataset_sharegpt.json` | ShareGPT conversations format |
| **Nutrition Label** | `nutrition_label.json/html` | Dataset transparency report |
| **Provenance** | `dataset_signed.jsonl` | Cryptographically signed records |

---

## 🔐 Security & Privacy

### Design Principles

1. **No platform automation** — Zero scraping, Selenium, Playwright, or private APIs
2. **Local-only processing** — Zero network calls to Meta's servers
3. **Read-only inputs** — Original exports are never modified or deleted
4. **No embedded secrets** — Owner ID and paths live only in user config
5. **PII protection** — Phones and emails can be redacted; logs never contain message content

### GitHub Safety

The `.gitignore` file blocks all sensitive files from being committed:

```
config.yaml          ← Your owner ID and paths (NEVER commit)
consent.json         ← Participant consent data (NEVER commit)
dataset/             ← Your processed conversations (NEVER commit)
exports/             ← Your raw chat exports (NEVER commit)
logs/                ← Processing logs (NEVER commit)
*.jsonl, *.json, *.csv, *.txt, *.html  ← Output datasets (NEVER commit)
*.apk, *.exe         ← Compiled binaries (NEVER commit)
```

### Vulnerability Reporting

See `SECURITY.md` for how to report security issues responsibly.

---

## 🧪 Running Tests

```powershell
pip install pytest pytest-cov
pytest tests/ -v
```

**53 tests covering:**
- WhatsApp `.txt` parsing (Arabic, timestamps, media, system messages)
- Meta DYI `.json` parsing
- PII detection & redaction
- Path traversal / ZIP slip blocking
- SHA-256 integrity
- Assistant-only target generation
- No future-message leakage
- Conversation split isolation
- Pydantic schema validation
- Quality scoring & dialect detection
- Provenance signing & verification
- ML framework templates
- Nutrition label generation
- Consent management
- Batch processing & idempotency
- Atomic writes & security

---

## 🐙 GitHub & Distribution

### Step-by-Step Setup

See **`GITHUB_SETUP.md`** for complete instructions:

1. Initialize git: `git init`
2. Create initial commit: `git add . && git commit -m "Initial commit"`
3. Create repository on GitHub (do NOT add README or .gitignore)
4. Connect: `git remote add origin https://github.com/YOURUSERNAME/dwy-tool.git`
5. Push: `git push -u origin main`
6. Enable GitHub Actions in repository settings
7. Tag and release: `git tag v0.2.0 && git push origin v0.2.0`

### GitHub Actions

Two workflows are included:

- **`.github/workflows/ci.yml`** — Runs tests on Python 3.10–3.13 on every push/PR
- **`.github/workflows/release.yml`** — Builds Windows executable on version tags

### What NOT to Commit

- `config.yaml` — contains your phone number/owner ID
- `consent.json` — contains participant data
- `dataset/` — contains your conversations
- `exports/` — contains raw chat data
- Any real message content

---

## 📱 APK / Android

DWY Tool can be packaged as an Android APK using **Chaquopy** or **Kivy + Buildozer**.

**Important:** The APK is a **local file processor only**. Users must export their chats via Meta's official tools first, transfer files to their Android device, then open them in DWY Tool. No scraping or automation is included.

See **`BUILD_APK.md`** for complete build instructions.

---

## 🤝 Contributing

See **`CONTRIBUTING.md`** for full guidelines.

### Quick Rules

- ✅ Do: Add tests, update docs, follow PEP 8, keep processing local
- ❌ Don't: Add WhatsApp Web scraping, hardcode secrets, commit real chat data

---

## 📄 License

MIT License — see `LICENSE` file.

---

## ❓ FAQ

**Q: Can DWY Tool log into WhatsApp for me?**
A: No. That would violate Meta's Terms of Service and risk your account. You must export your chats yourself.

**Q: Is my data uploaded anywhere?**
A: No. DWY Tool makes zero network calls. Everything stays on your computer.

**Q: Can I use this for AI model training?**
A: Yes. The JSONL output with `role: assistant` targets is ready for Hugging Face TRL SFTTrainer and similar frameworks.

**Q: Does it support Arabic?**
A: Yes. Full UTF-8 support including Egyptian dialect, diacritics, emoji, and mixed Arabic-English.

**Q: Is it open source?**
A: Yes, under the MIT License.

---

## 📞 Support

- **Bug reports:** Open a GitHub Issue
- **Security issues:** See `SECURITY.md`
- **Feature requests:** Open a GitHub Issue
- **Documentation:** This README and `GITHUB_SETUP.md`

---

*DWY Tool v0.2.0 — Built for privacy, safety, and ML-readiness.*
