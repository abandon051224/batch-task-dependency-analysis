# -*- coding: utf-8 -*-
"""读取本机数据库连接配置（config.ini）。

config.ini 已在 .gitignore 中忽略，密码不写入代码、不提交 Git；
首次使用可复制 config.example.ini 为 config.ini 后填写。
"""
import configparser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.ini"


def get_config() -> dict:
    """解析 config.ini，返回连接参数字典。"""
    parser = configparser.ConfigParser()
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"未找到配置文件 {CONFIG_PATH}，请复制 config.example.ini 为 config.ini 并填写。"
        )
    parser.read(CONFIG_PATH, encoding="utf-8")
    section = parser["mysql"]
    return {
        "host": section.get("host", "127.0.0.1"),
        "port": section.getint("port", 3306),
        "user": section.get("user", "root"),
        "password": section.get("password", ""),
        "database": section.get("database", "task_dep_analysis"),
        "charset": section.get("charset", "utf8mb4"),
    }
