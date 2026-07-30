from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from datasis_entry import is_cli_invocation
from datasis_runtime import APP_VERSION, default_user_folder, user_data_dir

PROJECT_DIR = Path(__file__).resolve().parents[1]


class ReleaseFoundationTests(unittest.TestCase):
    def test_version_is_consistent_across_runtime_and_release_files(self) -> None:
        version_file = (PROJECT_DIR / "VERSION").read_text(encoding="utf-8").strip()
        version_resource = (PROJECT_DIR / "packaging" / "windows_version_info.txt").read_text(encoding="utf-8")

        self.assertEqual(APP_VERSION, version_file)
        self.assertIn(f"StringStruct('ProductVersion', '{APP_VERSION}')", version_resource)
        self.assertIn(f"StringStruct('FileVersion', '{APP_VERSION}')", version_resource)

        build_script = (PROJECT_DIR / "build_release.ps1").read_text(encoding="utf-8")
        self.assertIn('PythonVersion.Trim() -ne "3.12"', build_script)
        self.assertIn('"requirements-lock.txt"', build_script)

    def test_runtime_paths_use_local_app_data_and_user_documents(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            local_app_data = Path(temp_dir) / "local"
            with patch.dict(os.environ, {"LOCALAPPDATA": str(local_app_data)}):
                self.assertEqual(user_data_dir(), local_app_data / "Datasis")

        expected = Path.home() / "Documents"
        self.assertEqual(default_user_folder(), expected if expected.is_dir() else Path.home())

    def test_cli_entry_is_selected_by_executable_name_or_flag(self) -> None:
        self.assertTrue(is_cli_invocation([], executable=r"C:\Tools\datasis-cli.exe"))
        self.assertTrue(is_cli_invocation(["--cli"], executable=r"C:\Tools\Datasis.exe"))
        self.assertFalse(is_cli_invocation([], executable=r"C:\Tools\Datasis.exe"))

    @unittest.skipUnless(os.name == "nt" and shutil.which("powershell.exe"), "Windows PowerShell is required")
    def test_portable_launcher_caches_each_version_under_local_app_data(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            release = root / "release"
            local_app_data = root / "local-app-data"
            release.mkdir()
            shutil.copy2(PROJECT_DIR / "Start-Datasis.ps1", release / "Start-Datasis.ps1")
            shutil.copy2(PROJECT_DIR / "VERSION", release / "VERSION")
            (release / "payload.txt").write_text("portable", encoding="utf-8")

            environment = os.environ.copy()
            environment["LOCALAPPDATA"] = str(local_app_data)
            completed = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(release / "Start-Datasis.ps1"),
                    "-Mode",
                    "CacheOnly",
                ],
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=environment,
            )

            target = local_app_data / "Datasis" / "app" / APP_VERSION
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual((target / "payload.txt").read_text(encoding="utf-8"), "portable")
            self.assertTrue((target / ".ready").is_file())

            (release / "payload.txt").write_text("changed-without-version-bump", encoding="utf-8")
            second_run = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(release / "Start-Datasis.ps1"),
                    "-Mode",
                    "CacheOnly",
                ],
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=environment,
            )

            self.assertEqual(second_run.returncode, 0, second_run.stderr)
            self.assertEqual((target / "payload.txt").read_text(encoding="utf-8"), "portable")


if __name__ == "__main__":
    unittest.main()
