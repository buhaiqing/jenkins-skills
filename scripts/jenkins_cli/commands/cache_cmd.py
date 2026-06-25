"""
Cache 管理命令
"""

from typing import Optional, List

from jenkins_cli import client
from jenkins_cli.formatters.json_fmt import format_output, format_error


def cache_stats_cmd(args) -> str:
    """获取缓存统计"""
    try:
        result = client.get_cache_statistics()
        return format_output("cache stats", result)
    except Exception as e:
        return format_error("cache stats", e)


def cache_clear_cmd(args) -> str:
    """清除缓存"""
    try:
        cache_type = getattr(args, "type", None)
        job_name = getattr(args, "job", None)
        result = client.clear_cache(cache_type=cache_type, job_name=job_name)
        return format_output("cache clear", result)
    except Exception as e:
        return format_error("cache clear", e)


def cache_warm_cmd(args) -> str:
    """预热缓存"""
    try:
        ops = getattr(args, "ops", None)
        if ops:
            operations = [o.strip() for o in ops.split(",")]
        else:
            operations = None
        result = client.warm_cache(operations=operations)
        return format_output("cache warm", result)
    except Exception as e:
        return format_error("cache warm", e)
