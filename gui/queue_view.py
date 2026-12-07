import os
import subprocess
import customtkinter as ctk
from . import style


def reveal_in_explorer(file_path: str, fallback_folder: str = ""):
    """Highlight a downloaded file in Windows Explorer, or open its parent folder."""
    try:
        if file_path and os.path.exists(file_path):
            if os.name == "nt":
                subprocess.Popen(["explorer", "/select,", os.path.normpath(file_path)])
            else:
                subprocess.Popen(["xdg-open", os.path.dirname(file_path)])
            return
        target_dir = (
            os.path.dirname(file_path)
            if file_path and os.path.isdir(os.path.dirname(file_path))
            else fallback_folder
        )
        if target_dir and os.path.isdir(target_dir):
            if os.name == "nt":
                os.startfile(target_dir)
            else:
                subprocess.Popen(["xdg-open", target_dir])
    except Exception as e:
        print(f"[WARN] Could not open file location: {e}")


class JobRow(ctk.CTkFrame):
    def __init__(self, master, job, download_manager, on_remove_row=None):
        super().__init__(master, fg_color=style.BG_CARD, corner_radius=style.CORNER_RADIUS_NORMAL)
        self.job = job
        self.download_manager = download_manager
        self.on_remove_row = on_remove_row

        # Top row: Title + Status badge
        self.title_label = ctk.CTkLabel(
            self,
            text=job.title,
            anchor="w",
            justify="left",
            wraplength=480,
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            text_color=style.FG_PRIMARY,
        )
        self.title_label.grid(
            row=0, column=0, sticky="w", padx=style.PADDING_NORMAL, pady=(style.PADDING_NORMAL, 0)
        )

        badge_row = ctk.CTkFrame(self, fg_color="transparent")
        badge_row.grid(
            row=0, column=1, sticky="e", padx=style.PADDING_NORMAL, pady=(style.PADDING_NORMAL, 0)
        )

        fmt_tag = "MP3" if job.fmt == "mp3" else f"{job.quality} • MP4"
        self.meta_badge = ctk.CTkLabel(
            badge_row,
            text=fmt_tag,
            font=(style.FONT_FAMILY, style.FONT_SIZE_TINY, "bold"),
            text_color=style.FG_MUTED,
        )
        self.meta_badge.pack(side="left", padx=(0, style.PADDING_SMALL))

        self.status_label = ctk.CTkLabel(
            badge_row,
            text=job.status.upper(),
            font=(style.FONT_FAMILY, style.FONT_SIZE_TINY, "bold"),
            text_color=style.FG_MUTED,
        )
        self.status_label.pack(side="left")

        # Progress bar
        self.progress = ctk.CTkProgressBar(
            self, height=8, progress_color=style.ACCENT_DARK, fg_color="#1a1a24"
        )
        self.progress.set(job.progress / 100)
        self.progress.grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=style.PADDING_NORMAL,
            pady=style.PADDING_SMALL,
        )

        # Bottom row: Details + Action buttons
        self.detail_label = ctk.CTkLabel(
            self,
            text="",
            anchor="w",
            justify="left",
            wraplength=440,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            text_color=style.FG_MUTED,
        )
        self.detail_label.grid(
            row=2, column=0, sticky="w", padx=style.PADDING_NORMAL, pady=(0, style.PADDING_NORMAL)
        )

        self.actions_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.actions_frame.grid(
            row=2, column=1, sticky="e", padx=style.PADDING_NORMAL, pady=(0, style.PADDING_NORMAL)
        )

        self.primary_btn = ctk.CTkButton(
            self.actions_frame,
            text="Cancel",
            width=88,
            height=28,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL, "bold"),
            fg_color="#1a1a24",
            hover_color=style.STATUS_DANGER,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
            command=self._on_cancel,
        )
        self.primary_btn.pack(side="left")

        self.remove_btn = ctk.CTkButton(
            self.actions_frame,
            text="✕",
            width=30,
            height=28,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL, "bold"),
            fg_color="#1a1a24",
            hover_color=style.STATUS_DANGER,
            text_color=style.FG_MUTED,
            corner_radius=style.CORNER_RADIUS_SMALL,
            command=self._on_remove,
        )

        self.grid_columnconfigure(0, weight=1)
        self.update_from_job(job)

    def update_from_job(self, job):
        self.job = job
        self.title_label.configure(text=job.title)

        status_color = style.FG_MUTED
        if job.status in ("downloading", "processing"):
            status_color = style.ACCENT_LIGHT
        elif job.status == "done":
            status_color = style.STATUS_SUCCESS
        elif job.status == "failed":
            status_color = style.STATUS_DANGER
        elif job.status == "cancelled":
            status_color = style.STATUS_WARNING

        self.status_label.configure(text=job.status.upper(), text_color=status_color)
        self.progress.set(max(0.0, min(1.0, job.progress / 100)))

        detail = ""
        if job.status == "queued":
            detail = "Waiting for worker slot..."
            self.progress.configure(progress_color=style.ACCENT_DARK)
        elif job.status == "downloading":
            parts = [f"{job.progress:.0f}%"]
            if job.speed:
                parts.append(job.speed)
            if job.eta:
                parts.append(f"ETA {job.eta}")
            detail = "  •  ".join(parts)
            self.progress.configure(progress_color=style.ACCENT_DARK)
        elif job.status == "processing":
            detail = "Merging & embedding metadata with FFmpeg..."
            self.progress.configure(progress_color=style.ACCENT_LIGHT)
        elif job.status == "failed":
            detail = (job.error or "Download failed")[:110]
            self.progress.configure(progress_color=style.STATUS_DANGER)
        elif job.status == "done":
            ch = f"{job.channel}  •  " if job.channel else ""
            detail = f"{ch}Saved successfully"
            self.progress.configure(progress_color=style.STATUS_SUCCESS)
        elif job.status == "cancelled":
            detail = "Cancelled"
            self.progress.configure(progress_color=style.FG_MUTED)

        self.detail_label.configure(text=detail)

        # Configure buttons per state
        if job.status in ("queued", "downloading", "processing"):
            self.remove_btn.pack_forget()
            self.primary_btn.configure(
                text="Cancel",
                width=88,
                fg_color="#1a1a24",
                hover_color=style.STATUS_DANGER,
                state="normal",
                command=self._on_cancel,
            )
        elif job.status == "done":
            self.primary_btn.configure(
                text="Show File",
                width=92,
                fg_color="#1a1a24",
                hover_color=style.ACCENT_DARK,
                state="normal",
                command=self._on_show_file,
            )
            if not self.remove_btn.winfo_ismapped():
                self.remove_btn.pack(side="left", padx=(6, 0))
        elif job.status in ("failed", "cancelled"):
            self.primary_btn.configure(
                text="Retry",
                width=80,
                fg_color=style.ACCENT_DARK,
                hover_color=style.ACCENT_LIGHT,
                state="normal",
                command=self._on_retry,
            )
            if not self.remove_btn.winfo_ismapped():
                self.remove_btn.pack(side="left", padx=(6, 0))

    def _on_cancel(self):
        self.download_manager.cancel(self.job.job_id)

    def _on_retry(self):
        old_id = self.job.job_id
        if self.on_remove_row:
            self.on_remove_row(old_id, remove_from_manager=False)
        self.download_manager.retry(old_id)

    def _on_show_file(self):
        reveal_in_explorer(self.job.file_path, self.job.folder)

    def _on_remove(self):
        if self.on_remove_row:
            self.on_remove_row(self.job.job_id, remove_from_manager=True)


class QueueView(ctk.CTkFrame):
    def __init__(self, master, download_manager, on_submit_url=None, on_queue_changed=None):
        super().__init__(master, fg_color="transparent")
        self.download_manager = download_manager
        self.on_submit_url = on_submit_url
        self.on_queue_changed = on_queue_changed
        self.rows = {}
        self._hint_after_id = None

        # Header
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(
            fill="x",
            padx=style.PADDING_XLARGE,
            pady=(style.PADDING_XLARGE, style.PADDING_SMALL),
        )

        title_row = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_row.pack(fill="x")

        ctk.CTkLabel(
            title_row,
            text="Download Queue",
            font=(style.FONT_FAMILY, style.FONT_SIZE_XLARGE, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(side="left")

        self.clear_btn = ctk.CTkButton(
            title_row,
            text="Clear Finished",
            width=120,
            height=32,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL, "bold"),
            fg_color=style.BG_CARD,
            hover_color=style.BG_LIGHT,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
            command=self._clear_finished,
        )
        self.clear_btn.pack(side="right")

        ctk.CTkLabel(
            header_frame,
            text="Copy any YouTube link to snatch it automatically, or paste a URL below.",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL),
            text_color=style.FG_MUTED,
        ).pack(anchor="w", pady=(style.PADDING_XS, 0))

        # Manual URL Input Bar
        url_card = ctk.CTkFrame(
            self, fg_color=style.BG_CARD, corner_radius=style.CORNER_RADIUS_NORMAL
        )
        url_card.pack(
            fill="x",
            padx=style.PADDING_XLARGE,
            pady=(style.PADDING_NORMAL, style.PADDING_XS),
        )

        url_inner = ctk.CTkFrame(url_card, fg_color="transparent")
        url_inner.pack(fill="x", padx=style.PADDING_NORMAL, pady=style.PADDING_NORMAL)

        self.url_var = ctk.StringVar()
        self.url_entry = ctk.CTkEntry(
            url_inner,
            textvariable=self.url_var,
            placeholder_text="Paste a YouTube, Shorts, Music, or Playlist URL...",
            height=38,
            fg_color=style.BG,
            border_color=style.BG,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
        )
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, style.PADDING_SMALL))
        self.url_entry.bind("<Return>", lambda _e: self._submit_manual_url())

        ctk.CTkButton(
            url_inner,
            text="Grab Link",
            width=110,
            height=38,
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            fg_color=style.ACCENT_DARK,
            hover_color=style.ACCENT_LIGHT,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
            command=self._submit_manual_url,
        ).pack(side="left")

        self.hint_label = ctk.CTkLabel(
            self,
            text="",
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            text_color=style.STATUS_WARNING,
        )
        self.hint_label.pack(anchor="w", padx=style.PADDING_XLARGE)

        # Scrollable Jobs Container
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(
            fill="both",
            expand=True,
            padx=style.PADDING_NORMAL,
            pady=(0, style.PADDING_NORMAL),
        )

        self.placeholder = ctk.CTkLabel(
            self.scroll,
            text="No active downloads.\nCopy a YouTube link or paste one above to get started!",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL),
            text_color=style.FG_MUTED,
        )

        self.refresh_queue()

    def _show_hint(self, message: str, color=style.STATUS_WARNING):
        if self._hint_after_id:
            try:
                self.after_cancel(self._hint_after_id)
            except Exception:
                pass
        self.hint_label.configure(text=message, text_color=color)
        self._hint_after_id = self.after(
            3500, lambda: self.hint_label.configure(text="")
        )

    def _submit_manual_url(self):
        raw = self.url_var.get().strip()
        if not raw:
            return
        if self.on_submit_url:
            accepted = self.on_submit_url(raw)
            if accepted:
                self.url_var.set("")
                self.hint_label.configure(text="")
            else:
                self._show_hint("Please enter a valid YouTube or YouTube Music link.")

    def _remove_row(self, job_id, remove_from_manager=True):
        if remove_from_manager:
            self.download_manager.remove_job(job_id)
        row = self.rows.pop(job_id, None)
        if row:
            row.destroy()
        if not self.rows:
            self.placeholder.pack(expand=True, pady=90)
        if self.on_queue_changed:
            self.on_queue_changed()

    def _clear_finished(self):
        self.download_manager.clear_finished()
        self.refresh_queue()
        if self.on_queue_changed:
            self.on_queue_changed()

    def _add_row(self, job):
        if job.job_id in self.rows:
            self.rows[job.job_id].update_from_job(job)
            return
        row = JobRow(
            self.scroll, job, self.download_manager, on_remove_row=self._remove_row
        )
        row.pack(fill="x", pady=style.PADDING_XS)
        self.rows[job.job_id] = row

    def update_job(self, job):
        self.placeholder.pack_forget()
        if job.job_id not in self.rows:
            self._add_row(job)
        else:
            self.rows[job.job_id].update_from_job(job)

    def refresh_queue(self):
        for row in self.rows.values():
            row.destroy()
        self.rows.clear()
        jobs = list(self.download_manager.jobs.values())
        if not jobs:
            self.placeholder.pack(expand=True, pady=90)
        else:
            self.placeholder.pack_forget()
            for job in jobs:
                self._add_row(job)
