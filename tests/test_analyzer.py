# -*- coding: utf-8 -*-
"""分析层单元测试：正常输入 / 边界值 / 异常输入 三类用例（不依赖数据库）。

运行（在 code 目录下）：
    python -m unittest discover -s tests -v
也可直接运行本文件：
    python tests/test_analyzer.py
"""
import sys
import unittest
from pathlib import Path

# 把工程根目录加入导入路径，保证直接运行本文件时也能找到 app 包
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.analyzer import TaskDependencyAnalyzer


class TestNormalDAG(unittest.TestCase):
    """用例 1：正常无环 DAG。"""

    def setUp(self):
        # A 抽数 -> B 清洗 -> C 统计 -> D 报表；E 质量报告依赖 B
        self.tasks = {"A": "抽取数据", "B": "清洗数据", "C": "统计指标", "D": "生成报表", "E": "质量报告"}
        self.edges = [("A", "B"), ("B", "C"), ("C", "D"), ("B", "E")]
        self.an = TaskDependencyAnalyzer(self.tasks, self.edges)

    def test_no_cycle_and_topological_order(self):
        self.assertEqual(self.an.detect_cycles(), [])
        topo = self.an.topological_sort()
        self.assertFalse(topo["has_cycle"])
        order = topo["order"]
        pos = {t: i for i, t in enumerate(order)}
        self.assertLess(pos["A"], pos["B"])
        self.assertLess(pos["B"], pos["C"])
        self.assertLess(pos["C"], pos["D"])
        self.assertLess(pos["B"], pos["E"])

    def test_transitive_closure(self):
        self.assertEqual(set(self.an.downstream("A")), {"B", "C", "D", "E"})
        self.assertEqual(set(self.an.upstream("D")), {"A", "B", "C"})

    def test_validate_ok(self):
        types_ = [v["check_type"] for v in self.an.validate()]
        self.assertIn("OK", types_)
        self.assertNotIn("MISSING_DEP", types_)


class TestBoundary(unittest.TestCase):
    """用例 2：边界值——单任务、空任务集。"""

    def test_single_task_no_dependency(self):
        an = TaskDependencyAnalyzer({"X": "孤立任务"}, [])
        self.assertEqual(an.topological_sort()["order"], ["X"])
        self.assertEqual(an.upstream("X"), [])
        self.assertEqual(an.downstream("X"), [])

    def test_empty_task_set(self):
        an = TaskDependencyAnalyzer({}, [])
        self.assertEqual(an.topological_sort()["order"], [])
        self.assertEqual(an.detect_cycles(), [])


class TestAbnormal(unittest.TestCase):
    """用例 3：异常输入——环路、悬空依赖、重复编号。"""

    def test_cycle_detected_and_backtracked(self):
        tasks = {"A": "任务A", "B": "任务B", "C": "任务C"}
        edges = [("A", "B"), ("B", "C"), ("C", "A")]  # A->B->C->A
        an = TaskDependencyAnalyzer(tasks, edges)
        cycles = an.detect_cycles()
        self.assertEqual(len(cycles), 1)
        cycle = cycles[0]
        self.assertEqual(set(cycle), {"A", "B", "C"})
        topo = an.topological_sort()
        self.assertTrue(topo["has_cycle"])
        self.assertEqual(set(topo["remaining"]), {"A", "B", "C"})

    def test_missing_dependency(self):
        an = TaskDependencyAnalyzer({"D": "任务D"}, [("X", "D")])  # X 不存在
        reports = an.validate()
        self.assertTrue(any(r["check_type"] == "MISSING_DEP" for r in reports))

    def test_duplicate_ids(self):
        rows = [{"task_id": "A"}, {"task_id": "A"}, {"task_id": "B"}]
        self.assertEqual(TaskDependencyAnalyzer.detect_duplicate_ids(rows), ["A"])


if __name__ == "__main__":
    unittest.main()
