"""
日志管理模块

将日志统一输出到 ~/.jenkins_cli/.runtime/logs/ 目录
支持自动滚动：按大小或日期滚动
"""

import logging
import os
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

# .runtime/logs 目录
RUNTIME_LOG_DIR = Path.home() / ".jenkins_cli" / ".runtime" / "logs"
RUNTIME_LOG_DIR.mkdir(parents=True, exist_ok=True)

# 日志文件配置
LOG_FILE_MAX_BYTES = 10 * 1024 * 1024  # 10MB
LOG_FILE_BACKUP_COUNT = 5  # 保留 5 个备份文件
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(request_id)s | %(message)s"

# 全局 request_id 上下文
_request_id_context = {}


class RequestIdFilter(logging.Filter):
    """日志过滤器，添加 request_id 到每条日志"""

    def filter(self, record):
        record.request_id = _request_id_context.get("request_id", "-")
        return True


def set_request_id(request_id: str) -> None:
    """设置当前请求的 request_id"""
    _request_id_context["request_id"] = request_id


def clear_request_id() -> None:
    """清除 request_id"""
    _request_id_context.pop("request_id", None)


def get_logger(
    name: str,
    level: Optional[int] = None,
    console: bool = True,
) -> logging.Logger:
    """
    获取配置好的 logger

    Args:
        name: logger 名称
        level: 日志级别，默认从环境变量 JENKINS_LOG_LEVEL 读取
        console: 是否输出到控制台

    Returns:
        配置好的 Logger 实例
    """
    logger = logging.getLogger(name)

    # 避免重复添加 handler
    if logger.handlers:
        return logger

    # 从环境变量读取日志级别
    if level is None:
        level_str = os.getenv("JENKINS_LOG_LEVEL", "INFO").upper()
        level = int(getattr(logging, level_str, logging.INFO))

    logger.setLevel(level)

    # 日志格式
    formatter = logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT)

    # 文件 Handler - 带滚动
    log_file = RUNTIME_LOG_DIR / f"jenkins_cli_{datetime.now().strftime('%Y%m%d')}.log"
    max_bytes = int(os.getenv("JENKINS_LOG_MAX_BYTES", str(LOG_FILE_MAX_BYTES)))
    backup_count = int(os.getenv("JENKINS_LOG_BACKUP_COUNT", str(LOG_FILE_BACKUP_COUNT)))

    file_handler = RotatingFileHandler(
        filename=str(log_file),
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(RequestIdFilter())
    logger.addHandler(file_handler)

    # 控制台 Handler（可选）
    if console and not os.getenv("JENKINS_LOG_QUIET"):
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(int(level))
        console_handler.setFormatter(formatter)
        console_handler.addFilter(RequestIdFilter())
        logger.addHandler(console_handler)

    return logger


def get_log_files() -> list:
    """
    获取所有日志文件列表

    Returns:
        按修改时间排序的日志文件列表
    """
    if not RUNTIME_LOG_DIR.exists():
        return []

    files = []
    for f in RUNTIME_LOG_DIR.iterdir():
        if f.is_file() and f.suffix == ".log":
            files.append(
                {
                    "name": f.name,
                    "path": str(f),
                    "size": f.stat().st_size,
                    "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
                }
            )

    files.sort(key=lambda x: x["modified"], reverse=True)
    return files


def read_log_file(
    filename: Optional[str] = None,
    lines: int = 100,
) -> str:
    """
    读取日志文件内容

    Args:
        filename: 日志文件名，默认读取今天的日志
        lines: 返回的行数，默认 100

    Returns:
        日志内容
    """
    if filename:
        log_file = RUNTIME_LOG_DIR / filename
    else:
        log_file = RUNTIME_LOG_DIR / f"jenkins_cli_{datetime.now().strftime('%Y%m%d')}.log"

    if not log_file.exists():
        return f"Log file not found: {log_file}"

    try:
        with open(log_file, "r", encoding="utf-8") as f:
            all_lines = f.readlines()
            return "".join(all_lines[-lines:])
    except Exception as e:
        return f"Error reading log file: {e}"


def cleanup_old_logs(max_days: int = 7) -> int:
    """
    清理过期的日志文件

    Args:
        max_days: 保留天数

    Returns:
        删除的文件数量
    """
    if not RUNTIME_LOG_DIR.exists():
        return 0

    import time

    cutoff = time.time() - (max_days * 86400)
    cleaned = 0

    for f in RUNTIME_LOG_DIR.iterdir():
        if f.is_file() and f.suffix == ".log":
            try:
                if f.stat().st_mtime < cutoff:
                    f.unlink()
                    cleaned += 1
            except OSError:
                continue

    return cleaned


def get_log_info() -> dict:
    """
    获取日志系统信息

    Returns:
        包含日志目录和文件信息的字典
    """
    files = get_log_files()
    total_size = sum(f["size"] for f in files)

    return {
        "log_dir": str(RUNTIME_LOG_DIR),
        "exists": RUNTIME_LOG_DIR.exists(),
        "file_count": len(files),
        "total_size_bytes": total_size,
        "files": files,
        "config": {
            "max_bytes": LOG_FILE_MAX_BYTES,
            "backup_count": LOG_FILE_BACKUP_COUNT,
        },
    }
