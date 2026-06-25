"""
Jenkins 配置模块
"""

import os
import re
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()


class ConfigError(Exception):
    """配置错误"""
    pass


class JenkinsConfig:
    """Jenkins 配置类"""

    URL = os.getenv("JENKINS_URL", "http://localhost:8080")
    USER = os.getenv("JENKINS_USER")
    API_TOKEN = os.getenv("JENKINS_API_TOKEN")

    MAX_RETRIES = int(os.getenv("JENKINS_MAX_RETRIES", "3"))
    BASE_DELAY = float(os.getenv("JENKINS_RETRY_BASE_DELAY", "1.0"))
    MAX_DELAY = float(os.getenv("JENKINS_RETRY_MAX_DELAY", "60.0"))
    BACKOFF_MULTIPLIER = float(os.getenv("JENKINS_RETRY_BACKOFF_MULTIPLIER", "2.0"))

    DEFAULT_TIMEOUT = int(os.getenv("JENKINS_DEFAULT_TIMEOUT", "10"))
    HEALTH_CHECK_TIMEOUT = int(os.getenv("JENKINS_HEALTH_TIMEOUT", "5"))

    CRUMB_CACHE_MINUTES = int(os.getenv("JENKINS_CRUMB_CACHE_MINUTES", "30"))

    CACHE_STATIC_TTL = int(os.getenv("JENKINS_CACHE_STATIC_TTL", "3600"))
    CACHE_SEMI_STATIC_TTL = int(os.getenv("JENKINS_CACHE_SEMI_STATIC_TTL", "300"))
    CACHE_DYNAMIC_TTL = int(os.getenv("JENKINS_CACHE_DYNAMIC_TTL", "30"))
    CACHE_SHORT_TTL = int(os.getenv("JENKINS_CACHE_SHORT_TTL", "10"))

    CACHE_STATIC_SIZE = int(os.getenv("JENKINS_CACHE_STATIC_SIZE", "1000"))
    CACHE_SEMI_STATIC_SIZE = int(os.getenv("JENKINS_CACHE_SEMI_STATIC_SIZE", "500"))
    CACHE_DYNAMIC_SIZE = int(os.getenv("JENKINS_CACHE_DYNAMIC_SIZE", "200"))
    CACHE_PERMANENT_SIZE = int(os.getenv("JENKINS_CACHE_PERMANENT_SIZE", "2000"))
    CACHE_SHORT_SIZE = int(os.getenv("JENKINS_CACHE_SHORT_SIZE", "100"))

    MAX_LOG_SIZE = int(os.getenv("JENKINS_MAX_LOG_SIZE", "1000"))
    MAX_CONTENT_SIZE = int(os.getenv("JENKINS_MAX_CONTENT_SIZE", "10000"))
    DEFAULT_MAX_ARTIFACT_SIZE_MB = int(os.getenv("JENKINS_MAX_ARTIFACT_SIZE_MB", "50"))

    DEFAULT_MAX_DEPTH = int(os.getenv("JENKINS_DEFAULT_MAX_DEPTH", "10"))
    DEFAULT_MAX_BUILDS = int(os.getenv("JENKINS_DEFAULT_MAX_BUILDS", "10"))

    # 日志配置
    LOG_LEVEL = os.getenv("JENKINS_LOG_LEVEL", "INFO")
    LOG_MAX_BYTES = int(os.getenv("JENKINS_LOG_MAX_BYTES", str(10 * 1024 * 1024)))
    LOG_BACKUP_COUNT = int(os.getenv("JENKINS_LOG_BACKUP_COUNT", "5"))

    @classmethod
    def validate(cls) -> None:
        """验证必需配置（带详细错误提示）"""
        errors = []

        # 1. 检查必需变量
        if not cls.URL:
            errors.append("JENKINS_URL is empty")
        else:
            # 2. 验证 URL 格式
            url_errors = cls._validate_url(cls.URL)
            errors.extend(url_errors)

        if not cls.USER:
            errors.append("JENKINS_USER is empty")
        else:
            # 3. 验证用户名
            user_errors = cls._validate_user(cls.USER)
            errors.extend(user_errors)

        if not cls.API_TOKEN:
            errors.append("JENKINS_API_TOKEN is empty")
        else:
            # 4. 验证 API Token 格式
            token_errors = cls._validate_token(cls.API_TOKEN)
            errors.extend(token_errors)

        if errors:
            raise ConfigError("\n".join(f"  - {e}" for e in errors))

    @staticmethod
    def _validate_url(url: str) -> list:
        """验证 URL 格式"""
        errors = []
        try:
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https"):
                errors.append(
                    f"JENKINS_URL has invalid scheme '{parsed.scheme}', expected http/https"
                )
            if not parsed.netloc:
                errors.append("JENKINS_URL has no host")
            if parsed.scheme == "https" and parsed.port and parsed.port not in (
                443,
                8443,
            ):
                # 不是错误，只是警告
                pass
        except Exception as e:
            errors.append(f"JENKINS_URL cannot be parsed: {e}")
        return errors

    @staticmethod
    def _validate_user(user: str) -> list:
        """验证用户名"""
        errors = []
        if not user.strip():
            errors.append("JENKINS_USER is empty or whitespace")
        if len(user) > 100:
            errors.append("JENKINS_USER is too long (max 100 chars)")
        # Jenkins 用户名通常不允许特殊字符
        if re.search(r"[<>:\"'/?\\|*\s]", user):
            errors.append(
                f"JENKINS_USER contains illegal characters: {user[:20]!r}"
            )
        return errors

    @staticmethod
    def _validate_token(token: str) -> list:
        """验证 API Token 格式"""
        errors = []
        if not token.strip():
            errors.append("JENKINS_API_TOKEN is empty or whitespace")
        if len(token) < 8:
            errors.append("JENKINS_API_TOKEN is too short (min 8 chars)")
        if len(token) > 200:
            errors.append("JENKINS_API_TOKEN is too long (max 200 chars)")
        # API token 通常不应该包含空格
        if " " in token:
            errors.append("JENKINS_API_TOKEN contains whitespace")
        return errors
