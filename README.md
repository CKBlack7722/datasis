# Datasis CSV 資料檢查 App

Datasis 是一個桌面版 CSV 留存資料檢查工具。使用者可以在 App 內選擇資料夾，指定檢查類型與樣本數，App 會掃描該資料夾中的 CSV，執行基本格式檢查、id 一致性檢查、留存項目規則檢查，並可匯出錯誤清單與合併檔。

## 目前功能

- 自由選擇要檢查的資料夾。
- 支援網調與面訪兩種檢查類型。
- 支援刪除 id、修正 id，並輸出處理後檔案。
- 可在基本檢查通過後自動合併檔案。
- 顯示錯誤檔案、規則、id、列號、欄位、值與錯誤訊息。
- 匯出 UTF-8 with BOM 的錯誤清單 CSV。
- 使用 CustomTkinter 建立較現代化的桌面 App 介面。

## 專案檔案

- `datasis_app.py`：桌面 App 介面與操作流程。
- `datasis_checker.py`：CSV 檢查核心邏輯。
- `run_checks.py`：工程師用的命令列檢查入口。
- `check_logic_summary.md`：檢查規則摘要。
- `datasis_app_rule_design.md`：規則與 App 設計紀錄。
- `datasis_rules.draft.yaml`：規則草稿。
- `run_app.ps1`：Windows PowerShell 啟動腳本。
- `requirements.txt`：Python 套件清單。
- `帶回家使用說明.md`：換電腦使用說明。

## 不上傳到 GitHub 的內容

這個 repository 預設作為公開版程式碼備份，因此不會上傳：

- 正式資料 CSV。
- 測試資料 CSV。
- `output/` 檢查輸出結果。
- `datasis_processed/` 處理後資料。
- `.venv/` Python 虛擬環境。
- `__pycache__/` 與 `*.pyc` 快取檔。
- `Datasis留存項目紀錄表.docx` 內部原始文件。

新手提醒：`.gitignore` 不會刪除你的本機資料，它只是在 Git 版本控制中忽略這些檔案，避免不小心推到公開 GitHub。

## 第一次安裝

建議使用 Python 3.10 以上。

```powershell
cd Z:\AIWork\datasis
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

如果你的電腦沒有 `py` 指令，也可以用：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 啟動 App

```powershell
.\run_app.ps1
```

如果 PowerShell 不允許執行 ps1：

```powershell
powershell -ExecutionPolicy Bypass -File .\run_app.ps1
```

App 開啟後，請在畫面中按「選擇」挑選要檢查的資料夾。App 會針對畫面上指定的資料夾執行，不會固定檢查專案根目錄。

## 命令列檢查

`run_checks.py` 是工程師用的測試入口，可以指定每次要檢查的資料夾。

```powershell
.\.venv\Scripts\python.exe run_checks.py "<資料夾>" <web|face> <全部樣本數>
```

範例：

```powershell
.\.venv\Scripts\python.exe run_checks.py ".\sample_error_cases_web_100" web 100
```

如果資料夾每次不同，只要改第一個參數即可，不需要修改程式碼。

## CSV 編碼

Datasis CSV 建議使用 UTF-8 with BOM。這可以降低 Excel、Windows PowerShell、GitHub 與 Codex 讀取中文時發生亂碼的機率。

先前 `README.md` 在部分 PowerShell 指令中看起來像亂碼，主因通常不是檔案內容壞掉，而是 UTF-8 without BOM 在 Windows PowerShell 5.1 或部分讀檔流程中被誤判成其他編碼。這個專案已加入 `.editorconfig`，提醒編輯器對 Markdown 與 PowerShell 檔案使用 UTF-8 BOM。

## GitHub 使用流程

第一次建立版本：

```powershell
git init
git branch -M main
git remote add origin https://github.com/CKBlack7722/datasis.git
git status --short
git add .
git commit -m "Prepare public Datasis app with CustomTkinter UI"
git push -u origin main
```

每次修改後：

```powershell
git status --short
git add .
git commit -m "描述這次修改"
git push
```

在 `git add .` 前，請先確認 `git status --short` 沒有出現 CSV、資料資料夾、`output/` 或內部文件。
