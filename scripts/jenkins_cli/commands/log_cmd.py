"""
日志管理命令
"""

import os
from jenkins_cli import logger as logger_module
from jenkins_cli.formatters.json_fmt import format_output, format_error


def log_info_cmd(args) -> str:
    """获取日志系统信息"""
    try:
        result = logger_module.get_log_info()
        return format_output("log info", result)
    except Exception as e:
        return format_error("log info", e)


def log_list_cmd(args) -> str:
    """列出日志文件"""
    try:
        files = logger_module.get_log_files()
        return format_output("log list", {"count": len(files), "files": files})
    except Exception as e:
        return format_error("log list", e)


def log_read_cmd(args) -> str:
    """读取日志内容"""
    try:
        filename = getattr(args, "file", None)
        lines = getattr(args, "lines", 100)
        content = logger_module.read_log_file(filename=filename, lines=lines)
        return format_output(
            "log read",
            {
                "file": filename or "current",
                "lines": lines,
                "content": content,
            },
        )
    except Exception as e:
        return format_error("log read", e)


def log_cleanup_cmd(args) -> str:
    """清理过期日志"""
    try:
        max_days = getattr(args, "max_age", 7)
        cleaned = logger_module.cleanup_old_logs(max_days=max_days)
        return format_output(
            "log cleanup",
            {
                "cleaned_count": cleaned,
                "max_age_days": max_days,
                "message": f"Cleaned {cleaned} old log files",
            },
        )
    except Exception as e:
        return format_error("log cleanup", e)
