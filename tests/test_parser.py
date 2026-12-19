# -*- coding: utf-8 -*-
"""CSV 任务清单解析测试。"""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.parser import read_csv
from scripts.import_excel import import_batch


class TestCsvParser(unittest.TestCase):
    def test_reads_chinese_headers_and_deduplicates_dependencies(self):
        content = "任务编号,任务名称,前置任务编号\nA,读取数据,\nB,清洗数据,A; A；A\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "tasks.csv"
            path.write_text(content, encoding="utf-8-sig")

            parsed = read_csv(str(path))

        self.assertEqual(parsed["tasks"], [
            {"task_id": "A", "task_name": "读取数据", "depends": []},
            {"task_id": "B", "task_name": "清洗数据", "depends": ["A"]},
        ])

    def test_requires_dependency_column(self):
        content = "task_id,task_name\nA,读取数据\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "tasks.csv"
            path.write_text(content, encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "depends_on"):
                read_csv(str(path))

    def test_import_rejects_missing_dependency_before_database_write(self):
        content = "task_id,task_name,depends_on\nB,清洗数据,UNKNOWN\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "tasks.csv"
            path.write_text(content, encoding="utf-8")

            with patch("scripts.import_excel.db.replace_batch") as replace_batch:
                with self.assertRaisesRegex(ValueError, "悬空依赖"):
                    import_batch("sample", str(path))

        replace_batch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
