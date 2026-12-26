# Security Policy — DWY Tool

## Supported versions

| Version | Status |
|---------|--------|
| 0.2.0+  | Supported |

## Design principles (safe by default)

1. **No platform automation.** DWY Tool never scrapes, automates, or logs into WhatsApp, Instagram, or Messenger. It only reads files the user has already exported themselves using Meta's official tools.
2. **Local-only processing.** The application makes zero network calls to Meta's servers. All processing happens on the user's device.
3. **Read-only inputs.** Original export files are never modified, deleted, or overwritten.
4. **No embedded secrets.** Never hardcode API keys, tokens, passwords, or phone numbers in the source or in compiled binaries.
5. **PII protection.** Phone numbers and emails can be redacted; logs never contain raw conversation content.

## Reporting a vulnerability

If you find a security issue, please:

1. **Do not** create a public GitHub issue.
2. Email the maintainer privately (see GitHub repository contact).
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Affected version(s)
   - Suggested fix (if any)

We will acknowledge receipt within 72 hours and work on a fix.

## Supply chain

Dependencies are pinned in `requirements.txt`. Review them before building:
- `pydantic` — data validation
- `PyYAML` — configuration parsing
- `tqdm` — progress bars
- `colorlog` — colored console logging
- `pytest` — testing (dev only)

## Data handling

- User-supplied `owner_id` and file paths are stored only in `config.yaml`, which is **gitignored** and never committed.
- Output datasets, manifests, and media are written to a user-chosen output directory.
- No conversation data is transmitted anywhere.

## Threat model

| Threat | Mitigation |
|--------|------------|
| Reverse-engineering of APK/.exe | No secrets embedded in binary |
| Account suspension from automation | No automation/scraping of any kind |
| PII leakage in logs | Logs record file paths/counts only, never message content |
| ZIP Slip / path traversal | Blocked in `security.py` |
| Source file modification | Read-only inputs; atomic writes for outputs |
