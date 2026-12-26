"""Dataset exporters: JSONL, JSON, CSV, TXT, HTML.

All exports are local, read-only with respect to source files, and
contain no raw secrets. HTML export renders colored bubbles so the
account owner's messages are visually distinct from participants'.
"""

from __future__ import annotations

import csv
import html
import json
from datetime import datetime
from pathlib import Path
from typing import Iterable, Iterator, List

from .schema import ConversationRecord, MessageRole
from .nutrition import generate_nutrition_label, generate_html_nutrition_report
from .templates import export_template


def _escape_csv(text: str) -> str:
    return text.replace('"', '""')


def _iso(ts) -> str:
    if ts is None:
        return ""
    if isinstance(ts, datetime):
        return ts.isoformat()
    return str(ts)


def _role_label(record: dict, owner_id: str) -> str:
    if record.get("sender_is_owner"):
        return "YOU (Owner)"
    return record.get("sender", "Participant")


def export_jsonl(records: List[dict], path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in records]
    data = ("\n".join(lines) + ("\n" if lines else "")).encode("utf-8")
    from .security import atomic_write
    atomic_write(path, data)


def export_json(records: List[dict], path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(records, ensure_ascii=False, indent=2).encode("utf-8")
    from .security import atomic_write
    atomic_write(path, data)


def export_csv(records: List[dict], path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "record_id", "conversation_id", "source_file", "source_platform",
        "role", "sender_id", "sender_is_owner", "content", "message_type",
        "timestamp", "context_message_count", "is_pii_redacted",
        "is_low_quality", "low_quality_reason", "is_media_placeholder",
        "is_system_notification", "split",
    ]
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(fields)
        for r in records:
            writer.writerow([r.get(f, "") for f in fields])


def export_txt(records: List[dict], path: Path, owner_id: str) -> None:
    """Human-readable chat transcript, chronological, with sender labels."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: List[str] = []
    for r in records:
        ts = _iso(r.get("timestamp"))
        sender = _role_label(r, owner_id)
        content = r.get("content", "")
        if r.get("is_media_placeholder"):
            content = f"[MEDIA: {r.get('message_type', 'media')}]"
        if r.get("is_system_notification"):
            content = f"[SYSTEM] {content}"
        prefix = f"{ts} | {sender}" if ts else sender
        lines.append(f"{prefix}: {content}")
    data = ("\n".join(lines) + "\n").encode("utf-8")
    from .security import atomic_write
    atomic_write(path, data)


def export_html(
    records: List[dict],
    path: Path,
    owner_id: str,
    owner_color: str = "#DCF8C6",
    participant_color: str = "#FFFFFF",
    system_color: str = "#EFEFEF",
) -> None:
    """HTML chat transcript with colored bubbles.

    Owner messages appear in owner_color; participant messages in
    participant_color; system notifications in system_color.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    def bubble(sender: str, is_owner: bool, content: str, ts: str, cls: str) -> str:
        safe_content = html.escape(content, quote=False).replace("\n", "<br>")
        safe_sender = html.escape(sender)
        safe_ts = html.escape(ts)
        if is_owner:
            bg = owner_color
            align = "flex-end"
        elif cls == "system":
            bg = system_color
            align = "center"
        else:
            bg = participant_color
            align = "flex-start"
        return f"""
        <div class="msg {cls}" style="display:flex; justify-content:{align}; margin:6px 0; max-width:70%;">
          <div style="background:{bg}; padding:8px 12px; border-radius:12px; font-family:sans-serif; font-size:14px; line-height:1.4; color:#111; box-shadow:0 1px 2px rgba(0,0,0,0.08);">
            <div style="font-weight:bold; font-size:12px; margin-bottom:4px; opacity:0.8;">{safe_sender}</div>
            <div>{safe_content}</div>
            <div style="font-size:10px; margin-top:4px; opacity:0.6; text-align:{'right' if is_owner else 'left'};">{safe_ts}</div>
          </div>
        </div>
        """

    items: List[str] = []
    for r in records:
        ts = _iso(r.get("timestamp"))
        sender = _role_label(r, owner_id)
        is_owner = bool(r.get("sender_is_owner"))
        content = r.get("content", "")
        cls = "text"
        if r.get("is_system_notification"):
            cls = "system"
            content = f"[System] {content}"
        elif r.get("is_media_placeholder"):
            cls = "media"
            content = f"[Media: {r.get('message_type', 'media')}]"
        items.append(bubble(sender, is_owner, content, ts, cls))

    css = """
    :root { --bg: #f0f2f5; --owner: #DCF8C6; --participant: #FFFFFF; --system: #EFEFEF; }
    body { background: var(--bg); font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; margin: 0; padding: 24px; color: #1c1e21; }
    .container { max-width: 900px; margin: 0 auto; }
    .header { text-align: center; margin-bottom: 20px; }
    .header h1 { margin: 0; font-size: 24px; color: #1c1e21; }
    .header p { margin: 4px 0 0; font-size: 14px; color: #656770; }
    .legend { display: flex; gap: 16px; justify-content: center; margin-bottom: 16px; font-size: 12px; color: #656770; }
    .legend span { display: inline-flex; align-items: center; gap: 6px; }
    .color-box { width: 12px; height: 12px; border-radius: 3px; }
    .chat { display: flex; flex-direction: column; gap: 2px; }
    .system { text-align: center; margin: 8px 0; }
    .system .msg > div { background: var(--system); font-style: italic; font-size: 12px; color: #656770; padding: 4px 8px; border-radius: 8px; max-width: 100%; }
    .media { opacity: 0.9; }
    @media (max-width: 600px) { body { padding: 12px; } .msg { max-width: 85%; } }
    """

    owner_label = "You (Owner)"
    participant_label = "Participant"
    html_doc = f"""<!DOCTYPE html>
<html lang="en" dir="auto">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chat Export</title>
<style>{css}</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>Chat Export</h1>
    <p>Local export — processed offline. No data leaves your device.</p>
  </div>
  <div class="legend">
    <span><span class="color-box" style="background:var(--owner); border:1px solid #ccc;"></span>{owner_label}</span>
    <span><span class="color-box" style="background:var(--participant); border:1px solid #ccc;"></span>{participant_label}</span>
    <span><span class="color-box" style="background:var(--system); border:1px solid #ccc;"></span>System</span>
  </div>
  <div class="chat">
    {"".join(items)}
  </div>
</div>
</body>
</html>"""
    data = html_doc.encode("utf-8")
    from .security import atomic_write
    atomic_write(path, data)


def export_all(
    records: List[dict],
    output_dir: Path | str,
    formats: List[str],
    owner_id: str,
) -> dict[str, Path]:
    """Write records in every requested format. Returns {format: path}."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    results: dict[str, Path] = {}

    if "jsonl" in formats:
        p = output_dir / "dataset.jsonl"
        export_jsonl(records, p)
        results["jsonl"] = p
    if "json" in formats:
        p = output_dir / "dataset.json"
        export_json(records, p)
        results["json"] = p
    if "csv" in formats:
        p = output_dir / "dataset.csv"
        export_csv(records, p)
        results["csv"] = p
    if "txt" in formats:
        p = output_dir / "chat_transcript.txt"
        export_txt(records, p, owner_id=owner_id)
        results["txt"] = p
    if "html" in formats:
        p = output_dir / "chat_transcript.html"
        export_html(records, p, owner_id=owner_id)
        results["html"] = p

    return results


def export_templates(
    records: list[dict],
    output_dir: Path | str,
    template_names: list[str],
) -> dict[str, Path]:
    """Export records in ML framework template formats."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    results: dict[str, Path] = {}
    for name in template_names:
        p = output_dir / f"dataset_{name}.json"
        export_template(records, name, p)
        results[name] = p
    return results


def export_nutrition_label(
    records: list[dict],
    output_dir: Path | str,
    owner_id: str,
    source_files: list[dict],
    formats: list[str],
) -> dict[str, Path]:
    """Generate JSON + HTML nutrition label reports."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    results: dict[str, Path] = {}

    from .nutrition import generate_nutrition_label, generate_html_nutrition_report

    json_path = output_dir / "nutrition_label.json"
    label = generate_nutrition_label(records, owner_id, source_files, formats, output_path=json_path)
    results["nutrition_json"] = json_path

    html_path = output_dir / "nutrition_label.html"
    results["nutrition_html"] = html_path
    generate_html_nutrition_report(label, html_path)

    return results


def load_jsonl(path: Path) -> Iterator[dict]:
    """Yield records from a JSONL file."""
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)
