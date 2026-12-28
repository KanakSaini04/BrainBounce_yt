from __future__ import annotations

import os
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app.core.config import (
    DOCS_DIR,
    FINAL_OUTPUT_DIR,
    KOKORO_VOICES,
    LIBRARY_DIR,
    LOGS_DIR,
    MAX_FINAL_VIDEOS,
    MUSIC_DIR,
    RESOLUTIONS,
    ROOT_DIR,
    SCRIPTS_DIR,
    US_UK_VOICES,
    VIDEO_PRESETS,
    VOICE_ENGINE_OPTIONS,
    WAREHOUSE_CATEGORIES,
    WAREHOUSE_DIR,
    get_active_preset,
    get_system_health,
    load_config,
    save_config,
)
from app.core.logger import load_run_history
from app.core.pipeline import run_pipeline
from app.core.storage import (
    enforce_fifo_to_warehouse,
    list_final_videos,
    list_warehouse_videos,
)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class AiVideoApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.cfg = load_config()
        self.title("AiVideo Studio — Organization Production Console")
        self.geometry("1120x750")
        self.minsize(940, 620)

        self._worker: threading.Thread | None = None
        self._cancel_flag = False
        self._last_output: Path | None = None

        self._build_ui()
        self._refresh_monitor()
        self._refresh_storage()

    def _build_ui(self) -> None:
        header = ctk.CTkFrame(self, height=58, corner_radius=0, fg_color="#0B101C")
        header.pack(fill="x")
        ctk.CTkLabel(
            header,
            text="AiVideo Studio",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#F1F5F9",
        ).pack(side="left", padx=20, pady=12)
        ctk.CTkLabel(
            header,
            text="1_Voice_Engine  •  2_Image_Engine  •  3_Video_Engine  •  FIFO (3 Max) → Warehouse",
            font=ctk.CTkFont(size=12),
            text_color="#94A3B8",
        ).pack(side="left", padx=6)

        self.tabs = ctk.CTkTabview(self, corner_radius=10)
        self.tabs.pack(fill="both", expand=True, padx=16, pady=(8, 16))

        self.tab_mon = self.tabs.add("Monitor")
        self.tab_gen = self.tabs.add("Generate")
        self.tab_store = self.tabs.add("FinalOutput & Warehouse")
        self.tab_docs = self.tabs.add("Rules & Docs")
        self.tab_cfg = self.tabs.add("Settings")

        self._build_monitor_tab()
        self._build_generate_tab()
        self._build_storage_tab()
        self._build_docs_tab()
        self._build_settings_tab()

    # ---------------- MONITOR TAB ----------------
    def _build_monitor_tab(self) -> None:
        t = self.tab_mon
        top = ctk.CTkFrame(t, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(10, 6))
        ctk.CTkLabel(top, text="System Health", font=ctk.CTkFont(size=15, weight="bold")).pack(side="left")
        ctk.CTkButton(top, text="Refresh", width=100, command=self._refresh_monitor).pack(side="right")
        ctk.CTkButton(top, text="Open Logs", width=105, fg_color="#1E293B", command=lambda: os.startfile(LOGS_DIR)).pack(side="right", padx=6)
        ctk.CTkButton(top, text="Open Library", width=110, fg_color="#1E293B", command=lambda: os.startfile(LIBRARY_DIR)).pack(side="right")

        self.health_frame = ctk.CTkFrame(t, fg_color="#0F172A", corner_radius=10)
        self.health_frame.pack(fill="x", padx=12, pady=(0, 12))

        ctk.CTkLabel(t, text="Recent Pipeline Runs", font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=12, pady=(4, 4))
        self.runs_box = ctk.CTkTextbox(t, height=230, corner_radius=8, font=ctk.CTkFont(family="Consolas", size=12))
        self.runs_box.pack(fill="both", expand=True, padx=12, pady=(0, 10))

    def _refresh_monitor(self) -> None:
        for w in self.health_frame.winfo_children():
            w.destroy()
        for i, (label, status, ok) in enumerate(get_system_health(self.cfg)):
            r, c = divmod(i, 2)
            card = ctk.CTkFrame(self.health_frame, fg_color="#162033", corner_radius=8)
            card.grid(row=r, column=c, sticky="ew", padx=8, pady=6)
            self.health_frame.grid_columnconfigure(0, weight=1)
            self.health_frame.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(card, text="●", text_color="#22C55E" if ok else "#F59E0B", font=ctk.CTkFont(size=14)).pack(side="left", padx=(12, 6), pady=8)
            ctk.CTkLabel(card, text=label, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(0, 8))
            ctk.CTkLabel(card, text=status, text_color="#CBD5E1", font=ctk.CTkFont(size=12)).pack(side="right", padx=12)

        self.runs_box.delete("1.0", "end")
        history = load_run_history()
        if not history:
            self.runs_box.insert("end", "No recorded runs yet.\n")
        else:
            for item in history[:25]:
                self.runs_box.insert(
                    "end",
                    f"{item.get('timestamp','')} | {item.get('status',''):7s} | [{item.get('category','')}] "
                    f"| {item.get('duration_sec',0)}s | warns={item.get('warnings',0)} | {item.get('topic','')}\n",
                )

    # ---------------- GENERATE TAB ----------------
    def _build_generate_tab(self) -> None:
        t = self.tab_gen
        row_top = ctk.CTkFrame(t, fg_color="transparent")
        row_top.pack(fill="x", padx=12, pady=(10, 4))
        ctk.CTkLabel(row_top, text="Topics Queue (1 per line):", font=ctk.CTkFont(weight="bold")).pack(anchor="w")
        self.topic_box = ctk.CTkTextbox(row_top, height=68, corner_radius=8)
        self.topic_box.pack(fill="x", pady=(4, 0))
        self.topic_box.insert("1.0", "The $1.8 Trillion AI Test: Crash or Boom in 2027?")

        sc_hdr = ctk.CTkFrame(t, fg_color="transparent")
        sc_hdr.pack(fill="x", padx=12, pady=(8, 2))
        ctk.CTkLabel(sc_hdr, text="Custom Script (paste or load from library/scripts/):", font=ctk.CTkFont(size=12), text_color="#94A3B8").pack(side="left")
        ctk.CTkButton(sc_hdr, text="Load .txt Script", width=115, height=26, fg_color="#1E293B", command=self._load_script_file).pack(side="right")

        self.script_box = ctk.CTkTextbox(t, height=100, corner_radius=8)
        self.script_box.pack(fill="x", padx=12)

        opts = ctk.CTkFrame(t, fg_color="transparent")
        opts.pack(fill="x", padx=12, pady=12)

        eng_labels = [e[0] for e in VOICE_ENGINE_OPTIONS]
        self._engine_map = dict(VOICE_ENGINE_OPTIONS)
        cur_eng_code = str(self.cfg.get("voice_engine", "edge-tts")).lower()
        cur_eng = next((lbl for lbl, code in VOICE_ENGINE_OPTIONS if code == cur_eng_code), eng_labels[0])
        ctk.CTkLabel(opts, text="Engine:").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=(0, 6))
        self.engine_var = ctk.StringVar(value=cur_eng)
        ctk.CTkOptionMenu(
            opts,
            variable=self.engine_var,
            values=eng_labels,
            width=215,
            command=self._on_engine_change,
        ).grid(row=0, column=1, sticky="w", padx=(0, 14), pady=(0, 6))

        ctk.CTkLabel(opts, text="Voice:").grid(row=0, column=2, sticky="w", padx=(0, 6), pady=(0, 6))
        self._voice_map: dict[str, str] = {}
        self.voice_var = ctk.StringVar(value="")
        self.voice_menu = ctk.CTkOptionMenu(opts, variable=self.voice_var, values=[""], width=230)
        self.voice_menu.grid(row=0, column=3, columnspan=3, sticky="w", pady=(0, 6))
        self._populate_voices_for_engine(cur_eng_code, self.cfg.get("voice_name"))

        res_labels = [r[0] for r in RESOLUTIONS]
        self._res_map = dict(RESOLUTIONS)
        cur_r = next((lbl for lbl, code in RESOLUTIONS if code == self.cfg.get("resolution")), res_labels[0])
        ctk.CTkLabel(opts, text="Res:").grid(row=1, column=0, sticky="w", padx=(0, 6))
        self.res_var = ctk.StringVar(value=cur_r)
        ctk.CTkOptionMenu(opts, variable=self.res_var, values=res_labels, width=215).grid(row=1, column=1, sticky="w", padx=(0, 14))

        ctk.CTkLabel(opts, text="Category:").grid(row=1, column=2, sticky="w", padx=(0, 6))
        self.cat_var = ctk.StringVar(value="Auto")
        ctk.CTkOptionMenu(opts, variable=self.cat_var, values=["Auto", *WAREHOUSE_CATEGORIES], width=130).grid(row=1, column=3, sticky="w", padx=(0, 14))

        ctk.CTkLabel(opts, text="Min:").grid(row=1, column=4, sticky="w", padx=(0, 6))
        self.len_var = ctk.StringVar(value=str(self.cfg.get("target_minutes", 10)))
        ctk.CTkOptionMenu(opts, variable=self.len_var, values=["1", "2", "5", "8", "10", "12"], width=80).grid(row=1, column=5, sticky="w")

        self._preset_map = {meta["label"]: key for key, meta in VIDEO_PRESETS.items()}
        preset_labels = list(self._preset_map.keys())
        cur_p_key = str(self.cfg.get("video_preset", "ai_tech")).lower()
        cur_p_lbl = VIDEO_PRESETS.get(cur_p_key, VIDEO_PRESETS["ai_tech"])["label"]
        ctk.CTkLabel(opts, text="Style:").grid(row=2, column=0, sticky="w", padx=(0, 6), pady=(6, 0))
        self.preset_var = ctk.StringVar(value=cur_p_lbl)
        ctk.CTkOptionMenu(
            opts,
            variable=self.preset_var,
            values=preset_labels,
            width=215,
            command=self._on_preset_change,
        ).grid(row=2, column=1, sticky="w", padx=(0, 14), pady=(6, 0))

        btn_row = ctk.CTkFrame(t, fg_color="transparent")
        btn_row.pack(fill="x", padx=12, pady=(0, 10))
        self.btn_start = ctk.CTkButton(btn_row, text="Generate Video(s)", command=self._start_generation, height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_start.pack(side="left")
        self.btn_cancel = ctk.CTkButton(btn_row, text="Cancel", command=self._cancel_generation, height=40, width=95, fg_color="#334155", state="disabled")
        self.btn_cancel.pack(side="left", padx=10)
        ctk.CTkButton(btn_row, text="Open finaloutput/", command=lambda: os.startfile(FINAL_OUTPUT_DIR), height=40, fg_color="#0F172A", border_width=1, border_color="#334155").pack(side="right")

        self.status_lbl = ctk.CTkLabel(t, text="Ready.", text_color="#94A3B8")
        self.status_lbl.pack(anchor="w", padx=12)
        self.progress = ctk.CTkProgressBar(t, height=12)
        self.progress.pack(fill="x", padx=12, pady=(4, 8))
        self.progress.set(0)

        self.log_box = ctk.CTkTextbox(t, height=180, corner_radius=8, font=ctk.CTkFont(family="Consolas", size=12))
        self.log_box.pack(fill="both", expand=True, padx=12, pady=(0, 8))

    # ---------------- FINALOUTPUT & WAREHOUSE TAB ----------------
    def _build_storage_tab(self) -> None:
        t = self.tab_store
        top = ctk.CTkFrame(t, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=10)
        ctk.CTkButton(top, text="Refresh", width=90, command=self._refresh_storage).pack(side="left")
        ctk.CTkButton(top, text="Run FIFO Clean (3 Max)", width=165, fg_color="#0284C7", command=self._manual_fifo).pack(side="left", padx=10)
        ctk.CTkButton(top, text="Open finaloutput/", fg_color="#1E293B", command=lambda: os.startfile(FINAL_OUTPUT_DIR)).pack(side="left", padx=(0, 8))
        ctk.CTkButton(top, text="Open warehouse/", fg_color="#1E293B", command=lambda: os.startfile(WAREHOUSE_DIR)).pack(side="left")

        panes = ctk.CTkFrame(t, fg_color="transparent")
        panes.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        panes.grid_columnconfigure(0, weight=1)
        panes.grid_columnconfigure(1, weight=1)
        panes.grid_rowconfigure(1, weight=1)

        self.final_lbl = ctk.CTkLabel(panes, text=f"finaloutput/ (FIFO Max {MAX_FINAL_VIDEOS})", font=ctk.CTkFont(weight="bold"))
        self.final_lbl.grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.final_list = tk.Listbox(panes, bg="#0F172A", fg="#F1F5F9", selectbackground="#0284C7", font=("Segoe UI", 11), borderwidth=0, highlightthickness=0)
        self.final_list.grid(row=1, column=0, sticky="nsew", padx=(0, 8))

        ctk.CTkLabel(panes, text="warehouse/ (Archived by Category)", font=ctk.CTkFont(weight="bold")).grid(row=0, column=1, sticky="w", pady=(0, 4))
        self.wh_list = tk.Listbox(panes, bg="#0F172A", fg="#CBD5E1", selectbackground="#0284C7", font=("Segoe UI", 11), borderwidth=0, highlightthickness=0)
        self.wh_list.grid(row=1, column=1, sticky="nsew", padx=(8, 0))

        actions = ctk.CTkFrame(t, fg_color="transparent")
        actions.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkButton(actions, text="Play Selected", command=self._play_selected).pack(side="left")
        ctk.CTkButton(actions, text="Open Metadata", command=self._open_selected_meta, fg_color="#1E293B").pack(side="left", padx=8)
        ctk.CTkButton(actions, text="Open Folder", command=self._open_selected_folder, fg_color="#1E293B").pack(side="left")

    def _refresh_storage(self) -> None:
        self.final_list.delete(0, "end")
        self._final_paths = list_final_videos()
        max_v = int(self.cfg.get("max_final_videos", MAX_FINAL_VIDEOS))
        self.final_lbl.configure(text=f"finaloutput/ ({len(self._final_paths)}/{max_v} FIFO)")
        for d in self._final_paths:
            mark = " [MP4]" if (d / "final_video.mp4").exists() else ""
            self.final_list.insert("end", f"{d.name}{mark}")

        self.wh_list.delete(0, "end")
        self._wh_paths: list[Path] = []
        by_cat = list_warehouse_videos()
        for cat, items in by_cat.items():
            for d in items:
                self._wh_paths.append(d)
                self.wh_list.insert("end", f"[{cat}]  {d.name}")

    def _manual_fifo(self) -> None:
        moved = enforce_fifo_to_warehouse(max_videos=int(self.cfg.get("max_final_videos", MAX_FINAL_VIDEOS)))
        self._refresh_storage()
        self._refresh_monitor()
        messagebox.showinfo("FIFO Complete", f"Moved {len(moved)} oldest video(s) to warehouse/.")

    def _get_selected_path(self) -> Path | None:
        sf = self.final_list.curselection()
        if sf:
            return self._final_paths[sf[0]]
        sw = self.wh_list.curselection()
        if sw:
            return self._wh_paths[sw[0]]
        return None

    def _play_selected(self) -> None:
        p = self._get_selected_path()
        if p and (p / "final_video.mp4").exists():
            os.startfile(p / "final_video.mp4")

    def _open_selected_meta(self) -> None:
        p = self._get_selected_path()
        if p and (p / "metadata.txt").exists():
            subprocess.Popen(["notepad.exe", str(p / "metadata.txt")])

    def _open_selected_folder(self) -> None:
        p = self._get_selected_path()
        if p:
            os.startfile(p)

    # ---------------- DOCS TAB ----------------
    def _build_docs_tab(self) -> None:
        t = self.tab_docs
        bar = ctk.CTkFrame(t, fg_color="transparent")
        bar.pack(fill="x", padx=12, pady=10)
        docs = {
            "Rules & Compliance": DOCS_DIR / "RULES_AND_COMPLIANCE.md",
            "Licenses": DOCS_DIR / "LICENSES_AND_ATTRIBUTIONS.md",
            "Architecture": DOCS_DIR / "ARCHITECTURE.md",
            "Operations": DOCS_DIR / "OPERATIONS_GUIDE.md",
            "LICENSE": ROOT_DIR / "LICENSE",
        }
        for label, path in docs.items():
            ctk.CTkButton(bar, text=label, height=32, fg_color="#1E293B", command=lambda p=path: self._show_doc(p)).pack(side="left", padx=(0, 8))
        self.doc_viewer = ctk.CTkTextbox(t, corner_radius=8, font=ctk.CTkFont(family="Consolas", size=12))
        self.doc_viewer.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        self._show_doc(DOCS_DIR / "RULES_AND_COMPLIANCE.md")

    def _show_doc(self, path: Path) -> None:
        self.doc_viewer.delete("1.0", "end")
        self.doc_viewer.insert("1.0", path.read_text(encoding="utf-8") if path.exists() else f"Missing: {path}")

    # ---------------- SETTINGS TAB ----------------
    def _build_settings_tab(self) -> None:
        t = self.tab_cfg
        scroll = ctk.CTkScrollableFrame(t)
        scroll.pack(fill="both", expand=True, padx=12, pady=10)
        self._cfg_entries: dict[str, ctk.CTkEntry] = {}
        fields = [
            ("niche", "Channel Niche"),
            ("voice_engine", "Voice Engine (edge-tts / kokoro)"),
            ("max_final_videos", "FinalOutput FIFO Limit (default: 3)"),
            ("visual_mode", "Visual Mode (hybrid / api / local)"),
            ("gemini_api_key", "Gemini API Key (optional)"),
            ("ollama_url", "Local Ollama URL (optional)"),
            ("ollama_model", "Local Ollama Model"),
            ("image_api_url", "Custom Image API URL ({prompt}, {width}, {height})"),
            ("local_sd_command", "Local SD CLI Command ({prompt}, {output})"),
            ("bgm_volume", "Background Music Volume (0.0 - 0.3)"),
            ("caption_font_size", "Caption Font Size"),
        ]
        for key, label in fields:
            ctk.CTkLabel(scroll, text=label, anchor="w").pack(fill="x", padx=8, pady=(8, 2))
            entry = ctk.CTkEntry(scroll)
            entry.insert(0, str(self.cfg.get(key, "")))
            entry.pack(fill="x", padx=8)
            self._cfg_entries[key] = entry
        ctk.CTkButton(scroll, text="Save Settings", command=self._save_settings, height=38).pack(anchor="w", padx=8, pady=16)

    def _populate_voices_for_engine(self, engine_code: str, preferred_voice: str | None = None) -> None:
        voices = KOKORO_VOICES if engine_code == "kokoro" else US_UK_VOICES
        self._voice_map = dict(voices)
        labels = [v[0] for v in voices]
        cur_v = next((lbl for lbl, code in voices if code == preferred_voice), labels[0])
        self.voice_menu.configure(values=labels)
        self.voice_var.set(cur_v)

    def _on_engine_change(self, selected_label: str) -> None:
        eng_code = self._engine_map.get(selected_label, "edge-tts")
        self._populate_voices_for_engine(eng_code, self.cfg.get("voice_name"))

    def _load_script_file(self) -> None:
        fp = filedialog.askopenfilename(initialdir=str(SCRIPTS_DIR), title="Select Script", filetypes=[("Text", "*.txt"), ("All", "*.*")])
        if fp:
            self.script_box.delete("1.0", "end")
            self.script_box.insert("1.0", Path(fp).read_text(encoding="utf-8"))

    def _log(self, msg: str) -> None:
        self.after(0, lambda: (self.log_box.insert("end", msg + "\n"), self.log_box.see("end")))

    def _set_progress(self, val: float, stage: str) -> None:
        self.after(0, lambda: (self.progress.set(val), self.status_lbl.configure(text=stage)))

    def _on_preset_change(self, selected_label: str) -> None:
        key = self._preset_map.get(selected_label, "ai_tech")
        preset = VIDEO_PRESETS.get(key, VIDEO_PRESETS["ai_tech"])
        self.cfg["video_preset"] = key
        if key != "custom":
            self.cfg["niche"] = preset["niche"]
            self.cfg["style_prefix"] = preset["style_prefix"]
            self.cfg["badge_label"] = preset["badge"]
            self.cat_var.set(preset["category"])
        save_config(self.cfg)

    def _start_generation(self) -> None:
        topics = [line.strip() for line in self.topic_box.get("1.0", "end").splitlines() if line.strip()]
        if not topics:
            messagebox.showwarning("No Topic", "Enter at least one topic.")
            return
        custom_script = self.script_box.get("1.0", "end").strip() if len(topics) == 1 else ""
        cat_sel = self.cat_var.get()
        cat = None if cat_sel == "Auto" else cat_sel

        p_key = self._preset_map.get(self.preset_var.get(), "ai_tech")
        self.cfg["video_preset"] = p_key
        preset = get_active_preset(self.cfg)
        if p_key != "custom":
            self.cfg["niche"] = preset["niche"]
            self.cfg["style_prefix"] = preset["style_prefix"]
            self.cfg["badge_label"] = preset["badge"]

        self.cfg["voice_engine"] = self._engine_map[self.engine_var.get()]
        self.cfg["voice_name"] = self._voice_map[self.voice_var.get()]
        self.cfg["resolution"] = self._res_map[self.res_var.get()]
        self.cfg["target_minutes"] = int(self.len_var.get())
        save_config(self.cfg)

        self._cancel_flag = False
        self.btn_start.configure(state="disabled")
        self.btn_cancel.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.progress.set(0)

        def worker() -> None:
            try:
                for i, topic in enumerate(topics, start=1):
                    if self._cancel_flag:
                        raise RuntimeError("Cancelled by user.")
                    self._log(f"\n=== [{i}/{len(topics)}] {topic} ===")
                    self._last_output = run_pipeline(
                        topic=topic,
                        cfg=dict(self.cfg),
                        custom_script=custom_script,
                        target_minutes=int(self.cfg["target_minutes"]),
                        category=cat,
                        log=self._log,
                        progress=self._set_progress,
                        cancel_check=lambda: self._cancel_flag,
                    )
                self.after(0, self._on_done, True, "")
            except Exception as exc:
                self.after(0, self._on_done, False, str(exc))

        self._worker = threading.Thread(target=worker, daemon=True)
        self._worker.start()

    def _cancel_generation(self) -> None:
        self._cancel_flag = True
        self._log("Cancelling after current step...")

    def _on_done(self, ok: bool, err: str) -> None:
        self.btn_start.configure(state="normal")
        self.btn_cancel.configure(state="disabled")
        self._refresh_storage()
        self._refresh_monitor()
        if ok:
            self.status_lbl.configure(text="Completed! Ready in finaloutput/.")
            messagebox.showinfo("Done", f"Video ready in finaloutput/:\n{self._last_output}")
        else:
            self.status_lbl.configure(text=f"Stopped: {err}")
            messagebox.showerror("Error", err)

    def _save_settings(self) -> None:
        for k, entry in self._cfg_entries.items():
            val = entry.get().strip()
            if k == "bgm_volume":
                try:
                    self.cfg[k] = max(0.0, min(0.5, float(val)))
                except ValueError:
                    pass
            elif k in ("caption_font_size", "max_final_videos"):
                try:
                    self.cfg[k] = max(1, int(val))
                except ValueError:
                    pass
            elif k == "voice_engine":
                self.cfg[k] = "kokoro" if val.lower() == "kokoro" else "edge-tts"
            else:
                self.cfg[k] = val
        save_config(self.cfg)
        cur_eng = self.cfg.get("voice_engine", "edge-tts")
        eng_lbl = next((lbl for lbl, code in VOICE_ENGINE_OPTIONS if code == cur_eng), VOICE_ENGINE_OPTIONS[0][0])
        self.engine_var.set(eng_lbl)
        self._populate_voices_for_engine(cur_eng, self.cfg.get("voice_name"))
        self._refresh_monitor()
        self._refresh_storage()
        messagebox.showinfo("Saved", "Settings saved.")


def main() -> None:
    app = AiVideoApp()
    app.mainloop()


if __name__ == "__main__":
    main()
