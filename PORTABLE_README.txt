Datasis Portable

一般使用者
1. 請保持整個發布資料夾內容完整，不要只複製 Datasis.exe。
2. 從 NAS 使用時，請雙擊 Start-Datasis.cmd。
3. 啟動器會將相同版本快取到本機 LocalAppData，再從本機執行。
4. App 內可以選擇本機、映射磁碟機或 UNC 網路資料夾。

AI agent / 自動化
使用 datasis-cli.cmd，參數格式如下：
datasis-cli.cmd "\\NAS\share\survey-data" web 5712 --json

退出碼
0 = 檢查完成且沒有資料錯誤
1 = 檢查完成但資料有錯誤
2 = 參數、路徑或執行失敗

本機快取
%LOCALAPPDATA%\Datasis\app\<版本>

錯誤記錄
%LOCALAPPDATA%\Datasis\logs\datasis.log
