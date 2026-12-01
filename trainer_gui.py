import ctypes
import os
from pathlib import Path
import shutil
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import List, Optional, Tuple
import webbrowser

from i18n import (
    LABEL_BY_LANG_CODE,
    LANG_CODE_BY_LABEL,
    LANG_OPTIONS,
    Translator,
)
from memory_trainer import ProcessMemory, find_process_pid
from mono_injector import invoke_managed_method
from save_editor import (
    DEFAULT_SAVE_DIR,
    SaveSlotInfo,
    list_backups,
    list_save_slots,
    modify_save_gold,
    modify_save_stamina,
    restore_backup,
)

APP_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)
BACKUP_DIR = APP_DIR / "backups"
MINIGAME_DLL = APP_DIR / "MinigameHelper.dll"
MINIGAME_LOG = APP_DIR / "minigame_debug.log"
TARGET_EXE = "NTR_Lesson.exe"
GITHUB_HOMEPAGE = "https://github.com/55openoi"


def _ensure_minigame_dll() -> Path:
    """Ensure MinigameHelper.dll exists in APP_DIR (extract from PyInstaller bundle if needed)."""
    if MINIGAME_DLL.exists():
        return MINIGAME_DLL
    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir:
        bundled = Path(bundle_dir) / "MinigameHelper.dll"
        if bundled.exists():
            shutil.copy2(bundled, MINIGAME_DLL)
    return MINIGAME_DLL


def _enable_dpi_awareness() -> None:
    """Enable per-monitor / system DPI awareness on Windows to avoid blurry UI."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _parse_int_input(raw: str, field_name: str, tr: Optional[Translator] = None) -> int:
    cleaned = raw.strip().replace(",", "").replace(" ", "")
    err_msg = (
        tr.t("err_invalid_int", name=field_name)
        if tr is not None
        else f"请输入有效的{field_name}整数！"
    )
    if not cleaned:
        raise ValueError(err_msg)
    try:
        return int(cleaned)
    except ValueError as exc:
        raise ValueError(err_msg) from exc


class MemoryScannerPanel(ttk.Frame):
    """Reusable 4-byte int32 memory scanner & locker panel."""

    def __init__(
        self,
        parent: tk.Widget,
        tr: Translator,
        name_key: str,
        default_target: str,
        presets: Tuple[int, ...],
        lock_key: str,
        hint_key: str,
    ):
        super().__init__(parent, padding=10)
        self.tr = tr
        self.name_key = name_key
        self.lock_key = lock_key
        self.hint_key = hint_key
        self.candidates: List[int] = []
        self.scanning = False
        self.freeze_var = tk.BooleanVar(value=False)
        self.freeze_value: Optional[int] = None
        self.last_pid: Optional[int] = None

        status_row = ttk.Frame(self)
        status_row.pack(fill="x", pady=(0, 8))
        self.proc_prefix_lbl = ttk.Label(status_row)
        self.proc_prefix_lbl.pack(side="left")
        self.proc_status_lbl = ttk.Label(
            status_row, font=("Microsoft YaHei UI", 9, "bold")
        )
        self.proc_status_lbl.pack(side="left", padx=6)

        self.scan_box = ttk.LabelFrame(self, padding=10)
        self.scan_box.pack(fill="both", expand=True)

        r1 = ttk.Frame(self.scan_box)
        r1.pack(fill="x")
        self.cur_val_lbl = ttk.Label(r1)
        self.cur_val_lbl.pack(side="left")
        self.mem_scan_var = tk.StringVar()
        scan_entry = ttk.Entry(r1, textvariable=self.mem_scan_var, width=16)
        scan_entry.pack(side="left", padx=6)
        scan_entry.bind("<Return>", self._on_scan_enter)

        self.btn_first = ttk.Button(r1, command=self.on_first_scan)
        self.btn_first.pack(side="left", padx=3)
        self.btn_next = ttk.Button(r1, command=self.on_next_scan, state="disabled")
        self.btn_next.pack(side="left", padx=3)
        self.btn_reset = ttk.Button(r1, command=self.on_reset_scan)
        self.btn_reset.pack(side="left", padx=3)

        self.scan_info_lbl = ttk.Label(
            self.scan_box, foreground="#555555", wraplength=760
        )
        self.scan_info_lbl.pack(anchor="w", pady=(6, 4))

        list_wrap = ttk.Frame(self.scan_box)
        list_wrap.pack(fill="both", expand=True, pady=(2, 0))
        self.addr_listbox = tk.Listbox(list_wrap, height=6, font=("Consolas", 9))
        self.addr_listbox.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(list_wrap, orient="vertical", command=self.addr_listbox.yview)
        sb.pack(side="right", fill="y")
        self.addr_listbox.configure(yscrollcommand=sb.set)

        self.mod_box = ttk.LabelFrame(self, padding=10)
        self.mod_box.pack(fill="x", pady=(10, 0))

        r2 = ttk.Frame(self.mod_box)
        r2.pack(fill="x")
        self.target_val_lbl = ttk.Label(r2)
        self.target_val_lbl.pack(side="left")
        self.mem_target_var = tk.StringVar(value=default_target)
        target_entry = ttk.Entry(r2, textvariable=self.mem_target_var, width=16)
        target_entry.pack(side="left", padx=6)
        target_entry.bind("<Return>", lambda _e: self.on_write_memory())

        for val in presets:
            ttk.Button(
                r2,
                text=f"{val:,}",
                width=9,
                command=lambda v=val: self.mem_target_var.set(str(v)),
            ).pack(side="left", padx=2)

        r3 = ttk.Frame(self.mod_box)
        r3.pack(fill="x", pady=(8, 0))
        self.lock_chk = ttk.Checkbutton(
            r3,
            variable=self.freeze_var,
            command=self.on_toggle_freeze,
        )
        self.lock_chk.pack(side="left")
        self.btn_write = ttk.Button(r3, command=self.on_write_memory)
        self.btn_write.pack(side="right")

        self.apply_language()

    def _label_name(self) -> str:
        return self.tr.t(self.name_key)

    def apply_language(self) -> None:
        name = self._label_name()
        self.proc_prefix_lbl.config(text=self.tr.t("proc_label"))
        self.scan_box.config(text=self.tr.t("scan_box_title", name=name))
        self.cur_val_lbl.config(text=self.tr.t("cur_val_label", name=name))
        self.btn_first.config(text=self.tr.t("btn_first_scan"))
        self.btn_next.config(text=self.tr.t("btn_next_scan"))
        self.btn_reset.config(text=self.tr.t("btn_reset"))
        self.mod_box.config(text=self.tr.t("write_box_title", name=name))
        self.target_val_lbl.config(text=self.tr.t("target_val_label", name=name))
        self.lock_chk.config(text=self.tr.t(self.lock_key))
        self.btn_write.config(text=self.tr.t("btn_write_mem"))
        if not self.candidates and not self.scanning:
            self.scan_info_lbl.config(text=self.tr.t(self.hint_key))
        self._refresh_proc_label(self.last_pid)

    def _refresh_proc_label(self, pid: Optional[int]) -> None:
        if pid:
            self.proc_status_lbl.config(
                text=self.tr.t("proc_running", pid=pid), foreground="#2e7d32"
            )
        else:
            self.proc_status_lbl.config(
                text=self.tr.t("proc_not_found"), foreground="#c62828"
            )

    def _on_scan_enter(self, _event) -> None:
        if self.candidates:
            self.on_next_scan()
        else:
            self.on_first_scan()

    def poll_tick(self, pid: Optional[int]) -> None:
        self.last_pid = pid
        self._refresh_proc_label(pid)
        if pid:
            if self.freeze_var.get() and self.candidates and self.freeze_value is not None:
                try:
                    with ProcessMemory(pid) as pm:
                        for addr in self.candidates[:20]:
                            pm.write_int32(addr, self.freeze_value)
                except OSError:
                    pass
        else:
            if self.freeze_var.get():
                self.freeze_var.set(False)
                self.freeze_value = None

    def _update_addr_list(self, pid: Optional[int] = None) -> None:
        self.addr_listbox.delete(0, tk.END)
        live_vals: List[Optional[int]] = []
        if pid and 0 < len(self.candidates) <= 20:
            try:
                with ProcessMemory(pid) as pm:
                    live_vals = [pm.read_int32(a) for a in self.candidates]
            except OSError:
                live_vals = []

        for idx, addr in enumerate(self.candidates[:50]):
            if idx < len(live_vals) and live_vals[idx] is not None:
                tag = self.tr.t("cur_val_tag", val=f"{live_vals[idx]:,}")
                self.addr_listbox.insert(tk.END, f"0x{addr:016X}    [{tag}]")
            else:
                self.addr_listbox.insert(tk.END, f"0x{addr:016X}")

        if len(self.candidates) > 50:
            self.addr_listbox.insert(
                tk.END,
                self.tr.t("more_addrs_hint", count=len(self.candidates) - 50),
            )

    def _set_scanning_ui(self, active: bool) -> None:
        self.scanning = active
        if active:
            self.btn_first.config(state="disabled")
            self.btn_next.config(state="disabled")
            self.btn_reset.config(state="disabled")
        else:
            self.btn_first.config(state="normal")
            self.btn_reset.config(state="normal")
            self.btn_next.config(state="normal" if self.candidates else "disabled")

    def _start_scan_worker(self, is_next: bool) -> None:
        if self.scanning:
            return
        if is_next and not self.candidates:
            return
        try:
            val = _parse_int_input(
                self.mem_scan_var.get(), self._label_name(), self.tr
            )
        except ValueError as exc:
            messagebox.showerror(self.tr.t("dlg_error"), str(exc))
            return

        pid = find_process_pid(TARGET_EXE)
        if not pid:
            messagebox.showwarning(self.tr.t("dlg_warn"), self.tr.t("err_no_process"))
            return

        self._set_scanning_ui(True)
        self.scan_info_lbl.config(
            text=self.tr.t("scanning_next" if is_next else "scanning_first")
        )
        prev_candidates = list(self.candidates)

        def worker():
            try:
                with ProcessMemory(pid) as pm:
                    found = (
                        pm.scan_next_int32(prev_candidates, val)
                        if is_next
                        else pm.scan_first_int32(val)
                    )
                self.after(0, lambda: self._on_scan_done(found, pid, None))
            except Exception as exc:
                self.after(0, lambda e=str(exc): self._on_scan_done([], pid, e))

        threading.Thread(target=worker, daemon=True).start()

    def on_first_scan(self) -> None:
        self._start_scan_worker(is_next=False)

    def on_next_scan(self) -> None:
        self._start_scan_worker(is_next=True)

    def _on_scan_done(
        self, found: List[int], pid: int, error: Optional[str]
    ) -> None:
        if error:
            self._set_scanning_ui(False)
            self.scan_info_lbl.config(text=self.tr.t("scan_err", err=error))
            messagebox.showerror(self.tr.t("err_scan_fail"), error)
            return

        self.candidates = found
        self._set_scanning_ui(False)
        self._update_addr_list(pid)
        if found:
            key = "scan_found_few" if len(found) <= 10 else "scan_found_many"
            self.scan_info_lbl.config(
                text=self.tr.t(key, count=len(found), name=self._label_name())
            )
        else:
            self.scan_info_lbl.config(text=self.tr.t("scan_none"))

    def on_reset_scan(self) -> None:
        if self.scanning:
            return
        self.candidates = []
        self.freeze_var.set(False)
        self.freeze_value = None
        self.addr_listbox.delete(0, tk.END)
        self.btn_next.config(state="disabled")
        self.scan_info_lbl.config(
            text=self.tr.t("scan_reset_msg", name=self._label_name())
        )

    def on_toggle_freeze(self) -> None:
        if self.freeze_var.get():
            if not self.candidates:
                self.freeze_var.set(False)
                messagebox.showwarning(
                    self.tr.t("dlg_warn"),
                    self.tr.t("err_need_scan_lock", name=self._label_name()),
                )
                return
            if len(self.candidates) > 20:
                self.freeze_var.set(False)
                messagebox.showwarning(
                    self.tr.t("dlg_warn"), self.tr.t("err_too_many_lock")
                )
                return
            try:
                self.freeze_value = _parse_int_input(
                    self.mem_target_var.get(), self._label_name(), self.tr
                )
            except ValueError as exc:
                self.freeze_var.set(False)
                messagebox.showerror(self.tr.t("dlg_error"), str(exc))
        else:
            self.freeze_value = None

    def on_write_memory(self) -> None:
        if not self.candidates:
            messagebox.showwarning(
                self.tr.t("dlg_warn"),
                self.tr.t("err_need_scan_write", name=self._label_name()),
            )
            return
        if len(self.candidates) > 20:
            if not messagebox.askyesno(
                self.tr.t("dlg_confirm"),
                self.tr.t("confirm_write_many", count=len(self.candidates)),
            ):
                return

        try:
            new_val = _parse_int_input(
                self.mem_target_var.get(), self._label_name(), self.tr
            )
        except ValueError as exc:
            messagebox.showerror(self.tr.t("dlg_error"), str(exc))
            return

        pid = find_process_pid(TARGET_EXE)
        if not pid:
            messagebox.showwarning(
                self.tr.t("dlg_warn"), self.tr.t("err_no_process_short")
            )
            return

        try:
            written = 0
            with ProcessMemory(pid) as pm:
                for addr in self.candidates[:20]:
                    if pm.write_int32(addr, new_val):
                        written += 1
            if self.freeze_var.get():
                self.freeze_value = new_val
            self._update_addr_list(pid)
            messagebox.showinfo(
                self.tr.t("dlg_success"),
                self.tr.t(
                    "msg_write_ok",
                    written=written,
                    name=self._label_name(),
                    val=f"{new_val:,}",
                ),
            )
        except Exception as exc:
            messagebox.showerror(self.tr.t("err_write_fail"), str(exc))


class MinigamePerfectPanel(ttk.Frame):
    """In-memory Mono hook controller for Thug Cleanup minigame skip and unstick."""

    def __init__(self, parent: tk.Widget, tr: Translator):
        super().__init__(parent, padding=10)
        self.tr = tr
        self.last_pid: Optional[int] = None
        self.last_status_key: str = "mg_hint_idle"
        self.last_status_color: str = "#555555"

        status_row = ttk.Frame(self)
        status_row.pack(fill="x", pady=(0, 8))
        self.proc_prefix_lbl = ttk.Label(status_row)
        self.proc_prefix_lbl.pack(side="left")
        self.proc_status_lbl = ttk.Label(
            status_row, font=("Microsoft YaHei UI", 9, "bold")
        )
        self.proc_status_lbl.pack(side="left", padx=6)

        self.info_box = ttk.LabelFrame(self, padding=10)
        self.info_box.pack(fill="x")
        self.info_body_lbl = ttk.Label(
            self.info_box, justify="left", foreground="#333333", wraplength=760
        )
        self.info_body_lbl.pack(anchor="w")

        self.ctrl_box = ttk.LabelFrame(self, padding=10)
        self.ctrl_box.pack(fill="x", pady=(10, 0))

        self.state_lbl = ttk.Label(
            self.ctrl_box,
            font=("Microsoft YaHei UI", 9),
            foreground=self.last_status_color,
        )
        self.state_lbl.pack(anchor="w", pady=(0, 8))

        btn_row = ttk.Frame(self.ctrl_box)
        btn_row.pack(fill="x")
        self.btn_skip = ttk.Button(btn_row, command=self.on_skip_and_win)
        self.btn_skip.pack(side="left", padx=(0, 8))
        self.btn_unstick = ttk.Button(btn_row, command=self.on_unstick)
        self.btn_unstick.pack(side="left", padx=(0, 8))
        self.btn_refresh_log = ttk.Button(btn_row, command=self.refresh_log)
        self.btn_refresh_log.pack(side="right")

        self.log_box = ttk.LabelFrame(self, padding=8)
        self.log_box.pack(fill="both", expand=True, pady=(10, 0))
        self.log_text = tk.Text(
            self.log_box, height=7, font=("Consolas", 8), state="disabled", wrap="none"
        )
        self.log_text.pack(side="left", fill="both", expand=True)
        log_sb = ttk.Scrollbar(self.log_box, orient="vertical", command=self.log_text.yview)
        log_sb.pack(side="right", fill="y")
        self.log_text.configure(yscrollcommand=log_sb.set)

        self.apply_language()

    def apply_language(self) -> None:
        self.proc_prefix_lbl.config(text=self.tr.t("proc_label"))
        self.info_box.config(text=self.tr.t("mg_info_title"))
        self.info_body_lbl.config(text=self.tr.t("mg_info_body"))
        self.ctrl_box.config(text=self.tr.t("mg_ctrl_title"))
        self.state_lbl.config(
            text=self.tr.t(self.last_status_key), foreground=self.last_status_color
        )
        self.btn_skip.config(text=self.tr.t("mg_btn_skip"))
        self.btn_unstick.config(text=self.tr.t("mg_btn_unstick"))
        self.btn_refresh_log.config(text=self.tr.t("mg_btn_refresh_log"))
        self.log_box.config(text=self.tr.t("mg_log_title"))
        self._refresh_proc_label(self.last_pid)
        self.refresh_log()

    def _refresh_proc_label(self, pid: Optional[int]) -> None:
        if pid:
            self.proc_status_lbl.config(
                text=self.tr.t("proc_running", pid=pid), foreground="#2e7d32"
            )
        else:
            self.proc_status_lbl.config(
                text=self.tr.t("proc_not_found"), foreground="#c62828"
            )

    def poll_tick(self, pid: Optional[int]) -> None:
        self.last_pid = pid
        self._refresh_proc_label(pid)

    def refresh_log(self) -> None:
        content = (
            MINIGAME_LOG.read_text(encoding="utf-8", errors="ignore")
            if MINIGAME_LOG.exists()
            else self.tr.t("mg_no_log")
        )
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.insert("1.0", content)
        self.log_text.config(state="disabled")

    def _invoke_action(
        self, method: str, status_key: str, status_color: str, dialog_key: str
    ) -> None:
        pid = find_process_pid(TARGET_EXE)
        if not pid:
            messagebox.showwarning(self.tr.t("dlg_warn"), self.tr.t("err_no_process"))
            return
        dll_path = _ensure_minigame_dll()
        if not dll_path.exists():
            messagebox.showerror(
                self.tr.t("dlg_error"),
                self.tr.t("err_missing_dll", path=dll_path),
            )
            return
        try:
            ok = invoke_managed_method(
                pid, dll_path, "NTRTrainer", "Loader", method
            )
        except Exception as exc:
            messagebox.showerror(self.tr.t("err_op_fail"), str(exc))
            return

        if ok != 1:
            messagebox.showerror(self.tr.t("err_op_fail"), self.tr.t("err_inject_fail"))
            return

        self.last_status_key = status_key
        self.last_status_color = status_color
        self.state_lbl.config(text=self.tr.t(status_key), foreground=status_color)
        self.after(300, self.refresh_log)
        messagebox.showinfo(self.tr.t("dlg_success"), self.tr.t(dialog_key))

    def on_skip_and_win(self) -> None:
        self._invoke_action(
            "SkipAndWin", "mg_skip_ok_status", "#2e7d32", "mg_skip_ok_dialog"
        )

    def on_unstick(self) -> None:
        self._invoke_action(
            "Unstick", "mg_unstick_ok_status", "#1565c0", "mg_unstick_ok_dialog"
        )


class TrainerApp(tk.Tk):
    def __init__(self, lang: str = "zh"):
        super().__init__()
        self.tr = Translator(lang)
        self.geometry("860x700")
        self.minsize(680, 540)

        self.save_dir: Path = DEFAULT_SAVE_DIR
        self.slots: List[SaveSlotInfo] = []

        self._build_ui()
        self.apply_language()
        self.refresh_saves()
        self.bind("<Configure>", self._on_window_resize)
        self._poll_process()

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        if "vista" in style.theme_names():
            style.theme_use("vista")

        header = ttk.Frame(self, padding=(12, 10, 12, 4))
        header.pack(fill="x")

        title_col = ttk.Frame(header)
        title_col.pack(side="left", fill="x", expand=True)
        self.header_title_lbl = ttk.Label(
            title_col, font=("Microsoft YaHei UI", 13, "bold")
        )
        self.header_title_lbl.pack(anchor="w")
        self.ai_badge_lbl = ttk.Label(
            title_col,
            foreground="#2e7d32",
            font=("Microsoft YaHei UI", 8, "bold"),
        )
        self.ai_badge_lbl.pack(anchor="w", pady=(2, 0))

        lang_col = ttk.Frame(header)
        lang_col.pack(side="right", anchor="n")
        lang_row = ttk.Frame(lang_col)
        lang_row.pack(anchor="e")
        self.lang_lbl = ttk.Label(lang_row, font=("Microsoft YaHei UI", 9))
        self.lang_lbl.pack(side="left", padx=(0, 6))
        self.lang_var = tk.StringVar(value=LABEL_BY_LANG_CODE[self.tr.lang])
        self.lang_combo = ttk.Combobox(
            lang_row,
            textvariable=self.lang_var,
            values=[label for _, label in LANG_OPTIONS],
            state="readonly",
            width=27,
        )
        self.lang_combo.pack(side="left")
        self.lang_combo.bind("<<ComboboxSelected>>", self.on_language_changed)

        self.author_link_lbl = ttk.Label(
            lang_col,
            foreground="#1565c0",
            cursor="hand2",
            font=("Microsoft YaHei UI", 8, "underline"),
        )
        self.author_link_lbl.pack(anchor="e", pady=(4, 0))
        self.author_link_lbl.bind("<Button-1>", self.open_author_homepage)
        self.author_link_lbl.bind(
            "<Enter>", lambda _e: self.author_link_lbl.config(foreground="#0d47a1")
        )
        self.author_link_lbl.bind(
            "<Leave>", lambda _e: self.author_link_lbl.config(foreground="#1565c0")
        )

        # Prominent educational-use & AI-authorship banner (packed top before notebook)
        banner_frame = tk.Frame(
            self,
            bg="#fff3cd",
            highlightbackground="#f0c36d",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        banner_frame.pack(side="top", fill="x", padx=12, pady=(4, 2))
        self.footer_ai_lbl = tk.Label(
            banner_frame,
            bg="#fff3cd",
            fg="#7a4f01",
            font=("Microsoft YaHei UI", 9, "bold"),
            justify="left",
            anchor="w",
            wraplength=800,
        )
        self.footer_ai_lbl.pack(fill="x", anchor="w")

        # Pack footer bottom BEFORE expanding notebook so it never gets pushed off-screen
        footer_frame = ttk.Frame(self, padding=(12, 0, 12, 8))
        footer_frame.pack(side="bottom", fill="x")
        self.footer_lbl = ttk.Label(
            footer_frame,
            foreground="#666666",
            font=("Microsoft YaHei UI", 8),
            justify="left",
            wraplength=800,
        )
        self.footer_lbl.pack(anchor="w")

        self.notebook = ttk.Notebook(self, padding=(10, 6, 10, 6))
        self.notebook.pack(fill="both", expand=True)

        self.tab_save = ttk.Frame(self.notebook, padding=10)
        self.mem_gold_panel = MemoryScannerPanel(
            self.notebook,
            tr=self.tr,
            name_key="mem_gold_name",
            default_target="999999",
            presets=(9999, 99999, 999999),
            lock_key="mem_gold_lock",
            hint_key="mem_gold_hint",
        )
        self.mem_stamina_panel = MemoryScannerPanel(
            self.notebook,
            tr=self.tr,
            name_key="mem_stamina_name",
            default_target="200",
            presets=(200, 999, 9999),
            lock_key="mem_stamina_lock",
            hint_key="mem_stamina_hint",
        )
        self.minigame_panel = MinigamePerfectPanel(self.notebook, tr=self.tr)

        self.notebook.add(self.tab_save, text="")
        self.notebook.add(self.mem_gold_panel, text="")
        self.notebook.add(self.mem_stamina_panel, text="")
        self.notebook.add(self.minigame_panel, text="")

        self._build_save_tab()

    def _build_save_tab(self) -> None:
        self.save_tip_lbl = ttk.Label(
            self.tab_save, foreground="#444444", justify="left", wraplength=760
        )
        self.save_tip_lbl.pack(anchor="w", pady=(0, 8))

        list_frame = ttk.Frame(self.tab_save)
        list_frame.pack(fill="both", expand=True)

        cols = ("file", "scene", "gold", "stamina", "mtime")
        self.save_tree = ttk.Treeview(
            list_frame, columns=cols, show="headings", height=6, selectmode="browse"
        )
        self.save_tree.column("file", width=110)
        self.save_tree.column("scene", width=130)
        self.save_tree.column("gold", width=105, anchor="e")
        self.save_tree.column("stamina", width=115, anchor="center")
        self.save_tree.column("mtime", width=155, anchor="center")
        self.save_tree.pack(side="left", fill="both", expand=True)

        sb = ttk.Scrollbar(list_frame, orient="vertical", command=self.save_tree.yview)
        sb.pack(side="right", fill="y")
        self.save_tree.configure(yscrollcommand=sb.set)

        self.gold_ctrl = ttk.LabelFrame(self.tab_save, padding=8)
        self.gold_ctrl.pack(fill="x", pady=(8, 0))
        gr = ttk.Frame(self.gold_ctrl)
        gr.pack(fill="x")
        self.save_gold_lbl = ttk.Label(gr)
        self.save_gold_lbl.pack(side="left")
        self.save_gold_var = tk.StringVar(value="999999")
        gold_entry = ttk.Entry(gr, textvariable=self.save_gold_var, width=15)
        gold_entry.pack(side="left", padx=(6, 8))
        gold_entry.bind("<Return>", lambda _e: self.apply_save_gold())
        for val in (9999, 99999, 999999):
            ttk.Button(
                gr,
                text=f"{val:,}",
                width=9,
                command=lambda v=val: self.save_gold_var.set(str(v)),
            ).pack(side="left", padx=2)
        self.save_gold_btn = ttk.Button(gr, command=self.apply_save_gold)
        self.save_gold_btn.pack(side="right")

        self.stam_ctrl = ttk.LabelFrame(self.tab_save, padding=8)
        self.stam_ctrl.pack(fill="x", pady=(8, 0))
        sr = ttk.Frame(self.stam_ctrl)
        sr.pack(fill="x")
        self.save_stam_lbl = ttk.Label(sr)
        self.save_stam_lbl.pack(side="left")
        self.save_stamina_var = tk.StringVar(value="99999")
        stam_entry = ttk.Entry(sr, textvariable=self.save_stamina_var, width=15)
        stam_entry.pack(side="left", padx=(6, 8))
        stam_entry.bind("<Return>", lambda _e: self.apply_save_stamina())
        for val in (999, 9999, 99999):
            ttk.Button(
                sr,
                text=f"{val:,}",
                width=9,
                command=lambda v=val: self.save_stamina_var.set(str(v)),
            ).pack(side="left", padx=2)
        self.save_stam_btn = ttk.Button(sr, command=self.apply_save_stamina)
        self.save_stam_btn.pack(side="right")

        bottom = ttk.Frame(self.tab_save)
        bottom.pack(fill="x", pady=(10, 0))
        self.btn_refresh = ttk.Button(bottom, command=self.refresh_saves)
        self.btn_refresh.pack(side="left")
        self.btn_choose_dir = ttk.Button(bottom, command=self.choose_save_dir)
        self.btn_choose_dir.pack(side="left", padx=(6, 0))
        self.btn_open_dir = ttk.Button(bottom, command=self.open_save_dir)
        self.btn_open_dir.pack(side="left", padx=(6, 0))
        self.btn_restore = ttk.Button(bottom, command=self.restore_selected_backup)
        self.btn_restore.pack(side="right")

    def _on_window_resize(self, event) -> None:
        if event.widget is not self:
            return
        w = max(360, event.width - 56)
        inner_w = max(320, event.width - 96)
        self.footer_ai_lbl.config(wraplength=w)
        self.footer_lbl.config(wraplength=w)
        self.save_tip_lbl.config(wraplength=inner_w)
        self.mem_gold_panel.scan_info_lbl.config(wraplength=inner_w)
        self.mem_stamina_panel.scan_info_lbl.config(wraplength=inner_w)
        self.minigame_panel.info_body_lbl.config(wraplength=inner_w)

    def open_author_homepage(self, _event=None) -> None:
        webbrowser.open_new_tab(GITHUB_HOMEPAGE)

    def on_language_changed(self, _event=None) -> None:
        code = LANG_CODE_BY_LABEL.get(self.lang_var.get(), "zh")
        self.set_language(code)

    def set_language(self, lang_code: str) -> None:
        self.tr.set_lang(lang_code)
        self.lang_var.set(LABEL_BY_LANG_CODE[self.tr.lang])
        self.apply_language()

    def apply_language(self) -> None:
        self.title(self.tr.t("window_title"))
        self.header_title_lbl.config(text=self.tr.t("app_title"))
        self.ai_badge_lbl.config(text=self.tr.t("ai_badge"))
        self.author_link_lbl.config(text=self.tr.t("author_home"))
        self.lang_lbl.config(text=self.tr.t("lang_label"))

        self.notebook.tab(self.tab_save, text=self.tr.t("tab_save"))
        self.notebook.tab(self.mem_gold_panel, text=self.tr.t("tab_mem_gold"))
        self.notebook.tab(self.mem_stamina_panel, text=self.tr.t("tab_mem_stamina"))
        self.notebook.tab(self.minigame_panel, text=self.tr.t("tab_minigame"))

        self.save_tip_lbl.config(text=self.tr.t("save_tip"))
        self.save_tree.heading("file", text=self.tr.t("col_file"))
        self.save_tree.heading("scene", text=self.tr.t("col_scene"))
        self.save_tree.heading("gold", text=self.tr.t("col_gold"))
        self.save_tree.heading("stamina", text=self.tr.t("col_stamina"))
        self.save_tree.heading("mtime", text=self.tr.t("col_mtime"))

        self.gold_ctrl.config(text=self.tr.t("save_gold_box"))
        self.save_gold_lbl.config(text=self.tr.t("save_gold_label"))
        self.save_gold_btn.config(text=self.tr.t("save_gold_btn"))

        self.stam_ctrl.config(text=self.tr.t("save_stam_box"))
        self.save_stam_lbl.config(text=self.tr.t("save_stam_label"))
        self.save_stam_btn.config(text=self.tr.t("save_stam_btn"))

        self.btn_refresh.config(text=self.tr.t("btn_refresh_saves"))
        self.btn_choose_dir.config(text=self.tr.t("btn_choose_dir"))
        self.btn_open_dir.config(text=self.tr.t("btn_open_dir"))
        self.btn_restore.config(text=self.tr.t("btn_restore_bak"))

        self.footer_lbl.config(text=self.tr.t("footer_save_dir", path=self.save_dir))
        self.footer_ai_lbl.config(text=self.tr.t("footer_ai_note"))

        self.mem_gold_panel.apply_language()
        self.mem_stamina_panel.apply_language()
        self.minigame_panel.apply_language()

    def _poll_process(self) -> None:
        pid = find_process_pid(TARGET_EXE)
        self.mem_gold_panel.poll_tick(pid)
        self.mem_stamina_panel.poll_tick(pid)
        self.minigame_panel.poll_tick(pid)
        self.after(500, self._poll_process)

    def refresh_saves(self) -> None:
        for row in self.save_tree.get_children():
            self.save_tree.delete(row)
        self.slots = list_save_slots(self.save_dir)
        for idx, slot in enumerate(self.slots):
            stam_str = (
                f"{slot.current_stamina} / {slot.max_stamina}"
                if slot.current_stamina is not None
                else "-"
            )
            self.save_tree.insert(
                "",
                "end",
                iid=str(idx),
                values=(
                    slot.filename,
                    slot.scene,
                    f"{slot.gold:,}",
                    stam_str,
                    slot.modified_time,
                ),
            )
        if self.slots:
            self.save_tree.selection_set("0")

    def choose_save_dir(self) -> None:
        chosen = filedialog.askdirectory(
            title=self.tr.t("dlg_choose_save_dir"),
            initialdir=str(self.save_dir if self.save_dir.exists() else Path.home()),
        )
        if chosen:
            self.save_dir = Path(chosen)
            self.footer_lbl.config(text=self.tr.t("footer_save_dir", path=self.save_dir))
            self.refresh_saves()

    def open_save_dir(self) -> None:
        if not self.save_dir.exists():
            messagebox.showwarning(
                self.tr.t("dlg_warn"),
                self.tr.t("err_dir_not_exist", path=self.save_dir),
            )
            return
        os.startfile(str(self.save_dir))

    def _get_selected_slot(self) -> Optional[SaveSlotInfo]:
        sel = self.save_tree.selection()
        if not sel:
            messagebox.showwarning(self.tr.t("dlg_warn"), self.tr.t("err_select_slot"))
            return None
        return self.slots[int(sel[0])]

    def restore_selected_backup(self) -> None:
        slot = self._get_selected_slot()
        if not slot:
            return
        backups = list_backups(BACKUP_DIR, slot.path.stem)
        if not backups:
            messagebox.showinfo(
                self.tr.t("dlg_info"),
                self.tr.t("msg_no_backup", filename=slot.filename),
            )
            return
        chosen = filedialog.askopenfilename(
            title=self.tr.t("dlg_choose_backup", filename=slot.filename),
            initialdir=str(BACKUP_DIR),
            initialfile=backups[0].name,
            filetypes=[
                (self.tr.t("ftype_bak"), "*.bak"),
                (self.tr.t("ftype_all"), "*.*"),
            ],
        )
        if not chosen:
            return
        bak_path = Path(chosen)
        if not messagebox.askyesno(
            self.tr.t("dlg_confirm"),
            self.tr.t("confirm_restore", bak=bak_path.name, filename=slot.filename),
        ):
            return
        try:
            restore_backup(bak_path, slot.path)
        except Exception as exc:
            messagebox.showerror(self.tr.t("err_restore_fail"), str(exc))
            return
        self.refresh_saves()
        messagebox.showinfo(
            self.tr.t("dlg_success"),
            self.tr.t("msg_restore_ok", filename=slot.filename),
        )

    def apply_save_gold(self) -> None:
        slot = self._get_selected_slot()
        if not slot:
            return
        try:
            new_gold = _parse_int_input(
                self.save_gold_var.get(), self.tr.t("field_gold"), self.tr
            )
        except ValueError as exc:
            messagebox.showerror(self.tr.t("dlg_error"), str(exc))
            return

        try:
            backup_path = modify_save_gold(slot.path, new_gold, BACKUP_DIR)
        except Exception as exc:
            messagebox.showerror(self.tr.t("err_mod_fail"), str(exc))
            return

        self.refresh_saves()
        messagebox.showinfo(
            self.tr.t("dlg_success"),
            self.tr.t(
                "msg_save_gold_ok",
                filename=slot.filename,
                val=f"{new_gold:,}",
                bak=backup_path,
            ),
        )

    def apply_save_stamina(self) -> None:
        slot = self._get_selected_slot()
        if not slot:
            return
        try:
            new_stam = _parse_int_input(
                self.save_stamina_var.get(), self.tr.t("field_stamina"), self.tr
            )
        except ValueError as exc:
            messagebox.showerror(self.tr.t("dlg_error"), str(exc))
            return

        try:
            backup_path = modify_save_stamina(
                slot.path, new_stam, BACKUP_DIR, update_max=True
            )
        except Exception as exc:
            messagebox.showerror(self.tr.t("err_mod_fail"), str(exc))
            return

        self.refresh_saves()
        messagebox.showinfo(
            self.tr.t("dlg_success"),
            self.tr.t(
                "msg_save_stam_ok",
                filename=slot.filename,
                val=f"{new_stam:,}",
                bak=backup_path,
            ),
        )


if __name__ == "__main__":
    _enable_dpi_awareness()
    app = TrainerApp()
    app.mainloop()
