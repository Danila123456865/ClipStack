"""ClipStack: a small local clipboard history manager for Windows."""
from __future__ import annotations

import ctypes
import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime
import pyperclip

from storage import ClipStore


BG = "#10141c"
SIDEBAR = "#151b26"
PANEL = "#1a2230"
PANEL_ALT = "#202a3a"
BORDER = "#2d394b"
TEXT = "#edf2f8"
MUTED = "#96a4b8"
ACCENT = "#76a9fa"
ACCENT_HOVER = "#91baff"
GREEN = "#5bd6a2"
DANGER = "#ff7777"
APP_ID = "Danila.ClipStack.DesktopApp"


def _resource_path(relative_path: str) -> Path:
    """Resolve bundled assets both in source mode and in a PyInstaller build."""
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / relative_path


def _enable_windows_dpi_awareness() -> None:
    """Ask Windows for per-monitor DPI coordinates before Tk creates a window."""
    if sys.platform != "win32":
        return
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        return
    except (AttributeError, OSError):
        pass
    try:
        # Fallback for older Windows versions.
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        pass


def _set_windows_app_id() -> None:
    """Give Windows a stable app identity so the taskbar uses ClipStack branding."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except (AttributeError, OSError):
            pass


class ClipStackApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.store = ClipStore()
        self.mode = "all"
        self.selected_id: int | None = None
        self.paused = False
        self.last_clipboard = self._read_clipboard()
        self._build_window()
        self._refresh()
        self.root.after(700, self._poll_clipboard)

    def _build_window(self) -> None:
        self.root.title("ClipStack")
        icon_path = _resource_path("assets/clipstack.ico")
        if icon_path.is_file():
            try:
                # On Windows this sets the window icon shown in the title bar and taskbar.
                self.root.iconbitmap(default=str(icon_path))
                self.root.iconbitmap(str(icon_path))
            except tk.TclError:
                pass
        # Start maximized so the workspace does not look cramped on modern displays.
        # The geometry is the fallback if the window manager cannot maximize Tk.
        self.root.geometry("1440x900")
        self.root.minsize(1000, 650)
        try:
            self.root.state("zoomed")
        except tk.TclError:
            pass
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT,
            rowheight=44, borderwidth=0, font=("Segoe UI", 11)
        )
        style.configure(
            "Treeview.Heading", background=PANEL_ALT, foreground=MUTED,
            relief="flat", font=("Segoe UI Semibold", 9)
        )
        style.map("Treeview", background=[("selected", "#29466c")], foreground=[("selected", TEXT)])
        style.configure("Vertical.TScrollbar", background=PANEL_ALT, troughcolor=PANEL, bordercolor=PANEL)
        style.configure("TCombobox", fieldbackground=PANEL_ALT, background=PANEL_ALT, foreground=TEXT, arrowcolor=TEXT)

        outer = tk.Frame(self.root, bg=BG)
        outer.pack(fill="both", expand=True)

        sidebar = tk.Frame(outer, bg=SIDEBAR, width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=SIDEBAR)
        brand.pack(fill="x", padx=22, pady=(25, 28))
        tk.Label(brand, text="▣  ClipStack", bg=SIDEBAR, fg=TEXT,
                 font=("Segoe UI Semibold", 21)).pack(anchor="w")
        tk.Label(brand, text="YOUR CLIPBOARD, ORGANIZED", bg=SIDEBAR, fg=MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(5, 0))

        self.nav_buttons: dict[str, tk.Button] = {}
        self.category_nav_buttons: dict[str, tk.Button] = {}
        self._nav_button(sidebar, "all", "▤   Все записи")
        self._nav_button(sidebar, "favorites", "★   Избранное")
        self._nav_button(sidebar, "today", "◷   Сегодня")

        tk.Label(sidebar, text="КАТЕГОРИИ", bg=SIDEBAR, fg=MUTED,
                 font=("Segoe UI Semibold", 8)).pack(anchor="w", padx=22, pady=(27, 8))
        self.category_frame = tk.Frame(sidebar, bg=SIDEBAR)
        self.category_frame.pack(fill="x", padx=10)
        self._refresh_categories()

        bottom = tk.Frame(sidebar, bg=SIDEBAR)
        bottom.pack(side="bottom", fill="x", padx=18, pady=18)
        tk.Label(bottom, text="LOCAL STORAGE", bg=SIDEBAR, fg=GREEN,
                 font=("Segoe UI Semibold", 8)).pack(anchor="w")
        tk.Label(bottom, text="Данные остаются на этом ПК", bg=SIDEBAR, fg=MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 0))

        content = tk.Frame(outer, bg=BG)
        content.pack(side="left", fill="both", expand=True, padx=25, pady=22)

        header = tk.Frame(content, bg=BG)
        header.pack(fill="x", pady=(0, 18))
        heading = tk.Frame(header, bg=BG)
        heading.pack(side="left", fill="x", expand=True)
        tk.Label(heading, text="Clipboard history", bg=BG, fg=TEXT,
                 font=("Segoe UI Semibold", 25)).pack(anchor="w")
        self.count_label = tk.Label(heading, text="Ваши скопированные фрагменты", bg=BG, fg=MUTED,
                                    font=("Segoe UI", 9))
        self.count_label.pack(anchor="w", pady=(4, 0))

        actions = tk.Frame(header, bg=BG)
        actions.pack(side="right", anchor="n")
        self.pause_button = self._button(actions, "Ⅱ  Пауза", self._toggle_pause, secondary=True)
        self.pause_button.pack(side="left", padx=(0, 8))
        self._button(actions, "+  Добавить", self._add_note).pack(side="left")

        toolbar = tk.Frame(content, bg=BG)
        toolbar.pack(fill="x", pady=(0, 14))
        search_wrap = tk.Frame(toolbar, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        search_wrap.pack(side="left", fill="x", expand=True, ipady=1)
        tk.Label(search_wrap, text="⌕", bg=PANEL, fg=MUTED, font=("Segoe UI", 17)).pack(side="left", padx=(12, 4))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh())
        search = tk.Entry(search_wrap, textvariable=self.search_var, bg=PANEL, fg=TEXT,
                          insertbackground=TEXT, relief="flat", font=("Segoe UI", 10))
        search.pack(side="left", fill="x", expand=True, ipady=10, padx=(2, 10))
        search.insert(0, "")
        tk.Label(toolbar, text="Ctrl+F", bg=BG, fg=MUTED, font=("Segoe UI", 8)).pack(side="left", padx=12)
        self.root.bind_all("<Control-f>", lambda _event: (search.focus_set(), "break"))

        body = tk.Frame(content, bg=BG)
        body.pack(fill="both", expand=True)
        list_panel = tk.Frame(body, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        list_panel.pack(side="left", fill="both", expand=True)
        tk.Label(list_panel, text="  ПОСЛЕДНИЕ ФРАГМЕНТЫ", bg=PANEL, fg=MUTED,
                 font=("Segoe UI Semibold", 8), anchor="w").pack(fill="x", pady=(12, 8))
        tree_frame = tk.Frame(list_panel, bg=PANEL)
        tree_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.tree = ttk.Treeview(tree_frame, columns=("content", "category", "date"), show="headings", selectmode="browse")
        self.tree.heading("content", text="СОДЕРЖИМОЕ")
        self.tree.heading("category", text="ТИП")
        self.tree.heading("date", text="ДАТА")
        self.tree.column("content", width=350, minwidth=160, stretch=True)
        self.tree.column("category", width=90, minwidth=70, stretch=False, anchor="center")
        self.tree.column("date", width=105, minwidth=90, stretch=False, anchor="center")
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>", lambda _event: self._copy_selected())

        detail = tk.Frame(body, bg=PANEL, width=310, highlightbackground=BORDER, highlightthickness=1)
        detail.pack(side="left", fill="y", padx=(14, 0))
        detail.pack_propagate(False)
        detail_header = tk.Frame(detail, bg=PANEL)
        detail_header.pack(fill="x", padx=16, pady=(15, 8))
        tk.Label(detail_header, text="ПРЕДПРОСМОТР", bg=PANEL, fg=MUTED,
                 font=("Segoe UI Semibold", 8)).pack(side="left")
        self.favorite_button = self._button(detail_header, "☆", self._toggle_favorite, secondary=True, compact=True)
        self.favorite_button.pack(side="right")

        self.preview = tk.Text(detail, bg=PANEL_ALT, fg=TEXT, insertbackground=TEXT,
                               relief="flat", wrap="word", padx=12, pady=12,
                               font=("Consolas", 10), state="disabled")
        self.preview.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        meta = tk.Frame(detail, bg=PANEL)
        meta.pack(fill="x", padx=14, pady=(0, 8))
        tk.Label(meta, text="Категория", bg=PANEL, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w")
        self.category_var = tk.StringVar(value="General")
        self.category_combo = ttk.Combobox(meta, textvariable=self.category_var, values=["General", "Code", "Link", "Note"], state="normal")
        self.category_combo.pack(fill="x", pady=(4, 0))
        self.category_combo.bind("<<ComboboxSelected>>", lambda _event: self._save_category())
        self.category_combo.bind("<FocusOut>", lambda _event: self._save_category())

        detail_actions = tk.Frame(detail, bg=PANEL)
        detail_actions.pack(fill="x", padx=14, pady=(4, 15))
        self._button(detail_actions, "Копировать", self._copy_selected).pack(fill="x", pady=(0, 7))
        self._button(detail_actions, "Удалить запись", self._delete_selected, danger=True).pack(fill="x")

        footer = tk.Frame(content, bg=BG)
        footer.pack(fill="x", pady=(10, 0))
        self.status_label = tk.Label(footer, text="Мониторинг буфера обмена включён", bg=BG, fg=GREEN,
                                     font=("Segoe UI", 8))
        self.status_label.pack(side="left")
        self._button(footer, "Очистить историю", self._clear_history, secondary=True, compact=True).pack(side="right")

    def _nav_button(self, parent: tk.Widget, mode: str, label: str, category: bool = False) -> None:
        button = tk.Button(parent, text=label, command=lambda: self._set_mode(mode),
                           anchor="w", relief="flat", bd=0, padx=13, pady=10,
                           bg=SIDEBAR, fg=MUTED, activebackground=PANEL_ALT,
                           activeforeground=TEXT, font=("Segoe UI", 10), cursor="hand2")
        button.pack(fill="x", padx=8, pady=2)
        if category:
            self.category_nav_buttons[mode] = button
        else:
            self.nav_buttons[mode] = button

    def _button(self, parent: tk.Widget, label: str, command, secondary: bool = False,
                danger: bool = False, compact: bool = False) -> tk.Button:
        bg = PANEL_ALT if secondary else ("#542f38" if danger else ACCENT)
        fg = DANGER if danger else (TEXT if secondary else "#0c1726")
        return tk.Button(parent, text=label, command=command, relief="flat", bd=0,
                         bg=bg, fg=fg, activebackground=(BORDER if secondary else ACCENT_HOVER),
                         activeforeground=fg, padx=(9 if compact else 13),
                         pady=(6 if compact else 9), font=("Segoe UI Semibold", 9), cursor="hand2")

    def _refresh_categories(self) -> None:
        for child in self.category_frame.winfo_children():
            child.destroy()
        self.category_nav_buttons.clear()
        for category in self.store.categories():
            self._nav_button(self.category_frame, f"category:{category}", f"#   {category}", category=True)

    def _set_mode(self, mode: str) -> None:
        self.mode = mode
        self._refresh()

    def _refresh(self) -> None:
        for mode, button in self.nav_buttons.items():
            button.configure(bg=PANEL_ALT if self.mode == mode else SIDEBAR,
                             fg=TEXT if self.mode == mode else MUTED)
        for key, button in self.category_nav_buttons.items():
            active = self.mode == key
            button.configure(bg=PANEL_ALT if active else SIDEBAR,
                             fg=TEXT if active else MUTED)
        rows = self.store.list(self.search_var.get() if hasattr(self, "search_var") else "", self.mode)
        self.tree.delete(*self.tree.get_children())
        self._row_to_id: dict[str, int] = {}
        for row in rows:
            preview = row["content"].replace("\n", " ↵ ").replace("\r", "")
            if len(preview) > 85:
                preview = preview[:82] + "…"
            if row["is_favorite"]:
                preview = "★  " + preview
            try:
                created = datetime.fromisoformat(row["created_at"]).astimezone().strftime("%H:%M" if datetime.fromisoformat(row["created_at"]).date() == datetime.now().date() else "%d.%m.%y")
            except ValueError:
                created = row["created_at"][:16]
            item = self.tree.insert("", "end", values=(preview, row["category"], created))
            self._row_to_id[item] = row["id"]
        self.count_label.configure(text=f"{len(rows)} записей в этом разделе")
        self._refresh_categories()
        if self.selected_id and self.store.get(self.selected_id):
            self._show_preview(self.selected_id)
        else:
            self.selected_id = None
            self._show_empty_preview()

    def _on_select(self, _event=None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        self.selected_id = self._row_to_id.get(selected[0])
        if self.selected_id is not None:
            self._show_preview(self.selected_id)

    def _show_preview(self, clip_id: int) -> None:
        row = self.store.get(clip_id)
        if not row:
            self._show_empty_preview()
            return
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", row["content"])
        self.preview.configure(state="disabled")
        self.favorite_button.configure(text="★" if row["is_favorite"] else "☆")
        self.category_var.set(row["category"])

    def _show_empty_preview(self) -> None:
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", "Выбери запись, чтобы посмотреть её содержимое.\n\nДвойной щелчок по строке — быстрое копирование.")
        self.preview.configure(state="disabled")
        self.favorite_button.configure(text="☆")
        self.category_var.set("General")

    def _read_clipboard(self) -> str:
        try:
            value = pyperclip.paste()
            return value if isinstance(value, str) else ""
        except Exception:
            return ""

    def _poll_clipboard(self) -> None:
        if not self.paused:
            value = self._read_clipboard()
            if value and value != self.last_clipboard and len(value) <= 50000:
                self.last_clipboard = value
                self.store.add(value)
                self._refresh()
                self.status_label.configure(text="Новая запись сохранена", fg=GREEN)
        self.root.after(700, self._poll_clipboard)

    def _toggle_pause(self) -> None:
        self.paused = not self.paused
        if self.paused:
            self.pause_button.configure(text="▶  Продолжить")
            self.status_label.configure(text="Пауза — буфер обмена не записывается", fg="#f3c76b")
        else:
            self.last_clipboard = self._read_clipboard()
            self.pause_button.configure(text="Ⅱ  Пауза")
            self.status_label.configure(text="Мониторинг буфера обмена включён", fg=GREEN)

    def _copy_selected(self) -> None:
        if self.selected_id is None:
            return
        row = self.store.get(self.selected_id)
        if not row:
            return
        try:
            pyperclip.copy(row["content"])
            self.last_clipboard = row["content"]
            self.status_label.configure(text="Скопировано в буфер обмена", fg=GREEN)
        except Exception as error:
            messagebox.showerror("ClipStack", f"Не удалось скопировать текст:\n{error}")

    def _toggle_favorite(self) -> None:
        if self.selected_id is None:
            return
        row = self.store.get(self.selected_id)
        if row:
            self.store.set_favorite(self.selected_id, not bool(row["is_favorite"]))
            self._refresh()
            self.status_label.configure(text="Избранное обновлено", fg=GREEN)

    def _save_category(self) -> None:
        if self.selected_id is None:
            return
        row = self.store.get(self.selected_id)
        category = self.category_var.get().strip() or "General"
        if row and row["category"] != category:
            self.store.set_category(self.selected_id, category)
            self._refresh()

    def _delete_selected(self) -> None:
        if self.selected_id is None:
            return
        if messagebox.askyesno("Удалить запись", "Удалить выбранный фрагмент из истории?"):
            self.store.delete(self.selected_id)
            self.selected_id = None
            self._refresh()
            self.status_label.configure(text="Запись удалена", fg=GREEN)

    def _clear_history(self) -> None:
        if messagebox.askyesno("Очистить историю", "Удалить все сохранённые фрагменты? Это действие нельзя отменить."):
            self.store.clear()
            self.selected_id = None
            self._refresh()
            self.status_label.configure(text="История очищена", fg=GREEN)

    def _add_note(self) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить фрагмент")
        dialog.geometry("560x410")
        dialog.configure(bg=PANEL)
        dialog.transient(self.root)
        dialog.grab_set()
        tk.Label(dialog, text="Новый фрагмент", bg=PANEL, fg=TEXT,
                 font=("Segoe UI Semibold", 16)).pack(anchor="w", padx=18, pady=(18, 8))
        editor = tk.Text(dialog, bg=PANEL_ALT, fg=TEXT, insertbackground=TEXT,
                         relief="flat", wrap="word", padx=10, pady=10,
                         font=("Segoe UI", 10), height=9)
        editor.pack(fill="both", expand=True, padx=18, pady=6)
        category_var = tk.StringVar(value="Note")
        row = tk.Frame(dialog, bg=PANEL)
        row.pack(fill="x", padx=18, pady=12)
        ttk.Combobox(row, textvariable=category_var, values=["Note", "Code", "Link", "General"], width=14).pack(side="left")

        def save() -> None:
            content = editor.get("1.0", "end-1c")
            if not content.strip():
                messagebox.showinfo("ClipStack", "Сначала введи текст.", parent=dialog)
                return
            self.store.add(content, category_var.get())
            dialog.destroy()
            self.mode = "all"
            self.selected_id = None
            self._refresh()
            self.status_label.configure(text="Фрагмент добавлен", fg=GREEN)

        self._button(row, "Сохранить", save).pack(side="right")
        editor.focus_set()

    def _on_close(self) -> None:
        self.root.destroy()


def main() -> None:
    # Windows DPI and taskbar identity must be configured before creating Tk.
    _enable_windows_dpi_awareness()
    _set_windows_app_id()
    root = tk.Tk()
    try:
        # Make typography and controls slightly larger without changing the user's
        # Windows display settings. Tk also follows the monitor's native DPI.
        try:
            current_scale = float(root.tk.call("tk", "scaling"))
            root.tk.call("tk", "scaling", current_scale * 1.08)
        except (tk.TclError, ValueError):
            pass
        ClipStackApp(root)
    except Exception as error:
        messagebox.showerror("ClipStack — ошибка запуска", str(error))
        root.destroy()
        raise
    root.mainloop()


if __name__ == "__main__":
    main()
