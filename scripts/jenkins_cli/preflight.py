"""
Preflight 检查模块

在 CLI 启动前执行环境检查，包括：
- Python 版本
- 依赖包
- Jenkins 配置（URL/USER/TOKEN 存在性 + 格式）
"""

import os
import sys
from typing import List, Tuple, Optional


class PreflightError(Exception):
    """Preflight 检查失败异常"""
    pass


def check_python_version(min_version: Tuple[int, int] = (3, 9)) -> List[str]:
    """
    检查 Python 版本

    Args:
        min_version: 最低要求版本 (major, minor)

    Returns:
        错误信息列表，为空表示通过
    """
    errors = []
    current = sys.version_info[:2]

    if current < min_version:
        errors.append(
            f"Python 版本过低: 当前 {current[0]}.{current[1]}，"
            f"需要 >= {min_version[0]}.{min_version[1]}"
        )

    return errors


def check_dependencies() -> List[Tuple[str, str, Optional[str]]]:
    """
    检查依赖包是否已安装

    Returns:
        缺失的依赖列表 [(包名, 版本要求, 导入名), ...]
    """
    required = [
        ("requests", ">=2.32.4", "requests"),
        ("pydantic", ">=2.0", "pydantic"),
        ("python-dotenv", None, "dotenv"),
        ("cachetools", ">=5.5.0", "cachetools"),
    ]

    missing = []

    for pkg_name, version_spec, import_name in required:
        try:
            __import__(import_name)
        except ImportError:
            version_str = version_spec if version_spec else ""
            missing.append((pkg_name, version_str, import_name))

    return missing


def check_jenkins_config(requires_jenkins: bool = True) -> List[str]:
    """
    检查 Jenkins 配置（存在性 + 格式）

    runtime / log 等不需要连接 Jenkins 的命令传 False 跳过。

    Returns:
        错误信息列表，为空表示通过
    """
    if not requires_jenkins:
        return []

    from jenkins_cli.config import JenkinsConfig

    try:
        JenkinsConfig.validate()
        return []
    except Exception as e:
        return [f"Configuration validation failed:\n{e}"]


def run_preflight(requires_jenkins: bool = True) -> None:
    """
    执行完整的 preflight 检查

    发现问题时打印友好提示并退出程序
    """
    errors = []

    # 1. 检查 Python 版本
    errors.extend(check_python_version())

    # 2. 检查依赖包
    missing_deps = check_dependencies()
    for pkg_name, version_spec, _ in missing_deps:
        dep_str = f"{pkg_name}{version_spec}" if version_spec else pkg_name
        errors.append(f"缺少依赖: {dep_str}")

    # 3. 检查 Jenkins 配置（硬性）
    errors.extend(check_jenkins_config(requires_jenkins))

    if not errors:
        return

    print("=" * 70, file=sys.stderr)
    print("❌ 环境检查失败，请在修复以下问题后重试：", file=sys.stderr)
    print("-" * 70, file=sys.stderr)
    for error in errors:
        print(f"   • {error}", file=sys.stderr)

    if missing_deps:
        print("-" * 70, file=sys.stderr)
        print("📦 请执行以下命令安装依赖：", file=sys.stderr)
        print("-" * 70, file=sys.stderr)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        scripts_dir = os.path.dirname(script_dir)
        print(f"   cd {scripts_dir}", file=sys.stderr)
        print("   pip install -r requirements.txt", file=sys.stderr)

    print("=" * 70, file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    run_preflight()
