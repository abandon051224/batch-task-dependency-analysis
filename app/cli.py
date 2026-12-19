# -*- coding: utf-8 -*-
"""命令行交互入口。

用法（在 code 目录下）：
    python -m app.cli
"""
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app import db, reporter
from scripts.import_excel import import_batch, SAMPLES


def _cmd_import() -> None:
    db.init_schema()
    for batch, path in SAMPLES.items():
        if Path(path).exists():
            stat = import_batch(batch, path)
            print(f"[入库] {stat['batch']}: 任务 {stat['task_count']} 个，依赖边 {stat['edge_count']} 条")
        else:
            print(f"[跳过] 未找到文件：{path}")


def _cmd_analyze() -> None:
    batch = input("请输入批次（normal / cyclic）：").strip()
    if batch not in ("normal", "cyclic"):
        print("批次无效。")
        return
    result = reporter.analyze_from_db(batch)
    print(reporter.render_text(result))


def _cmd_query() -> None:
    batch = input("请输入批次（normal / cyclic）：").strip()
    task_id = input("请输入任务编号：").strip()
    q = reporter.query_relation(batch, task_id)
    if q["task_name"] is None:
        print(f"未找到任务 {task_id}。")
        return
    print(f"任务：{q['task_id']} {q['task_name']}")
    print("全部前驱（溯源）：" + (", ".join(q["upstream"]) or "无"))
    print("全部后继（影响范围）：" + (", ".join(q["downstream"]) or "无"))


MENU = {
    "1": ("导入样例 Excel 入库", _cmd_import),
    "2": ("分析指定批次并输出报告", _cmd_analyze),
    "3": ("查询任务上下游依赖", _cmd_query),
    "0": ("退出", None),
}


def main() -> None:
    db.init_schema()
    while True:
        print("\n===== 批处理任务依赖关系分析工具 =====")
        for key, (label, _) in MENU.items():
            print(f"  {key}. {label}")
        choice = input("请选择：").strip()
        if choice == "0":
            print("再见。")
            break
        action = MENU.get(choice)
        if action is None:
            print("无效选择，请重试。")
            continue
        try:
            action[1]()
        except Exception as exc:  # 命令行下给出可读错误，不直接崩溃退出
            print(f"操作出错：{exc}")


if __name__ == "__main__":
    main()
