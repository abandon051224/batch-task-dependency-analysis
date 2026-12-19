# -*- coding: utf-8 -*-
"""运行演示：对两个批次执行分析并打印结构化报告，演示一次双向依赖查询。

用法（在 code 目录下）：
    python scripts/run_demo.py
"""
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app import db, reporter


def main() -> None:
    db.init_schema()
    for batch in ("normal", "cyclic"):
        result = reporter.analyze_from_db(batch)
        print(reporter.render_text(result))
        print("\n" + "-" * 60 + "\n")

    # 双向查询演示：正常批次中查看“推送报表至BI门户”的上下游
    demo_id = "JOB_018"
    q = reporter.query_relation("normal", demo_id)
    print(f"【双向查询】{q['task_id']} {q['task_name'] or ''}")
    print("  全部前驱（溯源）：" + (", ".join(q["upstream"]) or "无"))
    print("  全部后继（影响范围）：" + (", ".join(q["downstream"]) or "无"))


if __name__ == "__main__":
    main()
