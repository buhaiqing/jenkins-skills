"""
运行时状态管理模块

统一管理所有需要持久化的运行时数据：
- .runtime/batch/     # 批量操作状态
- .runtime/cache/     # 缓存持久化（可选）

所有运行时生成的内容都放在 .runtime 目录下，
与源代码分离，便于清理和管理。
"""

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

# .runtime 根目录
RUNTIME_DIR = Path.home() / ".jenkins_cli" / ".runtime"
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

# 子目录
BATCH_DIR = RUNTIME_DIR / "batch"
BATCH_DIR.mkdir(parents=True, exist_ok=True)

# 全局锁
_lock = threading.Lock()


def _get_batch_file(operation_id: str) -> Path:
    """获取批量操作状态文件路径"""
    return BATCH_DIR / f"{operation_id}.json"


def save_batch_operation(operation_id: str, data: Dict[str, Any]) -> None:
    """
    保存批量操作状态到 .runtime/batch/

    Args:
        operation_id: 操作 ID
        data: 操作数据
    """
    with _lock:
        file_path = _get_batch_file(operation_id)
        data["_meta"] = {
            "operation_id": operation_id,
            "saved_at": datetime.utcnow().isoformat() + "Z",
            "file": str(file_path),
        }
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def load_batch_operation(operation_id: str) -> Optional[Dict[str, Any]]:
    """
    从 .runtime/batch/ 加载批量操作状态

    Args:
        operation_id: 操作 ID

    Returns:
        操作数据，如果不存在则返回 None
    """
    file_path = _get_batch_file(operation_id)
    if not file_path.exists():
        return None

    with _lock:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None


def delete_batch_operation(operation_id: str) -> bool:
    """
    删除批量操作状态文件

    Args:
        operation_id: 操作 ID

    Returns:
        是否成功删除
    """
    file_path = _get_batch_file(operation_id)
    if not file_path.exists():
        return False

    with _lock:
        try:
            file_path.unlink()
            return True
        except OSError:
            return False


def list_batch_operations() -> list:
    """
    列出所有批量操作状态

    Returns:
        批量操作 ID 列表
    """
    if not BATCH_DIR.exists():
        return []

    with _lock:
        return [f.stem for f in BATCH_DIR.iterdir() if f.suffix == ".json"]


def cleanup_old_operations(max_age_hours: int = 24) -> int:
    """
    清理过期的批量操作状态文件

    Args:
        max_age_hours: 最长保留时间（小时）

    Returns:
        清理的文件数量
    """
    if not BATCH_DIR.exists():
        return 0

    cleaned = 0
    cutoff = datetime.utcnow().timestamp() - (max_age_hours * 3600)

    with _lock:
        for file_path in BATCH_DIR.iterdir():
            if file_path.suffix != ".json":
                continue
            try:
                mtime = file_path.stat().st_mtime
                if mtime < cutoff:
                    file_path.unlink()
                    cleaned += 1
            except OSError:
                continue

    return cleaned


def get_runtime_info() -> Dict[str, Any]:
    """
    获取运行时目录信息

    Returns:
        包含各子目录状态的字典
    """
    batch_operations = list_batch_operations()

    return {
        "runtime_dir": str(RUNTIME_DIR),
        "exists": RUNTIME_DIR.exists(),
        "batch": {
            "dir": str(BATCH_DIR),
            "operation_count": len(batch_operations),
            "operations": batch_operations,
        },
    }
