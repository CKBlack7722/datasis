from __future__ import annotations

import logging
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
import pandas as pd

from datasis_checker import (
    CheckOptions,
    build_auto_check_plan,
    check_auto_folder,
    prepare_processed_folder,
    write_csv,
)
from datasis_runtime import APP_VERSION, configure_logging, default_user_folder

LOGGER = logging.getLogger(__name__)

FONT_FAMILY = "Microsoft JhengHei UI"
FONT_BODY = (FONT_FAMILY, 15)
FONT_BODY_BOLD = (FONT_FAMILY, 15, "bold")
FONT_SECTION = (FONT_FAMILY, 16, "bold")
FONT_TITLE = (FONT_FAMILY, 28, "bold")

COLORS = {
    "app": "#E8EEF2",
    "panel": "#FFFFFF",
    "panel_soft": "#F4F8F9",
    "ink": "#17313A",
    "muted": "#61737D",
    "line": "#CFDCE0",
    "primary": "#087D78",
    "primary_hover": "#056863",
    "secondary": "#385461",
    "secondary_hover": "#293F49",
    "accent": "#16A6A0",
}


def t(value: str) -> str:
    return value.encode("ascii").decode("unicode_escape")


GUIDE_TEXT = t(
    r"\u4f7f\u7528\u6d41\u7a0b"
    "\n1. " r"\u9078\u64c7\u8981\u6aa2\u67e5\u7684\u8cc7\u6599\u593e\u3002"
    "\n2. " r"\u9078\u64c7\u7db2\u8abf\u6216\u9762\u8a2a\u3002"
    "\n3. " r"\u5982\u679c\u9700\u8981\u522a\u9664\u6216\u4fee\u6b63 id\uff0c\u5148\u5728\u524d\u8655\u7406\u5340\u586b\u5beb\u3002"
    "\n4. " r"\u5982\u9700\u6bd4\u5c0d\u6848\u6578\uff0c\u8f38\u5165\u5168\u90e8(\u5408\u4f75)\u6a23\u672c\u6578\u5f8c\u958b\u59cb\u6aa2\u67e5\u3002"
    "\n5. " r"\u540c\u985e\u578b\u6709 2 \u500b\u4ee5\u4e0a\u539f\u59cb\u6a94\u6642\uff0cApp \u6703\u81ea\u52d5\u5408\u4f75\u5f8c\u518d\u6aa2\u67e5\u3002"
    "\n\n" r"\u6ce8\u610f\uff1a\u6c92\u6709\u8a2d\u5b9a\u524d\u8655\u7406\u6642\uff0cApp \u4e0d\u6703\u7522\u751f _\u66f4\u65b0.csv\u3002"
)

ERROR_COLUMNS = [
    "file_name",
    "file_keyword",
    "rule_id",
    "rule_name",
    "id",
    "row_number",
    "field",
    "value",
    "message",
]

ERROR_HEADINGS = {
    "file_name": t(r"\u6a94\u6848"),
    "file_keyword": t(r"\u985e\u5225"),
    "rule_id": t(r"\u898f\u5247\u4ee3\u78bc"),
    "rule_name": t(r"\u898f\u5247\u540d\u7a31"),
    "id": "id",
    "row_number": t(r"\u5217\u865f"),
    "field": t(r"\u6b04\u4f4d"),
    "value": t(r"\u503c"),
    "message": t(r"\u932f\u8aa4\u8a0a\u606f"),
}


class DatasisApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.title(t(r"Datasis CSV \u8cc7\u6599\u6aa2\u67e5") + f" v{APP_VERSION}")
        self.geometry("1560x920")
        self.minsize(980, 540)
        self.configure(fg_color=COLORS["app"])
        self.after(0, lambda: self.state("zoomed"))

        self.folder_var = tk.StringVar(value=str(default_user_folder()))
        self.survey_type_var = tk.StringVar(value="web")
        self.sample_count_var = tk.StringVar()
        self.has_transfer_var = tk.BooleanVar(value=False)
        self.transfer_codes_var = tk.StringVar()
        self.completed_count_var = tk.StringVar()
        self.file_scope_var = tk.StringVar(value="all")
        self.summary_var = tk.StringVar(value=t(r"\u5c1a\u672a\u57f7\u884c\u6aa2\u67e5"))
        self.status_var = tk.StringVar(value=t(r"\u8acb\u5148\u9078\u64c7\u8cc7\u6599\u593e"))

        self.results = []
        self.errors_df = pd.DataFrame()
        self.warnings: list[str] = []
        self.processed_folder: Path | None = None

        self._configure_ttk()
        self._build_layout()
        self.after(250, self._refresh_file_list)

    def _configure_ttk(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Treeview",
            rowheight=34,
            font=FONT_BODY,
            background=COLORS["panel"],
            fieldbackground=COLORS["panel"],
            foreground=COLORS["ink"],
            borderwidth=0,
        )
        style.map("Treeview", background=[("selected", "#D7F0EE")], foreground=[("selected", COLORS["ink"])])
        style.configure(
            "Treeview.Heading",
            font=FONT_BODY_BOLD,
            background="#DDE9EC",
            foreground=COLORS["ink"],
            relief="flat",
        )
        style.map("Treeview.Heading", background=[("active", "#CEE1E5")])
        style.configure("Vertical.TScrollbar", troughcolor=COLORS["panel_soft"], background="#9CB4BB")
        style.configure("Horizontal.TScrollbar", troughcolor=COLORS["panel_soft"], background="#9CB4BB")

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=455)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=24, pady=(20, 14))
        header.grid_columnconfigure(0, weight=1)
        title_row = ctk.CTkFrame(header, fg_color="transparent")
        title_row.grid(row=0, column=0, sticky="w")
        ctk.CTkFrame(title_row, width=7, height=33, corner_radius=3, fg_color=COLORS["accent"]).pack(side="left", padx=(0, 12))
        ctk.CTkLabel(title_row, text=t(r"Datasis CSV \u8cc7\u6599\u6aa2\u67e5"), font=FONT_TITLE, text_color=COLORS["ink"]).pack(side="left")
        ctk.CTkLabel(
            header,
            text=t(r"\u9078\u8cc7\u6599\u593e\u3001\u524d\u8655\u7406\u3001\u57fa\u672c\u6aa2\u67e5\u3001\u7559\u5b58\u898f\u5247\u6aa2\u67e5\u8207\u532f\u51fa\u3002"),
            text_color=COLORS["muted"],
            font=FONT_BODY,
        ).grid(row=1, column=0, sticky="w", pady=(5, 0))

        # Large displays show the full panel; smaller work areas retain access through scrolling.
        self.settings_sidebar = ctk.CTkScrollableFrame(self, width=455, fg_color=COLORS["panel"], corner_radius=8, border_width=1, border_color=COLORS["line"])
        sidebar = self.settings_sidebar
        sidebar.grid(row=1, column=0, sticky="nsew", padx=(24, 12), pady=(0, 16))
        sidebar.grid_columnconfigure(0, weight=1)

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=1, column=1, sticky="nsew", padx=(0, 24), pady=(0, 16))
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)

        self._build_settings(sidebar)
        self._build_file_panel(main)
        self._build_result_panel(main)
        self._build_message_panel(main)
        self._build_status_bar()
        self._toggle_face_options()

    def _section_label(self, parent: ctk.CTkFrame, text: str, row: int) -> None:
        label = ctk.CTkLabel(parent, text=text, font=FONT_SECTION, text_color=COLORS["ink"])
        label.grid(row=row, column=0, sticky="w", pady=(12, 5))

    def _build_settings(self, parent: ctk.CTkFrame) -> None:
        ctk.CTkLabel(parent, text=t(r"\u6aa2\u67e5\u8a2d\u5b9a"), font=(FONT_FAMILY, 20, "bold"), text_color=COLORS["ink"]).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 0))
        body = ctk.CTkFrame(parent, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=18, pady=(4, 14))
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)

        source = ctk.CTkFrame(body, fg_color="transparent")
        source.grid(row=0, column=0, sticky="new", padx=(0, 7))
        source.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(source, text=t(r"\u8cc7\u6599\u4f86\u6e90"), font=FONT_SECTION, text_color=COLORS["ink"]).grid(row=0, column=0, sticky="w", pady=(0, 4))
        folder_row = ctk.CTkFrame(source, fg_color="transparent")
        folder_row.grid(row=1, column=0, sticky="ew")
        folder_row.grid_columnconfigure(0, weight=1)
        ctk.CTkEntry(folder_row, textvariable=self.folder_var, font=FONT_BODY, height=36, border_color=COLORS["line"]).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkButton(folder_row, text=t(r"\u9078\u64c7"), width=80, height=36, font=FONT_BODY_BOLD, fg_color=COLORS["secondary"], hover_color=COLORS["secondary_hover"], command=self._choose_folder).grid(row=0, column=1)
        ctk.CTkButton(source, text=t(r"\u91cd\u65b0\u6383\u63cf CSV"), height=31, font=FONT_BODY, fg_color="transparent", text_color=COLORS["secondary"], border_width=1, border_color=COLORS["line"], hover_color="#E6F0F2", command=self._refresh_file_list).grid(row=2, column=0, sticky="ew", pady=(5, 0))

        checks = ctk.CTkFrame(body, fg_color="transparent")
        checks.grid(row=0, column=1, sticky="new", padx=(7, 0))
        checks.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(checks, text=t(r"\u6aa2\u67e5\u9805\u76ee"), font=FONT_SECTION, text_color=COLORS["ink"]).grid(row=0, column=0, sticky="w", pady=(0, 4))
        type_row = ctk.CTkFrame(checks, fg_color="transparent")
        type_row.grid(row=1, column=0, sticky="ew")
        ctk.CTkRadioButton(type_row, text=t(r"\u7db2\u8abf"), variable=self.survey_type_var, value="web", font=FONT_BODY, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], command=self._toggle_face_options).pack(side="left")
        ctk.CTkRadioButton(type_row, text=t(r"\u9762\u8a2a"), variable=self.survey_type_var, value="face", font=FONT_BODY, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], command=self._toggle_face_options).pack(side="left", padx=(28, 0))

        self.face_frame = ctk.CTkFrame(checks, fg_color=COLORS["panel_soft"], border_width=1, border_color=COLORS["line"], corner_radius=6)
        self.face_frame.grid_columnconfigure(1, weight=1)
        self.transfer_checkbox = ctk.CTkCheckBox(self.face_frame, text=t(r"\u6709\u8f49\u51fa\u4ee3\u78bc"), variable=self.has_transfer_var, font=FONT_BODY, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"])
        self.transfer_checkbox.grid(row=0, column=0, sticky="w", padx=10, pady=(8, 4))
        ctk.CTkLabel(self.face_frame, text=t(r"\u8f49\u51fa"), font=FONT_BODY).grid(row=0, column=1, sticky="w", padx=(0, 6), pady=(8, 4))
        self.transfer_entry = ctk.CTkEntry(self.face_frame, textvariable=self.transfer_codes_var, placeholder_text="521,522", font=FONT_BODY, height=34)
        self.transfer_entry.grid(row=0, column=2, sticky="ew", padx=(0, 8), pady=(8, 4))
        self.face_frame.grid_columnconfigure(2, weight=1)
        ctk.CTkLabel(self.face_frame, text=t(r"\u5b8c\u6210\u6848"), font=FONT_BODY).grid(row=1, column=0, sticky="w", padx=(10, 6), pady=(4, 8))
        self.completed_entry = ctk.CTkEntry(self.face_frame, textvariable=self.completed_count_var, placeholder_text="4604 / F202501a=979", font=FONT_BODY, height=34)
        self.completed_entry.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(0, 8), pady=(4, 8))
        self.face_frame_row = 2

        ctk.CTkLabel(body, text=t(r"\u524d\u8655\u7406"), font=FONT_SECTION, text_color=COLORS["ink"]).grid(row=1, column=0, columnspan=2, sticky="w", pady=(10, 4))
        preprocessing = ctk.CTkFrame(body, fg_color="transparent")
        preprocessing.grid(row=2, column=0, columnspan=2, sticky="ew")
        preprocessing.grid_columnconfigure(0, weight=1)
        preprocessing.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(preprocessing, text=t(r"\u522a\u9664 id"), font=FONT_BODY, text_color=COLORS["ink"]).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(preprocessing, text=t(r"\u4fee\u6b63 id"), font=FONT_BODY, text_color=COLORS["ink"]).grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.delete_ids_text = ctk.CTkTextbox(preprocessing, height=62, font=FONT_BODY, border_width=1, border_color=COLORS["line"])
        self.delete_ids_text.grid(row=1, column=0, sticky="ew", pady=(3, 0), padx=(0, 5))
        self.update_ids_text = ctk.CTkTextbox(preprocessing, height=62, font=FONT_BODY, border_width=1, border_color=COLORS["line"])
        self.update_ids_text.grid(row=1, column=1, sticky="ew", pady=(3, 0), padx=(5, 0))
        ctk.CTkLabel(preprocessing, text=t(r"\u4e00\u884c\u4e00\u500b\u6216\u9017\u865f\u5206\u9694"), font=(FONT_FAMILY, 15), text_color=COLORS["muted"]).grid(row=2, column=0, sticky="w", pady=(2, 0))
        ctk.CTkLabel(preprocessing, text=t(r"old=new \u6216 old -> new"), font=(FONT_FAMILY, 15), text_color=COLORS["muted"]).grid(row=2, column=1, sticky="w", padx=(10, 0), pady=(2, 0))
        sample = ctk.CTkFrame(body, fg_color="transparent")
        sample.grid(row=3, column=0, sticky="new", padx=(0, 7), pady=(9, 0))
        sample.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(sample, text=t(r"\u5168\u90e8(\u5408\u4f75)\u6a23\u672c\u6578"), font=FONT_SECTION, text_color=COLORS["ink"]).grid(row=0, column=0, sticky="w", pady=(0, 4))
        ctk.CTkEntry(sample, textvariable=self.sample_count_var, placeholder_text=t(r"\u9078\u586b\uff0c\u4f8b\u5982 5712"), font=FONT_BODY, height=36).grid(row=1, column=0, sticky="ew")

        scope = ctk.CTkFrame(body, fg_color="transparent")
        scope.grid(row=3, column=1, sticky="new", padx=(7, 0), pady=(9, 0))
        ctk.CTkLabel(scope, text=t(r"\u6a94\u6848\u7bc4\u570d"), font=FONT_SECTION, text_color=COLORS["ink"]).grid(row=0, column=0, sticky="w", pady=(0, 2))
        scope_frame = ctk.CTkFrame(scope, fg_color=COLORS["panel_soft"], border_width=1, border_color=COLORS["line"], corner_radius=6)
        scope_frame.grid(row=1, column=0, sticky="ew")
        scope_frame.grid_columnconfigure(0, weight=1)
        scope_frame.grid_columnconfigure(1, weight=1)
        ctk.CTkRadioButton(scope_frame, text=t(r"\u539f\u59cb\u5206\u6a94(\u542b\u5408\u4f75\u6a94)"), variable=self.file_scope_var, value="all", font=FONT_BODY, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], command=self._on_file_scope_change).grid(row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(6, 3))
        ctk.CTkRadioButton(scope_frame, text=t(r"\u65e2\u6709\u5408\u4f75\u6a94"), variable=self.file_scope_var, value="only_existing_merged", font=FONT_BODY, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], command=self._on_file_scope_change).grid(row=1, column=0, columnspan=2, sticky="w", padx=10, pady=(3, 6))

        action_row = ctk.CTkFrame(body, fg_color="transparent")
        action_row.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        action_row.grid_columnconfigure(0, weight=2)
        action_row.grid_columnconfigure(1, weight=1)
        ctk.CTkButton(action_row, text=t(r"\u958b\u59cb\u6aa2\u67e5"), height=40, font=FONT_BODY_BOLD, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], command=self._run_checks).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(action_row, text=t(r"\u532f\u51fa\u932f\u8aa4"), height=40, font=FONT_BODY, fg_color=COLORS["secondary"], hover_color=COLORS["secondary_hover"], command=self._export_errors).grid(row=0, column=1, sticky="ew", padx=(6, 0))

    def _build_file_panel(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(parent, fg_color=COLORS["panel"], corner_radius=8, border_width=1, border_color=COLORS["line"])
        panel.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(panel, text=t(r"\u6383\u63cf\u5230\u7684 CSV"), font=FONT_SECTION, text_color=COLORS["ink"]).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))
        self.file_list = tk.Listbox(panel, height=5, relief="flat", font=FONT_BODY, activestyle="none", bg=COLORS["panel_soft"], fg=COLORS["ink"], selectbackground="#D7F0EE", highlightthickness=0, borderwidth=0)
        self.file_list.grid(row=1, column=0, sticky="ew", padx=16, pady=(4, 14))

    def _build_result_panel(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(parent, fg_color=COLORS["panel"], corner_radius=8, border_width=1, border_color=COLORS["line"])
        panel.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(panel, text=t(r"\u6aa2\u67e5\u7d50\u679c"), font=FONT_SECTION, text_color=COLORS["ink"]).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))
        ctk.CTkLabel(panel, textvariable=self.summary_var, font=FONT_BODY, text_color=COLORS["muted"]).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 8))

        tree_frame = ctk.CTkFrame(panel, fg_color="transparent")
        tree_frame.grid(row=2, column=0, sticky="nsew", padx=16, pady=(0, 16))
        tree_frame.grid_columnconfigure(0, weight=1)
        tree_frame.grid_rowconfigure(0, weight=1)
        self.error_tree = ttk.Treeview(tree_frame, columns=ERROR_COLUMNS, show="headings")
        for column in ERROR_COLUMNS:
            self.error_tree.heading(column, text=ERROR_HEADINGS[column])
            self.error_tree.column(column, width=self._column_width(column), anchor="w")
        self.error_tree.grid(row=0, column=0, sticky="nsew")
        yscroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.error_tree.yview)
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.error_tree.xview)
        xscroll.grid(row=1, column=0, sticky="ew")
        self.error_tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

    def _build_message_panel(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(parent, fg_color=COLORS["panel"], corner_radius=8, border_width=1, border_color=COLORS["line"])
        panel.grid(row=2, column=0, sticky="ew")
        panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(panel, text=t(r"\u8a0a\u606f"), font=FONT_SECTION, text_color=COLORS["ink"]).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))
        self.message_box = ctk.CTkTextbox(panel, height=118, font=FONT_BODY, fg_color=COLORS["panel_soft"], border_width=0)
        self.message_box.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 16))
        self._set_message(GUIDE_TEXT)

    def _build_status_bar(self) -> None:
        status = ctk.CTkFrame(self, height=36, fg_color=COLORS["ink"], corner_radius=0)
        status.grid(row=2, column=0, columnspan=2, sticky="ew")
        status.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(status, textvariable=self.status_var, anchor="w", font=FONT_BODY, text_color="#FFFFFF").grid(row=0, column=0, sticky="ew", padx=24, pady=6)

    def _column_width(self, column: str) -> int:
        widths = {
            "file_name": 230,
            "file_keyword": 110,
            "rule_id": 150,
            "rule_name": 320,
            "id": 120,
            "row_number": 70,
            "field": 100,
            "value": 100,
            "message": 300,
        }
        return widths[column]

    def _choose_folder(self) -> None:
        folder = filedialog.askdirectory(initialdir=self.folder_var.get() or str(default_user_folder()))
        if folder:
            self.folder_var.set(folder)
            self._refresh_file_list()

    def _toggle_face_options(self) -> None:
        if self.survey_type_var.get() == "face":
            self.face_frame.grid(row=self.face_frame_row, column=0, sticky="ew", pady=(0, 8))
            state = "normal"
        else:
            self.face_frame.grid_remove()
            state = "disabled"
        self.transfer_checkbox.configure(state=state)
        self.transfer_entry.configure(state=state)
        self.completed_entry.configure(state=state)

    def _check_options(self) -> CheckOptions:
        codes = tuple(code.strip() for code in self.transfer_codes_var.get().split(",") if code.strip())
        return CheckOptions(
            survey_type=self.survey_type_var.get(),
            sample_count=self.sample_count_var.get().strip(),
            has_transfer_codes=self.has_transfer_var.get(),
            transfer_codes=codes,
            completed_count=self.completed_count_var.get().strip(),
            file_scope=self.file_scope_var.get(),
        )

    def _refresh_file_list(self) -> None:
        self.file_list.delete(0, tk.END)
        folder = Path(self.folder_var.get())
        if not folder.exists():
            self.status_var.set(t(r"\u627e\u4e0d\u5230\u8cc7\u6599\u593e"))
            return
        plan = build_auto_check_plan(folder, file_scope=self.file_scope_var.get())
        files = sorted(plan.source_files + plan.existing_merged_files)
        merge_paths = {path for group in plan.merge_groups.values() for path in group}
        existing_paths = set(plan.existing_merged_files)
        for path in files:
            try:
                label = str(path.relative_to(folder))
            except ValueError:
                label = path.name
            if path in existing_paths:
                marker = t(r"\u65e2\u6709\u5408\u4f75\u6a94")
            elif path in merge_paths:
                marker = t(r"\u9700\u5408\u4f75")
            else:
                marker = t(r"\u55ae\u6a94")
            self.file_list.insert(tk.END, f"[{marker}] {label}")
        self.status_var.set(
            t(r"\u5df2\u6383\u63cf ")
            + str(len(files))
            + " CSV; "
            + str(len(plan.merge_groups))
            + t(r" \u985e\u578b\u9700\u5408\u4f75; ")
            + str(len(plan.existing_merged_files))
            + t(r" \u500b\u65e2\u6709\u5408\u4f75\u6a94")
        )

    def _on_file_scope_change(self) -> None:
        self._refresh_file_list()

    def _show_progress(self, message: str) -> None:
        self.progress_window = ctk.CTkToplevel(self)
        self.progress_window.title(t(r"\u6aa2\u67e5\u9032\u5ea6"))
        self.progress_window.transient(self)
        self.progress_window.grab_set()
        self.progress_window.resizable(False, False)
        frame = ctk.CTkFrame(self.progress_window)
        frame.grid(row=0, column=0, sticky="nsew", padx=18, pady=18)
        ctk.CTkLabel(frame, text=t(r"\u6b63\u5728\u8655\u7406\u8cc7\u6599"), font=("Microsoft JhengHei UI", 16, "bold")).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 4))
        self.progress_message_var = tk.StringVar(value=message)
        ctk.CTkLabel(frame, textvariable=self.progress_message_var, wraplength=380, justify="left").grid(row=1, column=0, sticky="w", padx=12, pady=(0, 12))
        self.progress_bar = ctk.CTkProgressBar(frame, mode="indeterminate", width=380)
        self.progress_bar.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 14))
        self.progress_bar.start()
        self.progress_window.protocol("WM_DELETE_WINDOW", lambda: None)
        self.update_idletasks()

    def _set_progress(self, message: str) -> None:
        self.status_var.set(message)
        if hasattr(self, "progress_message_var"):
            self.progress_message_var.set(message)
        self.update_idletasks()

    def _close_progress(self) -> None:
        if hasattr(self, "progress_bar"):
            self.progress_bar.stop()
        if hasattr(self, "progress_window") and self.progress_window.winfo_exists():
            self.progress_window.grab_release()
            self.progress_window.destroy()

    def _has_preprocessing(self) -> bool:
        return bool(self.delete_ids_text.get("1.0", tk.END).strip() or self.update_ids_text.get("1.0", tk.END).strip())

    def _run_checks(self) -> None:
        folder = Path(self.folder_var.get())
        if not folder.exists():
            messagebox.showerror(t(r"\u932f\u8aa4"), t(r"\u627e\u4e0d\u5230\u8cc7\u6599\u593e"))
            return

        self._show_progress(t(r"\u6e96\u5099\u57f7\u884c\u6aa2\u67e5..."))
        try:
            has_preprocessing = self._has_preprocessing()
            preprocessing_errors: list[dict] = []
            preprocessing_warnings: list[str] = []

            if has_preprocessing:
                self._set_progress(t(r"\u6b65\u9a5f 1/4\uff1a\u7522\u751f\u524d\u8655\u7406\u66f4\u65b0\u6a94..."))
                processed_folder, preprocessing_errors, preprocessing_warnings = prepare_processed_folder(
                    folder,
                    delete_ids_text=self.delete_ids_text.get("1.0", tk.END),
                    update_ids_text=self.update_ids_text.get("1.0", tk.END),
                    merge_before_check=False,
                    include_source_columns=False,
                    file_scope=self.file_scope_var.get(),
                )
            else:
                self._set_progress(t(r"\u6b65\u9a5f 1/4\uff1a\u672a\u8a2d\u5b9a\u524d\u8655\u7406\uff0c\u76f4\u63a5\u4f7f\u7528\u539f\u59cb\u8cc7\u6599\u593e..."))
                processed_folder = folder

            options = self._check_options()
            self._set_progress(t(r"\u6b65\u9a5f 2/4\uff1a\u5206\u6790\u6a94\u6848\u5206\u7d44\u8207\u57fa\u672c\u683c\u5f0f..."))
            self.results, self.errors_df, self.warnings, generated_dir = check_auto_folder(
                processed_folder,
                options,
            )
            self._set_progress(t(r"\u6b65\u9a5f 3/4\uff1a\u81ea\u52d5\u5408\u4f75\u4e26\u91cd\u65b0\u6aa2\u67e5\u6700\u7d42\u6a94\u6848..."))

            if preprocessing_errors:
                for error in preprocessing_errors:
                    error["survey_type"] = options.survey_type
                prep_df = pd.DataFrame(
                    preprocessing_errors,
                    columns=["file_name", "survey_type", "file_keyword", "rule_id", "rule_name", "id", "row_number", "field", "value", "message"],
                )
                self.errors_df = pd.concat([prep_df, self.errors_df], ignore_index=True)
            self.warnings = preprocessing_warnings + self.warnings
            self.processed_folder = generated_dir or (processed_folder if has_preprocessing else None)

            self._set_progress(t(r"\u6b65\u9a5f 4/4\uff1a\u6574\u7406\u7d50\u679c..."))
        # Checker failures are shown to the operator instead of closing the App.
        except Exception as exc:  # noqa: BLE001
            LOGGER.exception("GUI check execution failed for folder %s", folder)
            self._close_progress()
            messagebox.showerror(
                t(r"\u6aa2\u67e5\u5931\u6557"),
                str(exc) + "\n\n" + t(r"\u8a73\u7d30\u8a18\u9304\u5df2\u5beb\u5165 Datasis log\u3002"),
            )
            return
        self._close_progress()
        self._render_results()

    def _render_results(self) -> None:
        for row_id in self.error_tree.get_children():
            self.error_tree.delete(row_id)

        if not self.errors_df.empty:
            for _, row in self.errors_df.head(5000).iterrows():
                self.error_tree.insert("", tk.END, values=[row.get(column, "") for column in ERROR_COLUMNS])

        total_files = len(self.results)
        total_rows = sum(result.row_count for result in self.results)
        total_errors = len(self.errors_df)
        self.summary_var.set(f"{total_files} " + t(r"\u500b\u6a94\u6848\uff0c") + f"{total_rows} " + t(r"\u7b46\u8cc7\u6599\uff0c") + f"{total_errors} " + t(r"\u7b46\u932f\u8aa4"))

        lines = []
        if self.processed_folder:
            lines.append(t(r"\u7522\u51fa\u6a94\u6848\u8cc7\u6599\u593e\uff1a") + str(self.processed_folder))
        lines.append(t(r"\u6aa2\u67e5\u5b8c\u6210\uff1a") + f"{total_files} files, {total_rows} rows, {total_errors} errors")
        if total_errors > 5000:
            lines.append(t(r"\u756b\u9762\u6700\u591a\u986f\u793a\u524d 5000 \u7b46\u932f\u8aa4\uff1b\u5b8c\u6574\u5167\u5bb9\u8acb\u532f\u51fa CSV\u3002"))
        if self.warnings:
            lines.append("")
            lines.append(t(r"\u8b66\u544a\uff1a"))
            lines.extend(f"- {warning}" for warning in self.warnings)
        self._set_message("\n".join(lines))
        self.status_var.set(t(r"\u6aa2\u67e5\u5b8c\u6210\uff1a") + f"{total_errors} errors")

    def _set_message(self, text: str) -> None:
        self.message_box.configure(state="normal")
        self.message_box.delete("1.0", tk.END)
        self.message_box.insert(tk.END, text)
        self.message_box.configure(state="disabled")

    def _export_errors(self) -> None:
        if self.errors_df.empty:
            messagebox.showinfo(t(r"\u6c92\u6709\u932f\u8aa4"), t(r"\u76ee\u524d\u6c92\u6709\u53ef\u532f\u51fa\u7684\u932f\u8aa4\u8cc7\u6599\u3002"))
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")], initialfile="datasis_errors.csv")
        if path:
            write_csv(self.errors_df, path)
            messagebox.showinfo(t(r"\u5b8c\u6210"), t(r"\u5df2\u532f\u51fa\uff1a") + path)


    def report_callback_exception(self, exc_type: type[BaseException], exc_value: BaseException, traceback) -> None:
        LOGGER.error("Unhandled GUI callback exception", exc_info=(exc_type, exc_value, traceback))
        messagebox.showerror(
            t(r"\u7a0b\u5f0f\u767c\u751f\u932f\u8aa4"),
            str(exc_value) + "\n\n" + t(r"\u8a73\u7d30\u8a18\u9304\u5df2\u5beb\u5165 Datasis log\u3002"),
        )


def main() -> int:
    log_path = configure_logging()
    LOGGER.info("Starting Datasis %s", APP_VERSION)
    try:
        DatasisApp().mainloop()
    except Exception as exc:  # noqa: BLE001
        LOGGER.exception("Datasis failed during startup")
        try:
            messagebox.showerror(
                t(r"Datasis \u555f\u52d5\u5931\u6557"),
                f"{exc}\n\nLog: {log_path}",
            )
        except Exception:  # noqa: BLE001
            LOGGER.exception("Unable to display the startup error dialog")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
