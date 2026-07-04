from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
import pandas as pd

from datasis_checker import (
    CheckOptions,
    check_content_folder,
    check_prepared_folder,
    discover_csv_files,
    merge_group,
    merge_prepared_folder,
    prepare_processed_folder,
    run_basic_checks,
    write_csv,
)


APP_DIR = Path(__file__).resolve().parent


def t(value: str) -> str:
    return value.encode("ascii").decode("unicode_escape")


GUIDE_TEXT = t(
    r"\u4f7f\u7528\u6d41\u7a0b"
    "\n1. " r"\u9078\u64c7\u8981\u6aa2\u67e5\u7684\u8cc7\u6599\u593e\u3002"
    "\n2. " r"\u9078\u64c7\u7db2\u8abf\u6216\u9762\u8a2a\u3002"
    "\n3. " r"\u5982\u679c\u9700\u8981\u522a\u9664\u6216\u4fee\u6b63 id\uff0c\u5148\u5728\u524d\u8655\u7406\u5340\u586b\u5beb\u3002"
    "\n4. " r"\u8f38\u5165\u5168\u90e8\u6a23\u672c\u6578\u5f8c\u958b\u59cb\u6aa2\u67e5\u3002"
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

        self.title(t(r"Datasis CSV \u8cc7\u6599\u6aa2\u67e5"))
        self.geometry("1360x860")
        self.minsize(1180, 720)

        self.folder_var = tk.StringVar(value=str(APP_DIR))
        self.survey_type_var = tk.StringVar(value="web")
        self.sample_count_var = tk.StringVar()
        self.has_transfer_var = tk.BooleanVar(value=False)
        self.transfer_codes_var = tk.StringVar()
        self.completed_count_var = tk.StringVar()
        self.file_scope_var = tk.StringVar(value="exclude_existing_merged")
        self.include_source_columns_var = tk.BooleanVar(value=False)
        self.merge_before_check_var = tk.BooleanVar(value=True)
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
        style.configure("Treeview", rowheight=28, font=("Microsoft JhengHei UI", 9))
        style.configure("Treeview.Heading", font=("Microsoft JhengHei UI", 9, "bold"))

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=390)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=22, pady=(18, 10))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text=t(r"Datasis CSV \u8cc7\u6599\u6aa2\u67e5"), font=("Microsoft JhengHei UI", 26, "bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text=t(r"\u9078\u8cc7\u6599\u593e\u3001\u524d\u8655\u7406\u3001\u57fa\u672c\u6aa2\u67e5\u3001\u7559\u5b58\u898f\u5247\u6aa2\u67e5\u8207\u532f\u51fa\u3002"),
            text_color="#5f6368",
            font=("Microsoft JhengHei UI", 13),
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        sidebar = ctk.CTkScrollableFrame(self, width=390, label_text=t(r"\u6aa2\u67e5\u8a2d\u5b9a"))
        sidebar.grid(row=1, column=0, sticky="nsew", padx=(18, 10), pady=(0, 12))
        sidebar.grid_columnconfigure(0, weight=1)

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=1, column=1, sticky="nsew", padx=(0, 18), pady=(0, 12))
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)

        self._build_settings(sidebar)
        self._build_file_panel(main)
        self._build_result_panel(main)
        self._build_message_panel(main)
        self._build_status_bar()
        self._toggle_face_options()

    def _section_label(self, parent: ctk.CTkFrame, text: str, row: int) -> None:
        ctk.CTkLabel(parent, text=text, font=("Microsoft JhengHei UI", 15, "bold")).grid(row=row, column=0, sticky="w", pady=(16, 6))

    def _build_settings(self, parent: ctk.CTkFrame) -> None:
        row = 0
        self._section_label(parent, t(r"\u8cc7\u6599\u4f86\u6e90"), row)
        row += 1
        ctk.CTkLabel(parent, text=t(r"\u6aa2\u67e5\u8cc7\u6599\u593e"), anchor="w").grid(row=row, column=0, sticky="ew")
        row += 1
        folder_row = ctk.CTkFrame(parent, fg_color="transparent")
        folder_row.grid(row=row, column=0, sticky="ew", pady=(4, 8))
        folder_row.grid_columnconfigure(0, weight=1)
        ctk.CTkEntry(folder_row, textvariable=self.folder_var).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkButton(folder_row, text=t(r"\u9078\u64c7"), width=72, command=self._choose_folder).grid(row=0, column=1)
        row += 1
        ctk.CTkButton(parent, text=t(r"\u91cd\u65b0\u6383\u63cf CSV"), command=self._refresh_file_list).grid(row=row, column=0, sticky="ew", pady=(0, 10))
        row += 1

        self._section_label(parent, t(r"\u6aa2\u67e5\u9805\u76ee"), row)
        row += 1
        type_row = ctk.CTkFrame(parent, fg_color="transparent")
        type_row.grid(row=row, column=0, sticky="ew", pady=(0, 8))
        ctk.CTkRadioButton(type_row, text=t(r"\u7db2\u8abf"), variable=self.survey_type_var, value="web", command=self._toggle_face_options).pack(side="left")
        ctk.CTkRadioButton(type_row, text=t(r"\u9762\u8a2a"), variable=self.survey_type_var, value="face", command=self._toggle_face_options).pack(side="left", padx=(18, 0))
        row += 1

        self.face_frame = ctk.CTkFrame(parent)
        self.face_frame.grid_columnconfigure(1, weight=1)
        self.transfer_checkbox = ctk.CTkCheckBox(self.face_frame, text=t(r"\u6709\u8f49\u51fa\u4ee3\u78bc"), variable=self.has_transfer_var)
        self.transfer_checkbox.grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(12, 6))
        ctk.CTkLabel(self.face_frame, text=t(r"\u8f49\u51fa\u4ee3\u78bc")).grid(row=1, column=0, sticky="w", padx=(12, 8), pady=4)
        self.transfer_entry = ctk.CTkEntry(self.face_frame, textvariable=self.transfer_codes_var, placeholder_text="521,522")
        self.transfer_entry.grid(row=1, column=1, sticky="ew", padx=(0, 12), pady=4)
        ctk.CTkLabel(self.face_frame, text=t(r"\u5b8c\u6210\u6848\u6578")).grid(row=2, column=0, sticky="w", padx=(12, 8), pady=(4, 12))
        self.completed_entry = ctk.CTkEntry(self.face_frame, textvariable=self.completed_count_var, placeholder_text="4604 / F202501a=979")
        self.completed_entry.grid(row=2, column=1, sticky="ew", padx=(0, 12), pady=(4, 12))
        self.face_frame_row = row
        row += 1

        self._section_label(parent, t(r"\u524d\u8655\u7406"), row)
        row += 1
        ctk.CTkLabel(parent, text=t(r"\u522a\u9664 id\uff0c\u4e00\u884c\u4e00\u500b\u6216\u7528\u9017\u865f\u5206\u9694"), anchor="w").grid(row=row, column=0, sticky="ew")
        row += 1
        self.delete_ids_text = ctk.CTkTextbox(parent, height=82)
        self.delete_ids_text.grid(row=row, column=0, sticky="ew", pady=(4, 8))
        row += 1
        ctk.CTkLabel(parent, text=t(r"\u4fee\u6b63 id\uff0c\u6bcf\u884c old=new \u6216 old -> new"), anchor="w").grid(row=row, column=0, sticky="ew")
        row += 1
        self.update_ids_text = ctk.CTkTextbox(parent, height=82)
        self.update_ids_text.grid(row=row, column=0, sticky="ew", pady=(4, 8))
        row += 1

        ctk.CTkLabel(parent, text=t(r"\u5168\u90e8\u6a23\u672c\u6578(\u5df2\u522a\u9664\u6e2c\u8a66\u6a23\u672c)"), anchor="w").grid(row=row, column=0, sticky="ew", pady=(8, 0))
        row += 1
        ctk.CTkEntry(parent, textvariable=self.sample_count_var, placeholder_text="5712").grid(row=row, column=0, sticky="ew", pady=(4, 8))
        row += 1

        ctk.CTkLabel(parent, text=t(r"\u6a94\u6848\u7bc4\u570d"), anchor="w").grid(row=row, column=0, sticky="ew")
        row += 1
        scope_frame = ctk.CTkFrame(parent)
        scope_frame.grid(row=row, column=0, sticky="ew", pady=(4, 8))
        ctk.CTkRadioButton(scope_frame, text=t(r"\u5168\u90e8 CSV"), variable=self.file_scope_var, value="all", command=self._refresh_file_list).pack(anchor="w", padx=12, pady=(10, 4))
        ctk.CTkRadioButton(scope_frame, text=t(r"\u6392\u9664\u65e2\u6709\u5408\u4f75\u6a94"), variable=self.file_scope_var, value="exclude_existing_merged", command=self._refresh_file_list).pack(anchor="w", padx=12, pady=4)
        ctk.CTkRadioButton(scope_frame, text=t(r"\u53ea\u6aa2\u67e5\u65e2\u6709\u5408\u4f75\u6a94"), variable=self.file_scope_var, value="only_existing_merged", command=self._refresh_file_list).pack(anchor="w", padx=12, pady=(4, 10))
        row += 1

        ctk.CTkCheckBox(parent, text=t(r"\u57fa\u672c\u6aa2\u67e5\u901a\u904e\u5f8c\u5408\u4f75\u4e26\u5132\u5b58"), variable=self.merge_before_check_var).grid(row=row, column=0, sticky="w", pady=(6, 4))
        row += 1
        ctk.CTkCheckBox(parent, text=t(r"\u5408\u4f75\u6a94\u52a0\u5165\u4f86\u6e90\u6b04\u4f4d") + " (_source_file, _source_row_number)", variable=self.include_source_columns_var).grid(row=row, column=0, sticky="w", pady=(0, 12))
        row += 1

        self._section_label(parent, t(r"\u57f7\u884c"), row)
        row += 1
        ctk.CTkButton(parent, text=t(r"\u958b\u59cb\u6aa2\u67e5"), height=38, command=self._run_checks).grid(row=row, column=0, sticky="ew", pady=(0, 8))
        row += 1
        ctk.CTkButton(parent, text=t(r"\u532f\u51fa\u932f\u8aa4 CSV"), fg_color="#52616b", hover_color="#3e4c55", command=self._export_errors).grid(row=row, column=0, sticky="ew", pady=(0, 8))
        row += 1
        ctk.CTkButton(parent, text=t(r"\u532f\u51fa\u5408\u4f75\u6a94"), fg_color="#52616b", hover_color="#3e4c55", command=self._export_merged).grid(row=row, column=0, sticky="ew")

    def _build_file_panel(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(parent)
        panel.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(panel, text=t(r"\u6383\u63cf\u5230\u7684 CSV"), font=("Microsoft JhengHei UI", 16, "bold")).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 4))
        self.file_list = tk.Listbox(panel, height=7, relief="flat", font=("Microsoft JhengHei UI", 10), activestyle="none")
        self.file_list.grid(row=1, column=0, sticky="ew", padx=14, pady=(4, 14))

    def _build_result_panel(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(parent)
        panel.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(panel, text=t(r"\u6aa2\u67e5\u7d50\u679c"), font=("Microsoft JhengHei UI", 16, "bold")).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 2))
        ctk.CTkLabel(panel, textvariable=self.summary_var, text_color="#5f6368").grid(row=1, column=0, sticky="w", padx=14, pady=(0, 8))

        tree_frame = ctk.CTkFrame(panel, fg_color="transparent")
        tree_frame.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))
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
        panel = ctk.CTkFrame(parent)
        panel.grid(row=2, column=0, sticky="ew")
        panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(panel, text=t(r"\u8a0a\u606f"), font=("Microsoft JhengHei UI", 16, "bold")).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 4))
        self.message_box = ctk.CTkTextbox(panel, height=130)
        self.message_box.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 14))
        self._set_message(GUIDE_TEXT)

    def _build_status_bar(self) -> None:
        status = ctk.CTkFrame(self, height=30, fg_color="#eef2f4")
        status.grid(row=2, column=0, columnspan=2, sticky="ew")
        status.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(status, textvariable=self.status_var, anchor="w", text_color="#455a64").grid(row=0, column=0, sticky="ew", padx=18, pady=4)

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
        folder = filedialog.askdirectory(initialdir=self.folder_var.get() or str(APP_DIR))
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
        files = discover_csv_files(folder, file_scope=self.file_scope_var.get())
        for path in files:
            try:
                label = str(path.relative_to(folder))
            except ValueError:
                label = path.name
            self.file_list.insert(tk.END, label)
        self.status_var.set(t(r"\u5df2\u6383\u63cf ") + str(len(files)) + " CSV")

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
                self._set_progress(t(r"\u6b65\u9a5f 1/5\uff1a\u7522\u751f\u524d\u8655\u7406\u66f4\u65b0\u6a94..."))
                processed_folder, preprocessing_errors, preprocessing_warnings = prepare_processed_folder(
                    folder,
                    delete_ids_text=self.delete_ids_text.get("1.0", tk.END),
                    update_ids_text=self.update_ids_text.get("1.0", tk.END),
                    merge_before_check=self.merge_before_check_var.get(),
                    include_source_columns=self.include_source_columns_var.get(),
                    file_scope=self.file_scope_var.get(),
                )
                self.processed_folder = processed_folder
            else:
                self._set_progress(t(r"\u6b65\u9a5f 1/5\uff1a\u672a\u8a2d\u5b9a\u524d\u8655\u7406\uff0c\u76f4\u63a5\u4f7f\u7528\u539f\u59cb\u8cc7\u6599\u593e..."))
                processed_folder = folder
                self.processed_folder = None

            options = self._check_options()

            if self.merge_before_check_var.get():
                self._set_progress(t(r"\u6b65\u9a5f 2/5\uff1a\u57f7\u884c\u57fa\u672c\u6aa2\u67e5..."))
                basic_errors, basic_warnings = run_basic_checks(processed_folder, options)
                if basic_errors:
                    for error in basic_errors:
                        error["survey_type"] = options.survey_type
                    basic_df = pd.DataFrame(
                        basic_errors,
                        columns=["file_name", "survey_type", "file_keyword", "rule_id", "rule_name", "id", "row_number", "field", "value", "message"],
                    )
                    if preprocessing_errors:
                        for error in preprocessing_errors:
                            error["survey_type"] = options.survey_type
                        prep_df = pd.DataFrame(
                            preprocessing_errors,
                            columns=["file_name", "survey_type", "file_keyword", "rule_id", "rule_name", "id", "row_number", "field", "value", "message"],
                        )
                        basic_df = pd.concat([prep_df, basic_df], ignore_index=True)
                    self.results = []
                    self.errors_df = basic_df
                    self.warnings = preprocessing_warnings + basic_warnings
                else:
                    self._set_progress(t(r"\u6b65\u9a5f 3/5\uff1a\u5408\u4f75\u6a94\u6848..."))
                    merged_folder = merge_prepared_folder(processed_folder, include_source_columns=self.include_source_columns_var.get())
                    self.processed_folder = merged_folder
                    content_options = self._check_options()
                    content_options.file_scope = "all"
                    self._set_progress(t(r"\u6b65\u9a5f 4/5\uff1a\u57f7\u884c\u5167\u5bb9\u6aa2\u67e5..."))
                    self.results, self.errors_df, self.warnings = check_content_folder(
                        merged_folder,
                        content_options,
                        basic_warnings=preprocessing_warnings + basic_warnings,
                    )
                    if preprocessing_errors:
                        for error in preprocessing_errors:
                            error["survey_type"] = options.survey_type
                        prep_df = pd.DataFrame(
                            preprocessing_errors,
                            columns=["file_name", "survey_type", "file_keyword", "rule_id", "rule_name", "id", "row_number", "field", "value", "message"],
                        )
                        self.errors_df = pd.concat([prep_df, self.errors_df], ignore_index=True)
            else:
                self._set_progress(t(r"\u6b65\u9a5f 2/5\uff1a\u57f7\u884c\u6aa2\u67e5..."))
                self.results, self.errors_df, self.warnings = check_prepared_folder(
                    processed_folder,
                    options,
                    preprocessing_errors=preprocessing_errors,
                    preprocessing_warnings=preprocessing_warnings,
                )

            self._set_progress(t(r"\u6b65\u9a5f 5/5\uff1a\u6574\u7406\u7d50\u679c..."))
        except Exception as exc:
            self._close_progress()
            messagebox.showerror(t(r"\u6aa2\u67e5\u5931\u6557"), str(exc))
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

    def _export_merged(self) -> None:
        if not self.results:
            messagebox.showinfo(t(r"\u5c1a\u672a\u6aa2\u67e5"), t(r"\u8acb\u5148\u57f7\u884c\u6aa2\u67e5\uff0c\u518d\u532f\u51fa\u5408\u4f75\u6a94\u3002"))
            return
        output_dir = filedialog.askdirectory(initialdir=self.folder_var.get(), title=t(r"\u9078\u64c7\u5408\u4f75\u6a94\u8f38\u51fa\u8cc7\u6599\u593e"))
        if not output_dir:
            return
        keywords = sorted({result.keyword for result in self.results if result.keyword})
        count = 0
        for keyword in keywords:
            merged = merge_group(self.results, keyword, include_source_columns=self.include_source_columns_var.get())
            if merged.empty:
                continue
            write_csv(merged, Path(output_dir) / f"merged_{keyword}.csv")
            count += 1
        messagebox.showinfo(t(r"\u5b8c\u6210"), t(r"\u5df2\u532f\u51fa ") + str(count) + t(r" \u500b\u5408\u4f75\u6a94\u3002"))


if __name__ == "__main__":
    DatasisApp().mainloop()
