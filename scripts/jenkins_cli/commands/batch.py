"""
批量操作命令
"""

import json
from jenkins_cli import client
from jenkins_cli.formatters.json_fmt import format_output, format_error


def batch_trigger_cmd(args) -> str:
    """批量触发 Jobs"""
    try:
        with open(args.spec, "r") as f:
            spec_data = json.load(f)

        operations = spec_data.get("operations", [])
        max_concurrent = spec_data.get("max_concurrent", 5)
        fail_fast = spec_data.get("fail_fast", False)

        result = client.batch_trigger_jobs(
            operations=operations,
            max_concurrent=max_concurrent,
            fail_fast=fail_fast,
        )
        return format_output("batch trigger", result)
    except Exception as e:
        return format_error("batch trigger", e)


def batch_monitor_cmd(args) -> str:
    """监控批量操作"""
    try:
        result = client.batch_monitor_jobs(args.operation_id)
        return format_output("batch monitor", result)
    except Exception as e:
        return format_error("batch monitor", e)


def batch_cancel_cmd(args) -> str:
    """取消批量操作"""
    try:
        cancel_running = getattr(args, "cancel_running", False)
        result = client.batch_cancel_jobs(args.operation_id, cancel_running_builds=cancel_running)
        return format_output("batch cancel", result)
    except Exception as e:
        return format_error("batch cancel", e)
