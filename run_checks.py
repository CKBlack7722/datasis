from __future__ import annotations

import argparse
from pathlib import Path

from datasis_checker import CheckOptions, check_folder, merge_group, write_csv


PROJECT_DIR = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Datasis CSV checks against a specified folder.",
        epilog='Example: python run_checks.py ".\\網調\\法律正式" web 5712',
    )
    parser.add_argument("folder", help="要檢查的資料夾路徑")
    parser.add_argument("survey_type", choices=["web", "face"], help="檢查類型：web=網調，face=面訪")
    parser.add_argument("sample_count", help="全部樣本數(已刪除測試樣本)")
    parser.add_argument(
        "--file-scope",
        choices=["all", "exclude_existing_merged", "only_existing_merged"],
        default="exclude_existing_merged",
        help="檔案範圍，預設排除既有合併檔",
    )
    parser.add_argument("--completed-count", default="", help="面訪完成案數，可輸入單一數字或 F202501a=979,F202501b=1210")
    parser.add_argument("--transfer-codes", default="", help="面訪轉出代碼，多個代碼用逗號分隔")
    parser.add_argument("--has-transfer-codes", action="store_true", help="面訪資料是否有轉出代碼")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    folder = Path(args.folder).expanduser()
    if not folder.is_absolute():
        folder = (Path.cwd() / folder).resolve()
    if not folder.exists() or not folder.is_dir():
        raise SystemExit(f"找不到資料夾：{folder}")

    output_dir = PROJECT_DIR / "output"
    output_dir.mkdir(exist_ok=True)

    transfer_codes = tuple(code.strip() for code in args.transfer_codes.split(",") if code.strip())
    options = CheckOptions(
        survey_type=args.survey_type,
        sample_count=args.sample_count,
        has_transfer_codes=args.has_transfer_codes,
        transfer_codes=transfer_codes,
        completed_count=args.completed_count,
        file_scope=args.file_scope,
    )
    results, errors_df, warnings = check_folder(folder, options)

    print(f"folder={folder}")
    print(f"checked_files={len(results)}")
    print(f"checked_rows={sum(result.row_count for result in results)}")
    print(f"errors={len(errors_df)}")

    if warnings:
        print("warnings:")
        for warning in warnings:
            print(f"- {warning}")

    error_path = output_dir / f"datasis_errors_{args.survey_type}.csv"
    write_csv(errors_df, error_path)
    print(f"error_csv={error_path}")

    for keyword in sorted({result.keyword for result in results if result.keyword}):
        merged = merge_group(results, keyword, include_source_columns=False)
        if not merged.empty:
            write_csv(merged, output_dir / f"合併_{keyword}.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
