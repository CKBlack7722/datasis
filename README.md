# Datasis CSV 資料檢查 App

Datasis 是一個桌面版 CSV 留存資料檢查工具。使用者可以在 App 內選擇資料夾、指定檢查類型，並選擇是否比對合併後樣本數。App 會掃描該資料夾中的 CSV，執行基本格式檢查、id 一致性檢查、留存項目規則檢查，並可匯出錯誤清單。

## 目前功能

- 自由選擇要檢查的資料夾。
- 支援網調與面訪兩種檢查類型。
- 支援刪除 id、修正 id，並輸出處理後檔案。
- 自動依檔名類型分組：同類型只有一個原始檔時直接檢查，兩個以上時自動合併後再檢查。
- 資料夾內既有的合併檔會另外檢查，不會與原始分檔混在一起計數。
- 「全部(合併)樣本數」為選填，填寫時會逐一比對每個最終檢查檔案的資料筆數。
- 顯示錯誤檔案、規則、id、列號、欄位、值與錯誤訊息。
- 匯出 UTF-8 with BOM 的錯誤清單 CSV。
- 使用 CustomTkinter 建立較現代化的桌面 App 介面。

## 專案檔案

- `datasis_app.py`：桌面 App 介面與操作流程。
- `datasis_checker.py`：CSV 檢查核心邏輯。
- `run_checks.py`：工程師用的命令列檢查入口。
- `datasis_entry.py`：封裝後 GUI 與 AI CLI 的共同入口。
- `datasis_runtime.py`：版本、使用者路徑與錯誤記錄設定。
- `check_logic_summary.md`：檢查規則摘要。
- `datasis_app_rule_design.md`：規則與 App 設計紀錄。
- `datasis_rules.draft.yaml`：規則草稿。
- `run_app.ps1`：Windows PowerShell 啟動腳本。
- `requirements.txt`：Python 套件清單。
- `requirements-build.txt`：固定版本的封裝與 lint 工具。
- `requirements-lock.txt`：Windows Python 3.12 完整建置依賴鎖定檔。
- `datasis.spec`：PyInstaller Portable 雙入口封裝規格。
- `Start-Datasis.cmd`：NAS 發布版的一般使用者啟動器。
- `datasis-cli.cmd`：NAS 發布版的 AI agent 啟動器。
- `PACKAGING.md`：封裝、NAS 快取及程式碼簽章說明。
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

## 開發環境第一次設定

原始碼開發與封裝環境固定使用 Python 3.12。Portable 發布版的使用者不需要安裝 Python。

```powershell
cd Z:\AIWork\datasis
py -3.12 -m venv .venv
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

## NAS Portable 發布模式

正式發布採用 Portable one-folder（免安裝資料夾）模式。發布資料夾可以放在 NAS，使用者雙擊 `Start-Datasis.cmd` 後，啟動器會把該版本複製到：

```text
%LOCALAPPDATA%\Datasis\app\<版本>
```

接著從本機快取啟動，所以不需要管理員權限、不寫入 Registry（登錄檔），也不會每次從 NAS 載入大量 Python 套件。CSV 資料仍可直接選擇 NAS 上的資料夾。

目前 repository 已完成封裝前準備，但尚未產生正式 EXE 或 ZIP。

## 命令列檢查與 AI agent

`run_checks.py` 是工程師用的測試入口，可以指定每次要檢查的資料夾。

```powershell
.\.venv\Scripts\python.exe run_checks.py "<資料夾>" <web|face> [全部(合併)樣本數]
```

範例：

```powershell
.\.venv\Scripts\python.exe run_checks.py ".\sample_error_cases_web_100" web 100
```

如果資料夾每次不同，只要改第一個參數即可，不需要修改程式碼。

預設檔案範圍包含原始分檔與既有合併檔。若只要檢查資料夾中已存在的合併檔，可加上：

```powershell
--file-scope only_existing_merged
```

AI agent 建議加上 `--json`，取得固定格式的機器可讀結果，並使用 `--output-dir` 明確指定輸出位置：

```powershell
.\.venv\Scripts\python.exe run_checks.py "\\NAS\share\project" web 5712 `
  --output-dir ".\agent-output" --json
```

退出碼（exit code，程式結束狀態）定義如下：

- `0`：檢查完成且沒有資料錯誤。
- `1`：檢查完成，但發現資料錯誤。
- `2`：參數、路徑或程式執行失敗。

未指定 `--output-dir` 時，CLI 預設輸出到 `%LOCALAPPDATA%\Datasis\output`。錯誤 log 位於 `%LOCALAPPDATA%\Datasis\logs\datasis.log`。

## 封裝準備

未來要產生 Portable 候選版時執行：

```powershell
.\build_release.ps1
```

腳本會先建立隔離的 `.venv-build`、安裝固定版本依賴、執行全部測試，再使用 PyInstaller 建立 `Datasis.exe` 與 `datasis-cli.exe`。詳細流程請閱讀 `PACKAGING.md`。

新下載且未簽章的 EXE 可能觸發 Microsoft Defender SmartScreen。專案已預留 SHA-256 程式碼簽章與 timestamp（時間戳記）流程，但要降低公開發布時的提醒，仍需可信任的 Code Signing Certificate（程式碼簽章憑證）及逐步累積發布信譽。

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
