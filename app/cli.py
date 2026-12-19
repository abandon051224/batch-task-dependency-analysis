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


def _cmd_import_file() -> None:
    batch = input("请输入批次名称：").strip()
    path = input("请输入 CSV 或 Excel 文件路径：").strip().strip('"')
    if not batch or not path:
        print("批次和文件路径不能为空。")
        return
    if not Path(path).is_file():
        print(f"未找到文件：{path}")
        return
    stat = import_batch(batch, path)
    print(f"[入库] {stat['batch']}: 任务 {stat['task_count']} 个，依赖边 {stat['edge_count']} 条"
          f"（来源：{stat['meta']['source_file']}）")


def _cmd_analyze() -> None:
    batch = input("请输入批次：").strip()
    if not batch:
        print("批次不能为空。")
        return
    result = reporter.analyze_from_db(batch)
    if result["task_count"] == 0:
        print(f"批次 {batch} 中暂无任务，请先导入。")
        return
    print(reporter.render_text(result))


def _cmd_query() -> None:
    batch = input("请输入批次：").strip()
    task_id = input("请输入任务编号：").strip()
    if not batch:
        print("批次不能为空。")
        return
    q = reporter.query_relation(batch, task_id)
    if q["task_name"] is None:
        print(f"未找到任务 {task_id}。")
        return
    print(f"任务：{q['task_id']} {q['task_name']}")
    print("直接前置任务：" + (", ".join(q["direct_upstream"]) or "无"))
    print("直接后继任务：" + (", ".join(q["direct_downstream"]) or "无"))
    print("全部前驱（溯源）：" + (", ".join(q["upstream"]) or "无"))
    print("全部后继（影响范围）：" + (", ".join(q["downstream"]) or "无"))


MENU = {
    "1": ("导入样例（CSV / Excel）入库", _cmd_import),
    "2": ("分析指定批次并输出报告", _cmd_analyze),
    "3": ("查询任务上下游依赖", _cmd_query),
    "4": ("导入指定 CSV / Excel 文件", _cmd_import_file),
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
