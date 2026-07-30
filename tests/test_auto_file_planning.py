from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from datasis_checker import (
    CheckOptions,
    build_auto_check_plan,
    check_auto_folder,
    run_basic_checks,
    write_csv,
)


class AutoFilePlanningTests(unittest.TestCase):
    def test_plan_distinguishes_single_merge_groups_and_existing_merges(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            paths = [
                folder / "part_a_全部樣本.csv",
                folder / "part_b_全部樣本.csv",
                folder / "single_問卷填答時長.csv",
                folder / "合併_問卷登入次數.csv",
            ]
            for path in paths:
                path.touch()

            plan = build_auto_check_plan(folder, file_scope="all")

            self.assertEqual(len(plan.merge_groups["全部樣本"]), 2)
            self.assertEqual([path.name for path in plan.single_source_files], ["single_問卷填答時長.csv"])
            self.assertEqual([path.name for path in plan.existing_merged_files], ["合併_問卷登入次數.csv"])

    def test_sample_count_is_compared_with_every_final_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            all_sample = folder / "全部樣本.csv"
            duration = folder / "問卷填答時長.csv"
            write_csv(pd.DataFrame({"id": ["1", "2"]}), all_sample)
            write_csv(pd.DataFrame({"id": ["1"]}), duration)

            errors, _warnings = run_basic_checks(
                folder,
                CheckOptions("web", sample_count="2"),
                files=[all_sample, duration],
            )

            row_count_errors = [error for error in errors if error["rule_id"] == "basic_row_count"]
            self.assertEqual(len(row_count_errors), 1)
            self.assertEqual(row_count_errors[0]["file_name"], duration.name)

    def test_auto_check_merges_sources_and_checks_existing_merge_separately(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            write_csv(pd.DataFrame({"id": ["1"]}), folder / "part_a_全部樣本.csv")
            write_csv(pd.DataFrame({"id": ["2"]}), folder / "part_b_全部樣本.csv")
            existing_merge = folder / "合併_全部樣本.csv"
            write_csv(pd.DataFrame({"id": ["1", "2"]}), existing_merge)

            results, _errors, _warnings, generated_dir = check_auto_folder(
                folder,
                CheckOptions("web", sample_count="2", file_scope="all"),
            )

            self.assertIsNotNone(generated_dir)
            self.assertEqual(len(results), 2)
            self.assertEqual({result.row_count for result in results}, {2})
            self.assertIn(existing_merge, {result.file_path for result in results})
            self.assertTrue(any(result.file_path.parent == generated_dir for result in results))

    def test_auto_check_uses_single_source_files_without_merging(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            all_sample = folder / "全部樣本.csv"
            login = folder / "問卷登入次數.csv"
            write_csv(pd.DataFrame({"id": ["1", "2"]}), all_sample)
            write_csv(pd.DataFrame({"id": ["1", "2"]}), login)

            results, _errors, _warnings, generated_dir = check_auto_folder(
                folder,
                CheckOptions("web", sample_count="2", file_scope="all"),
            )

            self.assertIsNone(generated_dir)
            self.assertEqual({result.file_path for result in results}, {all_sample, login})

    def test_independent_existing_merges_do_not_share_duplicate_detection(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            first = folder / "合併_run_a_全部樣本.csv"
            second = folder / "合併_run_b_全部樣本.csv"
            write_csv(pd.DataFrame({"id": ["1", "2"]}), first)
            write_csv(pd.DataFrame({"id": ["1", "2"]}), second)

            results, errors, _warnings, _generated_dir = check_auto_folder(
                folder,
                CheckOptions("web", file_scope="only_existing_merged"),
            )

            id_errors = errors[errors["rule_id"] == "basic_id_consistency"]
            self.assertEqual(len(results), 2)
            self.assertTrue(id_errors.empty)

    def test_duplicate_ids_inside_one_existing_merge_are_still_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            merged = folder / "合併_run_a_全部樣本.csv"
            write_csv(pd.DataFrame({"id": ["1", "1"]}), merged)

            results, errors, _warnings, _generated_dir = check_auto_folder(
                folder,
                CheckOptions("web", file_scope="only_existing_merged"),
            )

            id_errors = errors[errors["rule_id"] == "basic_id_consistency"]
            self.assertEqual(results, [])
            self.assertEqual(len(id_errors), 1)
            self.assertIn("重複 id", id_errors.iloc[0]["message"])

    def test_sample_count_validation_handles_finite_and_special_values(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            sample_file = folder / "全部樣本.csv"
            write_csv(pd.DataFrame({"id": ["1"]}), sample_file)

            for value in ["", "0", "1", "42"]:
                with self.subTest(valid=value):
                    errors, _warnings = run_basic_checks(
                        folder,
                        CheckOptions("web", sample_count=value),
                        files=[sample_file],
                    )
                    input_errors = [error for error in errors if error["rule_id"] == "basic_sample_count_input"]
                    self.assertEqual(input_errors, [])

            for value in ["1.5", "-1", "nan", "inf", "-inf", "not-a-number"]:
                with self.subTest(invalid=value):
                    errors, _warnings = run_basic_checks(
                        folder,
                        CheckOptions("web", sample_count=value),
                        files=[sample_file],
                    )
                    input_errors = [error for error in errors if error["rule_id"] == "basic_sample_count_input"]
                    self.assertEqual(len(input_errors), 1)


if __name__ == "__main__":
    unittest.main()
