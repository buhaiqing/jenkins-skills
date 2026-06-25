"""
Jenkins 错误处理模块
"""

from typing import Any, Dict, Optional


class JenkinsError(Exception):
    """Jenkins 操作基础异常"""

    def __init__(
        self, message: str, suggestion: Optional[str] = None, details: Any = None
    ):
        super().__init__(message)
        self.message = message
        self.suggestion = suggestion
        self.details = details


class JenkinsConnectionError(JenkinsError):
    """Jenkins 服务器连接失败"""
    pass


class JenkinsNotFoundError(JenkinsError):
    """Jenkins 资源未找到"""
    pass


class JenkinsAuthenticationError(JenkinsError):
    """Jenkins 认证失败"""
    pass


class JenkinsValidationError(JenkinsError):
    """请求验证失败"""
    pass


def create_error_response(
    error: Exception,
    context: Optional[Dict[str, Any]] = None,
    operation: str = "operation",
) -> Dict[str, Any]:
    """
    创建标准化的错误响应格式
    """
    import requests

    request_id = context.get("request_id", "N/A") if context else "N/A"

    if isinstance(error, JenkinsError):
        response = {"error": error.message, "operation": operation}
        if error.suggestion:
            response["suggestion"] = error.suggestion
        if error.details:
            response["details"] = error.details
    elif isinstance(error, requests.exceptions.HTTPError):
        status_code = error.response.status_code if error.response else "Unknown"

        if status_code == 404:
            response = {
                "error": f"Resource not found during {operation}",
                "suggestion": "Verify the resource name and ensure it exists in Jenkins",
                "http_status": status_code,
            }
        elif status_code == 401:
            response = {
                "error": f"Authentication failed during {operation}",
                "suggestion": "Check Jenkins credentials (JENKINS_USER and JENKINS_API_TOKEN)",
                "http_status": status_code,
            }
        elif status_code == 403:
            response = {
                "error": f"Permission denied during {operation}",
                "suggestion": "Ensure your Jenkins user has the required permissions",
                "http_status": status_code,
            }
        else:
            response = {
                "error": f"HTTP error during {operation} (HTTP {status_code})",
                "suggestion": "Check Jenkins server connectivity and request parameters",
                "http_status": status_code,
            }
    elif isinstance(error, requests.exceptions.ConnectionError):
        response = {
            "error": f"Connection failed during {operation}",
            "suggestion": "Check Jenkins server URL and network connectivity",
        }
    elif isinstance(error, requests.exceptions.Timeout):
        response = {
            "error": f"Request timeout during {operation}",
            "suggestion": "Jenkins server is slow to respond. Consider increasing timeout values.",
        }
    else:
        response = {
            "error": f"Unexpected error during {operation}: {str(error)}",
            "suggestion": "Check server logs for more details",
        }

    return response


def format_error_for_output(error: Exception, command: str) -> Dict[str, Any]:
    """格式化错误输出"""
    return {
        "_meta": {"command": command},
        "status": "error",
        "error": create_error_response(error, None, command),
    }
