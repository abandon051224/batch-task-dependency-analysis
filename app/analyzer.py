# -*- coding: utf-8 -*-
"""核心分析层：依赖校验、循环依赖检测与回溯、拓扑排序、传递依赖双向查询。

模块设计为可被其他程序调用的通用分析单元：输入任务集合与依赖边，
输出结构化校验结果、执行顺序与上下游闭包，不绑定具体界面或存储。

依赖方向约定：edge = (dep_task_id, task_id)，即前驱 dep 先于后继 task 执行。
"""
from collections import deque


class TaskDependencyAnalyzer:
    """任务依赖关系分析器。"""

    def __init__(self, tasks: dict[str, str], edges: list[tuple[str, str]]):
        """初始化任务集合与邻接表。

        :param tasks: {任务编号: 任务名称}
        :param edges: [(前驱任务编号, 后继任务编号), ...]
        """
        self.tasks = dict(tasks)
        self.successors: dict[str, list[str]] = {t: [] for t in self.tasks}  # 前驱 -> 后继
        self.predecessors: dict[str, list[str]] = {t: [] for t in self.tasks}  # 后继 -> 前驱
        for dep, task in edges:
            if dep in self.successors:
                self.successors[dep].append(task)
            if task in self.predecessors:
                self.predecessors[task].append(dep)

    # ---------- 校验 ----------
    @staticmethod
    def detect_duplicate_ids(rows: list[dict]) -> list[str]:
        """检测重复任务编号，返回出现次数大于 1 的编号列表（保序）。"""
        count: dict[str, int] = {}
        for row in rows:
            tid = row["task_id"]
            count[tid] = count.get(tid, 0) + 1
        return [tid for tid, n in count.items() if n > 1]

    def validate(self) -> list[dict]:
        """合法性检查：重复编号在入库前检测；此处检查悬空依赖。

        返回报告项 [{check_type, target_id, message}]。
        """
        reports: list[dict] = []
        known = set(self.tasks)
        for task, deps in self.predecessors.items():
            for dep in deps:
                if dep not in known:
                    reports.append({
                        "check_type": "MISSING_DEP", "target_id": task,
                        "message": f"任务 {task} 依赖了不存在的前置任务 {dep}",
                    })
        if not reports:
            reports.append({"check_type": "OK", "target_id": None, "message": "任务编号与依赖关系校验通过"})
        return reports

    # ---------- 循环依赖检测（DFS 三色标记 + 路径回溯） ----------
    def detect_cycles(self) -> list[list[str]]:
        """检测全部循环依赖，返回成环节点链列表（如 [JOB_105, JOB_108, JOB_107, JOB_106]）。"""
        color: dict[str, int] = {t: 0 for t in self.tasks}  # 0 未访问 1 访问中 2 完成
        path: list[str] = []
        cycles: list[list[str]] = []
        seen_cycles: set[tuple[str, ...]] = set()

        def dfs(node: str) -> None:
            color[node] = 1
            path.append(node)
            for nxt in self.successors.get(node, []):
                if nxt not in color:
                    continue
                if color[nxt] == 1:
                    idx = path.index(nxt)
                    cycle = path[idx:] + [nxt]
                    key = tuple(cycle[:-1])
                    if key not in seen_cycles:
                        seen_cycles.add(key)
                        cycles.append(cycle)
                elif color[nxt] == 0:
                    dfs(nxt)
            path.pop()
            color[node] = 2

        for t in self.tasks:
            if color[t] == 0:
                dfs(t)
        return cycles

    # ---------- 拓扑排序（Kahn 入度法） ----------
    def topological_sort(self) -> dict:
        """Kahn 算法生成执行顺序。

        返回 {"order": [...], "has_cycle": bool, "remaining": [...]}。
        存在环路时 order 为可排序部分，remaining 为卷入环路的节点。
        """
        indegree = {t: len(self.predecessors[t]) for t in self.tasks}
        queue = deque([t for t, d in indegree.items() if d == 0])
        order: list[str] = []
        while queue:
            node = queue.popleft()
            order.append(node)
            for nxt in self.successors.get(node, []):
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    queue.append(nxt)
        remaining = [t for t in self.tasks if t not in set(order)]
        return {"order": order, "has_cycle": bool(remaining), "remaining": remaining}

    # ---------- 传递依赖双向查询 ----------
    def _closure(self, start: str, adjacency: dict[str, list[str]]) -> list[str]:
        """沿给定邻接表做 BFS 求传递闭包，返回去重保序列表。"""
        if start not in self.tasks:
            return []
        visited, queue = set(), deque([start])
        while queue:
            node = queue.popleft()
            for nxt in adjacency.get(node, []):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        return [t for t in self.tasks if t in visited]

    def upstream(self, task_id: str) -> list[str]:
        """返回全部前驱（直接 + 间接，溯源：错误数据从哪来）。"""
        return self._closure(task_id, self.predecessors)

    def downstream(self, task_id: str) -> list[str]:
        """返回全部后继（直接 + 间接，影响范围：改了它会波及谁）。"""
        return self._closure(task_id, self.successors)
