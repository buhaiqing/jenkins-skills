"""
Jenkins CLI 主入口
"""

import argparse
import os
import sys


def main():
    """CLI 主入口"""
    parser = argparse.ArgumentParser(
        description="Jenkins CLI - 纯 Python 实现的 Jenkins 命令行工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # 全局选项
    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用 DEBUG 日志（输出到 stderr，显示完整 HTTP 请求/响应）",
    )
    parser.add_argument(
        "--quiet",
        "-q",
        action="store_true",
        help="静默模式（不输出到控制台，仅输出 JSON 结果到 stdout）",
    )

    # 全局子解析器
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # === job 子命令 ===
    job_parser = subparsers.add_parser("job", help="Job 管理")
    job_subparsers = job_parser.add_subparsers(dest="subcommand", help="Job 子命令")

    # job trigger
    trigger_parser = job_subparsers.add_parser("trigger", help="触发 Job")
    trigger_parser.add_argument("job_name", help="Job 名称或路径")
    trigger_parser.add_argument("--params", help="JSON 格式参数")
    trigger_parser.set_defaults(func=lambda args: _handle_job_trigger(args))

    # job info
    info_parser = job_subparsers.add_parser("info", help="获取 Job 信息")
    info_parser.add_argument("job_name", help="Job 名称或路径")
    info_parser.add_argument("--no-auto-search", action="store_true", help="禁用自动搜索")
    info_parser.set_defaults(func=lambda args: _handle_job_info(args))

    # job list
    list_parser = job_subparsers.add_parser("list", help="列出所有 Jobs")
    list_parser.add_argument("--recursive", action="store_true", default=True, help="递归遍历")
    list_parser.add_argument("--depth", type=int, default=10, help="最大遍历深度")
    list_parser.add_argument("--include-folders", action="store_true", help="包含文件夹")
    list_parser.add_argument("--filter", help="状态过滤")
    list_parser.set_defaults(func=lambda args: _handle_job_list(args))

    # job search
    search_parser = job_subparsers.add_parser("search", help="搜索 Jobs")
    search_parser.add_argument("pattern", help="搜索模式")
    search_parser.add_argument("--regex", action="store_true", help="使用正则表达式")
    search_parser.set_defaults(func=lambda args: _handle_job_search(args))

    # job search-trigger
    search_trigger_parser = job_subparsers.add_parser("search-trigger", help="搜索并触发")
    search_trigger_parser.add_argument("pattern", help="搜索模式")
    search_trigger_parser.add_argument("--params", help="JSON 格式参数")
    search_trigger_parser.set_defaults(func=lambda args: _handle_search_trigger(args))

    # job delete
    delete_parser = job_subparsers.add_parser("delete", help="删除 Job（危险操作）")
    delete_parser.add_argument("job_name", help="Job 名称或路径")
    delete_parser.add_argument(
        "--force", "-f",
        action="store_true",
        help="跳过确认，强制删除（谨慎使用）"
    )
    delete_parser.set_defaults(func=lambda args: _handle_job_delete(args))

    # === folder 子命令 ===
    folder_parser = subparsers.add_parser("folder", help="文件夹操作")
    folder_subparsers = folder_parser.add_subparsers(dest="subcommand", help="文件夹子命令")

    folder_info_parser = folder_subparsers.add_parser("info", help="获取文件夹信息")
    folder_info_parser.add_argument("folder_path", help="文件夹路径")
    folder_info_parser.set_defaults(func=lambda args: _handle_folder_info(args))

    # === build 子命令 ===
    build_parser = subparsers.add_parser("build", help="Build 监控")
    build_subparsers = build_parser.add_subparsers(dest="subcommand", help="Build 子命令")

    build_status_parser = build_subparsers.add_parser("status", help="Build 状态")
    build_status_parser.add_argument("job_name", help="Job 名称")
    build_status_parser.add_argument("build_number", type=int, help="Build 编号")
    build_status_parser.add_argument(
        "--analyze",
        action="store_true",
        help="智能分析失败原因（自动获取日志并解析错误码）",
    )
    build_status_parser.set_defaults(func=lambda args: _handle_build_status(args))

    build_log_parser = build_subparsers.add_parser("log", help="控制台日志")
    build_log_parser.add_argument("job_name", help="Job 名称")
    build_log_parser.add_argument("build_number", type=int, help="Build 编号")
    build_log_parser.add_argument("--tail", type=int, help="显示最后 N 行")
    build_log_parser.set_defaults(func=lambda args: _handle_build_log(args))

    log_summary_parser = build_subparsers.add_parser("log-summary", help="日志摘要")
    log_summary_parser.add_argument("job_name", help="Job 名称")
    log_summary_parser.add_argument("build_number", type=int, help="Build 编号")
    log_summary_parser.set_defaults(func=lambda args: _handle_build_log_summary(args))

    # === pipeline 子命令 ===
    pipeline_parser = subparsers.add_parser("pipeline", help="Pipeline 操作")
    pipeline_subparsers = pipeline_parser.add_subparsers(dest="subcommand", help="Pipeline 子命令")

    pipeline_status_parser = pipeline_subparsers.add_parser("status", help="Pipeline 状态")
    pipeline_status_parser.add_argument("job_name", help="Job 名称")
    pipeline_status_parser.add_argument("build_number", type=int, help="Build 编号")
    pipeline_status_parser.set_defaults(func=lambda args: _handle_pipeline_status(args))

    # === artifact 子命令 ===
    artifact_parser = subparsers.add_parser("artifact", help="Artifact 操作")
    artifact_subparsers = artifact_parser.add_subparsers(dest="subcommand", help="Artifact 子命令")

    artifact_list_parser = artifact_subparsers.add_parser("list", help="列出 Artifacts")
    artifact_list_parser.add_argument("job_name", help="Job 名称")
    artifact_list_parser.add_argument("build_number", type=int, help="Build 编号")
    artifact_list_parser.set_defaults(func=lambda args: _handle_artifact_list(args))

    artifact_download_parser = artifact_subparsers.add_parser("download", help="下载 Artifact")
    artifact_download_parser.add_argument("job_name", help="Job 名称")
    artifact_download_parser.add_argument("build_number", type=int, help="Build 编号")
    artifact_download_parser.add_argument("artifact_path", help="Artifact 路径")
    artifact_download_parser.add_argument("--max-size", type=int, default=50, help="最大大小(MB)")
    artifact_download_parser.set_defaults(func=lambda args: _handle_artifact_download(args))

    artifact_search_parser = artifact_subparsers.add_parser("search", help="搜索 Artifacts")
    artifact_search_parser.add_argument("job_name", help="Job 名称")
    artifact_search_parser.add_argument("pattern", help="搜索模式")
    artifact_search_parser.add_argument("--regex", action="store_true", help="使用正则表达式")
    artifact_search_parser.set_defaults(func=lambda args: _handle_artifact_search(args))

    # === batch 子命令 ===
    batch_parser = subparsers.add_parser("batch", help="批量操作")
    batch_subparsers = batch_parser.add_subparsers(dest="subcommand", help="批量操作子命令")

    batch_trigger_parser = batch_subparsers.add_parser("trigger", help="批量触发")
    batch_trigger_parser.add_argument("--spec", required=True, help="批量规格 JSON 文件")
    batch_trigger_parser.set_defaults(func=lambda args: _handle_batch_trigger(args))

    batch_monitor_parser = batch_subparsers.add_parser("monitor", help="监控批量操作")
    batch_monitor_parser.add_argument("operation_id", help="操作 ID")
    batch_monitor_parser.set_defaults(func=lambda args: _handle_batch_monitor(args))

    batch_cancel_parser = batch_subparsers.add_parser("cancel", help="取消批量操作")
    batch_cancel_parser.add_argument("operation_id", help="操作 ID")
    batch_cancel_parser.add_argument("--cancel-running", action="store_true", help="取消运行中的 Builds")
    batch_cancel_parser.set_defaults(func=lambda args: _handle_batch_cancel(args))

    # === queue 子命令 ===
    queue_parser = subparsers.add_parser("queue", help="队列操作")
    queue_subparsers = queue_parser.add_subparsers(dest="subcommand", help="队列子命令")

    queue_info_parser = queue_subparsers.add_parser("info", help="队列信息")
    queue_info_parser.set_defaults(func=lambda args: _handle_queue_info(args))

    # === server 子命令 ===
    server_parser = subparsers.add_parser("server", help="服务器操作")
    server_subparsers = server_parser.add_subparsers(dest="subcommand", help="服务器子命令")

    server_info_parser = server_subparsers.add_parser("info", help="服务器信息")
    server_info_parser.set_defaults(func=lambda args: _handle_server_info(args))

    server_health_parser = server_subparsers.add_parser("health", help="健康检查")
    server_health_parser.set_defaults(func=lambda args: _handle_server_health(args))

    # === cache 子命令 ===
    cache_parser = subparsers.add_parser("cache", help="缓存操作")
    cache_subparsers = cache_parser.add_subparsers(dest="subcommand", help="缓存子命令")

    cache_stats_parser = cache_subparsers.add_parser("stats", help="缓存统计")
    cache_stats_parser.set_defaults(func=lambda args: _handle_cache_stats(args))

    cache_clear_parser = cache_subparsers.add_parser("clear", help="清除缓存")
    cache_clear_parser.add_argument("--type", help="缓存类型")
    cache_clear_parser.add_argument("--job", help="Job 名称")
    cache_clear_parser.set_defaults(func=lambda args: _handle_cache_clear(args))

    cache_warm_parser = cache_subparsers.add_parser("warm", help="预热缓存")
    cache_warm_parser.add_argument("--ops", help="操作的逗号分隔列表")
    cache_warm_parser.set_defaults(func=lambda args: _handle_cache_warm(args))

    # === runtime 子命令 ===
    runtime_parser = subparsers.add_parser("runtime", help="运行时状态管理")
    runtime_subparsers = runtime_parser.add_subparsers(dest="subcommand", help="运行时子命令")

    runtime_info_parser = runtime_subparsers.add_parser("info", help="运行时信息")
    runtime_info_parser.set_defaults(func=lambda args: _handle_runtime_info(args))

    runtime_list_parser = runtime_subparsers.add_parser("list", help="列出批量操作")
    runtime_list_parser.set_defaults(func=lambda args: _handle_runtime_list(args))

    runtime_cleanup_parser = runtime_subparsers.add_parser("cleanup", help="清理过期批量操作")
    runtime_cleanup_parser.add_argument("--max-age", type=int, default=24, help="最大保留小时数")
    runtime_cleanup_parser.set_defaults(func=lambda args: _handle_runtime_cleanup(args))

    # === log 子命令 ===
    log_parser = subparsers.add_parser("log", help="日志管理")
    log_subparsers = log_parser.add_subparsers(dest="subcommand", help="日志子命令")

    log_info_parser = log_subparsers.add_parser("info", help="日志系统信息")
    log_info_parser.set_defaults(func=lambda args: _handle_log_info(args))

    log_list_parser = log_subparsers.add_parser("list", help="列出日志文件")
    log_list_parser.set_defaults(func=lambda args: _handle_log_list(args))

    log_read_parser = log_subparsers.add_parser("read", help="读取日志内容")
    log_read_parser.add_argument("--file", help="日志文件名")
    log_read_parser.add_argument("--lines", type=int, default=100, help="返回行数")
    log_read_parser.set_defaults(func=lambda args: _handle_log_read(args))

    log_cleanup_parser = log_subparsers.add_parser("cleanup", help="清理过期日志")
    log_cleanup_parser.add_argument("--max-age", type=int, default=7, help="最大保留天数")
    log_cleanup_parser.set_defaults(func=lambda args: _handle_log_cleanup(args))

    # 解析参数
    args = parser.parse_args()

    # 处理全局选项
    if getattr(args, "debug", False):
        import logging as _logging
        os.environ["JENKINS_LOG_LEVEL"] = "DEBUG"

    if getattr(args, "quiet", False):
        os.environ["JENKINS_LOG_QUIET"] = "1"

    # 执行命令
    if hasattr(args, "func"):
        result = args.func(args)
        print(result)
        sys.exit(0)
    else:
        parser.print_help()
        sys.exit(1)


# ============ 命令处理函数 ============


def _handle_job_trigger(args):
    from jenkins_cli.commands.job import trigger_job_cmd

    return trigger_job_cmd(args)


def _handle_job_info(args):
    from jenkins_cli.commands.job import job_info_cmd

    return job_info_cmd(args)


def _handle_job_list(args):
    from jenkins_cli.commands.job import list_jobs_cmd

    return list_jobs_cmd(args)


def _handle_job_search(args):
    from jenkins_cli.commands.job import search_jobs_cmd

    return search_jobs_cmd(args)


def _handle_search_trigger(args):
    from jenkins_cli.commands.job import search_trigger_cmd

    return search_trigger_cmd(args)


def _handle_job_delete(args):
    from jenkins_cli.commands.job import delete_job_cmd

    return delete_job_cmd(args)


def _handle_folder_info(args):
    from jenkins_cli.commands.job import folder_info_cmd

    return folder_info_cmd(args)


def _handle_build_status(args):
    from jenkins_cli.commands.build import build_status_cmd

    return build_status_cmd(args)


def _handle_build_log(args):
    from jenkins_cli.commands.build import build_log_cmd

    return build_log_cmd(args)


def _handle_build_log_summary(args):
    from jenkins_cli.commands.build import build_log_summary_cmd

    return build_log_summary_cmd(args)


def _handle_pipeline_status(args):
    from jenkins_cli.commands.pipeline import pipeline_status_cmd

    return pipeline_status_cmd(args)


def _handle_artifact_list(args):
    from jenkins_cli.commands.artifact import artifact_list_cmd

    return artifact_list_cmd(args)


def _handle_artifact_download(args):
    from jenkins_cli.commands.artifact import artifact_download_cmd

    return artifact_download_cmd(args)


def _handle_artifact_search(args):
    from jenkins_cli.commands.artifact import artifact_search_cmd

    return artifact_search_cmd(args)


def _handle_batch_trigger(args):
    from jenkins_cli.commands.batch import batch_trigger_cmd

    return batch_trigger_cmd(args)


def _handle_batch_monitor(args):
    from jenkins_cli.commands.batch import batch_monitor_cmd

    return batch_monitor_cmd(args)


def _handle_batch_cancel(args):
    from jenkins_cli.commands.batch import batch_cancel_cmd

    return batch_cancel_cmd(args)


def _handle_queue_info(args):
    from jenkins_cli.commands.queue import queue_info_cmd

    return queue_info_cmd(args)


def _handle_server_info(args):
    from jenkins_cli.commands.server import server_info_cmd

    return server_info_cmd(args)


def _handle_server_health(args):
    from jenkins_cli.commands.server import server_health_cmd

    return server_health_cmd(args)


def _handle_cache_stats(args):
    from jenkins_cli.commands.cache_cmd import cache_stats_cmd

    return cache_stats_cmd(args)


def _handle_cache_clear(args):
    from jenkins_cli.commands.cache_cmd import cache_clear_cmd

    return cache_clear_cmd(args)


def _handle_cache_warm(args):
    from jenkins_cli.commands.cache_cmd import cache_warm_cmd

    return cache_warm_cmd(args)


def _handle_runtime_info(args):
    from jenkins_cli.commands.runtime_cmd import runtime_info_cmd

    return runtime_info_cmd(args)


def _handle_runtime_list(args):
    from jenkins_cli.commands.runtime_cmd import runtime_list_cmd

    return runtime_list_cmd(args)


def _handle_runtime_cleanup(args):
    from jenkins_cli.commands.runtime_cmd import runtime_cleanup_cmd

    return runtime_cleanup_cmd(args)


def _handle_log_info(args):
    from jenkins_cli.commands.log_cmd import log_info_cmd

    return log_info_cmd(args)


def _handle_log_list(args):
    from jenkins_cli.commands.log_cmd import log_list_cmd

    return log_list_cmd(args)


def _handle_log_read(args):
    from jenkins_cli.commands.log_cmd import log_read_cmd

    return log_read_cmd(args)


def _handle_log_cleanup(args):
    from jenkins_cli.commands.log_cmd import log_cleanup_cmd

    return log_cleanup_cmd(args)
