"""Command-line interface for the export processor.

Read-only, local archive processing. No network or platform automation.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml

from . import __version__
from .parser import parse_whatsapp_txt, parse_meta_dyi_json
from .security import sha256_file, atomic_write
from .dataset import build_examples, split_by_conversation, write_jsonl
from .exporters import export_all, export_templates, export_nutrition_label
from .consent import ConsentManager
from .provenance import sign_dataset

logger = logging.getLogger("wem_export")


def _setup_logging(log_level: str = "INFO", log_file: Optional[str] = None) -> None:
    handlers = [logging.StreamHandler(sys.stdout)]
    if log_file:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=handlers,
        force=True,
    )


def _load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _iter_export_files(input_dir: Path):
    for p in sorted(input_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() in (".txt", ".json", ".zip", ".html"):
            yield p


def cmd_process(args: argparse.Namespace) -> int:
    config = _load_config(args.config)
    owner_id = args.owner_id or config.get("owner_id", "")
    if not owner_id:
        logger.error("--owner-id is required (set in config.yaml or pass --owner-id)")
        return 2

    input_dir = Path(config.get("input_dir", "./exports")).resolve()
    output_dir = Path(config.get("output_dir", "./dataset")).resolve()
    redact_pii = config.get("redact_pii", True)
    min_context = config.get("min_context_messages", 1)
    max_chars = config.get("max_message_chars", 4000)
    train_ratio = config.get("train_ratio", 0.8)
    val_ratio = config.get("val_ratio", 0.1)
    test_ratio = config.get("test_ratio", 0.1)
    consent_file = config.get("consent_file", "./consent.json")
    export_templates_list = config.get("ml_templates", [])
    generate_nutrition = config.get("generate_nutrition_label", True)
    sign_provenance = config.get("sign_provenance", True)
    provenance_salt = config.get("provenance_salt", "")
    min_quality_score = config.get("min_quality_score", 0.0)
    require_consent = config.get("require_consent", False)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Load consent manager
    consent_mgr = ConsentManager(Path(consent_file))

    all_examples = []
    processed_files = []
    source_file_hashes: dict[str, str] = {}

    for path in _iter_export_files(input_dir):
        logger.info("Processing %s", path)
        before_hash = sha256_file(path)

        try:
            if path.suffix.lower() == ".txt":
                messages = list(parse_whatsapp_txt(path, owner_id))
                platform = "whatsapp"
            elif path.suffix.lower() == ".json":
                messages = list(parse_meta_dyi_json(path, owner_id))
                platform = "meta_dyi"
            else:
                logger.warning("Skipping unsupported file type: %s", path)
                continue

            # Sort by timestamp where available, stable for missing timestamps
            messages.sort(key=lambda m: (m.timestamp is None, m.timestamp or datetime.min))

            examples = build_examples(
                messages,
                owner_id=owner_id,
                conversation_id=path.stem,
                source_file=str(path),
                source_platform=platform,
                redact_pii=redact_pii,
                min_context=min_context,
                max_chars=max_chars,
                consent_manager=consent_mgr,
            )
            all_examples.extend(examples)
            processed_files.append({"file": str(path), "sha256_before": before_hash, "records": len(examples)})
            source_file_hashes[str(path)] = before_hash
            logger.info("  -> %d examples from %s", len(examples), path.name)

        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to process %s: %s", path, exc)
            continue

    # Apply quality filter
    if min_quality_score > 0.0:
        before_count = len(all_examples)
        all_examples = [e for e in all_examples if e.get("quality_score", 1.0) >= min_quality_score]
        logger.info("Quality filter: %d -> %d records (min_score=%.2f)", before_count, len(all_examples), min_quality_score)

    # Apply consent filter: skip owner targets whose context contains non-consented participants
    if require_consent:
        before_count = len(all_examples)
        filtered = []
        for e in all_examples:
            ctx = e.get("context", [])
            ok = True
            for c in ctx:
                if not c.get("sender_is_owner") and not consent_mgr.has_consented(c.get("sender", "")):
                    ok = False
                    break
            if ok:
                filtered.append(e)
        all_examples = filtered
        logger.info("Consent filter: %d -> %d records", before_count, len(all_examples))

    # Split by conversation (no cross-split leakage)
    train, val, test = split_by_conversation(
        all_examples, train_ratio=train_ratio, val_ratio=val_ratio, test_ratio=test_ratio
    )

    # Write split-specific JSONL files (ML-ready: train / validation / test)
    write_jsonl(train, output_dir / "train.jsonl")
    write_jsonl(val, output_dir / "validation.jsonl")
    write_jsonl(test, output_dir / "test.jsonl")

    # Also export the complete dataset in all configured formats
    all_with_split = train + val + test
    formats = []
    export_formats = config.get("export_formats") or ["jsonl"]
    if "jsonl" in export_formats:
        formats.append("jsonl")
    if "json" in export_formats:
        formats.append("json")
    if "csv" in export_formats:
        formats.append("csv")
    if "txt" in export_formats:
        formats.append("txt")
    if "html" in export_formats:
        formats.append("html")

    if formats:
        export_all(all_with_split, output_dir, formats, owner_id=owner_id)

    # ML framework templates
    if export_templates_list:
        template_results = export_templates(all_with_split, output_dir, export_templates_list)
        logger.info("ML templates exported: %s", list(template_results.keys()))

    # Nutrition label
    if generate_nutrition:
        nutrition_results = export_nutrition_label(
            all_with_split, output_dir, owner_id, processed_files, formats
        )
        logger.info("Nutrition label exported: %s", list(nutrition_results.keys()))

    # Provenance signing
    if sign_provenance:
        provenance_path = output_dir / "dataset_signed.jsonl"
        sign_dataset(all_with_split, source_file_hashes, provenance_path, provenance_salt)
        logger.info("Provenance-signed dataset exported: %s", provenance_path)

    # Write a processing manifest (no message content, only metadata)
    manifest = {
        "owner_id": owner_id,
        "processed_files": processed_files,
        "counts": {"train": len(train), "validation": len(val), "test": len(test), "total": len(all_with_split)},
        "formats": formats,
        "templates": export_templates_list,
        "nutrition_label": generate_nutrition,
        "provenance_signed": sign_provenance,
        "redact_pii": redact_pii,
        "min_quality_score": min_quality_score,
        "require_consent": require_consent,
    }
    atomic_write(output_dir / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))

    logger.info(
        "Done. train=%d validation=%d test=%d total=%d output=%s",
        len(train), len(val), len(test), len(all_with_split), output_dir,
    )
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    from .schema import ConversationRecord

    path = Path(args.input)
    errors = 0
    count = 0
    for i, line in enumerate(path.open("r", encoding="utf-8"), 1):
        if not line.strip():
            continue
        count += 1
        try:
            obj = json.loads(line)
            ConversationRecord(**obj)
        except Exception as exc:  # noqa: BLE001
            errors += 1
            logger.error("Line %d invalid: %s", i, exc)
    logger.info("Validated %d records, %d errors", count, errors)
    return 1 if errors else 0


def cmd_redact(args: argparse.Namespace) -> int:
    from .redaction import detect_pii, redact_text

    input_dir = Path(args.input)
    dry_run = args.dry_run
    for path in sorted(input_dir.rglob("*")):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        findings = detect_pii(text)
        if findings:
            logger.info("%s: %d PII finding(s)", path, len(findings))
            if not dry_run:
                path.write_text(redact_text(text), encoding="utf-8")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="dwy_tool",
        description="DWY Tool — Local processor for official WhatsApp / Instagram / Messenger data exports.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    p_process = sub.add_parser("process", help="Process exports into train/val/test JSONL")
    p_process.add_argument("--config", required=True, help="Path to config.yaml")
    p_process.add_argument("--owner-id", help="Account owner identifier (overrides config)")
    p_process.set_defaults(func=cmd_process)

    p_consent = sub.add_parser("consent", help="Manage participant consent for training use")
    p_consent.add_argument("--consent-file", default="./consent.json", help="Path to consent JSON file")
    p_consent.add_argument("--participant", required=True, help="Participant ID or name")
    p_consent.add_argument("--consent", action="store_true", help="Mark as consented")
    p_consent.add_argument("--no-consent", action="store_true", help="Mark as not consented")
    p_consent.add_argument("--method", choices=["verbal", "written", "documented"], help="Consent method")
    p_consent.add_argument("--notes", default="", help="Notes")
    p_consent.set_defaults(func=cmd_consent)

    p_validate = sub.add_parser("validate", help="Validate a JSONL dataset against schema")
    p_validate.add_argument("--input", required=True, help="Path to JSONL file")
    p_validate.set_defaults(func=cmd_validate)

    p_redact = sub.add_parser("redact", help="Dry-run or perform PII redaction on text exports")
    p_redact.add_argument("--input", required=True, help="Directory of text exports")
    p_redact.add_argument("--dry-run", action="store_true", default=True, help="Only report, do not modify")
    p_redact.set_defaults(func=cmd_redact)

    return p


def cmd_consent(args: argparse.Namespace) -> int:
    from .consent import ConsentManager

    mgr = ConsentManager(Path(args.consent_file))
    # Use participant argument as both ID and name lookup
    pid = args.participant
    name = args.participant

    if args.consent and args.no_consent:
        logger.error("Specify either --consent or --no-consent, not both")
        return 2

    if args.consent:
        mgr.set_consent(pid, name, True, method=args.method, notes=args.notes)
        logger.info("Participant %s marked as consented", name)
    elif args.no_consent:
        mgr.set_consent(pid, name, False, method=args.method, notes=args.notes)
        logger.info("Participant %s marked as not consented", name)
    else:
        # Show current status
        status = mgr.consent_status(pid)
        logger.info("Participant %s consent status: %s", name, status)
        for p in mgr.all_participants():
            logger.info("  %s (%s): %s", p.participant_name, p.participant_id, p.consent_status(p.participant_id))

    return 0


def main(argv: Optional[list] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _setup_logging(getattr(args, "log_level", "INFO"))
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
