"""
Server 命令
"""

from jenkins_cli import client
from jenkins_cli.formatters.json_fmt import format_output, format_error


def server_info_cmd(args) -> str:
    """获取服务器信息"""
    try:
        result = client.server_info()
        return format_output("server info", result)
    except Exception as e:
        return format_error("server info", e)


def server_health_cmd(args) -> str:
    """健康检查"""
    try:
        result = client.get_health()
        return format_output("server health", result.model_dump())
    except Exception as e:
        return format_error("server health", e)
