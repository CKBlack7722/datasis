from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from datasis_checker import write_csv
from datasis_runtime import APP_VERSION, CLI_SCHEMA_VERSION, shutdown_logging
from run_checks import EXIT_CHECK_ERRORS, EXIT_EXECUTION_ERROR, EXIT_OK, _resolve_path, main


class CliContractTests(unittest.TestCase):
    def invoke(self, arguments: list[str], local_app_data: Path) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            patch.dict(os.environ, {"LOCALAPPDATA": str(local_app_data)}),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            try:
                exit_code = main(arguments)
            finally:
                shutdown_logging()
        return exit_code, stdout.getvalue(), stderr.getvalue()

    def test_json_success_contract_and_explicit_output_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source"
            output = root / "agent-output"
            source.mkdir()

            exit_code, stdout, stderr = self.invoke(
                [str(source), "web", "--output-dir", str(output), "--json"],
                root / "local-app-data",
            )

            payload = json.loads(stdout)
            self.assertEqual(exit_code, EXIT_OK)
            self.assertEqual(stderr, "")
            self.assertEqual(payload["schema_version"], CLI_SCHEMA_VERSION)
            self.assertEqual(payload["app_version"], APP_VERSION)
            self.assertEqual(payload["status"], "passed")
            self.assertEqual(payload["error_count"], 0)
            self.assertTrue(Path(payload["error_csv"]).is_file())

    def test_data_errors_return_exit_code_one_and_valid_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source"
            source.mkdir()
            write_csv(pd.DataFrame({"id": ["1"]}), source / "全部樣本.csv")

            exit_code, stdout, _stderr = self.invoke(
                [str(source), "web", "nan", "--output-dir", str(root / "output"), "--json"],
                root / "local-app-data",
            )

            payload = json.loads(stdout)
            self.assertEqual(exit_code, EXIT_CHECK_ERRORS)
            self.assertEqual(payload["status"], "errors")
            self.assertGreaterEqual(payload["error_count"], 1)

    def test_execution_failure_returns_exit_code_two_and_valid_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            exit_code, stdout, _stderr = self.invoke(
                [str(root / "missing"), "web", "--json"],
                root / "local-app-data",
            )

            payload = json.loads(stdout)
            self.assertEqual(exit_code, EXIT_EXECUTION_ERROR)
            self.assertEqual(payload["status"], "execution_error")
            self.assertIn("error", payload)

    def test_unc_network_path_is_not_rebased_to_the_working_directory(self) -> None:
        unc_path = _resolve_path(r"\\nas-test.invalid\share\survey-data")

        self.assertTrue(unc_path.is_absolute())
        self.assertTrue(str(unc_path).startswith(r"\\nas-test.invalid\share"))


if __name__ == "__main__":
    unittest.main()
