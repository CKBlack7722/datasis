# Datasis CSV 資料檢查 App 規則設計草案

來源文件：`Datasis留存項目紀錄表.docx`

## 1. App 操作流程

### 1.1 先逐檔檢查，再合併同類檔案

App 先依檔名關鍵字分組，但檢查時仍以單一 CSV 為單位執行。每個檔案先依自身欄位結構套用規則，確認錯誤後再提供同類檔案的堆疊合併輸出。例如資料夾中有三個檔名包含 `問卷填答時長` 的 CSV，App 會先逐檔檢查三個檔案，檢查完成後再合併成一份輸出資料。

這樣設計的原因是：不同批次的問卷欄位可能自然不同。例如目前工作區的 `全部樣本` 中，備用1檔少了 `time4`。若先合併再檢查，可能會因為合併補空欄位而把備用1所有資料誤判成 `time4` 遺漏；逐檔檢查則只檢查該檔案實際存在的 `time1` 到 `timeN`。

合併輸出時 App 需保留來源資訊：

| 欄位 | 說明 |
|---|---|
| `_source_file` | 原始 CSV 檔名 |
| `_source_row_number` | 原始 CSV 中的資料列號 |

合併輸出需維持 CSV 格式：

| 項目 | 設計 |
|---|---|
| 檔案格式 | `.csv` |
| 編碼 | UTF-8 with BOM，也就是 UTF-8 帶簽名 |
| 欄位處理 | 不更動原始欄位名稱 |
| 資料處理 | 不改變原始資料值 |
| 來源追蹤欄位 | App 提供選項，可選擇是否額外加入 `_source_file`, `_source_row_number`；正式合併檔預設不加入，以保留原檔格式 |

合併前仍需做欄位結構檢查，但這只是合併輸出的提醒，不影響逐檔檢查：

| 狀況 | App 行為 |
|---|---|
| 同組檔案欄位名稱與順序完全一致 | 直接堆疊合併輸出 |
| 同組檔案欄位名稱相同但順序不同 | 依欄位名稱對齊後合併，並顯示提醒 |
| 同組檔案有欄位缺少或多出 | 允許合併，採欄位聯集輸出，缺少欄位以空值補齊，並顯示合併警告 |

目前工作區測試結果：

| 檔名關鍵字 | 檔案數 | 合併狀態 |
|---|---:|---|
| `問卷填答時長` | 3 | 欄位一致，可合併 |
| `問卷登入次數` | 3 | 欄位一致，可合併 |
| `單題填答時長` | 3 | 欄位一致，可合併 |
| `無反應選項次數` | 3 | 欄位一致，可合併 |
| `全部樣本` | 3 | 有欄位差異：`W202603c...全部樣本` 少了 `time4`；允許合併輸出，但逐檔檢查時不將此視為備用1檔的錯誤 |

1. 使用者選擇資料夾。
2. 使用者選擇檢查類型：
   - `web`：網調計畫
   - `face`：面訪計畫
3. App 掃描資料夾中的 `.csv` 檔。
4. App 依檔名關鍵字分組。
5. App 逐檔套用規則，例如：
   - `全部樣本`
   - `問卷填答時長`
   - `問卷登入次數`
   - `單題填答時長`
   - `無反應選項次數`
6. App 顯示錯誤清單，並可匯出錯誤 `.csv`。
7. 檢查完成後，App 可依檔名關鍵字輸出合併後的 `.csv`，編碼為 UTF-8 with BOM。

## 2. 建議增加的 App 設定功能

文件中有幾類規則無法只靠 CSV 欄位自動判斷，建議 App 增加「專案設定」區：

| 設定項目 | 用途 |
|---|---|
| 遺漏值定義 | 只將空字串、只有空白的值視為遺漏值；`NA` 或其他字符不算遺漏 |
| 是否有轉出代碼 | 僅面訪計畫需要；使用者選擇有/無轉出代碼 |
| 轉出代碼清單 | 僅面訪計畫需要；建議用半形逗號 `,` 分隔多個代碼，App 讀取時自動去除前後空白 |
| 問卷首題變項 | App 自動判斷，用於「單題填答時長」檢查首題是否有資料 |
| 問卷題目變項範圍 | App 自動判斷，扣除文件列出的核心變項後，其餘欄位視為問卷題目變項 |
| 無反應選項欄位規則 | App 自動判斷；扣除核心欄位與 `total` / `wtotal` 後，其餘欄位視為無反應選項欄位，欄位值一定為數字 |
| 完成案數 | 僅面訪計畫需要；App 提供欄位讓使用者輸入，用於「結果率」檢查 `I` 是否與完成案數相符 |

## 3. 規則輸出欄位

建議錯誤結果固定輸出以下欄位：

| 欄位 | 說明 |
|---|---|
| `file_name` | 發生錯誤的檔案 |
| `survey_type` | `web` 或 `face` |
| `file_keyword` | 套用的檔名關鍵字 |
| `rule_id` | 規則代碼 |
| `rule_name` | 規則名稱 |
| `id` | 錯誤資料列的 id；若無 id 則用列號 |
| `row_number` | CSV 原始列號 |
| `field` | 發生錯誤的欄位 |
| `value` | 原始值 |
| `message` | 錯誤說明 |

## 4. 可程式化檢查動作

| 動作代碼 | 用途 |
|---|---|
| `required_fields` | 指定欄位不可遺漏 |
| `required_pattern_fields` | 欄位名稱符合規則者不可遺漏，例如 `time1` 到 `timeN` |
| `required_when` | A 欄有資料或符合條件時，B 欄必須有資料 |
| `empty_when` | A 欄符合條件時，B 欄必須無資料 |
| `allowed_values_when` | A 欄符合條件時，B 欄值必須落在允許範圍 |
| `greater_than` | 數值必須大於指定值 |
| `sum_equals` | 指定欄位加總需等於總計欄位 |
| `all_empty_when_field_empty` | A 欄無資料時，一段欄位皆須無資料 |
| `all_required_when_field_present` | A 欄有資料時，一段欄位皆須有資料 |
| `empty_following_fields_when_empty` | A 欄無資料時，依 CSV 欄位順序檢查 A 後方全部欄位皆無資料 |

## 5. 規則整理

### A. 各計畫均適用

#### A1. 檔名包含：問卷填答時長

面訪計畫：

| rule_id | 規則 |
|---|---|
| `face_duration_001` | 除 `no`, `ptransfer`, `endtime`, `que_long`, `break_que`, `break_num` 外，其餘清單變項不可遺漏 |
| `face_duration_002` | `last = 100` 時，`result`, `pchar`, `disposition` 均為 `1`，且 `prefusal`, `pnoneligible` 均為 `0` |
| `face_duration_003` | `last != 100` 時，`result` 為 `2~4`，`pchar` 為 `2~5`，`disposition` 為 `2~8` |
| `face_duration_004` | `break_num` 有資料時，`endtime`, `que_long`, `break_que` 均有資料 |
| `face_duration_005` | `break_que` 有資料時，`endtime`, `que_long` 均有資料 |
| `face_duration_006` | `que_long` 有資料時，`endtime` 有資料 |
| `face_duration_007` | `endtime` 無資料時，依 CSV 欄位順序，`endtime` 後方全部欄位亦無資料 |
| `face_duration_008` | `result` 為 `1` 或 `2` 時，`endtime`, `que_long` 有資料 |
| `face_duration_009` | `result = 3` 時，`break_que`, `break_num` 無資料 |
| `face_duration_010` | 設有轉出代碼且 `last` 為轉出代碼時，`ptransfer` 有資料 |

網調計畫：

| rule_id | 規則 |
|---|---|
| `web_duration_001` | `id`, `wlast`, `wr` 不可遺漏 |
| `web_duration_002` | `wbreak_num` 有資料時，`wendtime`, `wque_long`, `wbreak_que` 均有資料 |
| `web_duration_003` | `wbreak_que` 有資料時，`wendtime`, `wque_long` 均有資料 |
| `web_duration_004` | `wque_long` 有資料時，`wendtime` 有資料 |
| `web_duration_005` | `wendtime` 無資料時，依 CSV 欄位順序，`wendtime` 後方全部欄位亦無資料 |
| `web_duration_006` | `wlast` 為 `1` 或 `2` 時，`wendtime`, `wque_long` 有資料 |
| `web_duration_007` | `wlast = 3` 時，`wbreak_que`, `wbreak_num` 無資料 |

#### A2. 檔名包含：全部樣本

面訪計畫：

| rule_id | 規則 |
|---|---|
| `face_all_001` | `que_freq`, `attempt` 不可遺漏，其他共通欄位沿用問卷填答時長面訪規則 |
| `face_all_002` | `attempt > 0` |
| `face_all_003` | `last = 100` 時，`result`, `pchar`, `disposition` 均為 `1`，且 `prefusal`, `pnoneligible` 均為 `0` |
| `face_all_004` | `last != 100` 時，`result` 為 `2~4`，`pchar` 為 `2~5`，`disposition` 為 `2~8` |
| `face_all_005` | 設有轉出代碼且 `last` 為轉出代碼時，`ptransfer` 有資料 |

網調計畫：

| rule_id | 規則 |
|---|---|
| `web_all_001` | `id`, `wlast`, `wr` 不可遺漏 |
| `web_all_002` | `time1` 到 `timeN` 不可遺漏 |
| `web_all_003` | `wque_freq`, `wattempt` 不可遺漏 |
| `web_all_004` | `whhmm` 有資料時，`wstartdate`, `wshhmm`, `wenddate` 均有資料 |
| `web_all_005` | `wenddate` 有資料時，`wstartdate`, `wshhmm` 均有資料 |
| `web_all_006` | `wshhmm` 有資料時，`wstartdate` 有資料 |
| `web_all_007` | `wstartdate` 無資料時，`wstartdate`, `wshhmm`, `wenddate`, `whhmm` 皆無資料 |

#### A3. 檔名包含：單題填答時長

面訪計畫：

| rule_id | 規則 |
|---|---|
| `face_item_time_001` | 除 `no`, `ptransfer`, `endtime`, 各問卷題目變項外，其餘共通欄位不可遺漏 |
| `face_item_time_002` | `last = 100` 時，`result`, `pchar`, `disposition` 均為 `1`，且 `prefusal`, `pnoneligible` 均為 `0` |
| `face_item_time_003` | `last != 100` 時，`result` 為 `2~4`，`pchar` 為 `2~5`，`disposition` 為 `2~8` |
| `face_item_time_004` | `result` 為 `1` 或 `2` 時，`endtime` 與問卷首題變項有資料 |
| `face_item_time_005` | `result = 3` 時，各問卷題目變項均無資料 |
| `face_item_time_006` | 設有轉出代碼且 `last` 為轉出代碼時，`ptransfer` 有資料 |

網調計畫：

| rule_id | 規則 |
|---|---|
| `web_item_time_001` | `id`, `wlast`, `wr` 不可遺漏 |
| `web_item_time_002` | `wlast` 為 `1` 或 `2` 時，`wendtime` 與問卷首題變項有資料 |
| `web_item_time_003` | `wlast = 3` 時，各問卷題目變項均無填答資料 |

#### A4. 檔名包含：無反應選項次數

面訪計畫：

| rule_id | 規則 |
|---|---|
| `face_nonresponse_001` | 除 `no`, `ptransfer`, 設定無反應選項之變項外，其餘共通欄位不可遺漏 |
| `face_nonresponse_002` | `last = 100` 時，`result`, `pchar`, `disposition` 均為 `1`，且 `prefusal`, `pnoneligible` 均為 `0` |
| `face_nonresponse_003` | `last != 100` 時，`result` 為 `2~4`，`pchar` 為 `2~5`，`disposition` 為 `2~8` |
| `face_nonresponse_004` | `total` 等於各題無反應選項被選取的總數 |
| `face_nonresponse_005` | 設有轉出代碼且 `last` 為轉出代碼時，`ptransfer` 有資料 |

網調計畫：

| rule_id | 規則 |
|---|---|
| `web_nonresponse_001` | `id`, `wlast`, `wr` 不可遺漏 |
| `web_nonresponse_002` | `wtotal` 不可遺漏，且等於各題無反應選項被選取的總數 |

#### A5. 檔名包含：問卷填答次數 / 問卷登入次數

面訪計畫：

| rule_id | 規則 |
|---|---|
| `face_login_count_001` | 除 `no`, `ptransfer` 外，其餘清單變項不可遺漏 |
| `face_login_count_002` | `last = 100` 時，`result`, `pchar`, `disposition` 均為 `1`，且 `prefusal`, `pnoneligible` 均為 `0` |
| `face_login_count_003` | `last != 100` 時，`result` 為 `2~4`，`pchar` 為 `2~5`，`disposition` 為 `2~8` |
| `face_login_count_004` | 設有轉出代碼且 `last` 為轉出代碼時，`ptransfer` 有資料 |

網調計畫：

| rule_id | 規則 |
|---|---|
| `web_login_count_001` | `id`, `wlast`, `wr` 不可遺漏 |
| `web_login_count_002` | `wque_freq` 不可遺漏 |

### B. 僅面訪計畫適用

#### B1. 檔名包含：訪次紀錄更改

| rule_id | 規則 |
|---|---|
| `face_visit_change_001` | `vdate1`, `vt1`, `vr1`, `vc_time1` 不可遺漏；其餘共通欄位沿用問卷填答時長面訪規則 |
| `face_visit_change_002` | `last = 100` 時，`result`, `pchar`, `disposition` 均為 `1`，且 `prefusal`, `pnoneligible` 均為 `0` |
| `face_visit_change_003` | `last != 100` 時，`result` 為 `2~4`，`pchar` 為 `2~5`，`disposition` 為 `2~8` |
| `face_visit_change_004` | 設有轉出代碼且 `last` 為轉出代碼時，`ptransfer` 有資料 |

#### B2. 檔名包含：訪次紀錄時間差

| rule_id | 規則 |
|---|---|
| `face_visit_lag_001` | `vc_time1`, `vtime1`, `vno1`, `vex1`, `lag_attempt` 不可遺漏；其餘共通欄位沿用全部樣本面訪規則 |
| `face_visit_lag_002` | `last = 100` 時，`result`, `pchar`, `disposition` 均為 `1`，且 `prefusal`, `pnoneligible` 均為 `0` |
| `face_visit_lag_003` | `last != 100` 時，`result` 為 `2~4`，`pchar` 為 `2~5`，`disposition` 為 `2~8` |
| `face_visit_lag_004` | `attempt > 0` |
| `face_visit_lag_005` | 設有轉出代碼且 `last` 為轉出代碼時，`ptransfer` 有資料 |

#### B3. 檔名包含：訪次紀錄數量

| rule_id | 規則 |
|---|---|
| `face_visit_count_001` | `no` 不可遺漏 |
| `face_visit_count_002` | `self_attempt`, `sample` 不可遺漏 |

#### B4. 檔名包含：資料更新次數

| rule_id | 規則 |
|---|---|
| `face_sync_count_001` | `no` 不可遺漏 |
| `face_sync_count_002` | `sync_total` 不可遺漏 |

#### B5. 檔名包含：轉出代碼樣本

| rule_id | 規則 |
|---|---|
| `face_transfer_sample_001` | 若專案不具轉出代碼，此類檔案可不檢查或提示「無須留存」 |
| `face_transfer_sample_002` | 若專案具轉出代碼，`tran1`, `tran2`, `tran_total`, `transferred` 不可遺漏；其餘共通欄位沿用問卷填答時長面訪規則 |
| `face_transfer_sample_003` | `last = 100` 時，`result`, `pchar`, `disposition` 均為 `1`，且 `prefusal`, `pnoneligible` 均為 `0` |
| `face_transfer_sample_004` | `last != 100` 時，`result` 為 `2~4`，`pchar` 為 `2~5`，`disposition` 為 `2~8` |
| `face_transfer_sample_005` | 設有轉出代碼且 `last` 為轉出代碼時，`ptransfer` 有資料 |

#### B6. 檔名包含：清空問卷換人重問

| rule_id | 規則 |
|---|---|
| `face_reask_001` | `qc` 不可遺漏；其餘共通欄位沿用全部樣本面訪規則 |
| `face_reask_002` | `last = 100` 時，`result`, `pchar`, `disposition` 均為 `1`，且 `prefusal`, `pnoneligible` 均為 `0` |
| `face_reask_003` | `last != 100` 時，`result` 為 `2~4`，`pchar` 為 `2~5`，`disposition` 為 `2~8` |
| `face_reask_004` | 設有轉出代碼且 `last` 為轉出代碼時，`ptransfer` 有資料 |

#### B7. 檔名包含：結果率

| rule_id | 規則 |
|---|---|
| `face_rate_001` | 所有變項不可遺漏 |
| `face_rate_002` | `I` 與完成案數相符 |

## 6. 需要確認的條件

目前主要規則已確認。後續實作時可再用更多面訪範例 CSV 驗證欄位自動判斷是否符合實際資料。
