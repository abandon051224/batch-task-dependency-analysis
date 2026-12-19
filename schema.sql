-- 批处理任务依赖关系分析工具 · 建库建表脚本（幂等：重复执行不删除已有数据）
-- 字符集 utf8mb4 / utf8mb4_0900_ai_ci，与本机 MySQL 8.0.45 一致
CREATE DATABASE IF NOT EXISTS task_dep_analysis
  DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE task_dep_analysis;

-- 任务表：主键为“来源批次 + 任务编号”组合键，允许不同批次出现相同编号
CREATE TABLE IF NOT EXISTS task (
  source_batch VARCHAR(32)  NOT NULL COMMENT '来源批次：normal 正常 DAG / cyclic 含环路',
  task_id      VARCHAR(32)  NOT NULL COMMENT '任务编号（批次内唯一）',
  task_name    VARCHAR(128) NOT NULL COMMENT '任务名称',
  remark       VARCHAR(255) DEFAULT NULL COMMENT '备注',
  PRIMARY KEY (source_batch, task_id),
  KEY idx_task_id (task_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='任务表';

-- 依赖边表：dep_task_id（前驱）先于 task_id（后继）执行；外键引用组合主键
CREATE TABLE IF NOT EXISTS dependency (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  source_batch VARCHAR(32) NOT NULL COMMENT '来源批次',
  task_id     VARCHAR(32) NOT NULL COMMENT '后继任务（依赖方）',
  dep_task_id VARCHAR(32) NOT NULL COMMENT '前驱任务（被依赖方）',
  UNIQUE KEY uk_edge (source_batch, task_id, dep_task_id),
  KEY idx_dep (source_batch, dep_task_id),
  CONSTRAINT fk_edge_task FOREIGN KEY (source_batch, task_id) REFERENCES task(source_batch, task_id),
  CONSTRAINT fk_edge_dep  FOREIGN KEY (source_batch, dep_task_id) REFERENCES task(source_batch, task_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='依赖边表';

-- 检查报告表：分类记录校验结果
CREATE TABLE IF NOT EXISTS check_report (
  report_id   INT AUTO_INCREMENT PRIMARY KEY,
  source_batch VARCHAR(32) NOT NULL COMMENT '来源批次',
  check_type  VARCHAR(20) NOT NULL COMMENT 'DUP_ID 重复编号 / MISSING_DEP 悬空依赖 / CYCLE 循环依赖 / OK 校验通过',
  target_id   VARCHAR(32) DEFAULT NULL COMMENT '涉及的任务编号',
  message     VARCHAR(500) DEFAULT NULL COMMENT '检查结论说明',
  created_at  DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '生成时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='检查报告表';
