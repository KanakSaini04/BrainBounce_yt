from __future__ import annotations

import os
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from .config import (
    PROJECTS_DIR,
    RESOLUTIONS,
    US_UK_VOICES,
    load_config,
    save_config,
)
from .pipeline import run_pipeline

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class AiVideoApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.cfg = load_config()
        self.title("AiVideo Studio — Automated YouTube Pipeline")
        self.geometry("980x680")
        self.minsize(860, 580)

        self._worker: threading.Thread | None = None
        self._cancel_flag = False
        self._last_project: Path | None = None

        self._build_ui()
        self._refresh_projects()

    def _build_ui(self) -> None:
        header = ctk.CTkFrame(self, height=54, corner_radius=0, fg_color="#0B101C")
        header.pack(fill="x")
        ctk.CTkLabel(
            header,
            text="AiVideo Studio",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#F1F5F9",
        ).pack(side="left", padx=20, pady=12)
        ctk.CTkLabel(
            header,
            text="Tech • AI • Finance  |  US / UK Automated Pipeline",
            font=ctk.CTkFont(size=12),
            text_color="#94A3B8",
        ).pack(side="left", padx=6)

        self.tabs = ctk.CTkTabview(self, corner_radius=10)
        self.tabs.pack(fill="both", expand=True, padx=16, pady=(8, 16))

        self.tab_gen = self.tabs.add("Generate")
        self.tab_proj = self.tabs.add("Projects")
        self.tab_cfg = self.tabs.add("Settings")

        self._build_generate_tab()
        self._build_projects_tab()
        self._build_settings_tab()

    # ---------------- GENERATE TAB ----------------
    def _build_generate_tab(self) -> None:
        t = self.tab_gen

        row_top = ctk.CTkFrame(t, fg_color="transparent")
        row_top.pack(fill="x", padx=12, pady=(10, 4))

        ctk.CTkLabel(row_top, text="Topics Queue (1 per line for daily batch):", font=ctk.CTkFont(weight="bold")).pack(anchor="w")
        self.topic_box = ctk.CTkTextbox(row_top, height=78, corner_radius=8)
        self.topic_box.pack(fill="x", pady=(4, 0))
        self.topic_box.insert("1.0", "Why AI Chip Stocks Are Reshaping the US & UK Economy in 2027")

        ctk.CTkLabel(t, text="Optional Custom Script (leave blank to auto-generate for a single topic):", font=ctk.CTkFont(size=12), text_color="#94A3B8").pack(anchor="w", padx=12, pady=(8, 2))
        self.script_box = ctk.CTkTextbox(t, height=96, corner_radius=8)
        self.script_box.pack(fill="x", padx=12)

        opts = ctk.CTkFrame(t, fg_color="transparent")
        opts.pack(fill="x", padx=12, pady=12)

        voice_labels = [v[0] for v in US_UK_VOICES]
        self._voice_map = dict(US_UK_VOICES)
        current_voice_label = next(
            (lbl for lbl, code in US_UK_VOICES if code == self.cfg.get("voice_name")),
            voice_labels[0],
        )
        ctk.CTkLabel(opts, text="Voice:").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.voice_var = ctk.StringVar(value=current_voice_label)
        ctk.CTkOptionMenu(opts, variable=self.voice_var, values=voice_labels, width=230).grid(row=0, column=1, padx=(0, 16))

        res_labels = [r[0] for r in RESOLUTIONS]
        self._res_map = dict(RESOLUTIONS)
        current_res_label = next(
            (lbl for lbl, code in RESOLUTIONS if code == self.cfg.get("resolution")),
            res_labels[0],
        )
        ctk.CTkLabel(opts, text="Resolution:").grid(row=0, column=2, sticky="w", padx=(0, 6))
        self.res_var = ctk.StringVar(value=current_res_label)
        ctk.CTkOptionMenu(opts, variable=self.res_var, values=res_labels, width=180).grid(row=0, column=3, padx=(0, 16))

        ctk.CTkLabel(opts, text="Length (min):").grid(row=0, column=4, sticky="w", padx=(0, 6))
        self.len_var = ctk.StringVar(value=str(self.cfg.get("target_minutes", 10)))
        ctk.CTkOptionMenu(opts, variable=self.len_var, values=["1", "2", "5", "8", "10", "12"], width=80).grid(row=0, column=5)

        btn_row = ctk.CTkFrame(t, fg_color="transparent")
        btn_row.pack(fill="x", padx=12, pady=(0, 10))

        self.btn_start = ctk.CTkButton(
            btn_row,
            text="Generate Video(s)",
            command=self._start_generation,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.btn_start.pack(side="left")

        self.btn_cancel = ctk.CTkButton(
            btn_row,
            text="Cancel",
            command=self._cancel_generation,
            height=40,
            width=100,
            fg_color="#334155",
            hover_color="#475569",
            state="disabled",
        )
        self.btn_cancel.pack(side="left", padx=10)

        self.btn_open_last = ctk.CTkButton(
            btn_row,
            text="Open Output Folder",
            command=self._open_last_folder,
            height=40,
            fg_color="#0F172A",
            border_width=1,
            border_color="#334155",
        )
        self.btn_open_last.pack(side="right")

        self.status_lbl = ctk.CTkLabel(t, text="Ready.", text_color="#94A3B8")
        self.status_lbl.pack(anchor="w", padx=12)

        self.progress = ctk.CTkProgressBar(t, height=12)
        self.progress.pack(fill="x", padx=12, pady=(4, 8))
        self.progress.set(0)

        self.log_box = ctk.CTkTextbox(t, height=180, corner_radius=8, font=ctk.CTkFont(family="Consolas", size=12))
        self.log_box.pack(fill="both", expand=True, padx=12, pady=(0, 8))

    # ---------------- PROJECTS TAB ----------------
    def _build_projects_tab(self) -> None:
        t = self.tab_proj
        top = ctk.CTkFrame(t, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=10)
        ctk.CTkButton(top, text="Refresh", width=90, command=self._refresh_projects).pack(side="left")
        ctk.CTkButton(
            top,
            text="Open Projects Folder",
            command=lambda: os.startfile(PROJECTS_DIR),
            fg_color="#1E293B",
        ).pack(side="left", padx=10)

        self.proj_list = tk.Listbox(
            t,
            bg="#0F172A",
            fg="#F1F5F9",
            selectbackground="#0284C7",
            font=("Segoe UI", 11),
            borderwidth=0,
            highlightthickness=0,
        )
        self.proj_list.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        actions = ctk.CTkFrame(t, fg_color="transparent")
        actions.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkButton(actions, text="Play Video", command=self._play_selected).pack(side="left")
        ctk.CTkButton(actions, text="Open Metadata", command=self._open_selected_meta, fg_color="#1E293B").pack(side="left", padx=10)
        ctk.CTkButton(actions, text="Open Folder", command=self._open_selected_folder, fg_color="#1E293B").pack(side="left")

    # ---------------- SETTINGS TAB ----------------
    def _build_settings_tab(self) -> None:
        t = self.tab_cfg
        scroll = ctk.CTkScrollableFrame(t)
        scroll.pack(fill="both", expand=True, padx=12, pady=10)

        self._cfg_entries: dict[str, ctk.CTkEntry] = {}
        fields = [
            ("niche", "Channel Niche"),
            ("visual_mode", "Visual Mode (hybrid / api / local)"),
            ("gemini_api_key", "Gemini API Key (optional, auto script writing)"),
            ("ollama_url", "Local Ollama URL (optional)"),
            ("ollama_model", "Local Ollama Model"),
            ("image_api_url", "Custom Image API URL template ({prompt}, {width}, {height})"),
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

    # ---------------- ACTIONS ----------------
    def _log(self, msg: str) -> None:
        self.after(0, self._append_log, msg)

    def _append_log(self, msg: str) -> None:
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")

    def _set_progress(self, val: float, stage: str) -> None:
        self.after(0, lambda: (self.progress.set(val), self.status_lbl.configure(text=stage)))

    def _start_generation(self) -> None:
        raw_topics = self.topic_box.get("1.0", "end").strip()
        topics = [line.strip() for line in raw_topics.splitlines() if line.strip()]
        if not topics:
            messagebox.showwarning("No Topic", "Enter at least one topic.")
            return

        custom_script = self.script_box.get("1.0", "end").strip()
        if len(topics) > 1:
            custom_script = ""  # Use auto script per topic in batch mode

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
                    proj = run_pipeline(
                        topic=topic,
                        cfg=dict(self.cfg),
                        custom_script=custom_script if len(topics) == 1 else "",
                        target_minutes=int(self.cfg["target_minutes"]),
                        log=self._log,
                        progress=self._set_progress,
                        cancel_check=lambda: self._cancel_flag,
                    )
                    self._last_project = proj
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
        self._refresh_projects()
        if ok:
            self.status_lbl.configure(text="Completed! Ready to upload.")
            messagebox.showinfo("Done", f"Video(s) generated successfully.\nFolder: {self._last_project}")
        else:
            self.status_lbl.configure(text=f"Stopped: {err}")
            messagebox.showerror("Error", err)

    def _open_last_folder(self) -> None:
        target = self._last_project if (self._last_project and self._last_project.exists()) else PROJECTS_DIR
        os.startfile(target)

    def _refresh_projects(self) -> None:
        self.proj_list.delete(0, "end")
        if not PROJECTS_DIR.exists():
            return
        dirs = sorted([d for d in PROJECTS_DIR.iterdir() if d.is_dir()], reverse=True)
        for d in dirs:
            mark = " [MP4]" if (d / "final_video.mp4").exists() else ""
            self.proj_list.insert("end", f"{d.name}{mark}")

    def _selected_project(self) -> Path | None:
        sel = self.proj_list.curselection()
        if not sel:
            return None
        name = self.proj_list.get(sel[0]).replace(" [MP4]", "")
        path = PROJECTS_DIR / name
        return path if path.exists() else None

    def _play_selected(self) -> None:
        p = self._selected_project()
        if p and (p / "final_video.mp4").exists():
            os.startfile(p / "final_video.mp4")

    def _open_selected_meta(self) -> None:
        p = self._selected_project()
        if p and (p / "metadata.txt").exists():
            subprocess.Popen(["notepad.exe", str(p / "metadata.txt")])

    def _open_selected_folder(self) -> None:
        p = self._selected_project()
        if p:
            os.startfile(p)

    def _save_settings(self) -> None:
        for k, entry in self._cfg_entries.items():
            val = entry.get().strip()
            if k == "bgm_volume":
                try:
                    self.cfg[k] = max(0.0, min(0.5, float(val)))
                except ValueError:
                    pass
            elif k == "caption_font_size":
                try:
                    self.cfg[k] = max(12, min(48, int(val)))
                except ValueError:
                    pass
            else:
                self.cfg[k] = val
        save_config(self.cfg)
        messagebox.showinfo("Saved", "Settings saved to config.json.")


def main() -> None:
    app = AiVideoApp()
    app.mainloop()


if __name__ == "__main__":
    main()
