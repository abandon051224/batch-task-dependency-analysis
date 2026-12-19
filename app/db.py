# -*- coding: utf-8 -*-
"""数据库访问层：连接、建表、批次数据读写与检查报告落库。

表结构与报告数据字典一一对应：
  task(task_id, task_name, source_batch, remark)
  dependency(id, task_id, dep_task_id)
  check_report(report_id, source_batch, check_type, target_id, message, created_at)
"""
from pathlib import Path

import pymysql

from .config import get_config, BASE_DIR

SCHEMA_PATH = BASE_DIR / "schema.sql"


def get_connection(use_db: bool = True) -> pymysql.connections.Connection:
    """建立 MySQL 连接。use_db=False 时不绑定具体库，便于建库。"""
    cfg = get_config()
    kwargs = {
        "host": cfg["host"],
        "port": cfg["port"],
        "user": cfg["user"],
        "password": cfg["password"],
        "charset": cfg["charset"],
        "autocommit": False,
    }
    if use_db:
        kwargs["database"] = cfg["database"]
    return pymysql.connect(**kwargs)


def _split_sql(sql_text: str) -> list[str]:
    """按分号拆分 schema.sql，剔除注释与空语句。"""
    statements = []
    for raw in sql_text.split(";"):
        lines = [ln for ln in raw.splitlines() if not ln.strip().startswith("--")]
        stmt = "\n".join(lines).strip()
        if stmt:
            statements.append(stmt)
    return statements


def init_schema() -> None:
    """读取并执行 schema.sql，建库建表（已存在则不重复创建）。"""
    conn = get_connection(use_db=False)
    try:
        with conn.cursor() as cur:
            for stmt in _split_sql(SCHEMA_PATH.read_text(encoding="utf-8")):
                cur.execute(stmt)
        conn.commit()
    finally:
        conn.close()


def replace_batch(batch: str, tasks: list[dict], edges: list[tuple[str, str]]) -> None:
    """以批次为单位全量替换任务与依赖边（先删后插，保证可重复入库）。

    tasks: [{"task_id", "task_name", "remark"}]
    edges: [(dep_task_id, task_id), ...]  前驱 -> 后继
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # 外键约束下先删边、再删任务
            cur.execute("DELETE FROM dependency WHERE task_id IN (SELECT task_id FROM task WHERE source_batch=%s)", (batch,))
            cur.execute("DELETE FROM task WHERE source_batch=%s", (batch,))
            for t in tasks:
                cur.execute(
                    "INSERT INTO task(task_id, task_name, source_batch, remark) VALUES (%s,%s,%s,%s)",
                    (t["task_id"], t["task_name"], batch, t.get("remark")),
                )
            for dep, task in edges:
                cur.execute(
                    "INSERT IGNORE INTO dependency(task_id, dep_task_id) VALUES (%s,%s)",
                    (task, dep),
                )
        conn.commit()
    finally:
        conn.close()


def load_tasks(batch: str) -> dict[str, str]:
    """读取某批次任务，返回 {task_id: task_name}。"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT task_id, task_name FROM task WHERE source_batch=%s ORDER BY task_id", (batch,))
            return {r[0]: r[1] for r in cur.fetchall()}
    finally:
        conn.close()


def load_edges(batch: str) -> list[tuple[str, str]]:
    """读取某批次依赖边，返回 [(dep_task_id, task_id), ...]。"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT d.dep_task_id, d.task_id FROM dependency d "
                "JOIN task t ON d.task_id=t.task_id WHERE t.source_batch=%s",
                (batch,))
            return [(r[0], r[1]) for r in cur.fetchall()]
    finally:
        conn.close()


def save_reports(batch: str, reports: list[dict]) -> None:
    """批量写入检查报告。reports: [{check_type, target_id, message}]。"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM check_report WHERE source_batch=%s", (batch,))
            for r in reports:
                cur.execute(
                    "INSERT INTO check_report(source_batch, check_type, target_id, message) VALUES (%s,%s,%s,%s)",
                    (batch, r["check_type"], r.get("target_id"), r.get("message")),
                )
        conn.commit()
    finally:
        conn.close()
