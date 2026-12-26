"""ML Framework Export Templates.

Differentiator: One-click export to popular ML training formats instead of
forcing users to manually convert JSONL.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def to_sfttrainer_format(records: list[dict]) -> list[dict[str, Any]]:
    """Convert to Hugging Face TRL SFTTrainer format."""
    out = []
    for r in records:
        if r.get("role") != "assistant":
            continue
        messages = []
        # Add context as user messages
        for ctx in r.get("context", []):
            role = "assistant" if ctx.get("sender_is_owner") else "user"
            messages.append({"role": role, "content": ctx.get("content", "")})
        # Add the assistant target
        messages.append({"role": "assistant", "content": r.get("content", "")})
        out.append({"messages": messages})
    return out


def to_alpaca_format(records: list[dict]) -> list[dict[str, Any]]:
    """Convert to Alpaca / instruction-tuning format."""
    out = []
    for r in records:
        if r.get("role") != "assistant":
            continue
        context = "\n".join(
            f"{'You' if c.get('sender_is_owner') else c.get('sender', 'Participant')}: {c.get('content', '')}"
            for c in r.get("context", [])
        )
        out.append({
            "instruction": "Respond to the conversation above as the account owner.",
            "input": context,
            "output": r.get("content", ""),
        })
    return out


def to_openai_chat_format(records: list[dict]) -> list[dict[str, Any]]:
    """Convert to OpenAI chat-completion JSONL format."""
    out = []
    for r in records:
        if r.get("role") != "assistant":
            continue
        messages = []
        for ctx in r.get("context", []):
            role = "assistant" if ctx.get("sender_is_owner") else "user"
            messages.append({"role": role, "content": ctx.get("content", "")})
        messages.append({"role": "assistant", "content": r.get("content", "")})
        out.append({"messages": messages})
    return out


def to_sharegpt_format(records: list[dict]) -> list[dict[str, Any]]:
    """Convert to ShareGPT format (conversations array)."""
    out = []
    for r in records:
        if r.get("role") != "assistant":
            continue
        conv = []
        for ctx in r.get("context", []):
            role = "assistant" if ctx.get("sender_is_owner") else "user"
            conv.append({"from": role, "value": ctx.get("content", "")})
        conv.append({"from": "assistant", "value": r.get("content", "")})
        out.append({"conversations": conv})
    return out


TEMPLATE_FUNCTIONS = {
    "sfttrainer": to_sfttrainer_format,
    "alpaca": to_alpaca_format,
    "openai_chat": to_openai_chat_format,
    "sharegpt": to_sharegpt_format,
}


def export_template(records: list[dict], template_name: str, output_path: Path) -> None:
    """Export records using a named ML template."""
    if template_name not in TEMPLATE_FUNCTIONS:
        raise ValueError(f"Unknown template: {template_name}. Available: {list(TEMPLATE_FUNCTIONS)}")
    data = TEMPLATE_FUNCTIONS[template_name](records)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    import json
    output_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
