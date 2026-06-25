"""
Jenkins HTTP 客户端
"""

import fnmatch
import re
import threading
import time
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote, urlencode

import requests
from dotenv import load_dotenv

from jenkins_cli.cache import JenkinsCacheManager, cache_manager, cached_request, smart_build_cache, smart_pipeline_cache
from jenkins_cli.config import JenkinsConfig
from jenkins_cli.errors import (
    JenkinsError,
    JenkinsNotFoundError,
    create_error_response,
)
from jenkins_cli.models import (
    ArtifactListResponse,
    BatchJobOperation,
    BatchJobResult,
    BatchMonitoringResponse,
    BatchOperationResponse,
    BuildArtifact,
    BuildStatusResponse,
    ConsoleLogResponse,
    FolderInfo,
    HealthCheckResponse,
    JobInfo,
    JobInfoResponse,
    JobParameter,
    JobTreeItem,
    PipelineStage,
    PipelineStageStatus,
    SummarizeBuildLogResponse,
    TriggerJobResponse,
)
from jenkins_cli.retry import with_retry
from jenkins_cli import logger as logger_module

load_dotenv()

# 全局 logger
logger = logger_module.get_logger("jenkins_cli.client", console=False)

# 全局 requests.Session（保持连接以支持 CSRF crumb 验证）
_session: Optional[requests.Session] = None
_session_lock = threading.Lock()


def get_session() -> requests.Session:
    """
    获取全局 Session 实例

    Jenkins CSRF crumb token 与会话绑定（cookies + HTTP keep-alive），
    使用 Session 可以保持连接，避免 crumb 失效。
    """
    global _session
    if _session is None:
        with _session_lock:
            if _session is None:
                _session = requests.Session()
                _session.auth = (JenkinsConfig.USER, JenkinsConfig.API_TOKEN)
    return _session


# 全局 CSRF crumb 缓存
_crumb_cache = {"token": None, "expires": None, "lock": threading.Lock()}


def get_jenkins_auth() -> Tuple[Optional[str], Optional[str]]:
    """获取 Jenkins 认证元组"""
    return (JenkinsConfig.USER, JenkinsConfig.API_TOKEN)


@with_retry(max_retries=2)
def _fetch_crumb_token(context: Dict[str, Any]):
    """获取新的 CSRF crumb token"""
    url = f"{JenkinsConfig.URL}/crumbIssuer/api/json"
    session = get_session()
    response = session.get(url, timeout=JenkinsConfig.DEFAULT_TIMEOUT)
    response.raise_for_status()
    return response


def get_jenkins_crumb(context: Dict[str, Any]) -> Optional[str]:
    """获取 Jenkins CSRF crumb token"""
    with _crumb_cache["lock"]:
        if (
            _crumb_cache["token"]
            and _crumb_cache["expires"]
            and datetime.now() < _crumb_cache["expires"]
        ):
            return _crumb_cache["token"]

        try:
            response = _fetch_crumb_token(context)
            crumb_data = response.json()
            crumb_token = crumb_data.get("crumb")
            crumb_field = crumb_data.get("crumbRequestField", "Jenkins-Crumb")

            if crumb_token:
                _crumb_cache["token"] = crumb_token
                _crumb_cache["field"] = crumb_field
                _crumb_cache["expires"] = datetime.now() + timedelta(
                    minutes=JenkinsConfig.CRUMB_CACHE_MINUTES
                )
                return crumb_token
            return None
        except requests.exceptions.RequestException:
            return None


@with_retry()
def jenkins_request_nested(
    method, job_path, endpoint_suffix, context: Dict[str, Any], **kwargs
):
    """处理嵌套 job 路径的请求"""
    path_parts = job_path.split("/")
    encoded_parts = [quote(part, safe="") for part in path_parts]
    encoded_path = "/job/".join(encoded_parts)

    url = f"{JenkinsConfig.URL}/job/{encoded_path}/{endpoint_suffix}"

    session = get_session()
    headers = kwargs.get("headers", {})

    if method.upper() in ["POST", "PUT", "DELETE"]:
        crumb = get_jenkins_crumb(context)
        crumb_field = _crumb_cache.get("field", "Jenkins-Crumb")
        if crumb:
            headers[crumb_field] = crumb

    kwargs["headers"] = headers

    response = session.request(method, url, **kwargs)

    # 智能重试：遇到 401/403 时清空 crumb 缓存并重试一次
    if response.status_code in (401, 403) and method.upper() in (
        "POST",
        "PUT",
        "DELETE",
    ):
        logger.warning(
            f"Got {response.status_code} on nested {method} request, "
            "clearing crumb cache and retrying once..."
        )
        with _crumb_cache["lock"]:
            _crumb_cache["token"] = None
            _crumb_cache["expires"] = None
        new_crumb = get_jenkins_crumb(context)
        crumb_field = _crumb_cache.get("field", "Jenkins-Crumb")
        if new_crumb:
            headers[crumb_field] = new_crumb
            kwargs["headers"] = headers
            response = session.request(method, url, **kwargs)

    response.raise_for_status()
    return response


@with_retry()
def jenkins_request(
    method, endpoint, context: Dict[str, Any], is_job_specific: bool = True, **kwargs
):
    """发送认证的 Jenkins 请求"""
    if is_job_specific:
        url = f"{JenkinsConfig.URL}/job/{endpoint}"
    else:
        url = f"{JenkinsConfig.URL}/{endpoint}"

    request_id = context.get("request_id", "N/A")
    session = get_session()
    headers = kwargs.get("headers", {})

    # 详细请求日志
    logger.debug(
        f"HTTP request: {method} {url}, "
        f"user={JenkinsConfig.USER}, "
        f"has_params={'params' in kwargs}, "
        f"has_data={'data' in kwargs}, "
        f"has_json={'json' in kwargs}"
    )

    if method.upper() in ["POST", "PUT", "DELETE"]:
        crumb = get_jenkins_crumb(context)
        crumb_field = _crumb_cache.get("field", "Jenkins-Crumb")
        if crumb:
            headers[crumb_field] = crumb
            logger.debug(f"Added CSRF crumb to {method} request")
        else:
            logger.warning(f"Failed to obtain CSRF crumb for {method} request")

    kwargs["headers"] = headers

    try:
        start_time = time.time()
        response = session.request(method, url, **kwargs)
        elapsed = (time.time() - start_time) * 1000

        logger.info(
            f"HTTP {method} {url} -> {response.status_code} "
            f"({elapsed:.0f}ms, {len(response.content)} bytes)"
        )

        # 智能重试：遇到 401/403 时清空 crumb 缓存并重试一次
        if response.status_code in (401, 403) and method.upper() in (
            "POST",
            "PUT",
            "DELETE",
        ):
            logger.warning(
                f"Got {response.status_code} on {method} request, "
                "clearing crumb cache and retrying once..."
            )
            with _crumb_cache["lock"]:
                _crumb_cache["token"] = None
                _crumb_cache["expires"] = None
            # 重新获取 crumb
            new_crumb = get_jenkins_crumb(context)
            crumb_field = _crumb_cache.get("field", "Jenkins-Crumb")
            if new_crumb:
                headers[crumb_field] = new_crumb
                kwargs["headers"] = headers
                response = session.request(method, url, **kwargs)
                logger.info(
                    f"Retry {method} {url} -> {response.status_code} "
                    f"({(time.time() - start_time) * 1000:.0f}ms)"
                )

        if response.status_code >= 400:
            logger.error(
                f"HTTP error {response.status_code}: {response.text[:500]}"
            )

        response.raise_for_status()
        return response
    except requests.exceptions.RequestException as e:
        logger.error(
            f"Request failed: {method} {url} - {type(e).__name__}: {str(e)}"
        )
        raise


def get_request_context() -> Dict[str, str]:
    """创建请求上下文"""
    request_id = str(uuid.uuid4())
    logger_module.set_request_id(request_id)
    logger.debug(f"Created new request context with id: {request_id}")
    return {"request_id": request_id}


def process_jenkins_parameters(
    params: Dict[str, Any], context: Dict[str, Any]
) -> Dict[str, str]:
    """处理 Jenkins 参数，支持多选参数"""
    processed_params = {}

    for key, value in params.items():
        if isinstance(value, list):
            processed_params[key] = ",".join(str(v) for v in value)
        elif isinstance(value, bool):
            processed_params[key] = str(value).lower()
        else:
            processed_params[key] = str(value)

    return processed_params


def create_job_not_found_error(job_name: str, operation: str) -> str:
    """创建找不到 Job 时的错误消息"""
    suggestions = [
        f"search_jobs('{job_name}')",
        f"search_jobs('*{job_name}*')",
        "list_jobs(recursive=True)",
        f"get_job_info('{job_name}', auto_search=True)",
    ]

    error_msg = f"Job '{job_name}' not found for {operation}. Try these:\n"
    for i, suggestion in enumerate(suggestions, 1):
        error_msg += f"  {i}. {suggestion}\n"

    return error_msg.strip()


# ============ Job 操作 ============


def trigger_job(job_name: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """触发 Jenkins Job"""
    context = get_request_context()

    jenkins_params = params.get("args", {}).get("params", params) if params else None

    processed_params = None

    if "/" in job_name:
        if jenkins_params:
            processed_params = process_jenkins_parameters(jenkins_params, context)
            headers = {"Content-Type": "application/x-www-form-urlencoded"}
            encoded_params = urlencode(processed_params)
            resp = jenkins_request_nested(
                "POST",
                job_name,
                "buildWithParameters",
                context,
                data=encoded_params,
                headers=headers,
            )
        else:
            resp = jenkins_request_nested("POST", job_name, "build", context)
    else:
        if jenkins_params:
            processed_params = process_jenkins_parameters(jenkins_params, context)
            build_url = f"{job_name}/buildWithParameters"
            headers = {"Content-Type": "application/x-www-form-urlencoded"}
            encoded_params = urlencode(processed_params)
            resp = jenkins_request(
                "POST", build_url, context, data=encoded_params, headers=headers
            )
        else:
            build_url = f"{job_name}/build"
            resp = jenkins_request("POST", build_url, context)

    queue_url = resp.headers.get("Location")

    cache_manager = JenkinsCacheManager()
    cache_manager.invalidate_job_caches(job_name)

    return TriggerJobResponse(
        job_name=job_name,
        status="Triggered",
        queue_url=queue_url,
        processed_params=processed_params,
    ).model_dump()


@cached_request(
    cache_type="static", key_func=lambda job_name, auto_search=True: f"job_info_{job_name}_{auto_search}"
)
def get_job_info(job_name: str, auto_search: bool = True) -> Dict[str, Any]:
    """获取 Job 详细信息"""
    context = get_request_context()

    try:
        if "/" in job_name:
            resp = jenkins_request_nested("GET", job_name, "api/json", context)
        else:
            endpoint = f"{job_name}/api/json"
            resp = jenkins_request("GET", endpoint, context)

        data = resp.json()

        parameters = []
        param_prop = next(
            (
                p
                for p in data.get("property", [])
                if p.get("_class") == "hudson.model.ParametersDefinitionProperty"
            ),
            None,
        )
        if param_prop:
            for param_def in param_prop.get("parameterDefinitions", []):
                parameters.append(
                    JobParameter(
                        name=param_def.get("name", ""),
                        type=param_def.get("type", "unknown"),
                        default_value=param_def.get("defaultParameterValue", {}).get(
                            "value"
                        ),
                        description=param_def.get("description", ""),
                        choices=param_def.get("choices"),
                    )
                )

        last_build = data.get("lastBuild")
        last_build_number = last_build.get("number") if last_build else None

        job_info = JobInfo(
            name=job_name,
            description=data.get("description"),
            parameters=parameters,
            last_build_number=last_build_number,
            last_build_status=None,
        )

        return JobInfoResponse(
            success=True,
            job_info=job_info,
            message=f"Found job '{job_name}' directly",
        ).model_dump()

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404 and auto_search:
            all_items = _collect_jobs_recursive("", context, JenkinsConfig.DEFAULT_MAX_DEPTH)
            jobs_only = [item for item in all_items if item.type == "job"]

            matching_jobs = []
            for job in jobs_only:
                if (
                    fnmatch.fnmatch(job.name.lower(), job_name.lower())
                    or fnmatch.fnmatch(job.full_name.lower(), job_name.lower())
                    or job_name.lower() in job.name.lower()
                    or job_name.lower() in job.full_name.lower()
                ):
                    matching_jobs.append(job)

            search_results = [job.model_dump() for job in matching_jobs]

            if matching_jobs:
                suggestions = [
                    f"Use exact path: get_job_info('{matching_jobs[0].full_name}')",
                    "Or try search_jobs() for more options",
                ]
                return JobInfoResponse(
                    success=False,
                    search_results=search_results,
                    message=f"Job '{job_name}' not found directly, but found {len(matching_jobs)} similar jobs",
                    suggestions=suggestions,
                ).model_dump()
            else:
                suggestions = [
                    f"Try: search_jobs('*{job_name}*')",
                    "Or: list_jobs(recursive=True)",
                ]
                return JobInfoResponse(
                    success=False,
                    message=f"Job '{job_name}' not found and no similar jobs found",
                    suggestions=suggestions,
                ).model_dump()
        else:
            raise

    except Exception as e:
        raise JenkinsError(f"Failed to get job info for '{job_name}': {e}")


def delete_job(job_name: str) -> Dict[str, Any]:
    """
    删除 Jenkins Job
    
    Args:
        job_name: Job 名称或路径
        
    Returns:
        删除结果字典
    """
    context = get_request_context()
    
    try:
        # 先获取 Job 信息确认存在
        job_info = get_job_info(job_name, auto_search=False)
        if not job_info.get("success", True):
            return {
                "success": False,
                "message": f"Job '{job_name}' 不存在或无法访问",
            }
        
        # 执行删除请求
        if "/" in job_name:
            resp = jenkins_request_nested("POST", job_name, "doDelete", context)
        else:
            endpoint = f"{job_name}/doDelete"
            resp = jenkins_request("POST", endpoint, context)
        
        # 清除相关缓存
        cache_manager = JenkinsCacheManager()
        cache_manager.invalidate_job_caches(job_name)
        
        return {
            "success": True,
            "message": f"Job '{job_name}' 已成功删除",
            "deleted_job": job_name,
        }
        
    except JenkinsNotFoundError:
        return {
            "success": False,
            "message": f"Job '{job_name}' 不存在",
        }
    except Exception as e:
        raise JenkinsError(f"Failed to delete job '{job_name}': {e}")


def _collect_jobs_recursive(
    path: str, context: Dict[str, Any], max_depth: int = 10, current_depth: int = 0
) -> List[JobTreeItem]:
    """递归收集所有 Jobs"""
    if current_depth >= max_depth:
        return []

    jobs = []

    try:
        if path:
            endpoint = "api/json"
            resp = jenkins_request_nested("GET", path, endpoint, context)
        else:
            resp = jenkins_request("GET", "api/json", context, is_job_specific=False)

        data = resp.json()
        items = data.get("jobs", [])

        for item in items:
            item_name = item.get("name", "")
            item_class = item.get("_class", "")
            item_url = item.get("url", "")
            item_description = item.get("description", "")

            full_name = f"{path}/{item_name}" if path else item_name

            if "folder" in item_class.lower():
                jobs.append(
                    JobTreeItem(
                        name=item_name,
                        full_name=full_name,
                        type="folder",
                        url=item_url,
                        description=item_description,
                    )
                )
                sub_jobs = _collect_jobs_recursive(
                    full_name, context, max_depth, current_depth + 1
                )
                jobs.extend(sub_jobs)
            else:
                jobs.append(
                    JobTreeItem(
                        name=item_name,
                        full_name=full_name,
                        type="job",
                        url=item_url,
                        description=item_description,
                    )
                )

        return jobs

    except Exception:
        return []


def _get_enhanced_job_info(job_name: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """获取增强的 Job 信息"""
    try:
        resp = jenkins_request_nested("GET", job_name, "api/json", context)
        job_data = resp.json()

        enhanced_info = {
            "buildable": job_data.get("buildable", True),
            "disabled": not job_data.get("buildable", True),
            "in_queue": job_data.get("inQueue", False),
            "building": len(job_data.get("builds", [])) > 0
            and any(build.get("building", False) for build in job_data.get("builds", [])[:5]),
            "last_build": job_data.get("lastBuild"),
            "last_successful_build": job_data.get("lastSuccessfulBuild"),
            "last_failed_build": job_data.get("lastFailedBuild"),
            "last_unstable_build": job_data.get("lastUnstableBuild"),
        }

        if enhanced_info["last_build"]:
            try:
                last_build_resp = jenkins_request_nested(
                    "GET", job_name, f"{enhanced_info['last_build']['number']}/api/json", context
                )
                last_build_data = last_build_resp.json()
                enhanced_info["last_build_result"] = last_build_data.get("result", "UNKNOWN")
                enhanced_info["last_build_timestamp"] = last_build_data.get("timestamp", 0)
                enhanced_info["last_build_duration"] = last_build_data.get("duration", 0)
            except Exception:
                enhanced_info["last_build_result"] = "UNKNOWN"
                enhanced_info["last_build_timestamp"] = 0
        else:
            enhanced_info["last_build_result"] = "NOT_BUILT"
            enhanced_info["last_build_timestamp"] = 0

        return enhanced_info

    except Exception:
        return {
            "buildable": True,
            "disabled": False,
            "in_queue": False,
            "building": False,
            "last_build_result": "UNKNOWN",
            "last_build_timestamp": 0,
        }


@cached_request(
    cache_type="semi_static",
    key_func=lambda recursive=True, max_depth=10, include_folders=False, **kwargs: f"list_jobs_{recursive}_{max_depth}_{include_folders}",
)
def list_jobs(
    recursive: bool = True,
    max_depth: int = JenkinsConfig.DEFAULT_MAX_DEPTH,
    include_folders: bool = False,
    status_filter: Optional[str] = None,
    last_build_result: Optional[str] = None,
    days_since_last_build: Optional[int] = None,
    enabled_only: Optional[bool] = None,
) -> List[Dict[str, Any]]:
    """列出 Jenkins Jobs"""
    context = get_request_context()

    if recursive:
        all_items = _collect_jobs_recursive("", context, max_depth)

        if include_folders:
            result_items = all_items
        else:
            result_items = [item for item in all_items if item.type == "job"]

        result = []
        for item in result_items:
            job_dict = item.model_dump()

            if item.type == "job" and (
                status_filter
                or last_build_result
                or days_since_last_build is not None
                or enabled_only is not None
            ):
                try:
                    enhanced_job = _get_enhanced_job_info(item.full_name, context)
                    job_dict.update(enhanced_job)

                    if not _job_matches_filters(
                        job_dict, status_filter, last_build_result, days_since_last_build, enabled_only
                    ):
                        continue
                except Exception:
                    if (
                        status_filter
                        or last_build_result
                        or days_since_last_build is not None
                        or enabled_only is not None
                    ):
                        continue

            result.append(job_dict)

    else:
        resp = jenkins_request("GET", "api/json", context, is_job_specific=False)
        jobs = resp.json().get("jobs", [])

        result = []
        for job in jobs:
            job_name = job.get("name", "")
            job_class = job.get("_class", "")
            item_type = "folder" if "folder" in job_class.lower() else "job"

            if item_type == "job" or (item_type == "folder" and include_folders):
                job_dict = {
                    "name": job_name,
                    "full_name": job_name,
                    "type": item_type,
                    "url": job.get("url", ""),
                    "description": job.get("description", ""),
                }

                if item_type == "job" and (
                    status_filter
                    or last_build_result
                    or days_since_last_build is not None
                    or enabled_only is not None
                ):
                    try:
                        enhanced_job = _get_enhanced_job_info(job_name, context)
                        job_dict.update(enhanced_job)

                        if not _job_matches_filters(
                            job_dict, status_filter, last_build_result, days_since_last_build, enabled_only
                        ):
                            continue
                    except Exception:
                        if (
                            status_filter
                            or last_build_result
                            or days_since_last_build is not None
                            or enabled_only is not None
                        ):
                            continue

                result.append(job_dict)

    return result


def _job_matches_filters(
    job_dict: Dict[str, Any],
    status_filter: Optional[str],
    last_build_result: Optional[str],
    days_since_last_build: Optional[int],
    enabled_only: Optional[bool],
) -> bool:
    """检查 Job 是否匹配过滤条件"""
    if status_filter:
        current_status = "idle"
        if job_dict.get("disabled", False):
            current_status = "disabled"
        elif job_dict.get("building", False):
            current_status = "building"
        elif job_dict.get("in_queue", False):
            current_status = "queued"
        else:
            current_status = "idle"

        if status_filter.lower() != current_status:
            return False

    if last_build_result:
        job_result = job_dict.get("last_build_result", "UNKNOWN")
        if last_build_result.upper() != job_result.upper():
            return False

    if days_since_last_build is not None:
        last_build_timestamp = job_dict.get("last_build_timestamp", 0)
        if last_build_timestamp == 0:
            return False

        last_build_time = datetime.fromtimestamp(last_build_timestamp / 1000)
        days_ago = (datetime.now() - last_build_time).days

        if days_ago > days_since_last_build:
            return False

    if enabled_only is not None:
        is_disabled = job_dict.get("disabled", False)
        if enabled_only and is_disabled:
            return False
        if not enabled_only and not is_disabled:
            return False

    return True


def get_folder_info(folder_path: str) -> Dict[str, Any]:
    """获取文件夹信息"""
    context = get_request_context()

    endpoint = "api/json"
    resp = jenkins_request_nested("GET", folder_path, endpoint, context)
    data = resp.json()

    jobs = []
    folders = []

    for item in data.get("jobs", []):
        item_name = item.get("name", "")
        item_class = item.get("_class", "")
        item_url = item.get("url", "")
        item_description = item.get("description", "")

        full_name = f"{folder_path}/{item_name}"

        tree_item = JobTreeItem(
            name=item_name,
            full_name=full_name,
            type="folder" if "folder" in item_class.lower() else "job",
            url=item_url,
            description=item_description,
        )

        if "folder" in item_class.lower():
            folders.append(tree_item)
        else:
            jobs.append(tree_item)

    folder_info = FolderInfo(
        name=folder_path.split("/")[-1],
        full_name=folder_path,
        description=data.get("description", ""),
        jobs=jobs,
        folders=folders,
    )

    return folder_info.model_dump()


def search_jobs(
    pattern: str,
    job_type: str = "job",
    max_depth: int = JenkinsConfig.DEFAULT_MAX_DEPTH,
    use_regex: bool = False,
    status_filter: Optional[str] = None,
    last_build_result: Optional[str] = None,
    days_since_last_build: Optional[int] = None,
    enabled_only: Optional[bool] = None,
) -> List[Dict[str, Any]]:
    """搜索 Jobs"""
    context = get_request_context()

    all_items = _collect_jobs_recursive("", context, max_depth)

    if job_type == "job":
        filtered_items = [item for item in all_items if item.type == "job"]
    elif job_type == "folder":
        filtered_items = [item for item in all_items if item.type == "folder"]
    else:
        filtered_items = all_items

    matching_items = []
    for item in filtered_items:
        pattern_matches = False

        if use_regex:
            try:
                regex_pattern = re.compile(pattern, re.IGNORECASE)
                pattern_matches = (
                    regex_pattern.search(item.name) is not None
                    or regex_pattern.search(item.full_name) is not None
                )
            except re.error:
                pattern_matches = (
                    fnmatch.fnmatch(item.name.lower(), pattern.lower())
                    or fnmatch.fnmatch(item.full_name.lower(), pattern.lower())
                )
        else:
            pattern_matches = (
                fnmatch.fnmatch(item.name.lower(), pattern.lower())
                or fnmatch.fnmatch(item.full_name.lower(), pattern.lower())
            )

        if pattern_matches:
            matching_items.append(item)

    result = []
    for item in matching_items:
        job_dict = item.model_dump()

        if item.type == "job" and (
            status_filter
            or last_build_result
            or days_since_last_build is not None
            or enabled_only is not None
        ):
            try:
                enhanced_job = _get_enhanced_job_info(item.full_name, context)
                job_dict.update(enhanced_job)

                if not _job_matches_filters(
                    job_dict, status_filter, last_build_result, days_since_last_build, enabled_only
                ):
                    continue
            except Exception:
                if (
                    status_filter
                    or last_build_result
                    or days_since_last_build is not None
                    or enabled_only is not None
                ):
                    continue

        result.append(job_dict)

    return result


def search_and_trigger(
    pattern: str,
    params: Optional[Dict[str, Any]] = None,
    max_depth: int = JenkinsConfig.DEFAULT_MAX_DEPTH,
) -> Dict[str, Any]:
    """搜索并触发 Job"""
    context = get_request_context()

    matches = search_jobs(pattern, "job", max_depth)

    if len(matches) == 0:
        return {
            "error": "No jobs found",
            "pattern": pattern,
            "suggestion": f"Try using search_jobs('{pattern}*') or search_jobs('*{pattern}*')",
        }
    elif len(matches) == 1:
        job_path = matches[0]["full_name"]
        trigger_result = trigger_job(job_path, params)
        return {"success": True, "matched_job": matches[0], "trigger_result": trigger_result}
    else:
        return {
            "error": "Multiple jobs match pattern",
            "pattern": pattern,
            "matches": matches,
            "suggestion": "Use a more specific pattern or call trigger_job with the exact path",
        }


# ============ Build 操作 ============


@smart_build_cache
def get_build_status(job_name: str, build_number: int) -> BuildStatusResponse:
    """获取 Build 状态"""
    context = get_request_context()

    if "/" in job_name:
        resp = jenkins_request_nested("GET", job_name, f"{build_number}/api/json", context)
    else:
        endpoint = f"{job_name}/{build_number}/api/json"
        resp = jenkins_request("GET", endpoint, context)

    data = resp.json()

    status = data.get("result", "BUILDING" if data.get("building") else "UNKNOWN")

    return BuildStatusResponse(
        job_name=job_name,
        build_number=build_number,
        status=status,
        timestamp=data.get("timestamp"),
        duration=data.get("duration"),
        url=data.get("url"),
    )


def get_console_log(job_name: str, build_number: int, start: int = 0) -> ConsoleLogResponse:
    """获取控制台日志"""
    context = get_request_context()

    if "/" in job_name:
        resp = jenkins_request_nested(
            "GET", job_name, f"{build_number}/logText/progressiveText", context, params={"start": start}
        )
    else:
        endpoint = f"{job_name}/{build_number}/logText/progressiveText"
        resp = jenkins_request("GET", endpoint, context, params={"start": start})

    has_more = resp.headers.get("X-More-Data", "false").lower() == "true"
    log_size = int(resp.headers.get("X-Text-Size", 0))

    return ConsoleLogResponse(log=resp.text, has_more=has_more, log_size=log_size)


def summarize_build_log(job_name: str, build_number: int) -> Dict[str, Any]:
    """生成构建日志摘要"""
    context = get_request_context()

    log_response = get_console_log(job_name, build_number)

    placeholder_summary = f"LLM summary placeholder for '{job_name}' build #{build_number}."

    return {
        "result": SummarizeBuildLogResponse(
            summary=placeholder_summary,
            prompt_used=f"Summarize log: {log_response.log[:100]}...",
            sampling_config={"temperature": 0.5, "max_tokens": 1024},
        ).model_dump()
    }


# ============ Pipeline 操作 ============


@smart_pipeline_cache
def get_pipeline_status(job_name: str, build_number: int) -> Dict[str, Any]:
    """获取 Pipeline 阶段状态"""
    context = get_request_context()

    build_info_resp = jenkins_request_nested("GET", job_name, f"{build_number}/api/json", context)
    build_info = build_info_resp.json()

    stages_resp = jenkins_request_nested("GET", job_name, f"{build_number}/wfapi/describe", context)
    stages_data = stages_resp.json()

    stages = []
    for stage_data in stages_data.get("stages", []):
        stage = PipelineStage(
            id=stage_data.get("id", ""),
            name=stage_data.get("name", "Unknown Stage"),
            status=stage_data.get("status", "UNKNOWN"),
            start_time=stage_data.get("startTimeMillis"),
            duration=stage_data.get("durationMillis"),
        )
        stages.append(stage)

    pipeline_status = PipelineStageStatus(
        job_name=job_name,
        build_number=build_number,
        pipeline_status=build_info.get("result", "IN_PROGRESS") or "IN_PROGRESS",
        stages=stages,
        total_duration=build_info.get("duration"),
        estimated_duration=build_info.get("estimatedDuration"),
    )

    return {"result": pipeline_status.model_dump()}


# ============ Artifact 操作 ============


@cached_request(
    cache_type="permanent", key_func=lambda job_name, build_number: f"artifacts_{job_name}_{build_number}"
)
def list_build_artifacts(job_name: str, build_number: int) -> Dict[str, Any]:
    """列出 Build Artifacts"""
    context = get_request_context()

    build_resp = jenkins_request_nested("GET", job_name, f"{build_number}/api/json", context)
    build_data = build_resp.json()

    jenkins_artifacts = build_data.get("artifacts", [])

    if not jenkins_artifacts:
        return {
            "result": ArtifactListResponse(
                job_name=job_name,
                build_number=build_number,
                artifacts=[],
                total_artifacts=0,
                total_size=0,
            ).model_dump()
        }

    artifacts = []
    total_size = 0

    for artifact_data in jenkins_artifacts:
        filename = artifact_data.get("fileName", "unknown")
        display_path = artifact_data.get("displayPath", filename)
        relative_path = artifact_data.get("relativePath", filename)

        download_url = f"{JenkinsConfig.URL}/job/{quote(job_name, safe='')}/{build_number}/artifact/{quote(relative_path, safe='')}"

        file_size = artifact_data.get("size")
        if file_size:
            total_size += file_size

        artifact = BuildArtifact(
            filename=filename,
            display_path=display_path,
            relative_path=relative_path,
            size=file_size,
            timestamp=build_data.get("timestamp"),
            download_url=download_url,
        )

        artifacts.append(artifact)

    return {
        "result": ArtifactListResponse(
            job_name=job_name,
            build_number=build_number,
            artifacts=artifacts,
            total_artifacts=len(artifacts),
            total_size=total_size if total_size > 0 else None,
        ).model_dump()
    }


def download_build_artifact(
    job_name: str, build_number: int, artifact_path: str, max_size_mb: int = 50
) -> Dict[str, Any]:
    """下载 Build Artifact"""
    context = get_request_context()

    max_size_bytes = max_size_mb * 1024 * 1024

    artifacts_resp = list_build_artifacts(job_name, build_number)
    if "error" in artifacts_resp:
        return artifacts_resp

    artifacts_data = artifacts_resp["result"]["artifacts"]
    target_artifact = None

    for artifact in artifacts_data:
        if artifact["relative_path"] == artifact_path or artifact["filename"] == artifact_path:
            target_artifact = artifact
            break

    if not target_artifact:
        return {
            "error": f"Artifact '{artifact_path}' not found in build '{job_name}' #{build_number}",
            "suggestion": f"Use list_build_artifacts('{job_name}', {build_number})",
        }

    if target_artifact.get("size") and target_artifact["size"] > max_size_bytes:
        return {
            "error": f"Artifact too large: {target_artifact['size']} bytes",
            "suggestion": f"Use a larger max_size_mb parameter",
            "download_url": target_artifact["download_url"],
        }

    artifact_resp = jenkins_request_nested(
        "GET", job_name, f"{build_number}/artifact/{target_artifact['relative_path']}", context
    )

    content_type = artifact_resp.headers.get("content-type", "")
    is_text = (
        content_type.startswith("text/")
        or "json" in content_type
        or "xml" in content_type
        or "yaml" in content_type
        or artifact_path.endswith((".txt", ".log", ".json", ".xml", ".yaml", ".yml", ".md", ".csv"))
    )

    if is_text:
        try:
            content = artifact_resp.text
            return {
                "result": {
                    "artifact_info": target_artifact,
                    "content": content[: JenkinsConfig.MAX_CONTENT_SIZE],
                    "content_truncated": len(content) > JenkinsConfig.MAX_CONTENT_SIZE,
                    "content_length": len(content),
                    "content_type": content_type,
                }
            }
        except UnicodeDecodeError:
            is_text = False

    if not is_text:
        return {
            "result": {
                "artifact_info": target_artifact,
                "message": "Binary artifact cannot be displayed as text",
                "download_url": target_artifact["download_url"],
                "content_type": content_type,
            }
        }

    # Fallback return (should not reach here in normal flow)
    return {
        "error": "Failed to process artifact",
        "suggestion": "Check the artifact path and Jenkins server connectivity",
    }


def search_build_artifacts(
    job_name: str, pattern: str, max_builds: int = 10, use_regex: bool = False
) -> Dict[str, Any]:
    """搜索 Build Artifacts"""
    context = get_request_context()

    job_info_resp = get_job_info(job_name, auto_search=False)
    if "error" in job_info_resp:
        return job_info_resp

    job_data = job_info_resp["result"]
    builds = job_data.get("builds", [])[:max_builds]

    if not builds:
        return {
            "result": {
                "job_name": job_name,
                "pattern": pattern,
                "matching_artifacts": [],
                "builds_searched": 0,
                "total_matches": 0,
            }
        }

    matching_artifacts = []
    builds_searched = 0

    for build in builds:
        build_number = build.get("number")
        if not build_number:
            continue

        builds_searched += 1

        try:
            artifacts_resp = list_build_artifacts(job_name, build_number)
            if "error" in artifacts_resp:
                continue

            build_artifacts = artifacts_resp["result"]["artifacts"]

            for artifact in build_artifacts:
                artifact_matches = False

                if use_regex:
                    try:
                        regex_pattern = re.compile(pattern, re.IGNORECASE)
                        artifact_matches = (
                            regex_pattern.search(artifact["filename"]) is not None
                            or regex_pattern.search(artifact["relative_path"]) is not None
                        )
                    except re.error:
                        artifact_matches = (
                            fnmatch.fnmatch(artifact["filename"].lower(), pattern.lower())
                            or fnmatch.fnmatch(artifact["relative_path"].lower(), pattern.lower())
                        )
                else:
                    artifact_matches = (
                        fnmatch.fnmatch(artifact["filename"].lower(), pattern.lower())
                        or fnmatch.fnmatch(artifact["relative_path"].lower(), pattern.lower())
                    )

                if artifact_matches:
                    enhanced_artifact = artifact.copy()
                    enhanced_artifact["build_number"] = build_number
                    enhanced_artifact["build_result"] = build.get("result", "UNKNOWN")
                    enhanced_artifact["build_timestamp"] = build.get("timestamp")
                    matching_artifacts.append(enhanced_artifact)

        except Exception:
            continue

    return {
        "result": {
            "job_name": job_name,
            "pattern": pattern,
            "use_regex": use_regex,
            "matching_artifacts": matching_artifacts,
            "builds_searched": builds_searched,
            "total_matches": len(matching_artifacts),
        }
    }


# ============ Queue 操作 ============


@cached_request(cache_type="short")
def get_queue_info() -> List[Dict[str, Any]]:
    """获取队列信息"""
    context = get_request_context()
    resp = jenkins_request("GET", "queue/api/json", context, is_job_specific=False)
    queue_data = resp.json().get("items", [])
    return queue_data


# ============ Server 操作 ============


@cached_request(cache_type="static")
def server_info() -> Dict[str, Any]:
    """获取服务器信息"""
    context = get_request_context()
    resp = jenkins_request("GET", "api/json", context, is_job_specific=False)
    data = resp.json()
    return {"version": data.get("jenkinsVersion"), "url": JenkinsConfig.URL}


@with_retry(max_retries=2, base_delay=0.5)
def _health_check_request():
    """健康检查请求"""
    auth = get_jenkins_auth()
    response = requests.get(
        f"{JenkinsConfig.URL}/api/json", auth=auth, timeout=JenkinsConfig.HEALTH_CHECK_TIMEOUT
    )
    response.raise_for_status()
    return response


def get_health() -> HealthCheckResponse:
    """健康检查"""
    try:
        response = _health_check_request()
        if "x-jenkins" not in response.headers:
            return HealthCheckResponse(status="error", details="Not a Jenkins endpoint")
        return HealthCheckResponse(status="ok")
    except Exception as e:
        return HealthCheckResponse(status="error", details=str(e))


# ============ Cache 操作 ============


def get_cache_statistics() -> Dict[str, Any]:
    """获取缓存统计"""
    stats = cache_manager.get_cache_stats()

    total_requests = stats["stats"]["hits"] + stats["stats"]["misses"]
    hit_rate = (stats["stats"]["hits"] / total_requests * 100) if total_requests > 0 else 0

    return {
        "performance": {
            "hit_rate_percentage": round(hit_rate, 2),
            "total_hits": stats["stats"]["hits"],
            "total_misses": stats["stats"]["misses"],
            "total_requests": total_requests,
            "cache_invalidations": stats["stats"]["invalidations"],
        },
        "cache_details": stats["cache_info"],
    }


def clear_cache(cache_type: Optional[str] = None, job_name: Optional[str] = None) -> Dict[str, Any]:
    """清除缓存"""
    if job_name:
        cache_manager.invalidate_job_caches(job_name)
        return {
            "status": "success",
            "message": f"Cleared caches for job: {job_name}",
            "action": "job_specific_clear",
        }
    elif cache_type == "all" or cache_type is None:
        cache_manager.clear_all_caches()
        return {"status": "success", "message": "All caches cleared", "action": "full_clear"}
    else:
        cache = cache_manager.get_cache_for_type(cache_type)
        if cache is not None:
            cache.clear()
            cache_manager.stats["invalidations"] += 1
            return {
                "status": "success",
                "message": f"Cleared {cache_type} cache",
                "action": "selective_clear",
            }
        else:
            return {
                "status": "error",
                "message": f"Invalid cache type: {cache_type}",
                "valid_types": ["all", "static", "semi_static", "dynamic", "permanent", "short"],
            }


def warm_cache(operations: Optional[List[str]] = None) -> Dict[str, Any]:
    """预热缓存"""
    if operations is None:
        operations = ["server_info", "job_list", "queue_info"]

    results = []

    for operation in operations:
        try:
            if operation == "server_info":
                server_info()
                results.append({"operation": "server_info", "status": "success"})
            elif operation == "job_list":
                list_jobs()
                results.append({"operation": "job_list", "status": "success"})
            elif operation == "queue_info":
                get_queue_info()
                results.append({"operation": "queue_info", "status": "success"})
            else:
                results.append({"operation": operation, "status": "skipped", "reason": "unknown"})
        except Exception as e:
            results.append({"operation": operation, "status": "failed", "error": str(e)})

    return {
        "status": "completed",
        "message": "Cache warming completed",
        "results": results,
        "warmed_operations": len([r for r in results if r["status"] == "success"]),
    }


# ============ Batch 操作 ============


# 使用 runtime 模块进行持久化，不再使用内存字典


def batch_trigger_jobs(
    operations: List[Dict[str, Any]],
    max_concurrent: int = 5,
    fail_fast: bool = False,
    wait_for_completion: bool = False,
) -> Dict[str, Any]:
    """批量触发 Jobs"""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    context = get_request_context()
    operation_id = str(uuid.uuid4())[:8]
    start_time = time.time()

    batch_ops = []
    for i, op in enumerate(operations):
        try:
            batch_op = BatchJobOperation(**op)
            batch_ops.append(batch_op)
        except Exception as e:
            return create_error_response(e, context, "batch job validation")

    batch_ops.sort(key=lambda x: x.priority)

    results = []
    successful = failed = skipped = 0

    def trigger_single_job(batch_op: BatchJobOperation) -> BatchJobResult:
        job_start_time = time.time()
        try:
            trigger_context = get_request_context()
            response = trigger_job(batch_op.job_name, batch_op.params)

            execution_time = time.time() - job_start_time

            return BatchJobResult(
                job_name=batch_op.job_name,
                success=True,
                queue_url=response.get("queue_url"),
                build_number=response.get("build_number"),
                execution_time=execution_time,
                timestamp=int(time.time() * 1000),
            )
        except Exception as e:
            execution_time = time.time() - job_start_time
            return BatchJobResult(
                job_name=batch_op.job_name,
                success=False,
                error=str(e),
                execution_time=execution_time,
                timestamp=int(time.time() * 1000),
            )

    with ThreadPoolExecutor(max_workers=min(max_concurrent, len(batch_ops))) as executor:
        future_to_op = {executor.submit(trigger_single_job, op): op for op in batch_ops}

        for future in as_completed(future_to_op):
            batch_op = future_to_op[future]
            try:
                result = future.result()
                results.append(result)

                if result.success:
                    successful += 1
                else:
                    failed += 1
                    if fail_fast:
                        for remaining_future in future_to_op:
                            if not remaining_future.done():
                                remaining_future.cancel()
                                skipped += 1
                        break
            except Exception:
                failed += 1
                results.append(
                    BatchJobResult(
                        job_name=batch_op.job_name,
                        success=False,
                        error="Execution error",
                        timestamp=int(time.time() * 1000),
                    )
                )

    total_execution_time = time.time() - start_time
    completed_at = int(time.time() * 1000)

    batch_response = BatchOperationResponse(
        operation_id=operation_id,
        total_jobs=len(batch_ops),
        successful=successful,
        failed=failed,
        skipped=skipped,
        results=results,
        total_execution_time=total_execution_time,
        started_at=int(start_time * 1000),
        completed_at=completed_at,
    )

    # 保存到 .runtime/batch/ 目录
    from jenkins_cli import runtime as runtime_module

    runtime_module.save_batch_operation(
        operation_id,
        {
            "response": batch_response.model_dump(),
            "status": "completed",
            "created_at": completed_at,
        },
    )

    return {"result": batch_response.model_dump()}


def batch_monitor_jobs(operation_id: str) -> Dict[str, Any]:
    """监控批量操作"""
    from jenkins_cli import runtime as runtime_module

    context = get_request_context()

    # 从 .runtime/batch/ 目录加载
    operation_data = runtime_module.load_batch_operation(operation_id)
    if operation_data is None:
        return create_error_response(
            JenkinsNotFoundError(f"Batch operation '{operation_id}' not found"),
            context,
            "batch monitoring",
        )

    batch_response = operation_data["response"]
    jobs_status = []

    for result in batch_response.get("results", []):
        job_name = result["job_name"]

        if result["success"] and result.get("build_number"):
            try:
                build_status = get_build_status(job_name, result["build_number"])
                if "error" not in build_status:
                    status_info = {
                        "job_name": job_name,
                        "build_number": result["build_number"],
                        "status": build_status.status,
                        "duration": build_status.duration,
                        "url": build_status.url,
                    }
                else:
                    status_info = {"job_name": job_name, "status": "UNKNOWN", "error": "Could not fetch"}
            except Exception:
                status_info = {"job_name": job_name, "status": "UNKNOWN", "error": "Status check failed"}
        else:
            status_info = {
                "job_name": job_name,
                "status": "FAILED" if not result["success"] else "NOT_STARTED",
                "error": result.get("error"),
            }

        jobs_status.append(status_info)

    total_jobs = len(jobs_status)
    completed_jobs = sum(
        1
        for job in jobs_status
        if job.get("status") in ["SUCCESS", "FAILURE", "UNSTABLE", "ABORTED", "FAILED"]
    )

    if completed_jobs == total_jobs:
        overall_status = "completed"
        progress_percentage = 100.0
    else:
        overall_status = "running"
        progress_percentage = (completed_jobs / total_jobs) * 100

    return {
        "result": BatchMonitoringResponse(
            operation_id=operation_id,
            jobs_status=jobs_status,
            overall_status=overall_status,
            progress_percentage=progress_percentage,
        ).model_dump()
    }


def batch_cancel_jobs(operation_id: str, cancel_running_builds: bool = False) -> Dict[str, Any]:
    """取消批量操作"""
    from jenkins_cli import runtime as runtime_module

    context = get_request_context()

    # 从 .runtime/batch/ 目录加载
    operation_data = runtime_module.load_batch_operation(operation_id)
    if operation_data is None:
        return create_error_response(
            JenkinsNotFoundError(f"Batch operation '{operation_id}' not found"),
            context,
            "batch cancellation",
        )

    # 更新状态为 cancelled
    operation_data["status"] = "cancelled"
    runtime_module.save_batch_operation(operation_id, operation_data)

    cancelled_jobs = []

    if cancel_running_builds:
        batch_response = operation_data["response"]

        for result in batch_response.get("results", []):
            if result["success"] and result.get("build_number"):
                job_name = result["job_name"]
                build_number = result["build_number"]

                try:
                    build_status = get_build_status(job_name, build_number)
                    if build_status.status == "BUILDING":
                        cancelled_jobs.append(
                            {
                                "job_name": job_name,
                                "build_number": build_number,
                                "status": "cancellation_requested",
                            }
                        )
                except Exception:
                    pass

    return {
        "result": {
            "operation_id": operation_id,
            "status": "cancelled",
            "cancelled_builds": cancelled_jobs,
            "message": f"Batch operation {operation_id} has been cancelled",
        }
    }
