"""
JSON 输出格式化器
"""

import json
from datetime import datetime
from typing import Any, Dict, Optional


def format_output(
    command: str,
    data: Any,
    status: str = "success",
    error: Optional[Dict[str, Any]] = None,
    duration_ms: Optional[int] = None,
) -> str:
    """格式化 JSON 输出"""
    from jenkins_cli.config import JenkinsConfig

    result = {
        "_meta": {
            "command": command,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "jenkins_url": JenkinsConfig.URL,
        },
        "status": status,
    }

    if duration_ms is not None:
        result["_meta"]["duration_ms"] = duration_ms

    if status == "success":
        result["data"] = data
    elif status == "error":
        result["error"] = error

    return json.dumps(result, ensure_ascii=False, indent=2)


def format_error(command: str, error: Exception) -> str:
    """格式化错误输出"""
    from jenkins_cli.errors import create_error_response

    error_data = create_error_response(error, None, command)

    return format_output(
        command=command,
        data=None,
        status="error",
        error=error_data,
    )
