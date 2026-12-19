# 批处理任务依赖关系分析工具

软件工程期末报告配套可行性验证代码。从任务清单中读取任务及其前置依赖，完成合法性检查、循环依赖检测与回溯、拓扑排序生成执行顺序，并支持前驱/后继传递依赖双向查询；数据持久化到 MySQL。

## 1. 运行环境（本机实测版本）

| 项 | 版本 / 说明 |
|---|---|
| 操作系统 | Windows |
| Python | 3.13（依赖：pymysql、openpyxl） |
| 数据库 | MySQL 8.0.45，端口 3306，字符集 utf8mb4 / utf8mb4_0900_ai_ci |
| 开发工具 | VS Code |

## 2. 安装与配置

```bash
# 1) 在 code 目录下创建并激活虚拟环境（Windows）
python -m venv .venv
.venv\Scripts\activate

# 2) 安装依赖
python -m pip install -r requirements.txt
```

> 也可在 VS Code 中按 `Ctrl+Shift+P` → `Python: Select Interpreter`，选择工程内 `.venv\Scripts\python.exe`，终端会自动使用该虚拟环境。

复制 `config.example.ini` 为 `config.ini`，填写本机 MySQL 连接信息：

```ini
[mysql]
host = 127.0.0.1
port = 3306
user = root
password = 你的密码
database = task_dep_analysis
charset = utf8mb4
```

> `config.ini` 含本机密码，已在 `.gitignore` 中忽略，不提交 Git。

## 3. 目录结构

```
code/
├── config.example.ini      # 配置模板
├── config.ini              # 本机配置（不提交 Git）
├── requirements.txt         # Python 依赖
├── schema.sql               # 建库建表脚本（幂等）
├── data/                    # 两份样例 Excel（随工程打包，相对路径读取）
├── app/
│   ├── config.py           # 配置读取
│   ├── db.py               # 数据库访问层
│   ├── parser.py           # Excel 任务清单解析
│   ├── analyzer.py         # 核心分析：校验 / 环检测 / 拓扑排序 / 双向闭包
│   ├── reporter.py         # 结构化报告生成与落库
│   └── cli.py              # 命令行交互入口
├── scripts/
│   ├── import_excel.py     # 两份样例 Excel 入库
│   └── run_demo.py         # 分析演示 + 双向查询演示
└── tests/
    └── test_analyzer.py    # 单元测试（正常 / 边界 / 异常）
```

## 4. 运行步骤

```bash
# 1) 两份样例 Excel 解析后入库（normal 正常 DAG / cyclic 含环路）
python scripts/import_excel.py

# 2) 运行分析演示，输出两份结构化检查报告并演示双向查询
python scripts/run_demo.py

# 3) 命令行交互
python -m app.cli

# 4) 运行单元测试
python -m unittest discover -s tests -v
```

## 5. 数据模型（与报告数据字典一致）

| 表 | 关键字段 | 说明 |
|---|---|---|
| `task` | task_id(PK)、task_name、source_batch、remark | 任务表 |
| `dependency` | id(PK)、task_id(后继)、dep_task_id(前驱)、唯一约束(task_id, dep_task_id) | 依赖边表，前驱先于后继执行 |
| `check_report` | report_id(PK)、source_batch、check_type、target_id、message、created_at | 检查报告表 |

`check_type` 取值：`DUP_ID` 重复编号、`MISSING_DEP` 悬空依赖、`CYCLE` 循环依赖、`OK` 校验通过。

## 6. 核心功能与算法

- **任务读取**：解析样例 Excel，拆分分号分隔的多个前置任务。
- **依赖检查**：重复编号入库前拦截；悬空依赖（依赖不存在的任务）校验。
- **循环依赖检测**：DFS 三色标记法，回溯输出成环节点链。
- **执行顺序生成**：Kahn 入度法拓扑排序；存在环路时列出卷入环路的任务。
- **双向查询**：前驱传递闭包（溯源）/ 后继传递闭包（影响范围）。

## 7. 测试用例（三类）

| 类别 | 用例 | 预期 |
|---|---|---|
| 正常输入 | 无环 DAG（抽取→清洗→统计→报表/质量报告） | 无环；拓扑序满足先后约束；上下游闭包正确；校验通过 |
| 边界值 | 孤立单任务；空任务集 | 单任务可排序、闭包为空；空集不报错 |
| 异常输入 | A→B→C→A 环路；依赖不存在的任务 X；重复编号 | 检出环路并回溯链；报悬空依赖；检出重复编号 |

## 8. 样例数据

- `输入样例2.xlsx`（批次 normal）：20 个任务、25 条依赖，正常 DAG。
- `输入样例1.xlsx`（批次 cyclic）：11 个任务、11 条依赖，含环路 `JOB_105 → JOB_106 → JOB_107 → JOB_108 → JOB_105`。

## 9. 打包迁移到其他电脑（可移植说明）

代码全部使用**相对路径**：以工程目录 `BASE_DIR` 定位 `data/` 样例与配置文件，不写死本机盘符；整个 `code` 文件夹复制到任意目录都能运行。

**随包提交的内容**：`app/`、`scripts/`、`tests/`、`data/`（两份样例）、`schema.sql`、`requirements.txt`、`config.example.ini`、`README.md`。
**不随包提交**：`.venv/`（虚拟环境，可重建）、`config.ini`（本机密码）、`__pycache__/`。

**在另一台电脑上运行的步骤**：
1. 安装 Python 3.x，并启动本机 MySQL 服务。
2. 解压 `code` 文件夹，终端进入该目录，创建虚拟环境并安装依赖：
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   python -m pip install -r requirements.txt
   ```
3. 复制 `config.example.ini` 为 `config.ini`，填写那台机器的 MySQL 主机、端口、账号、密码。
4. 入库并运行（首次运行会自动建库建表）：
   ```bash
   python scripts/import_excel.py
   python scripts/run_demo.py
   ```

> 唯一需要按机器修改的只有 `config.ini` 里的数据库连接信息；代码、样例数据、表结构都不依赖本机绝对路径。

## 10. Git 记录

代码在本地 Git 仓库初始化并保留提交记录；远程链接按需推送。提交信息按功能节点记录（初始化工程、入库与数据模型、核心分析算法、测试与报告生成）。
