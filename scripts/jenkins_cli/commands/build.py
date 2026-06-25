"""
Build 监控命令
"""

from jenkins_cli import client
from jenkins_cli.diagnose import analyze_build_failure
from jenkins_cli.formatters.json_fmt import format_output, format_error


def build_status_cmd(args) -> str:
    """获取 Build 状态"""
    try:
        result = client.get_build_status(args.job_name, args.build_number)
        data = result.model_dump()

        # 如果指定了 --analyze，进行失败分析
        if getattr(args, "analyze", False) and data.get("status") != "BUILDING":
            try:
                log_resp = client.get_console_log(args.job_name, args.build_number)
                log_text = log_resp.log
                analysis = analyze_build_failure(log_text, data.get("status", "UNKNOWN"))
                data["analysis"] = analysis
            except Exception as e:
                data["analysis_error"] = str(e)

        return format_output("build status", data)
    except Exception as e:
        return format_error("build status", e)


def build_log_cmd(args) -> str:
    """获取控制台日志"""
    try:
        start = getattr(args, "tail", None)
        result = client.get_console_log(args.job_name, args.build_number, start=start or 0)
        return format_output("build log", result.model_dump())
    except Exception as e:
        return format_error("build log", e)


def build_log_summary_cmd(args) -> str:
    """生成日志摘要"""
    try:
        result = client.summarize_build_log(args.job_name, args.build_number)
        return format_output("build log-summary", result)
    except Exception as e:
        return format_error("build log-summary", e)
