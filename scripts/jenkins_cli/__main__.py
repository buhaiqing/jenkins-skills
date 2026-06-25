"""
Jenkins CLI 入口点
"""

import logging
import sys

# Preflight 检查（必须在导入其他模块前执行，确保环境就绪）
# runtime / log 命令不需要连接 Jenkins，跳过配置校验
from jenkins_cli.preflight import run_preflight

_NO_JENKINS_CMDS = {"runtime", "log"}
_needs_jenkins = sys.argv[1] not in _NO_JENKINS_CMDS if len(sys.argv) > 1 else True
run_preflight(requires_jenkins=_needs_jenkins)

from jenkins_cli import logger as logger_module  # noqa: E402
from jenkins_cli.cli import main  # noqa: E402

# 初始化根 logger
_root_logger = logger_module.get_logger("jenkins_cli", console=True)
_root_logger.setLevel(logging.INFO)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        _root_logger.warning("Interrupted by user")
        sys.exit(130)
    except Exception as e:
        _root_logger.exception(f"Unhandled exception: {e}")
        sys.exit(1)
