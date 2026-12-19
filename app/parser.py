# -*- coding: utf-8 -*-
"""CSV / Excel 任务清单解析层。

两份样例前几行为标题/任务名称/编制人等元信息，随后是中文表头行，
normal 样例在表头下还有一行英文字段名（task_id/task_name/depends_on）。
本模块负责定位表头、跳过字段名行、拆分多个前置任务。
"""
import csv
import re
from pathlib import Path

import openpyxl

# 前置任务分隔符：中文分号、英文分号、逗号
_SPLIT_RE = re.compile(r"[;；,，]")
_HEADER_ALIASES = {
    "task_id": "task_id",
    "任务编号": "task_id",
    "task_name": "task_name",
    "任务名称": "task_name",
    "任务名": "task_name",
    "depends_on": "depends_on",
    "depends": "depends_on",
    "前置任务编号": "depends_on",
    "前置任务": "depends_on",
}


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


def read_csv(path: str) -> dict:
    """读取 CSV 任务清单，支持中英文列名和 UTF-8 / UTF-8 BOM 编码。"""
    meta = {"source_file": Path(path).name, "title": None, "task_set": None, "author": None}
    tasks: list[dict] = []

    with open(path, encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if not reader.fieldnames:
            raise ValueError(f"{path} 中未找到 CSV 表头")

        columns: dict[str, str] = {}
        for field in reader.fieldnames:
            if field is not None:
                canonical = _HEADER_ALIASES.get(field.strip().lower())
                if canonical:
                    columns.setdefault(canonical, field)

        required = ("task_id", "task_name", "depends_on")
        missing = [column for column in required if column not in columns]
        if missing:
            raise ValueError(f"{path} 缺少 CSV 列：{', '.join(missing)}")

        for row in reader:
            task_id = (row.get(columns["task_id"]) or "").strip()
            if not task_id:
                continue
            task_name = (row.get(columns["task_name"]) or "").strip()
            depends = _split_depends(row.get(columns["depends_on"]))
            tasks.append({"task_id": task_id, "task_name": task_name, "depends": depends})

    return {"meta": meta, "tasks": tasks}


def read_tasks(path: str) -> dict:
    """按文件扩展名读取 CSV 或 Excel 任务清单。"""
    suffix = Path(path).suffix.lower()
    if suffix == ".csv":
        return read_csv(path)
    if suffix in (".xlsx", ".xlsm"):
        return read_excel(path)
    raise ValueError(f"不支持的任务文件格式：{suffix or '(无扩展名)'}")
