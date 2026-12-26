# 🚀 DWY Tool — GitHub Setup Guide (Step-by-Step)

Follow these instructions exactly to publish DWY Tool to GitHub safely.

---

## Phase 1: Prepare Your Local Repository

### Step 1: Initialize Git

Open Command Prompt or PowerShell in `C:\Users\Youssef\Desktop\DWY APK`:

```powershell
cd "C:\Users\Youssef\Desktop\DWY APK"
git init
```

### Step 2: Verify .gitignore Protects Your Data

The `.gitignore` file already blocks all sensitive files. **Never commit these:**

- `config.yaml` — contains your `owner_id` (phone number)
- `consent.json` — contains participant consent data
- `dataset/` — contains your exported conversations
- `exports/` — contains your raw chat exports
- `logs/` — may contain file paths
- `*.jsonl`, `*.json`, `*.csv`, `*.txt`, `*.html` — output datasets
- `*.manifest.json` — provenance manifests
- `*.apk`, `*.exe` — compiled binaries

Verify it exists:
```powershell
Get-Content .gitignore | Select-Object -First 10
```

### Step 3: Create Initial Commit

```powershell
git add .
git commit -m "Initial commit: DWY Tool v0.2.0 - Local Chat Export Processor"
```

---

## Phase 2: Create GitHub Repository

### Step 4: Create Repository on GitHub

1. Go to [github.com](https://github.com) and sign in
2. Click the **+** icon → **New repository**
3. Repository name: `dwy-tool`
4. Description: `Local chat export processor for WhatsApp / Instagram / Messenger — safe, private, ML-ready`
5. Select **Public** or **Private** (recommended: Private if you plan to share compiled binaries)
6. **DO NOT** check "Add a README file" (we already have one)
7. **DO NOT** check "Add .gitignore" (we already have one)
8. Click **Create repository**

### Step 5: Connect Local to GitHub

Copy the repository URL from GitHub (looks like `https://github.com/YOURUSERNAME/dwy-tool.git`):

```powershell
git remote add origin https://github.com/YOURUSERNAME/dwy-tool.git
git branch -M main
git push -u origin main
```

Replace `YOURUSERNAME` with your actual GitHub username.

---

## Phase 3: Enable GitHub Actions (CI/CD)

### Step 6: Enable Actions

1. Go to your repository on GitHub
2. Click the **Actions** tab
3. Click **I understand my workflows, go ahead and enable them**

GitHub Actions will now run tests on every push and pull request automatically.

---

## Phase 4: Create a Release (Optional)

### Step 7: Tag and Release

```powershell
git tag v0.2.0
git push origin v0.2.0
```

Then on GitHub:
1. Go to **Releases** → **Draft a new release**
2. Tag: `v0.2.0`
3. Title: `DWY Tool v0.2.0`
4. Describe what's new
5. Click **Publish release**

---

## Phase 5: Using DWY Tool After Cloning

Anyone who clones your repo should:

```powershell
git clone https://github.com/YOURUSERNAME/dwy-tool.git
cd dwy-tool
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy config.example.yaml config.yaml
# Edit config.yaml: set your owner_id (phone number)
python -m wem_export
```

**IMPORTANT:** Tell users to NEVER commit `config.yaml` or real chat data.

---

## Safety Checklist Before Publishing

- [ ] `config.yaml` is NOT committed (gitignored)
- [ ] `consent.json` is NOT committed (gitignored)
- [ ] `dataset/` folder is NOT committed (gitignored)
- [ ] `exports/` folder is NOT committed (gitignored)
- [ ] No real chat data in any committed file
- [ ] No API keys, tokens, or passwords in any committed file
- [ ] `LICENSE` file is present (MIT)
- [ ] `SECURITY.md` is present with vulnerability reporting info
- [ ] `README.md` describes safe usage clearly

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `git` not recognized | Install Git from https://git-scm.com |
| Push rejected | Run `git pull --rebase origin main` then push again |
| Authentication error | Use a Personal Access Token (PAT) instead of password |
| Tests fail in CI | Check that `requirements.txt` versions match your environment |

---

## Support

- Open a **GitHub Issue** for bugs or feature requests
- See `SECURITY.md` for vulnerability reporting
- Read `README.md` for full usage instructions
