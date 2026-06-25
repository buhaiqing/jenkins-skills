"""
Jenkins 缓存管理模块
"""

import threading
from functools import wraps
from typing import Any, Dict, Optional

from cachetools import LRUCache, TTLCache

from jenkins_cli.config import JenkinsConfig


class JenkinsCacheManager:
    """
    多层缓存系统

    - Static Cache (1小时): 服务器信息、Job 配置
    - Semi-Static Cache (5分钟): Job 列表、队列信息
    - Dynamic Cache (30秒): 运行中 Build 状态
    - Permanent Cache (LRU): 已完成 Build 结果
    - Short-lived Cache (10秒): 控制台日志、Pipeline 阶段
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.static_cache = TTLCache(
            maxsize=JenkinsConfig.CACHE_STATIC_SIZE,
            ttl=JenkinsConfig.CACHE_STATIC_TTL,
        )
        self.semi_static_cache = TTLCache(
            maxsize=JenkinsConfig.CACHE_SEMI_STATIC_SIZE,
            ttl=JenkinsConfig.CACHE_SEMI_STATIC_TTL,
        )
        self.dynamic_cache = TTLCache(
            maxsize=JenkinsConfig.CACHE_DYNAMIC_SIZE,
            ttl=JenkinsConfig.CACHE_DYNAMIC_TTL,
        )
        self.permanent_cache = LRUCache(maxsize=JenkinsConfig.CACHE_PERMANENT_SIZE)
        self.short_cache = TTLCache(
            maxsize=JenkinsConfig.CACHE_SHORT_SIZE,
            ttl=JenkinsConfig.CACHE_SHORT_TTL,
        )

        self.stats = {"hits": 0, "misses": 0, "invalidations": 0}
        self._initialized = True

    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        return {
            "stats": self.stats.copy(),
            "cache_info": {
                "static": {
                    "size": len(self.static_cache),
                    "maxsize": self.static_cache.maxsize,
                    "ttl": JenkinsConfig.CACHE_STATIC_TTL,
                },
                "semi_static": {
                    "size": len(self.semi_static_cache),
                    "maxsize": self.semi_static_cache.maxsize,
                    "ttl": JenkinsConfig.CACHE_SEMI_STATIC_TTL,
                },
                "dynamic": {
                    "size": len(self.dynamic_cache),
                    "maxsize": self.dynamic_cache.maxsize,
                    "ttl": JenkinsConfig.CACHE_DYNAMIC_TTL,
                },
                "permanent": {
                    "size": len(self.permanent_cache),
                    "maxsize": self.permanent_cache.maxsize,
                    "ttl": "Never",
                },
                "short": {
                    "size": len(self.short_cache),
                    "maxsize": self.short_cache.maxsize,
                    "ttl": JenkinsConfig.CACHE_SHORT_TTL,
                },
            },
        }

    def clear_all_caches(self):
        """清除所有缓存"""
        with self._lock:
            self.static_cache.clear()
            self.semi_static_cache.clear()
            self.dynamic_cache.clear()
            self.permanent_cache.clear()
            self.short_cache.clear()
            self.stats["invalidations"] += 1

    def invalidate_job_caches(self, job_name: str):
        """清除特定 Job 的缓存"""
        with self._lock:
            keys_to_remove = []

            for cache in [
                self.static_cache,
                self.semi_static_cache,
                self.dynamic_cache,
                self.short_cache,
            ]:
                for key in list(cache.keys()):
                    if isinstance(key, tuple) and len(key) > 0 and str(key[0]) == job_name:
                        keys_to_remove.append((cache, key))

            for cache, key in keys_to_remove:
                try:
                    del cache[key]
                except KeyError:
                    pass

            self.stats["invalidations"] += 1

    def get_cache_for_type(self, cache_type: str):
        """根据类型获取缓存"""
        cache_map = {
            "static": self.static_cache,
            "semi_static": self.semi_static_cache,
            "dynamic": self.dynamic_cache,
            "permanent": self.permanent_cache,
            "short": self.short_cache,
        }
        return cache_map.get(cache_type)


# 全局缓存管理器实例
cache_manager = JenkinsCacheManager()


def cached_request(cache_type: str = "dynamic", key_func=None):
    """
    缓存 API 请求的装饰器
    """

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if key_func:
                key = key_func(*args, **kwargs)
            else:
                args_str = "_".join(str(arg) for arg in args)
                kwargs_str = "_".join(f"{k}={v}" for k, v in sorted(kwargs.items()))
                key = f"{func.__name__}_{args_str}_{kwargs_str}"

            cache = cache_manager.get_cache_for_type(cache_type)
            if cache is None:
                return func(*args, **kwargs)

            try:
                result = cache[key]
                cache_manager.stats["hits"] += 1
                return result
            except KeyError:
                result = func(*args, **kwargs)
                cache[key] = result
                cache_manager.stats["misses"] += 1
                return result

        return wrapper

    return decorator


def smart_build_cache(func):
    """
    智能缓存装饰器用于 Build 状态
    根据 Build 是否完成选择不同的缓存策略
    - 运行中的 Build 使用 dynamic cache
    - 已完成的 Build 使用 permanent cache
    """

    @wraps(func)
    def wrapper(job_name: str, build_number: int):
        from jenkins_cli.models import BuildStatusResponse

        key = f"build_status_{job_name}_{build_number}"

        # 先检查 permanent cache（已完成的 builds）
        try:
            result = cache_manager.permanent_cache[key]  # type: ignore[assignment]
            if result.status not in ["BUILDING", "PENDING", "UNKNOWN"]:  # type: ignore[attr-defined]
                cache_manager.stats["hits"] += 1
                return result
        except KeyError:
            pass

        # 检查 dynamic cache（运行中的 builds）
        try:
            result = cache_manager.dynamic_cache[key]  # type: ignore[assignment]
            cache_manager.stats["hits"] += 1

            # 如果 build 已完成，移至 permanent cache
            if result.status not in ["BUILDING", "PENDING", "UNKNOWN"]:  # type: ignore[attr-defined]
                cache_manager.permanent_cache[key] = result
                try:
                    del cache_manager.dynamic_cache[key]
                except KeyError:
                    pass

            return result
        except KeyError:
            pass

        # Cache miss，执行函数
        result: BuildStatusResponse = func(job_name, build_number)
        cache_manager.stats["misses"] += 1

        # 根据 Build 状态选择缓存
        if result.status in ["BUILDING", "PENDING", "UNKNOWN"]:
            cache_manager.dynamic_cache[key] = result
        else:
            cache_manager.permanent_cache[key] = result

        return result

    return wrapper


def smart_pipeline_cache(func):
    """
    智能缓存装饰器用于 Pipeline 状态
    根据 Pipeline 是否完成选择不同的缓存策略
    """

    @wraps(func)
    def wrapper(job_name: str, build_number: int):
        key = f"pipeline_status_{job_name}_{build_number}"

        # 先检查 permanent cache（已完成的 pipelines）
        try:
            result = cache_manager.permanent_cache[key]  # type: ignore[assignment]
            if result.get("status") in ["SUCCESS", "FAILED", "ABORTED", "UNSTABLE"]:  # type: ignore[union-attr]
                cache_manager.stats["hits"] += 1
                return result
        except KeyError:
            pass

        # 检查 dynamic cache（运行中的 pipelines）
        try:
            result = cache_manager.dynamic_cache[key]  # type: ignore[assignment]
            cache_manager.stats["hits"] += 1

            # 如果 pipeline 已完成，移至 permanent cache
            if result.get("status") in ["SUCCESS", "FAILED", "ABORTED", "UNSTABLE"]:  # type: ignore[union-attr]
                cache_manager.permanent_cache[key] = result
                try:
                    del cache_manager.dynamic_cache[key]
                except KeyError:
                    pass

            return result
        except KeyError:
            pass

        # Cache miss，执行函数
        result: Dict[str, Any] = func(job_name, build_number)
        cache_manager.stats["misses"] += 1

        # 根据 Pipeline 状态选择缓存
        if result.get("status") in ["SUCCESS", "FAILED", "ABORTED", "UNSTABLE"]:
            cache_manager.permanent_cache[key] = result
        else:
            cache_manager.dynamic_cache[key] = result

        return result

    return wrapper
