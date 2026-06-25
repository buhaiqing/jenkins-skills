"""
Jenkins 重试装饰器模块
"""

import time
import random
from functools import wraps
from typing import Optional, Set, Tuple

import requests

from jenkins_cli.config import JenkinsConfig


RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
RETRYABLE_EXCEPTIONS = (
    requests.exceptions.ConnectionError,
    requests.exceptions.Timeout,
    requests.exceptions.ConnectTimeout,
    requests.exceptions.ReadTimeout,
)


def with_retry(
    max_retries: int = JenkinsConfig.MAX_RETRIES,
    base_delay: float = JenkinsConfig.BASE_DELAY,
    max_delay: float = JenkinsConfig.MAX_DELAY,
    backoff_multiplier: float = JenkinsConfig.BACKOFF_MULTIPLIER,
    retryable_status_codes: Optional[Set[int]] = None,
    retryable_exceptions: Optional[Tuple] = None,
):
    """
    添加指数退避重试逻辑的装饰器
    """

    if retryable_status_codes is None:
        retryable_status_codes = RETRYABLE_STATUS_CODES
    if retryable_exceptions is None:
        retryable_exceptions = RETRYABLE_EXCEPTIONS

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            context = (
                args[2]
                if len(args) >= 3 and isinstance(args[2], dict)
                else {"request_id": "N/A"}
            )
            request_id = context.get("request_id", "N/A")

            last_exception = None

            for attempt in range(max_retries + 1):
                try:
                    response = func(*args, **kwargs)
                    if attempt > 0:
                        pass
                    return response

                except requests.exceptions.HTTPError as e:
                    if (
                        hasattr(e, "response")
                        and e.response is not None
                        and e.response.status_code in retryable_status_codes
                    ):
                        last_exception = e
                        if attempt < max_retries:
                            delay = min(
                                base_delay * (backoff_multiplier ** attempt), max_delay
                            )
                            jitter = random.uniform(0.1, 0.9) * delay
                            total_delay = delay + jitter
                            time.sleep(total_delay)
                            continue

                    raise

                except retryable_exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        delay = min(
                            base_delay * (backoff_multiplier ** attempt), max_delay
                        )
                        jitter = random.uniform(0.1, 0.9) * delay
                        total_delay = delay + jitter
                        time.sleep(total_delay)
                        continue

                except Exception:
                    raise

            if last_exception:
                raise last_exception

        return wrapper

    return decorator
