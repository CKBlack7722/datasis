from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Sequence

from datasis_checker import CheckOptions, check_auto_folder, write_csv
from datasis_runtime import APP_VERSION, CLI_SCHEMA_VERSION, configure_logging, user_data_dir

EXIT_OK = 0
EXIT_CHECK_ERRORS = 1
EXIT_EXECUTION_ERROR = 2
LOGGER = logging.getLogger(__name__)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Datasis CSV checks against a specified folder.",
        epilog='Example: datasis-cli.exe "D:\\survey-data" web 5712 --json',
    )
    parser.add_argument("folder", help="Folder containing the CSV files to check.")
    parser.add_argument("survey_type", choices=["web", "face"], help="Check type: web or face.")
    parser.add_argument("sample_count", nargs="?", default="", help="Optional expected row count for each final file.")
    parser.add_argument(
        "--file-scope",
        choices=["all", "only_existing_merged"],
        default="all",
        help="File scope: all or only_existing_merged.",
    )
    parser.add_argument("--completed-count", default="", help="Face-survey completed count or per-case mapping.")
    parser.add_argument("--transfer-codes", default="", help="Comma-separated face-survey transfer codes.")
    parser.add_argument("--has-transfer-codes", action="store_true", help="Enable face-survey transfer codes.")
    parser.add_argument("--output-dir", help="Output directory. Defaults to the user's local Datasis data folder.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit one machine-readable JSON object.")
    parser.add_argument("--version", action="version", version=f"Datasis {APP_VERSION}")
    return parser.parse_args(argv)


def _resolve_path(value: str, *, base: Path | None = None) -> Path:
    path = Path(value).expanduser()
    if path.is_absolute():
        return path.resolve()
    return ((base or Path.cwd()) / path).resolve()


def _emit(payload: dict, *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
        return

    print(f"folder={payload['folder']}")
    print(f"checked_files={payload['checked_files']}")
    print(f"checked_rows={payload['checked_rows']}")
    print(f"errors={payload['error_count']}")
    if payload["warnings"]:
        print("warnings:")
        for warning in payload["warnings"]:
            print(f"- {warning}")
    print(f"error_csv={payload['error_csv']}")
    if payload["generated_merged_folder"]:
        print(f"generated_merged_folder={payload['generated_merged_folder']}")


def run(args: argparse.Namespace) -> tuple[int, dict]:
    folder = _resolve_path(args.folder)
    if not folder.is_dir():
        raise ValueError(f"資料夾不存在或不是資料夾：{folder}")

    output_dir = _resolve_path(args.output_dir) if args.output_dir else user_data_dir() / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    transfer_codes = tuple(code.strip() for code in args.transfer_codes.split(",") if code.strip())
    options = CheckOptions(
        survey_type=args.survey_type,
        sample_count=args.sample_count,
        has_transfer_codes=args.has_transfer_codes,
        transfer_codes=transfer_codes,
        completed_count=args.completed_count,
        file_scope=args.file_scope,
    )
    results, errors_df, warnings, generated_dir = check_auto_folder(folder, options)

    error_path = output_dir / f"datasis_errors_{args.survey_type}.csv"
    write_csv(errors_df, error_path)
    payload = {
        "schema_version": CLI_SCHEMA_VERSION,
        "app_version": APP_VERSION,
        "status": "errors" if not errors_df.empty else "passed",
        "folder": str(folder),
        "survey_type": args.survey_type,
        "checked_files": len(results),
        "checked_rows": sum(result.row_count for result in results),
        "error_count": len(errors_df),
        "warning_count": len(warnings),
        "warnings": warnings,
        "error_csv": str(error_path.resolve()),
        "generated_merged_folder": str(generated_dir.resolve()) if generated_dir else None,
    }
    return (EXIT_CHECK_ERRORS if not errors_df.empty else EXIT_OK), payload


def main(argv: Sequence[str] | None = None) -> int:
    configure_logging()
    args = parse_args(argv)
    try:
        exit_code, payload = run(args)
    except Exception as exc:  # noqa: BLE001
        LOGGER.exception("CLI execution failed")
        payload = {
            "schema_version": CLI_SCHEMA_VERSION,
            "app_version": APP_VERSION,
            "status": "execution_error",
            "error": str(exc),
        }
        if args.as_json:
            print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
        else:
            print(f"execution_error={exc}", file=sys.stderr)
        return EXIT_EXECUTION_ERROR

    _emit(payload, as_json=args.as_json)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
