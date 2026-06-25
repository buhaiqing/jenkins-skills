"""
Job 管理命令
"""

import json
import sys
from typing import Any, Dict, Optional

from jenkins_cli import client
from jenkins_cli.formatters.json_fmt import format_output, format_error


def trigger_job_cmd(args) -> str:
    """触发 Job"""
    try:
        params = None
        if args.params:
            params = json.loads(args.params)

        result = client.trigger_job(args.job_name, params)
        return format_output("job trigger", result)
    except Exception as e:
        return format_error("job trigger", e)


def job_info_cmd(args) -> str:
    """获取 Job 信息"""
    try:
        auto_search = not getattr(args, "no_auto_search", False)
        result = client.get_job_info(args.job_name, auto_search=auto_search)
        return format_output("job info", result)
    except Exception as e:
        return format_error("job info", e)


def list_jobs_cmd(args) -> str:
    """列出 Jobs"""
    try:
        result = client.list_jobs(
            recursive=args.recursive,
            max_depth=getattr(args, "depth", 10),
            include_folders=getattr(args, "include_folders", False),
            status_filter=getattr(args, "filter", None),
        )
        return format_output("job list", result)
    except Exception as e:
        return format_error("job list", e)


def search_jobs_cmd(args) -> str:
    """搜索 Jobs"""
    try:
        result = client.search_jobs(
            pattern=args.pattern,
            use_regex=getattr(args, "regex", False),
        )
        return format_output("job search", result)
    except Exception as e:
        return format_error("job search", e)


def search_trigger_cmd(args) -> str:
    """搜索并触发 Job"""
    try:
        params = None
        if hasattr(args, "params") and args.params:
            params = json.loads(args.params)

        result = client.search_and_trigger(args.pattern, params)
        return format_output("job search-trigger", result)
    except Exception as e:
        return format_error("job search-trigger", e)


def folder_info_cmd(args) -> str:
    """获取文件夹信息"""
    try:
        result = client.get_folder_info(args.folder_path)
        return format_output("folder info", result)
    except Exception as e:
        return format_error("folder info", e)


def delete_job_cmd(args) -> str:
    """删除 Job，默认需要人工确认"""
    try:
        job_name = args.job_name
        force = getattr(args, "force", False)
        
        # 非强制模式下，先获取 Job 信息并请求用户确认
        if not force:
            # 获取 Job 详细信息用于确认
            job_info = client.get_job_info(job_name, auto_search=False)
            
            if not job_info.get("success", True):
                return format_error("job delete", Exception(f"Job '{job_name}' 不存在或无法访问"))
            
            # 显示 Job 信息供用户确认
            print("=" * 70, file=sys.stderr)
            print("⚠️  危险操作确认", file=sys.stderr)
            print("=" * 70, file=sys.stderr)
            print(f"即将删除 Job: {job_name}", file=sys.stderr)
            
            job_data = job_info.get("job", {})
            description = job_data.get("description", "N/A")
            last_build = job_data.get("last_build_number", "N/A")
            url = job_data.get("url", "N/A")
            
            print(f"描述: {description}", file=sys.stderr)
            print(f"最后构建: #{last_build}", file=sys.stderr)
            print(f"URL: {url}", file=sys.stderr)
            print("-" * 70, file=sys.stderr)
            print("此操作不可恢复！删除后 Job 及其构建历史将全部丢失。", file=sys.stderr)
            print("-" * 70, file=sys.stderr)
            
            # 请求用户确认
            try:
                confirm = input("确认删除? [y/N]: ")
            except EOFError:
                # 非交互环境（如管道）
                print("错误：非交互环境，请使用 --force 参数强制删除", file=sys.stderr)
                print("      python -m jenkins_cli job delete <job-name> --force", file=sys.stderr)
                return format_error("job delete", Exception("非交互环境需要 --force 参数"))
            
            if confirm.lower() != 'y':
                return format_output("job delete", {
                    "success": False,
                    "message": "已取消删除操作",
                    "job_name": job_name,
                })
        
        # 执行删除
        result = client.delete_job(job_name)
        return format_output("job delete", result)
        
    except Exception as e:
        return format_error("job delete", e)
