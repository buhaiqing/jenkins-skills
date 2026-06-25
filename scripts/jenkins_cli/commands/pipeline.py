"""
Pipeline 命令
"""

from jenkins_cli import client
from jenkins_cli.formatters.json_fmt import format_output, format_error


def pipeline_status_cmd(args) -> str:
    """获取 Pipeline 阶段状态"""
    try:
        result = client.get_pipeline_status(args.job_name, args.build_number)
        return format_output("pipeline status", result)
    except Exception as e:
        return format_error("pipeline status", e)
