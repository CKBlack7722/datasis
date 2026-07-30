# Datasis Portable 發布設計

## 發布目標

Datasis 採用 Portable one-folder（免安裝資料夾）模式。發布資料夾可以集中放在 NAS；使用者雙擊 `Start-Datasis.cmd` 後，啟動器會將該版本快取到 `%LOCALAPPDATA%\Datasis\app\<版本>`，再從本機執行。

這個模式不需要管理員權限、不寫入 Registry（登錄檔）、不建立 Windows Service（Windows 服務），刪除本機快取即可移除。

每一份發布內容都必須使用新的版本號。已發布的版本視為 immutable（不可變），不得在 `VERSION` 不變時替換內容；例如修正 `0.9.0` 後應發布為 `0.9.1`。本機快取也遵守這個原則，同版本不會重複覆寫。

## 使用者與 AI 入口

- `Datasis.exe`：GUI（圖形使用者介面），供一般使用者操作。
- `datasis-cli.exe`：CLI（命令列介面），供 AI agent 與自動化流程操作。
- `Start-Datasis.cmd`：從 NAS 複製版本到本機快取後啟動 GUI。
- `datasis-cli.cmd`：從 NAS 複製版本到本機快取後執行 CLI，並保留 CLI 的退出碼。

AI agent 建議使用 UNC（Universal Naming Convention，通用命名慣例）網路路徑，例如 `\\NAS\share\project`，不要依賴登入後才存在的映射磁碟代號。

## 建置環境

- Windows 10/11 64-bit
- Python 3.12
- `requirements.txt`：執行階段套件版本
- `requirements-build.txt`：建置工具版本
- `requirements-lock.txt`：Windows Python 3.12 實測過的完整依賴鎖定版本
- `datasis.spec`：PyInstaller 雙入口建置規格

執行以下命令才會真正建立封裝：

```powershell
.\build_release.ps1
```

輸出位置：

```text
release\Datasis-<版本>-win64\
release\Datasis-<版本>-win64.zip
```

建置腳本會先執行全部測試，測試失敗時停止封裝。

## 程式碼簽章與 SmartScreen

未簽章的新 EXE 無法保證不出現 Microsoft Defender SmartScreen 提醒。自簽憑證只適合開發或公司集中部署，不適合公開下載。

如已取得可信任的 Code Signing Certificate（程式碼簽章憑證），請先讓 `signtool.exe` 可從 PATH 找到，再設定：

```powershell
$env:DATASIS_SIGNING_THUMBPRINT = "憑證指紋"
$env:DATASIS_TIMESTAMP_URL = "憑證機構提供的 RFC 3161 timestamp URL"
.\build_release.ps1
```

建置腳本使用 SHA-256 簽章與時間戳記，並在壓縮前驗證簽章。簽章完成後不應再修改 EXE，否則簽章會失效。

參考：

- https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation
- https://learn.microsoft.com/windows/win32/seccrypto/signtool
