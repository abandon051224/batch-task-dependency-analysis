# -*- coding: utf-8 -*-
"""报告生成层：汇总分析结果，形成结构化检查报告（文本 + 数据库落库）。"""
from . import db
from .analyzer import TaskDependencyAnalyzer

CHECK_LABEL = {
    "DUP_ID": "重复编号",
    "MISSING_DEP": "悬空依赖",
    "CYCLE": "循环依赖",
    "OK": "校验通过",
}


def analyze_from_db(batch: str) -> dict:
    """从数据库读取指定批次，执行校验/环检测/拓扑排序，并把检查结论写入 check_report。"""
    tasks = db.load_tasks(batch)
    edges = db.load_edges(batch)
    analyzer = TaskDependencyAnalyzer(tasks, edges)

    validation = analyzer.validate()
    cycles = analyzer.detect_cycles()
    topo = analyzer.topological_sort()

    # 环路作为 CYCLE 报告项补充进校验结果
    for cycle in cycles:
        validation.append({
            "check_type": "CYCLE",
            "target_id": cycle[0],
            "message": "检测到循环依赖：" + " → ".join(cycle),
        })

    # 已检出缺失依赖或环路时，不再保留“校验通过”结论
    has_issue = any(v["check_type"] in ("MISSING_DEP", "CYCLE") for v in validation)
    if has_issue:
        validation = [v for v in validation if v["check_type"] != "OK"]

    legal = not any(v["check_type"] in ("MISSING_DEP", "CYCLE") for v in validation)
    result = {
        "batch": batch,
        "task_count": len(tasks),
        "edge_count": len(edges),
        "validation": validation,
        "cycles": cycles,
        "topo": topo,
        "legal": legal,
    }
    db.save_reports(batch, validation)
    return result


def render_text(result: dict) -> str:
    """把分析结果渲染为可读的结构化文本报告。"""
    lines = []
    lines.append(f"===== 任务依赖检查报告（批次：{result['batch']}） =====")
    lines.append(f"任务数：{result['task_count']}　依赖边数：{result['edge_count']}")
    lines.append(f"合法性结论：{'合法，可生成执行顺序' if result['legal'] else '不合法，存在需修复的问题'}")

    lines.append("\n【一、合法性检查】")
    if not result["validation"]:
        lines.append("  （无检查项）")
    for item in result["validation"]:
        label = CHECK_LABEL.get(item["check_type"], item["check_type"])
        target = item.get("target_id") or "-"
        lines.append(f"  · [{label}] {target}：{item['message']}")

    lines.append("\n【二、循环依赖】")
    if result["cycles"]:
        for cycle in result["cycles"]:
            lines.append("  · 成环节点链：" + " → ".join(cycle))
    else:
        lines.append("  未检测到循环依赖。")

    lines.append("\n【三、执行顺序（拓扑排序）】")
    order = result["topo"]["order"]
    if order:
        lines.append("  " + " → ".join(order))
    cycle_nodes = result["topo"].get("cycle_nodes", [])
    missing_blocked = result["topo"].get("missing_blocked", [])
    cycle_blocked = result["topo"].get("cycle_blocked", [])
    if cycle_nodes:
        lines.append("  卷入环路的任务：" + ", ".join(cycle_nodes))
    if cycle_blocked:
        lines.append("  受环路影响未能排序的任务：" + ", ".join(cycle_blocked))
    if missing_blocked:
        lines.append("  被缺失依赖阻塞的任务：" + ", ".join(missing_blocked))
    return "\n".join(lines)


def query_relation(batch: str, task_id: str) -> dict:
    """查询指定任务的前驱/后继传递闭包。"""
    tasks = db.load_tasks(batch)
    edges = db.load_edges(batch)
    analyzer = TaskDependencyAnalyzer(tasks, edges)
    return {
        "task_id": task_id,
        "task_name": tasks.get(task_id),
        "direct_upstream": analyzer.direct_upstream(task_id),
        "direct_downstream": analyzer.direct_downstream(task_id),
        "upstream": analyzer.upstream(task_id),
        "downstream": analyzer.downstream(task_id),
    }
