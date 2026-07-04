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
LOGIC_DOC = APP_DIR / "check_logic_summary.md"

GUIDE_TEXT = """Datasis CSV 資料檢查 App

基本流程
1. 選擇要檢查的資料夾。
2. 選擇檢查類型：網調或面訪。
3. 輸入全部樣本數，必要時填寫面訪設定。
4. 視需要輸入要刪除或修正的 id。
5. 按下「開始檢查」，App 會針對目前畫面上的資料夾執行。
6. 檢查完成後，可匯出錯誤清單 CSV 或合併檔。

資料夾掃描
App 會從選定資料夾往下掃描 CSV，並自動略過 output、__pycache__、
datasis_processed，以及 App 產生的錯誤清單或 sample 結果檔。

CSV 編碼
Datasis 匯出的 CSV 建議使用 UTF-8 with BOM。這樣在 Excel、Windows
PowerShell、GitHub 與 Codex 裡比較不容易出現中文亂碼。

公開 GitHub 注意事項
正式資料、測試資料、輸出結果與處理後資料都不應放進公開 repository。
公開版只保留程式碼、說明文件與規則文件。
"""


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
    "file_name": "檔案",
    "file_keyword": "類別",
    "rule_id": "規則代碼",
    "rule_name": "規則名稱",
    "id": "id",
    "row_number": "列號",
    "field": "欄位",
    "value": "值",
    "message": "錯誤訊息",
}


class DatasisApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.title("Datasis CSV 資料檢查")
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
        self.summary_var = tk.StringVar(value="尚未執行檢查")
        self.status_var = tk.StringVar(value="請先選擇資料夾")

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
        ctk.CTkLabel(header, text="Datasis CSV 資料檢查", font=("Microsoft JhengHei UI", 26, "bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="選資料夾、前處理、基本檢查、留存規則檢查與匯出，一條清楚的資料檢查流程。",
            text_color="#5f6368",
            font=("Microsoft JhengHei UI", 13),
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        sidebar = ctk.CTkScrollableFrame(self, width=390, label_text="檢查設定")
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
        self._section_label(parent, "資料來源", row)
        row += 1
        ctk.CTkLabel(parent, text="檢查資料夾", anchor="w").grid(row=row, column=0, sticky="ew")
        row += 1
        folder_row = ctk.CTkFrame(parent, fg_color="transparent")
        folder_row.grid(row=row, column=0, sticky="ew", pady=(4, 8))
        folder_row.grid_columnconfigure(0, weight=1)
        ctk.CTkEntry(folder_row, textvariable=self.folder_var).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkButton(folder_row, text="選擇", width=72, command=self._choose_folder).grid(row=0, column=1)
        row += 1

        ctk.CTkButton(parent, text="重新掃描 CSV", command=self._refresh_file_list).grid(row=row, column=0, sticky="ew", pady=(0, 10))
        row += 1

        self._section_label(parent, "檢查條件", row)
        row += 1
        type_row = ctk.CTkFrame(parent, fg_color="transparent")
        type_row.grid(row=row, column=0, sticky="ew", pady=(0, 8))
        ctk.CTkRadioButton(type_row, text="網調", variable=self.survey_type_var, value="web", command=self._toggle_face_options).pack(side="left")
        ctk.CTkRadioButton(type_row, text="面訪", variable=self.survey_type_var, value="face", command=self._toggle_face_options).pack(side="left", padx=(18, 0))
        row += 1

        ctk.CTkLabel(parent, text="全部樣本數(已刪除測試樣本)", anchor="w").grid(row=row, column=0, sticky="ew")
        row += 1
        ctk.CTkEntry(parent, textvariable=self.sample_count_var, placeholder_text="例如 5712").grid(row=row, column=0, sticky="ew", pady=(4, 8))
        row += 1

        ctk.CTkLabel(parent, text="檔案範圍", anchor="w").grid(row=row, column=0, sticky="ew")
        row += 1
        scope_frame = ctk.CTkFrame(parent)
        scope_frame.grid(row=row, column=0, sticky="ew", pady=(4, 8))
        ctk.CTkRadioButton(scope_frame, text="全部 CSV", variable=self.file_scope_var, value="all", command=self._refresh_file_list).pack(anchor="w", padx=12, pady=(10, 4))
        ctk.CTkRadioButton(scope_frame, text="排除既有合併檔", variable=self.file_scope_var, value="exclude_existing_merged", command=self._refresh_file_list).pack(anchor="w", padx=12, pady=4)
        ctk.CTkRadioButton(scope_frame, text="只檢查既有合併檔", variable=self.file_scope_var, value="only_existing_merged", command=self._refresh_file_list).pack(anchor="w", padx=12, pady=(4, 10))
        row += 1

        self._section_label(parent, "面訪設定", row)
        row += 1
        face_frame = ctk.CTkFrame(parent)
        face_frame.grid(row=row, column=0, sticky="ew", pady=(0, 8))
        face_frame.grid_columnconfigure(1, weight=1)
        self.transfer_checkbox = ctk.CTkCheckBox(face_frame, text="有轉出代碼", variable=self.has_transfer_var)
        self.transfer_checkbox.grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(12, 6))
        ctk.CTkLabel(face_frame, text="轉出代碼").grid(row=1, column=0, sticky="w", padx=(12, 8), pady=4)
        self.transfer_entry = ctk.CTkEntry(face_frame, textvariable=self.transfer_codes_var, placeholder_text="例如 521,522")
        self.transfer_entry.grid(row=1, column=1, sticky="ew", padx=(0, 12), pady=4)
        ctk.CTkLabel(face_frame, text="完成案數").grid(row=2, column=0, sticky="w", padx=(12, 8), pady=(4, 12))
        self.completed_entry = ctk.CTkEntry(face_frame, textvariable=self.completed_count_var, placeholder_text="例如 4604 或 F202501a=979")
        self.completed_entry.grid(row=2, column=1, sticky="ew", padx=(0, 12), pady=(4, 12))
        row += 1

        self._section_label(parent, "前處理", row)
        row += 1
        ctk.CTkLabel(parent, text="刪除 id，一行一個或用逗號分隔", anchor="w").grid(row=row, column=0, sticky="ew")
        row += 1
        self.delete_ids_text = ctk.CTkTextbox(parent, height=82)
        self.delete_ids_text.grid(row=row, column=0, sticky="ew", pady=(4, 8))
        row += 1
        ctk.CTkLabel(parent, text="修正 id，每行 old=new 或 old -> new", anchor="w").grid(row=row, column=0, sticky="ew")
        row += 1
        self.update_ids_text = ctk.CTkTextbox(parent, height=82)
        self.update_ids_text.grid(row=row, column=0, sticky="ew", pady=(4, 8))
        row += 1

        ctk.CTkCheckBox(parent, text="基本檢查通過後合併並儲存", variable=self.merge_before_check_var).grid(row=row, column=0, sticky="w", pady=(6, 4))
        row += 1
        ctk.CTkCheckBox(parent, text="合併檔加入來源欄位", variable=self.include_source_columns_var).grid(row=row, column=0, sticky="w", pady=(0, 12))
        row += 1

        self._section_label(parent, "執行", row)
        row += 1
        ctk.CTkButton(parent, text="開始檢查", height=38, command=self._run_checks).grid(row=row, column=0, sticky="ew", pady=(0, 8))
        row += 1
        ctk.CTkButton(parent, text="匯出錯誤 CSV", fg_color="#52616b", hover_color="#3e4c55", command=self._export_errors).grid(row=row, column=0, sticky="ew", pady=(0, 8))
        row += 1
        ctk.CTkButton(parent, text="匯出合併檔", fg_color="#52616b", hover_color="#3e4c55", command=self._export_merged).grid(row=row, column=0, sticky="ew")

    def _build_file_panel(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(parent)
        panel.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(panel, text="掃描到的 CSV", font=("Microsoft JhengHei UI", 16, "bold")).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 4))
        self.file_list = tk.Listbox(panel, height=7, relief="flat", font=("Microsoft JhengHei UI", 10), activestyle="none")
        self.file_list.grid(row=1, column=0, sticky="ew", padx=14, pady=(4, 14))

    def _build_result_panel(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(parent)
        panel.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(panel, text="檢查結果", font=("Microsoft JhengHei UI", 16, "bold")).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 2))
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
        ctk.CTkLabel(panel, text="訊息", font=("Microsoft JhengHei UI", 16, "bold")).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 4))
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
        state = "normal" if self.survey_type_var.get() == "face" else "disabled"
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
            self.status_var.set("找不到資料夾")
            return
        files = discover_csv_files(folder, file_scope=self.file_scope_var.get())
        for path in files:
            try:
                label = str(path.relative_to(folder))
            except ValueError:
                label = path.name
            self.file_list.insert(tk.END, label)
        self.status_var.set(f"已掃描 {len(files)} 個 CSV")

    def _show_progress(self, message: str) -> None:
        self.progress_window = ctk.CTkToplevel(self)
        self.progress_window.title("檢查進度")
        self.progress_window.transient(self)
        self.progress_window.grab_set()
        self.progress_window.resizable(False, False)
        frame = ctk.CTkFrame(self.progress_window)
        frame.grid(row=0, column=0, sticky="nsew", padx=18, pady=18)
        ctk.CTkLabel(frame, text="正在處理資料", font=("Microsoft JhengHei UI", 16, "bold")).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 4))
        self.progress_message_var = tk.StringVar(value=message)
        ctk.CTkLabel(frame, textvariable=self.progress_message_var, wraplength=380, justify="left").grid(row=1, column=0, sticky="w", padx=12, pady=(0, 12))
        self.progress_bar = ctk.CTkProgressBar(frame, mode="indeterminate", width=380)
        self.progress_bar.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 14))
        self.progress_bar.start()
        self.progress_window.protocol("WM_DELETE_WINDOW", lambda: None)
        self.progress_window.update_idletasks()
        x = self.winfo_rootx() + max((self.winfo_width() - self.progress_window.winfo_width()) // 2, 0)
        y = self.winfo_rooty() + max((self.winfo_height() - self.progress_window.winfo_height()) // 2, 0)
        self.progress_window.geometry(f"+{x}+{y}")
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

    def _run_checks(self) -> None:
        folder = Path(self.folder_var.get())
        if not folder.exists():
            messagebox.showerror("錯誤", "找不到資料夾")
            return

        self._show_progress("準備執行檢查...")
        try:
            self._set_progress("步驟 1/5：建立處理資料夾，套用刪除與修正 id 設定...")
            processed_folder, preprocessing_errors, preprocessing_warnings = prepare_processed_folder(
                folder,
                delete_ids_text=self.delete_ids_text.get("1.0", tk.END),
                update_ids_text=self.update_ids_text.get("1.0", tk.END),
                merge_before_check=self.merge_before_check_var.get(),
                include_source_columns=self.include_source_columns_var.get(),
                file_scope=self.file_scope_var.get(),
            )
            self.processed_folder = processed_folder
            options = self._check_options()

            if self.merge_before_check_var.get():
                self._set_progress("步驟 2/5：執行基本檔案格式與樣本編號檢查...")
                basic_errors, basic_warnings = run_basic_checks(processed_folder, options)
                if basic_errors:
                    self._set_progress("基本檢查未通過，整理錯誤清單...")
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
                    self._set_progress("步驟 3/5：合併檔案...")
                    merged_folder = merge_prepared_folder(processed_folder, include_source_columns=self.include_source_columns_var.get())
                    self.processed_folder = merged_folder
                    content_options = self._check_options()
                    content_options.file_scope = "all"
                    self._set_progress("步驟 4/5：執行留存項目內容檢查...")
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
                self._set_progress("步驟 2/5：直接檢查處理後資料夾...")
                self.results, self.errors_df, self.warnings = check_prepared_folder(
                    processed_folder,
                    options,
                    preprocessing_errors=preprocessing_errors,
                    preprocessing_warnings=preprocessing_warnings,
                )

            self._set_progress("步驟 5/5：整理檢查結果...")
        except Exception as exc:
            self._close_progress()
            messagebox.showerror("檢查失敗", str(exc))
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
        self.summary_var.set(f"{total_files} 個檔案，{total_rows} 筆資料，{total_errors} 筆錯誤")

        lines = []
        if self.processed_folder:
            lines.append(f"處理後檔案資料夾：{self.processed_folder}")
        lines.append(f"檢查完成：{total_files} 個檔案，{total_rows} 筆資料，{total_errors} 筆錯誤。")
        if total_errors > 5000:
            lines.append("畫面最多顯示前 5000 筆錯誤；完整內容請匯出錯誤 CSV。")
        if self.warnings:
            lines.append("")
            lines.append("警告：")
            lines.extend(f"- {warning}" for warning in self.warnings)
        self._set_message("\n".join(lines))
        self.status_var.set(f"檢查完成：{total_errors} 筆錯誤")

    def _set_message(self, text: str) -> None:
        self.message_box.configure(state="normal")
        self.message_box.delete("1.0", tk.END)
        self.message_box.insert(tk.END, text)
        self.message_box.configure(state="disabled")

    def _export_errors(self) -> None:
        if self.errors_df.empty:
            messagebox.showinfo("沒有錯誤", "目前沒有可匯出的錯誤資料。")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="datasis_errors.csv",
        )
        if path:
            write_csv(self.errors_df, path)
            messagebox.showinfo("完成", f"已匯出：{path}")

    def _export_merged(self) -> None:
        if not self.results:
            messagebox.showinfo("尚未檢查", "請先執行檢查，再匯出合併檔。")
            return
        output_dir = filedialog.askdirectory(initialdir=self.folder_var.get(), title="選擇合併檔輸出資料夾")
        if not output_dir:
            return
        keywords = sorted({result.keyword for result in self.results if result.keyword})
        count = 0
        for keyword in keywords:
            merged = merge_group(self.results, keyword, include_source_columns=self.include_source_columns_var.get())
            if merged.empty:
                continue
            write_csv(merged, Path(output_dir) / f"合併_{keyword}.csv")
            count += 1
        messagebox.showinfo("完成", f"已匯出 {count} 個合併檔。")


if __name__ == "__main__":
    DatasisApp().mainloop()
