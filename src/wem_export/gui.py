"""Desktop GUI for DWY Tool — Local Chat Export Processor.

Tkinter-based (stdlib). Local-only: reads user-selected export archives,
processes them offline, writes outputs to a user-chosen folder.
No scraping, no automation, no network calls to Meta platforms.

Differentiating safe features:
- Consent management for third-party participants
- Message approval workflow (review before export)
- Multi-platform unified timeline (WhatsApp + Instagram + Messenger)
- Dataset Nutrition Label (transparency report)
- ML framework templates (SFTTrainer, Alpaca, OpenAI, ShareGPT)
- Arabic dialect detection & quality scoring
- Provenance signing (cryptographic proof of origin)
"""

from __future__ import annotations

import json
import logging
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from typing import List, Optional

import yaml

from . import __version__
from .config_manager import load_config, save_config, get_owner_identifier, DEFAULT_CONFIG
from .parser import parse_whatsapp_txt, parse_meta_dyi_json
from .security import sha256_file, resolve_and_contain
from .dataset import build_examples, split_by_conversation
from .exporters import export_all, export_templates, export_nutrition_label
from .consent import ConsentManager
from .provenance import sign_dataset
from .quality import score_message
from .dialect import analyze_dialect

logger = logging.getLogger("dwyt.gui")

# Bubble colors
COLOR_OWNER = "#DCF8C6"
COLOR_PARTICIPANT = "#FFFFFF"
COLOR_SYSTEM = "#EFEFEF"
COLOR_OWNER_TEXT = "#0B5E3F"
COLOR_PARTICIPANT_TEXT = "#1C1E21"
COLOR_SYSTEM_TEXT = "#656770"

ML_TEMPLATES = ["sfttrainer", "alpaca", "openai_chat", "sharegpt"]


class ExportApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"DWY Tool v{__version__} — Local Chat Export Processor")
        self.geometry("1200x850")
        self.minsize(1000, 700)

        self.config_data: dict = dict(DEFAULT_CONFIG)
        self.config_path: Optional[Path] = None
        self.input_path: Optional[Path] = None
        self.output_dir: Optional[Path] = None
        self.records: List[dict] = []
        self.all_messages: List[dict] = []
        self.consent_mgr: Optional[ConsentManager] = None
        self._stop_event = threading.Event()

        self._build_ui()
        self._load_default_config()
        self._poll_ui()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        self.frame_process = ttk.Frame(notebook, padding=12)
        self.frame_preview = ttk.Frame(notebook, padding=12)
        self.frame_consent = ttk.Frame(notebook, padding=12)
        self.frame_logs = ttk.Frame(notebook, padding=12)

        notebook.add(self.frame_process, text="Process")
        notebook.add(self.frame_preview, text="Preview & Approve")
        notebook.add(self.frame_consent, text="Consent Manager")
        notebook.add(self.frame_logs, text="Logs")

        self._build_process_tab()
        self._build_preview_tab()
        self._build_consent_tab()
        self._build_logs_tab()

        self.status_var = tk.StringVar(value="Ready")
        status = ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w")
        status.pack(side="bottom", fill="x")

    def _build_process_tab(self) -> None:
        f = self.frame_process

        # 1. Input
        row = ttk.LabelFrame(f, text="1. Select export file or folder", padding=10)
        row.pack(fill="x", pady=(0, 8))
        self.var_input = tk.StringVar()
        ttk.Entry(row, textvariable=self.var_input, width=70).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(row, text="Browse…", command=self._browse_input).pack(side="left")

        # 2. Owner identity
        row = ttk.LabelFrame(f, text="2. Identify yourself (account owner)", padding=10)
        row.pack(fill="x", pady=(0, 8))
        ttk.Label(row, text="Your phone / username:").pack(side="left", padx=(0, 6))
        self.var_owner_id = tk.StringVar()
        ttk.Entry(row, textvariable=self.var_owner_id, width=30).pack(side="left", padx=(0, 12))
        ttk.Label(row, text="Display name:").pack(side="left", padx=(0, 6))
        self.var_owner_name = tk.StringVar()
        ttk.Entry(row, textvariable=self.var_owner_name, width=25).pack(side="left")
        ttk.Label(row, text="  Marks YOUR messages (green bubbles, assistant targets).",
                  foreground="#656770").pack(side="left", padx=(12, 0))

        # 3. Output & formats
        row = ttk.LabelFrame(f, text="3. Output folder & formats", padding=10)
        row.pack(fill="x", pady=(0, 8))
        self.var_output = tk.StringVar()
        ttk.Entry(row, textvariable=self.var_output, width=55).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(row, text="Browse…", command=self._browse_output).pack(side="left")

        fmt_frame = ttk.Frame(row)
        fmt_frame.pack(side="left", padx=(16, 0))
        self.var_fmt = {}
        for fmt in ["jsonl", "json", "csv", "txt", "html"]:
            var = tk.BooleanVar(value=(fmt in ["jsonl", "json", "csv", "txt", "html"]))
            self.var_fmt[fmt] = var
            ttk.Checkbutton(fmt_frame, text=fmt.upper(), variable=var).pack(anchor="w")

        # ML templates
        row = ttk.LabelFrame(f, text="4. ML Framework Templates (optional)", padding=10)
        row.pack(fill="x", pady=(0, 8))
        self.var_templates = {}
        for t in ML_TEMPLATES:
            var = tk.BooleanVar(value=False)
            self.var_templates[t] = var
            ttk.Checkbutton(row, text=t, variable=var).pack(side="left", padx=(0, 12))

        # 5. Privacy & safety
        row = ttk.LabelFrame(f, text="5. Privacy, Safety & Quality", padding=10)
        row.pack(fill="x", pady=(0, 8))

        self.var_redact = tk.BooleanVar(value=True)
        self.var_strict = tk.BooleanVar(value=False)
        self.var_nutrition = tk.BooleanVar(value=True)
        self.var_provenance = tk.BooleanVar(value=True)
        self.var_require_consent = tk.BooleanVar(value=False)
        self.var_arabic_dialect = tk.BooleanVar(value=True)

        ttk.Checkbutton(row, text="Redact phone numbers & emails", variable=self.var_redact).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(row, text="Strict PII (fail if unredacted found)", variable=self.var_strict).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(row, text="Generate Nutrition Label", variable=self.var_nutrition).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(row, text="Provenance signing", variable=self.var_provenance).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(row, text="Require participant consent", variable=self.var_require_consent).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(row, text="Arabic dialect detection", variable=self.var_arabic_dialect).pack(side="left")

        # Quality threshold
        q_frame = ttk.Frame(f)
        q_frame.pack(fill="x", pady=(0, 8))
        ttk.Label(q_frame, text="Minimum quality score (0.0–1.0):").pack(side="left")
        self.var_quality = tk.StringVar(value="0.0")
        ttk.Entry(q_frame, textvariable=self.var_quality, width=6).pack(side="left", padx=(6, 0))
        ttk.Label(q_frame, text="  Filter out low-quality messages before export.",
                  foreground="#656770").pack(side="left", padx=(10, 0))

        # Process button
        btn_frame = ttk.Frame(f)
        btn_frame.pack(fill="x", pady=(12, 0))
        self.btn_process = ttk.Button(btn_frame, text="Process exports → Create dataset", command=self._start_process)
        self.btn_process.pack(side="left")
        self.btn_cancel = ttk.Button(btn_frame, text="Cancel", command=self._cancel, state="disabled")
        self.btn_cancel.pack(side="left", padx=(8, 0))

        self.progress = ttk.Progressbar(f, mode="indeterminate")
        self.progress.pack(fill="x", pady=(8, 0))

        # Config
        cfg_frame = ttk.Frame(f)
        cfg_frame.pack(fill="x", pady=(10, 0))
        ttk.Button(cfg_frame, text="Save config", command=self._save_config).pack(side="left", padx=(0, 6))
        ttk.Button(cfg_frame, text="Load config", command=self._load_config_dialog).pack(side="left", padx=(0, 6))
        ttk.Label(cfg_frame, text="  config.yaml is gitignored — never commit it.",
                  foreground="#656770").pack(side="left")

    def _build_preview_tab(self) -> None:
        f = self.frame_preview

        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text="Review every parsed message. Approve/reject before export.",
                  font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Button(top, text="Refresh preview", command=self._refresh_preview).pack(side="right")

        # Filter bar
        filt = ttk.Frame(f)
        filt.pack(fill="x", pady=(0, 6))
        ttk.Label(filt, text="Filter:").pack(side="left")
        self.var_preview_filter = tk.StringVar(value="all")
        for val, label in [("all", "All"), ("approved", "Approved"), ("rejected", "Rejected"), ("low_quality", "Low Quality")]:
            ttk.Radiobutton(filt, text=label, value=val, variable=self.var_preview_filter,
                            command=self._refresh_preview).pack(side="left", padx=(0, 10))

        container = ttk.Frame(f)
        container.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(container, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.scrollable = ttk.Frame(self.canvas)
        self.scrollable.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.scrollable, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        self.preview_widgets: list = []
        self.approvals: dict[str, bool] = {}

    def _build_consent_tab(self) -> None:
        f = self.frame_consent

        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 10))
        ttk.Label(top, text="Manage third-party participant consent for training use.",
                  font=("Segoe UI", 10, "bold")).pack(side="left")

        # Consent file
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(0, 8))
        ttk.Label(row, text="Consent file:").pack(side="left", padx=(0, 6))
        self.var_consent_file = tk.StringVar(value="./consent.json")
        ttk.Entry(row, textvariable=self.var_consent_file, width=40).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Browse…", command=self._browse_consent_file).pack(side="left")

        # Add participant
        row = ttk.LabelFrame(f, text="Add / Update Participant", padding=10)
        row.pack(fill="x", pady=(0, 8))
        self.var_consent_id = tk.StringVar()
        self.var_consent_name = tk.StringVar()
        self.var_consent_method = tk.StringVar(value="verbal")
        self.var_consent_notes = tk.StringVar()
        ttk.Entry(row, textvariable=self.var_consent_id, width=25).pack(side="left", padx=(0, 6))
        ttk.Entry(row, textvariable=self.var_consent_name, width=25).pack(side="left", padx=(0, 6))
        ttk.Combobox(row, textvariable=self.var_consent_method, values=["verbal", "written", "documented"], width=12).pack(side="left", padx=(0, 6))
        ttk.Entry(row, textvariable=self.var_consent_notes, width=20).pack(side="left", padx=(0, 6))
        ttk.Button(row, text="Mark Consented", command=lambda: self._set_consent(True)).pack(side="left", padx=(0, 4))
        ttk.Button(row, text="Mark Not Consented", command=lambda: self._set_consent(False)).pack(side="left")

        # Participant list
        self.consent_listbox = tk.Listbox(f, height=12, font=("Consolas", 10))
        self.consent_listbox.pack(fill="both", expand=True, pady=(0, 6))
        ttk.Button(f, text="Refresh list", command=self._refresh_consent_list).pack(anchor="e")

    def _build_logs_tab(self) -> None:
        f = self.frame_logs
        self.log_text = tk.Text(f, height=20, wrap="word", state="disabled", font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True)
        ttk.Button(f, text="Clear logs", command=self._clear_logs).pack(anchor="e", pady=(6, 0))

    # ------------------------------------------------------------------ Helpers
    def _log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.configure(state="disabled")
        self.log_text.see("end")

    def _clear_logs(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _browse_input(self) -> None:
        path = filedialog.askopenfilename(
            title="Select export file",
            filetypes=[("All exports", "*.txt *.json *.zip *.html"),
                       ("WhatsApp chat", "*.txt"),
                       ("Meta DYI JSON", "*.json"),
                       ("Zip archive", "*.zip"),
                       ("HTML", "*.html"),
                       ("All files", "*.*")],
        )
        if path:
            self.var_input.set(path)
            self.input_path = Path(path)
            self._log(f"Input selected: {path}")

    def _browse_output(self) -> None:
        path = filedialog.askdirectory(title="Select output folder")
        if path:
            self.var_output.set(path)
            self.output_dir = Path(path)
            self._log(f"Output directory: {path}")

    def _browse_consent_file(self) -> None:
        path = filedialog.asksaveasfilename(title="Select consent file",
                                            defaultextension=".json",
                                            filetypes=[("JSON", "*.json"), ("All files", "*.*")])
        if path:
            self.var_consent_file.set(path)

    def _set_consent(self, consented: bool) -> None:
        pid = self.var_consent_id.get().strip()
        name = self.var_consent_name.get().strip() or pid
        method = self.var_consent_method.get()
        notes = self.var_consent_notes.get()
        if not pid:
            messagebox.showwarning("Missing ID", "Enter a participant ID/name.")
            return
        if self.consent_mgr is None:
            self.consent_mgr = ConsentManager(Path(self.var_consent_file.get()))
        self.consent_mgr.set_consent(pid, name, consented, method=method, notes=notes)
        self._log(f"Consent set: {name} -> {'consented' if consented else 'not consented'}")
        self._refresh_consent_list()

    def _refresh_consent_list(self) -> None:
        self.consent_listbox.delete(0, tk.END)
        if self.consent_mgr is None:
            self.consent_mgr = ConsentManager(Path(self.var_consent_file.get()))
        for p in self.consent_mgr.all_participants():
            status = "✓" if p.consented else "✗"
            self.consent_listbox.insert(tk.END, f"[{status}] {p.participant_name} ({p.participant_id})")

    def _load_default_config(self) -> None:
        for cand in [Path("config.yaml"), Path("config.example.yaml")]:
            if cand.exists():
                try:
                    self.config_data = load_config(cand)
                    self.config_path = cand
                    self._apply_config_to_ui()
                    self._log(f"Loaded config: {cand}")
                    return
                except Exception as exc:
                    self._log(f"Could not load config {cand}: {exc}")
        self._apply_config_to_ui()

    def _apply_config_to_ui(self) -> None:
        c = self.config_data
        self.var_owner_id.set(c.get("owner_id", ""))
        self.var_owner_name.set(c.get("owner_name", ""))
        self.var_input.set(c.get("input_dir", ""))
        self.var_output.set(c.get("output_dir", ""))
        self.var_redact.set(c.get("redact_pii", True))
        self.var_strict.set(c.get("strict_pii", False))
        self.var_nutrition.set(c.get("generate_nutrition_label", True))
        self.var_provenance.set(c.get("sign_provenance", True))
        self.var_require_consent.set(c.get("require_consent", False))
        self.var_arabic_dialect.set(c.get("arabic_dialect", True))
        self.var_quality.set(str(c.get("min_quality_score", 0.0)))
        self.var_consent_file.set(c.get("consent_file", "./consent.json"))
        tmpls = c.get("ml_templates", [])
        for t in ML_TEMPLATES:
            self.var_templates[t].set(t in tmpls)
        for fmt in ["jsonl", "json", "csv", "txt", "html"]:
            self.var_fmt[fmt].set(fmt in (c.get("export_formats") or ["jsonl", "json", "csv", "txt", "html"]))
        if c.get("input_dir"):
            self.input_path = Path(c["input_dir"])
        if c.get("output_dir"):
            self.output_dir = Path(c["output_dir"])

    def _save_config(self) -> None:
        path = filedialog.asksaveasfilename(title="Save config", defaultextension=".yaml",
                                            filetypes=[("YAML config", "*.yaml"), ("All files", "*.*")],
                                            initialfile="config.yaml")
        if not path:
            return
        config = dict(self.config_data)
        config["owner_id"] = self.var_owner_id.get().strip()
        config["owner_name"] = self.var_owner_name.get().strip()
        config["input_dir"] = self.var_input.get().strip()
        config["output_dir"] = self.var_output.get().strip()
        config["redact_pii"] = self.var_redact.get()
        config["strict_pii"] = self.var_strict.get()
        config["generate_nutrition_label"] = self.var_nutrition.get()
        config["sign_provenance"] = self.var_provenance.get()
        config["require_consent"] = self.var_require_consent.get()
        config["arabic_dialect"] = self.var_arabic_dialect.get()
        config["min_quality_score"] = float(self.var_quality.get() or 0.0)
        config["consent_file"] = self.var_consent_file.get().strip()
        config["ml_templates"] = [t for t, v in self.var_templates.items() if v.get()]
        fmts = [f for f, v in self.var_fmt.items() if v.get()]
        config["export_formats"] = fmts
        save_config(path, config)
        self.config_path = Path(path)
        self.config_data = config
        self._log(f"Config saved to {path} (never commit config.yaml to GitHub).")

    def _load_config_dialog(self) -> None:
        path = filedialog.askopenfilename(title="Load config", filetypes=[("YAML config", "*.yaml"), ("All files", "*.*")])
        if not path:
            return
        try:
            self.config_data = load_config(path)
            self.config_path = Path(path)
            self._apply_config_to_ui()
            self._log(f"Config loaded: {path}")
        except Exception as exc:
            messagebox.showerror("Config error", f"Failed to load config:\n{exc}")

    # ------------------------------------------------------------------ Process
    def _start_process(self) -> None:
        if self.input_path is None or not self.input_path.exists():
            messagebox.showwarning("Missing input", "Select an export file or folder first.")
            return
        if self.output_dir is None:
            messagebox.showwarning("Missing output", "Select an output folder.")
            return

        owner_id = get_owner_identifier({
            "owner_id": self.var_owner_id.get().strip(),
            "owner_name": self.var_owner_name.get().strip(),
        })
        if not owner_id:
            if not messagebox.askyesno("No owner ID",
                                       "No owner identifier set. Your messages won't be highlighted. Continue?"):
                return

        try:
            min_quality = float(self.var_quality.get() or 0.0)
        except ValueError:
            min_quality = 0.0

        self._stop_event.clear()
        self.btn_process.configure(state="disabled")
        self.btn_cancel.configure(state="normal")
        self.progress.start(10)
        self.status_var.set("Processing…")

        thread = threading.Thread(
            target=self._process_worker,
            args=(owner_id, min_quality),
            daemon=True,
        )
        thread.start()

    def _cancel(self) -> None:
        self._stop_event.set()
        self.status_var.set("Cancelling…")

    def _process_worker(self, owner_id: str, min_quality: float) -> None:
        try:
            input_path = self.input_path
            output_dir = self.output_dir
            output_dir.mkdir(parents=True, exist_ok=True)

            files: list[Path] = []
            if input_path.is_file():
                files = [input_path]
            else:
                for ext in ("*.txt", "*.json", "*.zip", "*.html"):
                    files.extend(input_path.rglob(ext))
            files = sorted(set(files))

            # Consent manager
            consent_file = Path(self.var_consent_file.get().strip())
            consent_mgr = ConsentManager(consent_file)
            self.consent_mgr = consent_mgr

            all_messages = []
            all_examples = []
            processed = []

            for idx, path in enumerate(files):
                if self._stop_event.is_set():
                    self.after(0, lambda: self._log("Cancelled by user."))
                    return

                try:
                    before_hash = sha256_file(path)
                except Exception as exc:
                    self.after(0, lambda p=path, e=exc: self._log(f"Skip {p.name}: cannot read ({e})"))
                    continue

                self.after(0, lambda p=path, i=idx, n=len(files): self._log(f"Processing {p.name} ({i+1}/{n})"))

                try:
                    suffix = path.suffix.lower()
                    if suffix == ".txt":
                        messages = list(parse_whatsapp_txt(path, owner_id))
                        platform = "whatsapp"
                    elif suffix == ".json":
                        messages = list(parse_meta_dyi_json(path, owner_id))
                        platform = "meta_dyi"
                    elif suffix == ".zip":
                        self.after(0, lambda p=path: self._log(f"  Zip: extract manually first. Skipping {p.name}."))
                        continue
                    else:
                        self.after(0, lambda p=path: self._log(f"  Unsupported type {suffix}. Skipping {p.name}."))
                        continue
                except Exception as exc:
                    self.after(0, lambda p=path, e=exc: self._log(f"  Failed to parse {p.name}: {e}"))
                    continue

                from datetime import datetime as _dt
                messages.sort(key=lambda m: (m.timestamp is None, m.timestamp or _dt.min))

                examples = build_examples(
                    messages,
                    owner_id=owner_id,
                    conversation_id=path.stem,
                    source_file=str(path),
                    source_platform=platform,
                    redact_pii=self.var_redact.get(),
                    min_context=self.config_data.get("min_context_messages", 1),
                    max_chars=self.config_data.get("max_message_chars", 4000),
                    consent_manager=consent_mgr,
                )
                all_messages.extend(examples)
                all_examples.extend(examples)
                processed.append({"file": str(path), "sha256_before": before_hash, "records": len(examples)})
                self.after(0, lambda p=path, n=len(examples): self._log(f"  -> {n} examples from {p.name}"))

            if self._stop_event.is_set():
                return

            # Quality filter
            if min_quality > 0.0:
                before_count = len(all_examples)
                all_examples = [e for e in all_examples if e.get("quality_score", 1.0) >= min_quality]
                self.after(0, lambda b=before_count, a=len(all_examples), q=min_quality:
                           self._log(f"Quality filter: {b} -> {a} records (min_score={q})"))

            # Consent filter
            if self.var_require_consent.get():
                before_count = len(all_examples)
                filtered = []
                for e in all_examples:
                    ok = True
                    for c in e.get("context", []):
                        if not c.get("sender_is_owner") and not consent_mgr.has_consented(c.get("sender", "")):
                            ok = False
                            break
                    if ok:
                        filtered.append(e)
                all_examples = filtered
                self.after(0, lambda b=before_count, a=len(all_examples):
                           self._log(f"Consent filter: {b} -> {a} records"))

            # Split by conversation
            train, val, test = split_by_conversation(
                all_examples,
                train_ratio=self.config_data.get("train_ratio", 0.8),
                val_ratio=self.config_data.get("val_ratio", 0.1),
                test_ratio=self.config_data.get("test_ratio", 0.1),
            )

            all_with_split = train + val + test
            for e in all_with_split:
                if e in train:
                    e["split"] = "train"
                elif e in val:
                    e["split"] = "validation"
                else:
                    e["split"] = "test"

            # Formats
            formats = [f for f, v in self.var_fmt.items() if v.get()]
            template_names = [t for t, v in self.var_templates.items() if v.get()]

            # Export all formats
            if formats:
                export_all(all_with_split, output_dir, formats, owner_id=owner_id)

            # ML templates
            if template_names:
                export_templates(all_with_split, output_dir, template_names)

            # Nutrition label
            if self.var_nutrition.get():
                export_nutrition_label(
                    all_with_split, output_dir, owner_id, processed, formats
                )

            # Provenance signing
            if self.var_provenance.get():
                salt = self.config_data.get("provenance_salt", "")
                src_hashes = {p["file"]: p["sha256_before"] for p in processed}
                sign_dataset(all_with_split, src_hashes, output_dir / "dataset_signed.jsonl", salt)

            # Manifest
            from .security import atomic_write
            manifest = {
                "owner_id": owner_id,
                "processed_files": processed,
                "counts": {"train": len(train), "validation": len(val), "test": len(test), "total": len(all_with_split)},
                "formats": formats,
                "templates": template_names,
                "nutrition_label": self.var_nutrition.get(),
                "provenance_signed": self.var_provenance.get(),
                "redact_pii": self.var_redact.get(),
                "min_quality_score": min_quality,
                "require_consent": self.var_require_consent.get(),
            }
            atomic_write(output_dir / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))

            self.records = all_with_split
            self.after(0, self._refresh_preview)
            self.after(0, lambda: self._log(
                f"Done. train={len(train)} validation={len(val)} test={len(test)} total={len(all_with_split)}"))
            self.after(0, lambda: self.status_var.set(f"Done — {len(all_with_split)} records exported to {output_dir}"))
            self.after(0, lambda: messagebox.showinfo(
                "Complete", f"Dataset created.\nTotal records: {len(all_with_split)}\nOutput: {output_dir}"))

        except Exception as exc:
            logger.exception("Processing failed")
            self.after(0, lambda e=exc: messagebox.showerror("Error", f"Processing failed:\n{e}"))
            self.after(0, lambda: self.status_var.set("Error"))
        finally:
            self.after(0, lambda: self.progress.stop())
            self.after(0, lambda: self.btn_process.configure(state="normal"))
            self.after(0, lambda: self.btn_cancel.configure(state="disabled"))

    # ------------------------------------------------------------------ Preview
    def _refresh_preview(self) -> None:
        for w in self.preview_widgets:
            w.destroy()
        self.preview_widgets.clear()

        if not self.records:
            lbl = ttk.Label(self.scrollable, text="No messages parsed yet. Process an export first.")
            lbl.pack(pady=40)
            self.preview_widgets.append(lbl)
            return

        filter_val = self.var_preview_filter.get()
        owner_id = self.var_owner_id.get().strip() or self.var_owner_name.get().strip()

        for r in self.records:
            rid = r.get("record_id", "")
            is_approved = self.approvals.get(rid, True)

            # Apply filter
            if filter_val == "approved" and not is_approved:
                continue
            if filter_val == "rejected" and is_approved:
                continue
            if filter_val == "low_quality" and r.get("quality_level") != "low":
                continue

            is_owner = bool(r.get("sender_is_owner"))
            sender = r.get("sender", "Participant")
            content = r.get("content", "")
            ts = r.get("timestamp") or ""
            ql = r.get("quality_level", "medium")
            qs = r.get("quality_score", 0)

            if r.get("is_system_notification"):
                bg, fg = COLOR_SYSTEM, COLOR_SYSTEM_TEXT
                anchor = "center"
                display_sender = "System"
                content = f"[System] {content}"
            elif is_owner:
                bg, fg = COLOR_OWNER, COLOR_OWNER_TEXT
                anchor = "e"
                display_sender = "You"
            else:
                bg, fg = COLOR_PARTICIPANT, COLOR_PARTICIPANT_TEXT
                anchor = "w"
                display_sender = sender

            if r.get("is_media_placeholder"):
                content = f"[Media: {r.get('message_type', 'media')}]"

            # Quality indicator
            q_color = {"high": "#1e7e34", "medium": "#c5a11e", "low": "#c53030"}.get(ql, "#656770")

            wrap = ttk.Frame(self.scrollable)
            wrap.pack(fill="x", pady=2, padx=4)

            align_frame = ttk.Frame(wrap)
            align_frame.pack(fill="x")
            align_frame.pack(anchor=anchor if anchor != "center" else "center")

            # Approval checkbox
            var = tk.BooleanVar(value=is_approved)

            def make_cb(var_, rid_):
                return lambda: self.approvals.__setitem__(rid_, var_.get())

            cb = tk.Checkbutton(align_frame, variable=var, command=make_cb(var, rid))
            cb.pack(side="left")

            bubble = tk.Label(
                align_frame,
                text=f"{display_sender} [{ql}]\n{content}\n{ts}",
                bg=bg,
                fg=fg,
                justify="right" if anchor == "e" else "left",
                anchor="e" if anchor == "e" else "w",
                padx=10, pady=8,
                relief="flat", borderwidth=1,
                font=("Segoe UI", 10),
                wraplength=650,
            )
            bubble.pack(side="left")
            # Quality score label
            ql_label = tk.Label(align_frame, text=f"Q:{qs:.2f}", fg=q_color,
                                font=("Segoe UI", 9, "bold"))
            ql_label.pack(side="left", padx=(6, 0))

            self.preview_widgets.extend([wrap, align_frame, cb, bubble, ql_label])

        self.canvas.update_idletasks()
        self.canvas.yview_moveto(1.0)

    # ------------------------------------------------------------------ Misc
    def _poll_ui(self) -> None:
        self.after(500, self._poll_ui)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = ExportApp()
    app.mainloop()


if __name__ == "__main__":
    main()
