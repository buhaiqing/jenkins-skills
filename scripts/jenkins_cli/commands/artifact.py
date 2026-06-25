"""
Artifact 操作命令
"""

from jenkins_cli import client
from jenkins_cli.formatters.json_fmt import format_output, format_error


def artifact_list_cmd(args) -> str:
    """列出 Artifacts"""
    try:
        result = client.list_build_artifacts(args.job_name, args.build_number)
        return format_output("artifact list", result)
    except Exception as e:
        return format_error("artifact list", e)


def artifact_download_cmd(args) -> str:
    """下载 Artifact"""
    try:
        max_size = getattr(args, "max_size", 50)
        result = client.download_build_artifact(
            args.job_name, args.build_number, args.artifact_path, max_size_mb=max_size
        )
        return format_output("artifact download", result)
    except Exception as e:
        return format_error("artifact download", e)


def artifact_search_cmd(args) -> str:
    """搜索 Artifacts"""
    try:
        result = client.search_build_artifacts(
            args.job_name,
            args.pattern,
            use_regex=getattr(args, "regex", False),
        )
        return format_output("artifact search", result)
    except Exception as e:
        return format_error("artifact search", e)
