# -*- coding: utf-8 -*-
"""批处理任务依赖关系分析工具 · 图形界面（tkinter，复用 app 内核，不重复实现业务逻辑）。

用法（在 code 目录下）：
    python -m app.gui

界面提供：样例 CSV 入库、自定义 CSV/Excel 入库、批次合法性/环路/拓扑报告、任务直接与传递上下游查询。
"""
import sys
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, simpledialog

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app import db, reporter
from scripts.import_excel import import_batch, SAMPLES

# ---------- 配色 ----------
BG = "#F1F5F9"
PANEL = "#FFFFFF"
FIELD = "#F8FAFC"
PRIMARY = "#173B63"
BTN = "#2563EB"
BTN_ACTIVE = "#1D4ED8"
TEXT = "#1E293B"
MUTED = "#64748B"
BORDER = "#DCE4EE"
OK = "#16805D"
WARN = "#B45309"

FONT = "Microsoft YaHei UI"
MONO = "Consolas"


class DepGui(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("批处理任务依赖关系分析工具")
        self.geometry("1040x800")
        self.minsize(920, 700)
        self.configure(bg=BG)

        self._build_header()
        self._build_import_panel()
        self._build_query_panel()
        self._build_report_panel()
        self._build_status_bar()

        db.init_schema()
        self._set_status("就绪：可导入样例 CSV，或选择自定义 CSV / Excel 文件。")

    # ---------- 界面搭建 ----------
    def _build_header(self) -> None:
        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=30, pady=(24, 12))
        tk.Label(header, text="TASK DEPENDENCY ANALYZER", font=(FONT, 9, "bold"),
                 fg=BTN, bg=BG).pack(anchor="w")
        tk.Label(header, text="批处理任务依赖分析", font=(FONT, 23, "bold"),
                 fg=PRIMARY, bg=BG).pack(anchor="w", pady=(5, 0))
        tk.Label(header, text="导入任务清单，检查依赖关系并生成可执行顺序",
                 font=(FONT, 10), fg=MUTED, bg=BG).pack(anchor="w", pady=(5, 0))

    def _card(self, parent: tk.Widget) -> tk.Frame:
        card = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER,
                        highlightthickness=1, bd=0)
        return card

    def _section_heading(self, parent: tk.Widget, title: str, subtitle: str) -> None:
        heading = tk.Frame(parent, bg=PANEL)
        heading.grid(row=0, column=0, columnspan=5, sticky="ew", pady=(0, 12))
        tk.Label(heading, text=title, font=(FONT, 12, "bold"),
                 fg=TEXT, bg=PANEL).pack(anchor="w")
        tk.Label(heading, text=subtitle, font=(FONT, 9),
                 fg=MUTED, bg=PANEL).pack(anchor="w", pady=(3, 0))

    def _button(self, parent: tk.Widget, text: str, command, primary: bool = False) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=(FONT, 10, "bold" if primary else "normal"),
            fg="white" if primary else TEXT,
            bg=BTN if primary else FIELD,
            activebackground=BTN_ACTIVE if primary else "#E9EFF6",
            activeforeground="white" if primary else TEXT,
            relief="flat",
            bd=0,
            padx=16,
            pady=8,
            cursor="hand2",
            highlightthickness=0,
        )

    def _build_import_panel(self) -> None:
        card = self._card(self)
        card.pack(fill="x", padx=30, pady=7)
        inner = tk.Frame(card, bg=PANEL)
        inner.pack(fill="x", padx=20, pady=18)
        self._section_heading(inner, "任务批次", "选择已有批次进行分析，或导入新的任务清单。")

        tk.Label(inner, text="批次", font=(FONT, 11, "bold"), fg=TEXT, bg=PANEL).grid(
            row=1, column=0, sticky="w", padx=(0, 10))
        self.batch_var = tk.StringVar(value="normal")
        tk.Entry(
            inner, textvariable=self.batch_var, font=(FONT, 11), width=20,
            bg=FIELD, fg=TEXT, relief="flat", bd=0, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=BTN, insertbackground=TEXT,
        ).grid(row=1, column=1, sticky="w", ipady=7)

        self._button(inner, "分析批次", self._on_analyze, primary=True).grid(
            row=1, column=2, padx=(12, 0), sticky="w")
        self._button(inner, "导入样例", self._on_import_samples).grid(
            row=1, column=3, padx=(18, 8), sticky="w")
        self._button(inner, "导入 CSV / Excel", self._on_import_file).grid(
            row=1, column=4, sticky="w")

    def _build_query_panel(self) -> None:
        card = self._card(self)
        card.pack(fill="x", padx=30, pady=7)
        inner = tk.Frame(card, bg=PANEL)
        inner.pack(fill="x", padx=20, pady=18)
        self._section_heading(inner, "依赖关系查询", "查看任务的直接依赖以及完整上下游影响范围。")

        tk.Label(inner, text="任务编号", font=(FONT, 11, "bold"), fg=TEXT, bg=PANEL).grid(
            row=1, column=0, sticky="w", padx=(0, 10))
        self.task_var = tk.StringVar()
        tk.Entry(
            inner, textvariable=self.task_var, font=(FONT, 11), width=20,
            bg=FIELD, fg=TEXT, relief="flat", bd=0, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=BTN, insertbackground=TEXT,
        ).grid(row=1, column=1, sticky="w", ipady=7)
        self._button(inner, "查询上下游", self._on_query, primary=True).grid(
            row=1, column=2, padx=(12, 0), sticky="w")

        self.query_text = tk.Label(
            inner, text="", font=(FONT, 10), fg=MUTED, bg=FIELD,
            justify="left", anchor="w", wraplength=850, padx=12, pady=10,
        )
        self.query_text.grid(row=2, column=0, columnspan=5, sticky="ew", pady=(14, 0))
        inner.grid_columnconfigure(4, weight=1)

    def _build_report_panel(self) -> None:
        card = self._card(self)
        card.pack(fill="both", expand=True, padx=30, pady=7)
        report_header = tk.Frame(card, bg=PANEL)
        report_header.pack(fill="x", padx=20, pady=(16, 10))
        tk.Label(report_header, text="分析报告", font=(FONT, 12, "bold"),
                 fg=TEXT, bg=PANEL).pack(anchor="w")
        tk.Label(report_header, text="分析结果和执行顺序会显示在这里",
                 font=(FONT, 9), fg=MUTED, bg=PANEL).pack(anchor="w", pady=(3, 0))
        self.report_box = scrolledtext.ScrolledText(
            card, font=(MONO, 10), fg=TEXT, bg=FIELD, relief="flat", bd=0,
            wrap="word", state="disabled", padx=16, pady=14,
            insertbackground=TEXT, selectbackground="#BFDBFE",
        )
        self.report_box.pack(fill="both", expand=True, padx=20, pady=(0, 18))

    def _build_status_bar(self) -> None:
        self.status_var = tk.StringVar()
        self.status_bar = tk.Label(
            self, textvariable=self.status_var, font=(FONT, 9),
            fg=MUTED, bg="#E8EEF5", anchor="w", padx=14, pady=8,
        )
        self.status_bar.pack(fill="x", padx=30, pady=(5, 18))

    # ---------- 业务动作 ----------
    def _set_status(self, msg: str, color: str = MUTED) -> None:
        self.status_var.set(msg)
        background = "#E8EEF5"
        if color == OK:
            background = "#E8F5EF"
        elif color == WARN:
            background = "#FFF3E8"
        self.status_bar.configure(fg=color, bg=background)

    def _write_report(self, text: str) -> None:
        self.report_box.configure(state="normal")
        self.report_box.delete("1.0", "end")
        self.report_box.insert("1.0", text)
        self.report_box.configure(state="disabled")

    def _on_import_samples(self) -> None:
        try:
            db.init_schema()
            lines = []
            for batch, path in SAMPLES.items():
                if not Path(path).exists():
                    lines.append(f"[跳过] 未找到 {Path(path).name}")
                    continue
                stat = import_batch(batch, path)
                lines.append(f"[入库] {batch}: {stat['task_count']} 任务 / {stat['edge_count']} 边"
                             f"（{stat['meta']['source_file']}）")
            self._write_report("\n".join(lines))
            self._set_status("样例任务导入完成。", OK)
        except Exception as exc:
            messagebox.showerror("入库失败", str(exc))
            self._set_status(f"入库失败：{exc}", WARN)

    def _on_import_file(self) -> None:
        path = filedialog.askopenfilename(
            title="选择任务清单文件",
            filetypes=[("CSV / Excel", "*.csv *.xlsx *.xlsm"), ("所有文件", "*.*")])
        if not path:
            return
        batch = self.batch_var.get().strip() or simpledialog.askstring("批次名称", "请输入批次名称：")
        if not batch:
            self._set_status("未指定批次，已取消导入。")
            return
        try:
            stat = import_batch(batch, path)
            self._write_report(f"[入库] {stat['batch']}: {stat['task_count']} 任务 / "
                               f"{stat['edge_count']} 边（{stat['meta']['source_file']}）")
            self.batch_var.set(batch)
            self._set_status(f"批次 {batch} 入库完成。", OK)
        except Exception as exc:
            messagebox.showerror("入库失败", str(exc))
            self._set_status(f"入库失败：{exc}", WARN)

    def _on_analyze(self) -> None:
        batch = self.batch_var.get().strip()
        if not batch:
            messagebox.showwarning("提示", "请先输入批次名称。")
            return
        try:
            result = reporter.analyze_from_db(batch)
            if result["task_count"] == 0:
                self._write_report(f"批次 {batch} 中暂无任务，请先导入。")
                self._set_status(f"批次 {batch} 暂无任务。", WARN)
                return
            self._write_report(reporter.render_text(result))
            color = OK if result["legal"] else WARN
            self._set_status(f"批次 {batch} 分析完成：{'合法' if result['legal'] else '存在问题'}。", color)
        except Exception as exc:
            messagebox.showerror("分析失败", str(exc))
            self._set_status(f"分析失败：{exc}", WARN)

    def _on_query(self) -> None:
        batch = self.batch_var.get().strip()
        task_id = self.task_var.get().strip()
        if not batch or not task_id:
            messagebox.showwarning("提示", "请输入批次名称与任务编号。")
            return
        try:
            q = reporter.query_relation(batch, task_id)
            if q["task_name"] is None:
                self.query_text.configure(text=f"未找到任务 {task_id}。", fg=WARN)
                self._set_status(f"未找到任务 {task_id}。", WARN)
                return
            lines = [
                f"任务：{q['task_id']} {q['task_name']}",
                "直接前置：" + (", ".join(q["direct_upstream"]) or "无"),
                "直接后继：" + (", ".join(q["direct_downstream"]) or "无"),
                "全部前驱（溯源）：" + (", ".join(q["upstream"]) or "无"),
                "全部后继（影响范围）：" + (", ".join(q["downstream"]) or "无"),
            ]
            self.query_text.configure(text="\n".join(lines), fg=TEXT)
            self._set_status(f"任务 {task_id} 关系查询完成。", OK)
        except Exception as exc:
            messagebox.showerror("查询失败", str(exc))
            self._set_status(f"查询失败：{exc}", WARN)


def main() -> None:
    app = DepGui()
    app.mainloop()


if __name__ == "__main__":
    main()
