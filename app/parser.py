# -*- coding: utf-8 -*-
"""Excel 任务清单解析层。

两份样例前几行为标题/任务名称/编制人等元信息，随后是中文表头行，
normal 样例在表头下还有一行英文字段名（task_id/task_name/depends_on）。
本模块负责定位表头、跳过字段名行、拆分多个前置任务。
"""
import re
from pathlib import Path

import openpyxl

# 前置任务分隔符：中文分号、英文分号、逗号
_SPLIT_RE = re.compile(r"[;；,，]")


def _split_depends(raw) -> list[str]:
    """把前置任务单元格拆成任务编号列表，去空白、去重、保序。"""
    if raw is None:
        return []
    parts = [p.strip() for p in _SPLIT_RE.split(str(raw)) if p.strip()]
    seen, ordered = set(), []
    for p in parts:
        if p not in seen:
            seen.add(p)
            ordered.append(p)
    return ordered


def read_excel(path: str) -> dict:
    """读取样例 Excel，返回 {"meta": dict, "tasks": list[dict]}。

    tasks 元素：{"task_id", "task_name", "depends": [前驱任务编号...]}
    """
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb[wb.sheetnames[0]]
        ws.reset_dimensions()
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
    finally:
        wb.close()

    meta = {"source_file": Path(path).name, "title": None, "task_set": None, "author": None}
    header_idx = None
    for i, row in enumerate(rows):
        cells = [str(c).strip() if c is not None else "" for c in row]
        if any(c in ("任务编号", "task_id") for c in cells):
            header_idx = i
            break

    if header_idx is None:
        raise ValueError(f"未在 {path} 中找到任务编号表头行")

    # 元信息：表头之前的行，按“标签:值”提取
    for row in rows[:header_idx]:
        if len(row) >= 2 and row[0] is not None:
            label = str(row[0]).strip().rstrip("：:")
            value = row[1]
            if label in ("任务名称", "任务名"):
                meta["task_set"] = str(value).strip()
            elif label in ("编制人", "负责人"):
                meta["author"] = str(value).strip()
            elif label:
                meta["title"] = str(value).strip()

    tasks: list[dict] = []
    for row in rows[header_idx + 1:]:
        cells = [c for c in row]
        if not cells or cells[0] is None:
            continue
        task_id = str(cells[0]).strip()
        # 跳过英文字段名行
        if task_id == "task_id":
            continue
        task_name = str(cells[1]).strip() if len(cells) > 1 and cells[1] is not None else ""
        depends = _split_depends(cells[2]) if len(cells) > 2 else []
        tasks.append({"task_id": task_id, "task_name": task_name, "depends": depends})

    return {"meta": meta, "tasks": tasks}
