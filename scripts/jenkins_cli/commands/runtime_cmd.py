"""
Runtime 管理命令
"""

from jenkins_cli import runtime as runtime_module
from jenkins_cli.formatters.json_fmt import format_output, format_error


def runtime_info_cmd(args) -> str:
    """获取运行时信息"""
    try:
        result = runtime_module.get_runtime_info()
        return format_output("runtime info", result)
    except Exception as e:
        return format_error("runtime info", e)


def runtime_cleanup_cmd(args) -> str:
    """清理过期批量操作"""
    try:
        max_age = getattr(args, "max_age", 24)
        cleaned = runtime_module.cleanup_old_operations(max_age_hours=max_age)
        return format_output(
            "runtime cleanup",
            {
                "cleaned_count": cleaned,
                "max_age_hours": max_age,
                "message": f"Cleaned {cleaned} expired batch operations",
            },
        )
    except Exception as e:
        return format_error("runtime cleanup", e)


def runtime_list_cmd(args) -> str:
    """列出所有批量操作"""
    try:
        operations = runtime_module.list_batch_operations()
        return format_output(
            "runtime list",
            {
                "operations": operations,
                "count": len(operations),
            },
        )
    except Exception as e:
        return format_error("runtime list", e)
