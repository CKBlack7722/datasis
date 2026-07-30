from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path
from uuid import uuid4

import pandas as pd

CSV_ENCODING = "utf-8-sig"

FILE_KEYWORDS = [
    "全部樣本",
    "問卷填答時長",
    "問卷登入次數",
    "問卷填答次數",
    "單題填答時長",
    "無反應選項次數",
    "訪次紀錄更改",
    "訪次紀錄時間差",
    "訪次紀錄數量",
    "訪次記錄數量",
    "資料更新次數",
    "轉出代碼樣本",
    "清空問卷換人重問",
    "結果率",
]

LOGIN_KEYWORDS = {"問卷登入次數", "問卷填答次數"}

KEYWORD_ALIASES = {
    "問卷填答次數": "問卷登入次數",
    "訪次記錄數量": "訪次紀錄數量",
}

SAMPLE_LEVEL_KEYWORDS = {
    "全部樣本",
    "問卷填答時長",
    "問卷登入次數",
    "單題填答時長",
    "無反應選項次數",
    "清空問卷換人重問",
    "訪次紀錄更改",
    "訪次紀錄時間差",
}

WEB_CORE = ["id", "wlast", "wr"]
FACE_CORE = [
    "id",
    "cno",
    "fno",
    "lno",
    "no",
    "areacode",
    "c_code",
    "t_code",
    "v_code",
    "last",
    "result",
    "pchar",
    "ptransfer",
    "prefusal",
    "pnoneligible",
    "disposition",
]

FACE_DURATION_EXTRA = ["endtime", "que_long", "break_que", "break_num"]
FACE_ALL_EXTRA = ["que_freq", "attempt"]

RULE_DESCRIPTIONS = {
    "basic_sample_count_input": "若有輸入「全部(合併)樣本數」，必須為非負整數",
    "basic_row_count": "每個最終檢查檔案的資料筆數必須與使用者輸入的「全部(合併)樣本數」相符",
    "basic_id_consistency": "樣本級檔案合併後的 id 不可重複，且必須與「全部樣本」的 id 完全一致",
    "basic_utf8_bom": "檔案格式均為 UTF-8 帶簽名",
    "basic_csv_read": "CSV 檔案必須可正常讀取",
    "basic_datetime_format": "日期時間變項（如 endtime / wendtime / tendtime 等）為西元年月日時分秒者，均須正確完整顯示",
    "basic_datetime_zero_time": "日期時間變項的時分秒不能有多筆呈現 000000",
    "face_status_schema": "面訪共通狀態檢查所需欄位必須存在",
    "face_status_100": "「last」為「100」：「result、pchar、disposition」均為「1」；「prefusal、pnoneligible」均為 0",
    "face_status_not_100": "「last」不為「100」：「result」為「2~4」；「pchar」為「2~5」；「disposition」為「2~8」",
    "face_transfer": "設有轉出代碼之計畫，且「last」為轉出代碼時，「ptransfer」具有資料",
    "web_all_001": "網調計畫／全部樣本：「id ~ wr」均無遺漏值",
    "web_all_002": "網調計畫／全部樣本：「time1 ~ timeN」均無遺漏值",
    "web_all_003": "網調計畫／全部樣本：「wque_freq ~ wattempt」均無遺漏值",
    "web_all_004": "網調計畫／全部樣本：「whhmm」具資料者，「wstartdate ~ wenddate」均具有資料",
    "web_all_005": "網調計畫／全部樣本：「wenddate」具資料者，「wstartdate ~ wshhmm」均具有資料",
    "web_all_006": "網調計畫／全部樣本：「wshhmm」具資料者，「wstartdate」具有資料",
    "web_all_007": "網調計畫／全部樣本：「wstartdate」不具資料者，「wstartdate ~ whhmm」亦不具資料",
    "web_duration_001": "網調計畫／問卷填答時長：「id ~ wr」均無遺漏值",
    "web_duration_002": "網調計畫／問卷填答時長：「wbreak_num」具資料者，「wendtime ~ wbreak_que」均具有資料",
    "web_duration_003": "網調計畫／問卷填答時長：「wbreak_que」具資料者，「wendtime ~ wque_long」均具有資料",
    "web_duration_004": "網調計畫／問卷填答時長：「wque_long」具資料者，「wendtime」具資料",
    "web_duration_005": "網調計畫／問卷填答時長：「wendtime」不具資料者，「wendtime」後之變項亦不具資料",
    "web_duration_006": "網調計畫／問卷填答時長：「wlast」為「1或2」：「wendtime、wque_long」具資料",
    "web_duration_007": "網調計畫／問卷填答時長：「wlast」為「3」：「wbreak_que、wbreak_num」不具資料",
    "web_login_count_001": "網調計畫／問卷填答或登入次數：「id ~ wr」均無遺漏值",
    "web_login_count_002": "網調計畫／問卷填答或登入次數：「wque_freq」無遺漏值",
    "web_item_time_001": "網調計畫／單題填答時長：「id ~ wr」均無遺漏值",
    "web_item_time_002": "網調計畫／單題填答時長：「wlast」為「1或2」：「wendtime」具資料，且「問卷首題變項」具資料",
    "web_item_time_003": "網調計畫／單題填答時長：「wlast」為「3」：「各問卷題目變項」均不具填答資料；但第一個題目欄位為「-」時允許",
    "web_nonresponse_001": "網調計畫／無反應選項次數：「id ~ wr」均無遺漏值",
    "web_nonresponse_002": "網調計畫／無反應選項次數：「wtotal」無遺漏值",
    "web_nonresponse_003": "網調計畫／無反應選項次數：「wtotal」與各題無反應選項被選取的總數一致",
    "face_all_001": "面訪計畫／全部樣本：除 no、ptransfer 外，其餘共通變項均無遺漏值",
    "face_all_002": "面訪計畫／全部樣本：「que_freq、attempt」均無遺漏值",
    "face_all_003": "面訪計畫／全部樣本：「attempt」應大於 0",
    "face_duration_001": "面訪計畫／問卷填答時長：除 no、ptransfer、endtime ~ break_num 外，其餘變項均無遺漏值",
    "face_duration_004": "面訪計畫／問卷填答時長：「break_num」具資料者，「endtime ~ break_que」均具有資料",
    "face_duration_005": "面訪計畫／問卷填答時長：「break_que」具資料者，「endtime ~ que_long」均具有資料",
    "face_duration_006": "面訪計畫／問卷填答時長：「que_long」具資料者，「endtime」具資料",
    "face_duration_007": "面訪計畫／問卷填答時長：「endtime」不具資料者，「endtime」後之變項亦不具資料",
    "face_duration_008": "面訪計畫／問卷填答時長：「result」為「1或2」：「endtime、que_long」具資料",
    "face_duration_009": "面訪計畫／問卷填答時長：「result」為「3」：「break_que、break_num」不具資料",
    "face_login_count_001": "面訪計畫／問卷填答或登入次數：除 no、ptransfer 外，其餘變項均無遺漏值",
    "face_login_count_002": "面訪計畫／問卷填答或登入次數：「que_freq」無遺漏值",
    "face_item_time_001": "面訪計畫／單題填答時長：除 no、ptransfer、endtime、各問卷題目變項外，其餘變項均無遺漏值",
    "face_item_time_004": "面訪計畫／單題填答時長：「result」為「1或2」：「endtime」具資料，且「問卷首題變項」具資料",
    "face_item_time_005": "面訪計畫／單題填答時長：「result」為「3」：「各問卷題目變項」均不具資料",
    "face_nonresponse_001": "面訪計畫／無反應選項次數：除 no、ptransfer 及設定無反應選項之變項外，其餘變項均無遺漏值",
    "face_nonresponse_004": "面訪計畫／無反應選項次數：「total」與各題無反應選項被選取的總數一致",
    "face_visit_change_001": "面訪計畫／訪次紀錄更改：「vdate1 ~ vc_time1」均無遺漏值；其餘變項同問卷填答時長檢查項",
    "face_visit_lag_001": "面訪計畫／訪次紀錄時間差：「vc_time1 ~ vex1、lag_attempt」均無遺漏值；其餘變項同全部樣本檢查項",
    "face_visit_lag_004": "面訪計畫／訪次紀錄時間差：「attempt」應大於 0",
    "face_visit_count_001": "面訪計畫／訪次紀錄數量：「no」無遺漏值，且「self_attempt、sample」均無遺漏值",
    "face_sync_count_001": "面訪計畫／資料更新次數：「no」無遺漏值，且「sync_total」無遺漏值",
    "face_transfer_sample_002": "面訪計畫／轉出代碼樣本：具轉出代碼時，「tran1 ~ transferred」均無遺漏值；其餘變項同問卷填答時長檢查項",
    "face_reask_001": "面訪計畫／清空問卷換人重問：「qc」無遺漏值；其餘變項同全部樣本檢查項",
    "face_rate_001": "面訪計畫／結果率：所有變項均無遺漏值",
    "face_rate_002": "面訪計畫／結果率：「I」與完成案數相符",
    "preprocess_delete_id_not_found": "刪除個案：使用者輸入的 id 必須至少在各含 id 欄位的檔案中找到；未找到者列為錯誤但不暫停後續檢查",
    "preprocess_delete_no_id_field": "刪除個案：檔案沒有 id 欄位，無法依 id 刪除，已略過該檔案",
    "preprocess_update_id_not_found": "修改 id：使用者輸入的舊 id 必須至少在各含 id 欄位的檔案中找到；未找到者列為錯誤但不暫停後續檢查",
    "preprocess_update_no_id_field": "修改 id：檔案沒有 id 欄位，無法依 id 修改，已略過該檔案",
    "preprocess_update_target_exists": "修改 id：新 id 在同一檔案已存在，修改後可能產生重複 id",
    "preprocess_update_mapping_format": "修改 id：id 對照格式必須為每列一筆舊 id 與新 id",
    "preprocess_update_duplicate_mapping": "修改 id：同一舊 id 不可設定多個新 id",
}


@dataclass
class CheckOptions:
    survey_type: str
    sample_count: str = ""
    has_transfer_codes: bool = False
    transfer_codes: tuple[str, ...] = ()
    completed_count: str = ""
    file_scope: str = "all"


@dataclass
class FileCheckResult:
    file_path: Path
    keyword: str
    row_count: int
    columns: list[str]
    errors: list[dict]
    warnings: list[str]


@dataclass
class AutoCheckPlan:
    source_files: list[Path]
    existing_merged_files: list[Path]
    single_source_files: list[Path]
    merge_groups: dict[str, list[Path]]


def is_missing(value: object) -> bool:
    if value is None:
        return True
    return str(value).strip() == ""


def normalize_number(value: object) -> float | None:
    if is_missing(value):
        return None
    try:
        return float(str(value).strip())
    except ValueError:
        return None


def numeric_equals(value: object, target: float) -> bool:
    number = normalize_number(value)
    return number is not None and number == float(target)


def numeric_in(value: object, allowed: Iterable[float]) -> bool:
    number = normalize_number(value)
    if number is None:
        return False
    return number in {float(v) for v in allowed}


def numeric_range(value: object, low: float, high: float) -> bool:
    number = normalize_number(value)
    return number is not None and low <= number <= high


def find_keyword(file_name: str) -> str:
    for keyword in FILE_KEYWORDS:
        if keyword in file_name:
            return KEYWORD_ALIASES.get(keyword, keyword)
    return ""


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding=CSV_ENCODING)


EXCLUDED_DISCOVERY_DIRS = {"datasis_processed", "output", "__pycache__"}


def is_existing_merged_file(path: str | Path) -> bool:
    return "合併" in Path(path).stem


def discover_csv_files(folder: str | Path, recursive: bool = True, file_scope: str = "all") -> list[Path]:
    root = Path(folder)
    files = []
    pattern = "**/*.csv" if recursive else "*.csv"
    for path in sorted(root.glob(pattern)):
        relative_parts = {part.lower() for part in path.relative_to(root).parts[:-1]}
        if relative_parts & EXCLUDED_DISCOVERY_DIRS:
            continue
        name = path.name
        lower_name = name.lower()
        if lower_name.startswith(("datasis_errors", "sample_errors")):
            continue
        is_merged = is_existing_merged_file(path)
        if file_scope == "exclude_existing_merged" and is_merged:
            continue
        if file_scope == "only_existing_merged" and not is_merged:
            continue
        files.append(path)
    return files


def build_auto_check_plan(folder: str | Path, file_scope: str = "all") -> AutoCheckPlan:
    files = discover_csv_files(folder, file_scope="all")
    existing_merged_files = [path for path in files if is_existing_merged_file(path)]
    source_files = [path for path in files if not is_existing_merged_file(path)]

    if file_scope == "only_existing_merged":
        source_files = []
    elif file_scope == "exclude_existing_merged":
        existing_merged_files = []

    grouped_sources: dict[str, list[Path]] = {}
    single_source_files: list[Path] = []
    for path in source_files:
        keyword = find_keyword(path.name)
        if not keyword:
            single_source_files.append(path)
            continue
        grouped_sources.setdefault(keyword, []).append(path)

    merge_groups: dict[str, list[Path]] = {}
    for keyword, group in grouped_sources.items():
        if len(group) >= 2:
            merge_groups[keyword] = group
        else:
            single_source_files.extend(group)

    return AutoCheckPlan(
        source_files=source_files,
        existing_merged_files=existing_merged_files,
        single_source_files=sorted(single_source_files),
        merge_groups={keyword: sorted(group) for keyword, group in sorted(merge_groups.items())},
    )


def basic_error(
    file_name: str,
    keyword: str,
    rule_id: str,
    field: str,
    value: object,
    message: str,
    id_value: str = "",
) -> dict:
    return {
        "file_name": file_name,
        "survey_type": "",
        "file_keyword": keyword,
        "rule_id": rule_id,
        "rule_name": RULE_DESCRIPTIONS.get(rule_id, "基本檔案格式及樣本編號檢查"),
        "id": id_value,
        "row_number": "",
        "field": field,
        "value": "" if value is None else value,
        "message": message,
    }


def has_utf8_bom(path: Path) -> bool:
    return path.read_bytes()[:3] == b"\xef\xbb\xbf"


def is_datetime_field(field: str) -> bool:
    name = field.lower()
    if re.fullmatch(r"time\d+", name):
        return False
    return (
        name in {"endtime", "wendtime", "tendtime"}
        or name.endswith(("endtime", "_time"))
        or re.fullmatch(r".*_time\d+[a-z]?", name) is not None
        or re.fullmatch(r"vc_?time\d*[a-z]?", name) is not None
        or re.fullmatch(r"vctime\d*[a-z]?", name) is not None
    )


def validate_datetime_value(value: object) -> bool:
    text = str(value).strip()
    if is_missing(text):
        return True
    if not re.fullmatch(r"\d{14}", text):
        return False
    try:
        datetime.strptime(text, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return False
    return True


def run_basic_checks(
    folder: str | Path,
    options: CheckOptions,
    files: list[Path] | None = None,
) -> tuple[list[dict], list[str]]:
    folder_path = Path(folder)
    files = list(files) if files is not None else discover_csv_files(folder_path, file_scope=options.file_scope)
    errors: list[dict] = []
    warnings: list[str] = []

    sample_count_text = options.sample_count.strip()
    sample_count = normalize_number(sample_count_text) if sample_count_text else None
    sample_count_is_valid = (
        sample_count is not None
        and isfinite(sample_count)
        and sample_count >= 0
        and sample_count.is_integer()
    )
    if sample_count_text and not sample_count_is_valid:
        errors.append(
            basic_error(
                "",
                "",
                "basic_sample_count_input",
                "全部(合併)樣本數",
                options.sample_count,
                "全部(合併)樣本數必須為非負整數；不需要比對時可留空",
            )
        )

    row_counts_by_file: list[tuple[Path, str, int]] = []
    ids_by_keyword: dict[str, list[str]] = {}
    missing_id_count_by_keyword: dict[str, int] = {}
    for file_path in files:
        keyword = find_keyword(file_path.name)
        if not has_utf8_bom(file_path):
            errors.append(
                basic_error(
                    file_path.name,
                    keyword,
                    "basic_utf8_bom",
                    "file_encoding",
                    "",
                    "檔案格式必須為 UTF-8 with BOM",
                )
            )
        try:
            df = read_csv(file_path)
        # Any CSV decoding or parser failure should be reported for this file.
        except Exception as exc:  # noqa: BLE001
            errors.append(
                basic_error(
                    file_path.name,
                    keyword,
                    "basic_csv_read",
                    "csv",
                    "",
                    f"CSV 讀取失敗：{exc}",
                )
            )
            continue

        row_counts_by_file.append((file_path, keyword, len(df)))

        if keyword and keyword in SAMPLE_LEVEL_KEYWORDS:
            if "id" not in df.columns:
                errors.append(
                    basic_error(
                        file_path.name,
                        keyword,
                        "basic_id_consistency",
                        "id",
                        "",
                        "樣本級檔案缺少 id 欄位，無法執行跨檔 id 一致性檢查",
                    )
                )
            else:
                ids = df["id"].astype(str).str.strip().tolist()
                ids_by_keyword.setdefault(keyword, []).extend(id_value for id_value in ids if id_value)
                missing_id_count_by_keyword[keyword] = missing_id_count_by_keyword.get(keyword, 0) + sum(
                    1 for id_value in ids if not id_value
                )

        for field in [c for c in df.columns if is_datetime_field(c)]:
            invalid_count = 0
            zero_time_count = 0
            first_invalid_value = ""
            first_invalid_row = ""
            for row_pos, value in df[field].items():
                text = str(value).strip()
                if is_missing(text):
                    continue
                if not validate_datetime_value(text):
                    invalid_count += 1
                    if not first_invalid_value:
                        first_invalid_value = text
                        first_invalid_row = str(int(row_pos) + 2)
                elif text[-6:] == "000000":
                    zero_time_count += 1
            if invalid_count:
                errors.append(
                    basic_error(
                        file_path.name,
                        keyword,
                        "basic_datetime_format",
                        field,
                        first_invalid_value,
                        f"{field} 應為完整正確的西元年月日時分秒 14 碼；共 {invalid_count} 筆格式錯誤，第一筆在列 {first_invalid_row}",
                    )
                )
            if zero_time_count > 1:
                errors.append(
                    basic_error(
                        file_path.name,
                        keyword,
                        "basic_datetime_zero_time",
                        field,
                        "000000",
                        f"{field} 的時分秒有 {zero_time_count} 筆呈現 000000，不可有多筆",
                    )
                )

    if sample_count_text and sample_count_is_valid:
        expected = int(sample_count)
        for file_path, keyword, row_count in row_counts_by_file:
            if row_count != expected:
                errors.append(
                    basic_error(
                        file_path.name,
                        keyword,
                        "basic_row_count",
                        "row_count",
                        row_count,
                        f"最終檢查檔案共有 {row_count} 筆，與設定值 {expected} 不符",
                    )
                )

    baseline_ids = ids_by_keyword.get("全部樣本")
    baseline_set = set(baseline_ids) if baseline_ids is not None else None
    if ids_by_keyword and baseline_set is None:
        warnings.append("沒有「全部樣本」檔案，已略過跨檔 id 一致性比較")

    for keyword, ids in sorted(ids_by_keyword.items()):
        seen_ids: set[str] = set()
        duplicate_ids: list[str] = []
        for id_value in ids:
            if id_value in seen_ids:
                duplicate_ids.append(id_value)
            else:
                seen_ids.add(id_value)

        missing_ids = sorted(baseline_set - seen_ids) if baseline_set is not None else []
        extra_ids = sorted(seen_ids - baseline_set) if baseline_set is not None else []
        missing_id_count = missing_id_count_by_keyword.get(keyword, 0)
        if not (duplicate_ids or missing_ids or extra_ids or missing_id_count):
            continue

        details: list[str] = []
        first_problem_id = ""
        if missing_id_count:
            details.append(f"空白 id {missing_id_count} 筆")
        if duplicate_ids:
            details.append(f"重複 id {len(duplicate_ids)} 筆，第一筆：{duplicate_ids[0]}")
            first_problem_id = duplicate_ids[0]
        if missing_ids:
            details.append(f"少於全部樣本 {len(missing_ids)} 筆，第一筆：{missing_ids[0]}")
            first_problem_id = first_problem_id or missing_ids[0]
        if extra_ids:
            details.append(f"多於全部樣本 {len(extra_ids)} 筆，第一筆：{extra_ids[0]}")
            first_problem_id = first_problem_id or extra_ids[0]
        errors.append(
            basic_error(
                "",
                keyword,
                "basic_id_consistency",
                "id",
                first_problem_id,
                "；".join(details),
                id_value=first_problem_id,
            )
        )

    if errors:
        warnings.append("基本檔案格式及樣本編號檢查未通過，已暫停後續檢查")
    return errors, warnings


def add_error(
    errors: list[dict],
    df: pd.DataFrame,
    file_path: Path,
    keyword: str,
    rule_id: str,
    rule_name: str,
    row_pos: int | None,
    field: str,
    value: object,
    message: str,
) -> None:
    if row_pos is None:
        row_number = ""
        id_value = ""
    else:
        row_number = row_pos + 2
        id_value = df.iloc[row_pos].get("id", "")
    errors.append(
        {
            "file_name": file_path.name,
            "survey_type": "",
            "file_keyword": keyword,
            "rule_id": rule_id,
            "rule_name": RULE_DESCRIPTIONS.get(rule_id, rule_name),
            "id": id_value,
            "row_number": row_number,
            "field": field,
            "value": "" if value is None else value,
            "message": message,
        }
    )


def add_schema_error(
    errors: list[dict],
    df: pd.DataFrame,
    file_path: Path,
    keyword: str,
    rule_id: str,
    field: str,
    message: str,
) -> None:
    add_error(errors, df, file_path, keyword, rule_id, "欄位結構檢查", None, field, "", message)


def require_fields(
    errors: list[dict],
    df: pd.DataFrame,
    file_path: Path,
    keyword: str,
    rule_id: str,
    fields: list[str],
) -> None:
    for field in fields:
        if field not in df.columns:
            add_schema_error(errors, df, file_path, keyword, rule_id, field, f"缺少必要欄位：{field}")
            continue
        missing_mask = df[field].map(is_missing)
        for row_pos, value in df.loc[missing_mask, field].items():
            add_error(
                errors,
                df,
                file_path,
                keyword,
                rule_id,
                "欄位不可遺漏",
                int(row_pos),
                field,
                value,
                f"{field} 不可遺漏",
            )


def require_when(
    errors: list[dict],
    df: pd.DataFrame,
    file_path: Path,
    keyword: str,
    rule_id: str,
    condition,
    fields: list[str],
    rule_name: str,
) -> None:
    for field in fields:
        if field not in df.columns:
            add_schema_error(errors, df, file_path, keyword, rule_id, field, f"缺少必要欄位：{field}")
            continue
    for row_pos, row in df.iterrows():
        if condition(row):
            for field in fields:
                if field in df.columns and is_missing(row[field]):
                    add_error(errors, df, file_path, keyword, rule_id, rule_name, int(row_pos), field, row[field], f"{field} 必須有資料")


def empty_when(
    errors: list[dict],
    df: pd.DataFrame,
    file_path: Path,
    keyword: str,
    rule_id: str,
    condition,
    fields: list[str],
    rule_name: str,
) -> None:
    for row_pos, row in df.iterrows():
        if condition(row):
            for field in fields:
                if field in df.columns and not is_missing(row[field]):
                    add_error(errors, df, file_path, keyword, rule_id, rule_name, int(row_pos), field, row[field], f"{field} 應無資料")


def empty_following_when_empty(
    errors: list[dict],
    df: pd.DataFrame,
    file_path: Path,
    keyword: str,
    rule_id: str,
    trigger: str,
) -> None:
    if trigger not in df.columns:
        add_schema_error(errors, df, file_path, keyword, rule_id, trigger, f"缺少必要欄位：{trigger}")
        return
    columns = list(df.columns)
    following = columns[columns.index(trigger) + 1 :]
    for row_pos, row in df.iterrows():
        if is_missing(row[trigger]):
            for field in following:
                if not is_missing(row[field]):
                    add_error(
                        errors,
                        df,
                        file_path,
                        keyword,
                        rule_id,
                        "後方欄位應無資料",
                        int(row_pos),
                        field,
                        row[field],
                        f"{trigger} 無資料時，後方欄位 {field} 應無資料",
                    )


def check_face_status(
    errors: list[dict],
    df: pd.DataFrame,
    file_path: Path,
    keyword: str,
    options: CheckOptions,
) -> None:
    needed = ["last", "result", "pchar", "disposition", "prefusal", "pnoneligible"]
    for field in needed:
        if field not in df.columns:
            add_schema_error(errors, df, file_path, keyword, "face_status_schema", field, f"缺少必要欄位：{field}")
            return

    for row_pos, row in df.iterrows():
        if numeric_equals(row["last"], 100):
            expected = {
                "result": [1],
                "pchar": [1],
                "disposition": [1],
                "prefusal": [0],
                "pnoneligible": [0],
            }
            for field, allowed in expected.items():
                if not numeric_in(row[field], allowed):
                    add_error(errors, df, file_path, keyword, "face_status_100", "last=100 狀態檢查", int(row_pos), field, row[field], f"{field} 應為 {allowed[0]}")
        else:
            ranges = {"result": (2, 4), "pchar": (2, 5), "disposition": (2, 8)}
            for field, (low, high) in ranges.items():
                if not numeric_range(row[field], low, high):
                    add_error(errors, df, file_path, keyword, "face_status_not_100", "last!=100 狀態檢查", int(row_pos), field, row[field], f"{field} 應介於 {low}~{high}")

        if options.has_transfer_codes and str(row.get("last", "")).strip() in options.transfer_codes:
            if "ptransfer" not in df.columns:
                add_schema_error(errors, df, file_path, keyword, "face_transfer", "ptransfer", "缺少必要欄位：ptransfer")
            elif is_missing(row["ptransfer"]):
                add_error(errors, df, file_path, keyword, "face_transfer", "轉出代碼檢查", int(row_pos), "ptransfer", row["ptransfer"], "last 為轉出代碼時，ptransfer 必須有資料")


def web_all(df: pd.DataFrame, file_path: Path, keyword: str) -> list[dict]:
    errors: list[dict] = []
    require_fields(errors, df, file_path, keyword, "web_all_001", WEB_CORE)
    time_fields = sorted(
        [c for c in df.columns if re.fullmatch(r"time\d+", c)],
        key=lambda field: int(field[4:]),
    )
    for row_pos, row in df.iterrows():
        last_filled_time_index = -1
        for index, field in enumerate(time_fields):
            if not is_missing(row.get(field, "")):
                last_filled_time_index = index
        for field in time_fields[: last_filled_time_index + 1]:
            if is_missing(row.get(field, "")):
                add_error(errors, df, file_path, keyword, "web_all_002", "time 欄位不可遺漏", int(row_pos), field, row.get(field, ""), f"{field} 不可遺漏")
    require_fields(errors, df, file_path, keyword, "web_all_003", ["wque_freq", "wattempt"])
    require_when(errors, df, file_path, keyword, "web_all_004", lambda r: not is_missing(r.get("whhmm", "")), ["wstartdate", "wshhmm", "wenddate"], "whhmm 有資料時前置欄位檢查")
    require_when(errors, df, file_path, keyword, "web_all_005", lambda r: not is_missing(r.get("wenddate", "")), ["wstartdate", "wshhmm"], "wenddate 有資料時前置欄位檢查")
    require_when(errors, df, file_path, keyword, "web_all_006", lambda r: not is_missing(r.get("wshhmm", "")), ["wstartdate"], "wshhmm 有資料時前置欄位檢查")
    empty_when(errors, df, file_path, keyword, "web_all_007", lambda r: is_missing(r.get("wstartdate", "")), ["wstartdate", "wshhmm", "wenddate", "whhmm"], "wstartdate 無資料時欄位應無資料")
    return errors


def web_duration(df: pd.DataFrame, file_path: Path, keyword: str) -> list[dict]:
    errors: list[dict] = []
    require_fields(errors, df, file_path, keyword, "web_duration_001", WEB_CORE)
    require_when(errors, df, file_path, keyword, "web_duration_002", lambda r: not is_missing(r.get("wbreak_num", "")), ["wendtime", "wque_long", "wbreak_que"], "wbreak_num 有資料時前置欄位檢查")
    require_when(errors, df, file_path, keyword, "web_duration_003", lambda r: not is_missing(r.get("wbreak_que", "")), ["wendtime", "wque_long"], "wbreak_que 有資料時前置欄位檢查")
    require_when(errors, df, file_path, keyword, "web_duration_004", lambda r: not is_missing(r.get("wque_long", "")), ["wendtime"], "wque_long 有資料時前置欄位檢查")
    empty_following_when_empty(errors, df, file_path, keyword, "web_duration_005", "wendtime")
    require_when(errors, df, file_path, keyword, "web_duration_006", lambda r: numeric_in(r.get("wlast", ""), [1, 2]), ["wendtime", "wque_long"], "wlast=1或2 欄位檢查")
    empty_when(errors, df, file_path, keyword, "web_duration_007", lambda r: numeric_equals(r.get("wlast", ""), 3), ["wbreak_que", "wbreak_num"], "wlast=3 欄位檢查")
    return errors


def web_login(df: pd.DataFrame, file_path: Path, keyword: str) -> list[dict]:
    errors: list[dict] = []
    require_fields(errors, df, file_path, keyword, "web_login_count_001", WEB_CORE)
    require_fields(errors, df, file_path, keyword, "web_login_count_002", ["wque_freq"])
    return errors


def web_item_time(df: pd.DataFrame, file_path: Path, keyword: str) -> list[dict]:
    errors: list[dict] = []
    core = WEB_CORE + ["wendtime"]
    question_fields = [c for c in df.columns if c not in core]
    first_question = question_fields[0] if question_fields else None
    require_fields(errors, df, file_path, keyword, "web_item_time_001", WEB_CORE)
    fields = ["wendtime"] + ([first_question] if first_question else [])
    require_when(errors, df, file_path, keyword, "web_item_time_002", lambda r: numeric_in(r.get("wlast", ""), [1, 2]), fields, "wlast=1或2 欄位檢查")
    for row_pos, row in df.iterrows():
        if numeric_equals(row.get("wlast", ""), 3):
            for index, field in enumerate(question_fields):
                value = row.get(field, "")
                if index == 0 and str(value).strip() == "-":
                    continue
                if not is_missing(value):
                    add_error(errors, df, file_path, keyword, "web_item_time_003", "wlast=3 題目欄位檢查", int(row_pos), field, value, f"{field} 應無資料")
    return errors


def web_nonresponse(df: pd.DataFrame, file_path: Path, keyword: str) -> list[dict]:
    errors: list[dict] = []
    core = WEB_CORE + ["wtotal"]
    source_fields = [c for c in df.columns if c not in core]
    require_fields(errors, df, file_path, keyword, "web_nonresponse_001", WEB_CORE)
    require_fields(errors, df, file_path, keyword, "web_nonresponse_002", ["wtotal"])
    if "wtotal" in df.columns and source_fields:
        for row_pos, row in df.iterrows():
            total = normalize_number(row["wtotal"])
            sources = [normalize_number(row[field]) or 0 for field in source_fields]
            if total is None or sum(sources) != total:
                add_error(errors, df, file_path, keyword, "web_nonresponse_003", "無反應選項加總檢查", int(row_pos), "wtotal", row["wtotal"], "wtotal 應等於無反應選項欄位加總")
    return errors


def face_required_common(errors: list[dict], df: pd.DataFrame, file_path: Path, keyword: str, rule_id: str, exclude: list[str]) -> None:
    fields = [field for field in FACE_CORE if field not in exclude]
    require_fields(errors, df, file_path, keyword, rule_id, fields)


def face_all(df: pd.DataFrame, file_path: Path, keyword: str, options: CheckOptions) -> list[dict]:
    errors: list[dict] = []
    face_required_common(errors, df, file_path, keyword, "face_all_001", ["no", "ptransfer"])
    require_fields(errors, df, file_path, keyword, "face_all_002", ["que_freq", "attempt"])
    if "attempt" in df.columns:
        for row_pos, value in df["attempt"].items():
            number = normalize_number(value)
            if number is None or number <= 0:
                add_error(errors, df, file_path, keyword, "face_all_003", "attempt 檢查", int(row_pos), "attempt", value, "attempt 應大於 0")
    check_face_status(errors, df, file_path, keyword, options)
    return errors


def face_duration(df: pd.DataFrame, file_path: Path, keyword: str, options: CheckOptions) -> list[dict]:
    errors: list[dict] = []
    face_required_common(errors, df, file_path, keyword, "face_duration_001", ["no", "ptransfer"])
    require_when(errors, df, file_path, keyword, "face_duration_004", lambda r: not is_missing(r.get("break_num", "")), ["endtime", "que_long", "break_que"], "break_num 有資料時前置欄位檢查")
    require_when(errors, df, file_path, keyword, "face_duration_005", lambda r: not is_missing(r.get("break_que", "")), ["endtime", "que_long"], "break_que 有資料時前置欄位檢查")
    require_when(errors, df, file_path, keyword, "face_duration_006", lambda r: not is_missing(r.get("que_long", "")), ["endtime"], "que_long 有資料時前置欄位檢查")
    empty_following_when_empty(errors, df, file_path, keyword, "face_duration_007", "endtime")
    require_when(errors, df, file_path, keyword, "face_duration_008", lambda r: numeric_in(r.get("result", ""), [1, 2]), ["endtime", "que_long"], "result=1或2 欄位檢查")
    empty_when(errors, df, file_path, keyword, "face_duration_009", lambda r: numeric_equals(r.get("result", ""), 3), ["break_que", "break_num"], "result=3 欄位檢查")
    check_face_status(errors, df, file_path, keyword, options)
    return errors


def face_login(df: pd.DataFrame, file_path: Path, keyword: str, options: CheckOptions) -> list[dict]:
    errors: list[dict] = []
    face_required_common(errors, df, file_path, keyword, "face_login_count_001", ["no", "ptransfer"])
    require_fields(errors, df, file_path, keyword, "face_login_count_002", ["que_freq"])
    check_face_status(errors, df, file_path, keyword, options)
    return errors


def face_item_time(df: pd.DataFrame, file_path: Path, keyword: str, options: CheckOptions) -> list[dict]:
    errors: list[dict] = []
    core = FACE_CORE + ["endtime"]
    question_fields = [c for c in df.columns if c not in core]
    first_question = question_fields[0] if question_fields else None
    face_required_common(errors, df, file_path, keyword, "face_item_time_001", ["no", "ptransfer"])
    fields = ["endtime"] + ([first_question] if first_question else [])
    require_when(errors, df, file_path, keyword, "face_item_time_004", lambda r: numeric_in(r.get("result", ""), [1, 2]), fields, "result=1或2 欄位檢查")
    empty_when(errors, df, file_path, keyword, "face_item_time_005", lambda r: numeric_equals(r.get("result", ""), 3), question_fields, "result=3 題目欄位檢查")
    check_face_status(errors, df, file_path, keyword, options)
    return errors


def face_nonresponse(df: pd.DataFrame, file_path: Path, keyword: str, options: CheckOptions) -> list[dict]:
    errors: list[dict] = []
    core = FACE_CORE + ["total"]
    source_fields = [c for c in df.columns if c not in core]
    face_required_common(errors, df, file_path, keyword, "face_nonresponse_001", ["no", "ptransfer"])
    require_fields(errors, df, file_path, keyword, "face_nonresponse_004", ["total"])
    if "total" in df.columns and source_fields:
        for row_pos, row in df.iterrows():
            total = normalize_number(row["total"])
            sources = [normalize_number(row[field]) or 0 for field in source_fields]
            if total is None or sum(sources) != total:
                add_error(errors, df, file_path, keyword, "face_nonresponse_004", "無反應選項加總檢查", int(row_pos), "total", row["total"], "total 應等於無反應選項欄位加總")
    check_face_status(errors, df, file_path, keyword, options)
    return errors


def completed_count_target(file_name: str, completed_count: str) -> float | None:
    text = completed_count.strip()
    if not text:
        return None
    direct = normalize_number(text)
    if direct is not None:
        return direct
    for part in re.split(r"[;,]", text):
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        if key.strip() and key.strip() in file_name:
            return normalize_number(value)
    return None


def face_rate(df: pd.DataFrame, file_path: Path, keyword: str, options: CheckOptions) -> list[dict]:
    errors: list[dict] = []
    last_row_pos = len(df) - 1
    for field in df.columns:
        if field in {"initial_no", "name"}:
            rows_to_check = df.index[df.index != last_row_pos]
            missing_mask = df.loc[rows_to_check, field].map(is_missing)
            for row_pos, value in df.loc[rows_to_check, field][missing_mask].items():
                add_error(errors, df, file_path, keyword, "face_rate_001", "結果率欄位不可遺漏", int(row_pos), field, value, f"{field} 不可遺漏")
        else:
            require_fields(errors, df, file_path, keyword, "face_rate_001", [field])

    if "I" in df.columns:
        target = completed_count_target(file_path.name, options.completed_count)
        if target is not None and len(df) > 0:
            value = df.iloc[last_row_pos]["I"]
            if not numeric_equals(value, target):
                add_error(errors, df, file_path, keyword, "face_rate_002", "完成案數比對", last_row_pos, "I", value, "結果率彙總列 I 應與使用者輸入的完成案數相符")
    return errors


def face_simple(df: pd.DataFrame, file_path: Path, keyword: str, options: CheckOptions) -> list[dict]:
    errors: list[dict] = []
    if keyword == "訪次紀錄更改":
        require_fields(errors, df, file_path, keyword, "face_visit_change_001", ["vdate1", "vt1", "vr1", "vc_time1"])
        face_required_common(errors, df, file_path, keyword, "face_visit_change_001", ["no", "ptransfer"])
        check_face_status(errors, df, file_path, keyword, options)
    elif keyword == "訪次紀錄時間差":
        require_fields(errors, df, file_path, keyword, "face_visit_lag_001", ["vc_time1", "vtime1", "vno1", "vex1", "lag_attempt"])
        face_required_common(errors, df, file_path, keyword, "face_visit_lag_001", ["no", "ptransfer"])
        require_fields(errors, df, file_path, keyword, "face_visit_lag_004", ["attempt"])
        if "attempt" in df.columns:
            for row_pos, value in df["attempt"].items():
                number = normalize_number(value)
                if number is None or number <= 0:
                    add_error(errors, df, file_path, keyword, "face_visit_lag_004", "attempt 檢查", int(row_pos), "attempt", value, "attempt 應大於 0")
        check_face_status(errors, df, file_path, keyword, options)
    elif keyword == "訪次紀錄數量":
        require_fields(errors, df, file_path, keyword, "face_visit_count_001", ["no", "self_attempt", "sample"])
    elif keyword == "資料更新次數":
        require_fields(errors, df, file_path, keyword, "face_sync_count_001", ["no", "sync_total"])
    elif keyword == "轉出代碼樣本":
        if not options.has_transfer_codes:
            return errors
        face_required_common(errors, df, file_path, keyword, "face_transfer_sample_002", ["no", "ptransfer"])
        require_fields(errors, df, file_path, keyword, "face_transfer_sample_002", ["tran1", "tran2", "tran_total", "transferred"])
        check_face_status(errors, df, file_path, keyword, options)
    elif keyword == "清空問卷換人重問":
        require_fields(errors, df, file_path, keyword, "face_reask_001", ["qc"])
        face_required_common(errors, df, file_path, keyword, "face_reask_001", ["no", "ptransfer"])
        require_fields(errors, df, file_path, keyword, "face_reask_001", ["attempt"])
        if "attempt" in df.columns:
            for row_pos, value in df["attempt"].items():
                number = normalize_number(value)
                if number is None or number <= 0:
                    add_error(errors, df, file_path, keyword, "face_reask_001", "attempt 檢查", int(row_pos), "attempt", value, "attempt 應大於 0")
        check_face_status(errors, df, file_path, keyword, options)
    elif keyword == "結果率":
        errors.extend(face_rate(df, file_path, keyword, options))
    return errors


def check_file(file_path: Path, options: CheckOptions) -> FileCheckResult:
    keyword = find_keyword(file_path.name)
    df = read_csv(file_path)
    warnings: list[str] = []
    if not keyword:
        return FileCheckResult(file_path, "", len(df), list(df.columns), [], [f"無法由檔名判斷檢查規則：{file_path.name}"])

    if options.survey_type == "web":
        if keyword == "全部樣本":
            errors = web_all(df, file_path, keyword)
        elif keyword == "問卷填答時長":
            errors = web_duration(df, file_path, keyword)
        elif keyword == "問卷登入次數":
            errors = web_login(df, file_path, keyword)
        elif keyword == "單題填答時長":
            errors = web_item_time(df, file_path, keyword)
        elif keyword == "無反應選項次數":
            errors = web_nonresponse(df, file_path, keyword)
        else:
            errors = []
            warnings.append(f"網調模式未套用此面訪專用檔案：{file_path.name}")
    else:
        if keyword == "全部樣本":
            errors = face_all(df, file_path, keyword, options)
        elif keyword == "問卷填答時長":
            errors = face_duration(df, file_path, keyword, options)
        elif keyword == "問卷登入次數":
            errors = face_login(df, file_path, keyword, options)
        elif keyword == "單題填答時長":
            errors = face_item_time(df, file_path, keyword, options)
        elif keyword == "無反應選項次數":
            errors = face_nonresponse(df, file_path, keyword, options)
        else:
            errors = face_simple(df, file_path, keyword, options)

    for error in errors:
        error["survey_type"] = options.survey_type
    return FileCheckResult(file_path, keyword, len(df), list(df.columns), errors, warnings)


def check_files(
    files: list[Path],
    options: CheckOptions,
    folder: str | Path = ".",
) -> tuple[list[FileCheckResult], pd.DataFrame, list[str]]:
    basic_errors, basic_warnings = run_basic_checks(folder, options, files=files)
    if basic_errors:
        for error in basic_errors:
            error["survey_type"] = options.survey_type
        errors_df = pd.DataFrame(
            basic_errors,
            columns=["file_name", "survey_type", "file_keyword", "rule_id", "rule_name", "id", "row_number", "field", "value", "message"],
        )
        return [], errors_df, basic_warnings

    results: list[FileCheckResult] = []
    all_errors: list[dict] = []
    warnings: list[str] = basic_warnings[:]
    for file_path in files:
        result = check_file(file_path, options)
        results.append(result)
        all_errors.extend(result.errors)
        warnings.extend(result.warnings)
    errors_df = pd.DataFrame(
        all_errors,
        columns=["file_name", "survey_type", "file_keyword", "rule_id", "rule_name", "id", "row_number", "field", "value", "message"],
    )
    warnings.extend(schema_warnings(results))
    return results, errors_df, warnings


def check_folder(folder: str | Path, options: CheckOptions) -> tuple[list[FileCheckResult], pd.DataFrame, list[str]]:
    files = discover_csv_files(folder, file_scope=options.file_scope)
    return check_files(files, options, folder=folder)


def schema_warnings(results: list[FileCheckResult]) -> list[str]:
    warnings: list[str] = []
    by_keyword: dict[str, list[FileCheckResult]] = {}
    for result in results:
        if result.keyword:
            by_keyword.setdefault(result.keyword, []).append(result)
    for keyword, group in by_keyword.items():
        if keyword == "結果率":
            continue
        if len(group) < 2:
            continue
        base = group[0]
        base_cols = base.columns
        base_set = set(base_cols)
        for result in group[1:]:
            if result.columns == base_cols:
                continue
            missing = [c for c in base_cols if c not in set(result.columns)]
            extra = [c for c in result.columns if c not in base_set]
            if missing or extra:
                warnings.append(f"{keyword} 合併欄位差異：{result.file_path.name} 缺少 {missing or '無'}，多出 {extra or '無'}")
            else:
                warnings.append(f"{keyword} 合併欄位順序差異：{result.file_path.name} 將依欄位名稱對齊")
    return warnings


def merge_group(results: list[FileCheckResult], keyword: str, include_source_columns: bool = True) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    union_columns: list[str] = []
    for result in results:
        if result.keyword != keyword:
            continue
        df = read_csv(result.file_path)
        for column in df.columns:
            if column not in union_columns:
                union_columns.append(column)
        if include_source_columns:
            df["_source_file"] = result.file_path.name
            df["_source_row_number"] = list(range(2, len(df) + 2))
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    output_columns = union_columns + (["_source_file", "_source_row_number"] if include_source_columns else [])
    return pd.concat([frame.reindex(columns=output_columns, fill_value="") for frame in frames], ignore_index=True)


def write_csv(df: pd.DataFrame, path: str | Path) -> None:
    df.to_csv(path, index=False, encoding=CSV_ENCODING)


def merge_auto_groups(
    folder: str | Path,
    merge_groups: dict[str, list[Path]],
    include_source_columns: bool = False,
) -> tuple[Path | None, list[Path]]:
    if not merge_groups:
        return None, []

    source_folder = Path(folder)
    merge_dir = (
        source_folder
        / "datasis_processed"
        / f"merged_run_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:6]}"
    )
    merge_dir.mkdir(parents=True, exist_ok=True)
    merged_files: list[Path] = []
    for keyword, paths in merge_groups.items():
        results = []
        for path in paths:
            df = read_csv(path)
            results.append(FileCheckResult(path, keyword, len(df), list(df.columns), [], []))
        merged = merge_group(results, keyword, include_source_columns=include_source_columns)
        if merged.empty:
            continue
        output_path = merge_dir / f"合併_{keyword}_更新.csv"
        write_csv(merged, output_path)
        merged_files.append(output_path)
    return merge_dir, merged_files


def check_auto_folder(
    folder: str | Path,
    options: CheckOptions,
) -> tuple[list[FileCheckResult], pd.DataFrame, list[str], Path | None]:
    folder_path = Path(folder)
    plan = build_auto_check_plan(folder_path, file_scope=options.file_scope)
    results: list[FileCheckResult] = []
    error_frames: list[pd.DataFrame] = []
    warnings: list[str] = []
    generated_dir: Path | None = None

    if plan.source_files:
        preflight_options = replace(options, sample_count="", file_scope="exclude_existing_merged")
        preflight_errors, preflight_warnings = run_basic_checks(
            folder_path,
            preflight_options,
            files=plan.source_files,
        )
        if preflight_errors:
            for error in preflight_errors:
                error["survey_type"] = options.survey_type
            error_frames.append(
                pd.DataFrame(
                    preflight_errors,
                    columns=[
                        "file_name",
                        "survey_type",
                        "file_keyword",
                        "rule_id",
                        "rule_name",
                        "id",
                        "row_number",
                        "field",
                        "value",
                        "message",
                    ],
                )
            )
            warnings.extend(preflight_warnings)
        else:
            generated_dir, generated_files = merge_auto_groups(folder_path, plan.merge_groups)
            primary_targets = plan.single_source_files + generated_files
            batch_results, batch_errors, batch_warnings = check_files(primary_targets, options, folder=folder_path)
            results.extend(batch_results)
            if not batch_errors.empty:
                error_frames.append(batch_errors)
            warnings.extend(batch_warnings)

    for existing_merged_file in plan.existing_merged_files:
        batch_results, batch_errors, batch_warnings = check_files(
            [existing_merged_file],
            options,
            folder=folder_path,
        )
        results.extend(batch_results)
        if not batch_errors.empty:
            error_frames.append(batch_errors)
        warnings.extend(batch_warnings)

    columns = [
        "file_name",
        "survey_type",
        "file_keyword",
        "rule_id",
        "rule_name",
        "id",
        "row_number",
        "field",
        "value",
        "message",
    ]
    errors_df = pd.concat(error_frames, ignore_index=True) if error_frames else pd.DataFrame(columns=columns)
    return results, errors_df, warnings, generated_dir


def parse_delete_ids(text: str) -> list[str]:
    seen = set()
    ids: list[str] = []
    for value in re.split(r"[\s,;，；]+", text.strip()):
        value = value.strip()
        if value and value not in seen:
            seen.add(value)
            ids.append(value)
    return ids


def parse_id_replacements(text: str) -> tuple[list[tuple[str, str]], list[dict]]:
    mappings: list[tuple[str, str]] = []
    errors: list[dict] = []
    seen_old: set[str] = set()
    separators = ("->", "=>", "=", "\t", ",", ";", "，", "；")
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        old_id = ""
        new_id = ""
        for separator in separators:
            if separator in line:
                old_id, new_id = [part.strip() for part in line.split(separator, 1)]
                break
        if not old_id or not new_id:
            errors.append(
                preprocess_error(
                    "(id 修改設定)",
                    "",
                    "preprocess_update_mapping_format",
                    line,
                    f"第 {line_number} 列格式無法辨識，請使用：舊id=新id、舊id,新id 或 舊id -> 新id",
                )
            )
            continue
        if old_id in seen_old:
            errors.append(
                preprocess_error(
                    "(id 修改設定)",
                    "",
                    "preprocess_update_duplicate_mapping",
                    old_id,
                    f"第 {line_number} 列重複設定舊 id：{old_id}",
                )
            )
            continue
        seen_old.add(old_id)
        mappings.append((old_id, new_id))
    return mappings, errors


def preprocess_error(file_name: str, keyword: str, rule_id: str, id_value: str, message: str) -> dict:
    return {
        "file_name": file_name,
        "survey_type": "",
        "file_keyword": keyword,
        "rule_id": rule_id,
        "rule_name": RULE_DESCRIPTIONS.get(rule_id, "前處理檢查"),
        "id": id_value,
        "row_number": "",
        "field": "id",
        "value": id_value,
        "message": message,
    }


def processed_file_name(path: Path) -> str:
    return f"{path.stem}_更新{path.suffix}"


def prepare_processed_folder(
    folder: str | Path,
    delete_ids_text: str = "",
    update_ids_text: str = "",
    merge_before_check: bool = False,
    include_source_columns: bool = False,
    file_scope: str = "all",
) -> tuple[Path, list[dict], list[str]]:
    source_folder = Path(folder)
    delete_ids = parse_delete_ids(delete_ids_text)
    delete_set = set(delete_ids)
    id_replacements, replacement_errors = parse_id_replacements(update_ids_text)
    replacement_map = dict(id_replacements)
    errors: list[dict] = []
    errors.extend(replacement_errors)
    warnings: list[str] = []
    updated_paths: list[Path] = []

    if not delete_ids and not id_replacements:
        return source_folder, errors, warnings

    run_dir = source_folder / "datasis_processed" / f"run_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:6]}"
    run_dir.mkdir(parents=True, exist_ok=True)

    source_scope = "exclude_existing_merged" if merge_before_check else file_scope
    for file_path in discover_csv_files(source_folder, file_scope=source_scope):
        keyword = find_keyword(file_path.name)
        df = read_csv(file_path)
        if delete_ids:
            if "id" not in df.columns:
                warnings.append(f"{file_path.name} 沒有 id 欄位，已略過刪除個案")
            else:
                present_ids = set(df["id"].astype(str).str.strip())
                for delete_id in delete_ids:
                    if delete_id not in present_ids:
                        errors.append(
                            preprocess_error(
                                file_path.name,
                                keyword,
                                "preprocess_delete_id_not_found",
                                delete_id,
                                f"{file_path.name} 查無此 id：{delete_id}",
                            )
                        )
                df = df[~df["id"].astype(str).str.strip().isin(delete_set)].copy()

        if id_replacements:
            if "id" not in df.columns:
                warnings.append(f"{file_path.name} 沒有 id 欄位，略過修改 id")
            else:
                stripped_ids = df["id"].astype(str).str.strip()
                present_ids = set(stripped_ids)
                for old_id, new_id in id_replacements:
                    if old_id not in present_ids:
                        errors.append(
                            preprocess_error(
                                file_path.name,
                                keyword,
                                "preprocess_update_id_not_found",
                                old_id,
                                f"{file_path.name} 查無要修改的舊 id：{old_id}",
                            )
                        )
                    elif new_id in present_ids and new_id != old_id:
                        errors.append(
                            preprocess_error(
                                file_path.name,
                                keyword,
                                "preprocess_update_target_exists",
                                new_id,
                                f"{file_path.name} 已有新 id：{new_id}，修改後可能重複",
                            )
                        )
                df.loc[:, "id"] = stripped_ids.replace(replacement_map)

        relative_parent = file_path.relative_to(source_folder).parent
        output_path = run_dir / relative_parent / processed_file_name(file_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        write_csv(df, output_path)
        updated_paths.append(output_path)

    return run_dir, errors, warnings


def merge_prepared_folder(folder: str | Path, include_source_columns: bool = False) -> Path:
    source_folder = Path(folder)
    result_like = [
        FileCheckResult(path, find_keyword(path.name), len(read_csv(path)), list(read_csv(path).columns), [], [])
        for path in discover_csv_files(source_folder, file_scope="all")
    ]
    merge_dir = source_folder / "merged"
    merge_dir.mkdir(exist_ok=True)
    for keyword in sorted({result.keyword for result in result_like if result.keyword}):
        merged = merge_group(result_like, keyword, include_source_columns=include_source_columns)
        if not merged.empty:
            write_csv(merged, merge_dir / f"合併_{keyword}_更新.csv")
    return merge_dir


def check_content_folder(folder: str | Path, options: CheckOptions, basic_warnings: list[str] | None = None) -> tuple[list[FileCheckResult], pd.DataFrame, list[str]]:
    results: list[FileCheckResult] = []
    all_errors: list[dict] = []
    warnings: list[str] = list(basic_warnings or [])
    for file_path in discover_csv_files(folder, file_scope=options.file_scope):
        result = check_file(file_path, options)
        results.append(result)
        all_errors.extend(result.errors)
        warnings.extend(result.warnings)
    errors_df = pd.DataFrame(
        all_errors,
        columns=["file_name", "survey_type", "file_keyword", "rule_id", "rule_name", "id", "row_number", "field", "value", "message"],
    )
    warnings.extend(schema_warnings(results))
    return results, errors_df, warnings


def check_prepared_folder(
    folder: str | Path,
    options: CheckOptions,
    preprocessing_errors: list[dict] | None = None,
    preprocessing_warnings: list[str] | None = None,
) -> tuple[list[FileCheckResult], pd.DataFrame, list[str]]:
    results, errors_df, warnings = check_folder(folder, options)
    preprocessing_errors = preprocessing_errors or []
    preprocessing_warnings = preprocessing_warnings or []
    for error in preprocessing_errors:
        error["survey_type"] = options.survey_type
    if preprocessing_errors:
        prep_df = pd.DataFrame(
            preprocessing_errors,
            columns=["file_name", "survey_type", "file_keyword", "rule_id", "rule_name", "id", "row_number", "field", "value", "message"],
        )
        errors_df = pd.concat([prep_df, errors_df], ignore_index=True)
    warnings = preprocessing_warnings + warnings
    return results, errors_df, warnings
