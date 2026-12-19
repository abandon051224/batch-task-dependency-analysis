# -*- coding: utf-8 -*-
"""把两份样例 Excel 解析后入库到 MySQL。

用法（在 code 目录下）：
    python scripts/import_excel.py
默认读取工程内 data/ 目录下的两份样例；也可通过参数指定路径。
"""
import sys
from pathlib import Path

# 把工程根目录加入导入路径
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app import db
from app.parser import read_excel
from app.analyzer import TaskDependencyAnalyzer

# 批次 -> 样例文件（工程内 data 目录，相对路径，便于打包迁移）
DATA_DIR = BASE_DIR / "data"
SAMPLES = {
    "normal": str(DATA_DIR / "输入样例2.xlsx"),
    "cyclic": str(DATA_DIR / "输入样例1.xlsx"),
}


def import_batch(batch: str, path: str) -> dict:
    """解析单个样例并入库，返回入库统计。"""
    parsed = read_excel(path)
    rows = parsed["tasks"]

    # 入库前拦截重复编号
    dup = TaskDependencyAnalyzer.detect_duplicate_ids(rows)
    if dup:
        raise ValueError(f"批次 {batch} 存在重复任务编号：{dup}")

    tasks = [{"task_id": r["task_id"], "task_name": r["task_name"], "remark": None} for r in rows]
    edges: list[tuple[str, str]] = []
    for r in rows:
        for dep in r["depends"]:
            edges.append((dep, r["task_id"]))

    db.replace_batch(batch, tasks, edges)
    return {"batch": batch, "task_count": len(tasks), "edge_count": len(edges),
            "meta": parsed["meta"]}


def main() -> None:
    db.init_schema()
    for batch, path in SAMPLES.items():
        if not Path(path).exists():
            print(f"[跳过] 未找到文件：{path}")
            continue
        stat = import_batch(batch, path)
        print(f"[入库] {stat['batch']}: 任务 {stat['task_count']} 个，依赖边 {stat['edge_count']} 条"
              f"（来源：{stat['meta']['source_file']}）")
    print("入库完成。")


if __name__ == "__main__":
    main()
