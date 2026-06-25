"""
Queue 命令
"""

from jenkins_cli import client
from jenkins_cli.formatters.json_fmt import format_output, format_error


def queue_info_cmd(args) -> str:
    """获取队列信息"""
    try:
        result = client.get_queue_info()
        return format_output("queue info", result)
    except Exception as e:
        return format_error("queue info", e)
