"""
错误诊断模块

提供智能错误诊断能力：
- 错误码知识库（SQLAlchemy、Jenkins 常见错误）
- 日志关键信息提取
- 失败原因分析
- 修复建议
"""

import re
from typing import Any, Dict, List, Optional


# ============ 错误码知识库 ============

# SQLAlchemy 错误码
SQLALCHEMY_ERROR_CODES = {
    "gkpj": {
        "type": "IntegrityError",
        "description": "数据完整性错误 - 通常是唯一约束、外键约束或检查约束冲突",
        "common_causes": [
            "尝试插入/更新违反唯一约束的记录",
            "外键引用的记录不存在",
            "NOT NULL 字段收到了 NULL 值",
        ],
        "suggestions": [
            "检查是否有重复的 k8s_cluster_id",
            "检查 argo_app 表的关联记录是否完整",
            "查看完整堆栈跟踪：https://sqlalche.me/e/20/gkpj",
        ],
    },
    "fk": {
        "type": "ForeignKeyViolation",
        "description": "外键约束违反",
        "suggestions": ["检查外键关联的父表记录是否存在"],
    },
    "uq": {
        "type": "UniqueViolation",
        "description": "唯一约束冲突",
        "suggestions": [
            "先查询现有数据",
            "使用 ON CONFLICT DO NOTHING 或 ON CONFLICT DO UPDATE",
        ],
    },
    "ck": {
        "type": "CheckViolation",
        "description": "检查约束违反",
        "suggestions": ["检查字段值是否满足约束条件"],
    },
    "np": {
        "type": "NotNullViolation",
        "description": "NOT NULL 约束违反",
        "suggestions": ["确保 NOT NULL 字段都有值"],
    },
    "23": {
        "type": "Integrity Constraint Violation",
        "description": "PostgreSQL 23xxx 系列错误都是完整性约束违反",
        "suggestions": ["根据具体子错误码 (gkpj/fk/uq/ck/np) 排查"],
    },
}

# Jenkins 常见错误模式
JENKINS_ERROR_PATTERNS = {
    r"No valid crumb was included in the request": {
        "type": "CSRFProtectionError",
        "description": "Jenkins CSRF 保护拒绝请求",
        "suggestions": [
            "CLI 已自动重试一次（清空 crumb 缓存后重新获取）",
            "如仍然失败，检查 Jenkins 是否启用了 CSRF 保护",
            "确认用户有 Build 权限",
        ],
    },
    r"AccessDenied|Forbidden|401|403": {
        "type": "PermissionError",
        "description": "权限不足或认证失败",
        "suggestions": [
            "检查 JENKINS_USER 和 JENKINS_API_TOKEN 是否正确",
            "确认用户有触发该 Job 的权限",
            "如使用 token，确认 token 未过期",
        ],
    },
    r"Connection refused|ConnectionError|NameResolutionError": {
        "type": "NetworkError",
        "description": "网络连接错误",
        "suggestions": [
            "检查 JENKINS_URL 是否正确",
            "检查网络连接",
            "检查 Jenkins 服务是否在运行",
            "检查防火墙规则",
        ],
    },
    r"Job .* not found|404": {
        "type": "NotFoundError",
        "description": "Job 不存在",
        "suggestions": [
            "使用 'job list' 查看所有 Jobs",
            "使用 'job search' 搜索",
            "确认 Job 路径正确（嵌套用 /）",
        ],
    },
}

# Python 异常模式
PYTHON_EXCEPTION_PATTERNS = {
    r"KeyError: '(\w+)'": {
        "type": "KeyError",
        "description": "字典中缺少 key",
        "suggestion": "检查数据是否完整，或添加 default 值处理",
    },
    r"AttributeError: '(\w+)' object has no attribute '(\w+)'": {
        "type": "AttributeError",
        "description": "对象缺少属性",
        "suggestion": "检查对象类型或使用 hasattr() 防御",
    },
    r"Timeout.*exceeded|ReadTimeout": {
        "type": "TimeoutError",
        "description": "请求超时",
        "suggestions": [
            "检查 Jenkins 服务器负载",
            "考虑增加 JENKINS_DEFAULT_TIMEOUT",
            "考虑减少并发任务数",
        ],
    },
}


# ============ 诊断函数 ============


def diagnose_log(log: str, max_findings: int = 10) -> Dict[str, Any]:
    """
    分析构建日志，提取关键错误和失败原因

    Args:
        log: 构建日志内容
        max_findings: 最大提取数量

    Returns:
        诊断结果
    """
    findings = {
        "errors": [],
        "warnings": [],
        "sqlalchemy_codes": [],
        "exception_types": [],
        "likely_root_cause": None,
        "stages": [],
        "timing": {},
    }

    if not log:
        findings["likely_root_cause"] = "Empty log"
        return findings

    # 1. 提取 SQLAlchemy 错误
    sqlalchemy_matches = re.findall(r"sqlalche\.me/e/\d+/(\w+)", log)
    for code in sqlalchemy_matches:
        code = code.lower()
        for pattern_code, info in SQLALCHEMY_ERROR_CODES.items():
            if pattern_code in code:
                findings["sqlalchemy_codes"].append(
                    {"code": code, **info}
                )
                break

    # 2. 匹配 Jenkins 错误模式
    for pattern, info in JENKINS_ERROR_PATTERNS.items():
        if re.search(pattern, log, re.IGNORECASE):
            findings["errors"].append({"pattern": pattern, **info})

    # 3. 匹配 Python 异常
    for pattern, info in PYTHON_EXCEPTION_PATTERNS.items():
        matches = re.findall(pattern, log)
        if matches:
            for m in matches[:3]:  # 每个模式最多 3 个
                findings["exception_types"].append(
                    {"pattern": pattern, "match": m if isinstance(m, str) else str(m), **info}
                )

    # 4. 提取 ERROR 行（去重，最多 10 条）
    error_lines = re.findall(
        r"\[?\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}[^\]]*\]?\s*[^\n]*?(?:ERROR|Error|error|Exception)[^\n]*",
        log,
    )
    findings["errors"].extend(
        [{"message": line[:300]} for line in error_lines[-max_findings:]]
    )

    # 5. 提取 WARNING
    warning_lines = re.findall(
        r"\[?\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}[^\]]*\]?\s*[^\n]*?(?:WARNING|Warning|warning)[^\n]*",
        log,
    )
    findings["warnings"].extend(
        [{"message": line[:200]} for line in warning_lines[-max_findings:]]
    )

    # 6. 提取 Pipeline 阶段
    stage_matches = re.findall(r"\[Pipeline\] \{ \(([^)]+)\)", log)
    findings["stages"] = list(dict.fromkeys(stage_matches))  # 去重保序

    # 7. 识别根因
    if findings["sqlalchemy_codes"]:
        code_info = findings["sqlalchemy_codes"][0]
        findings["likely_root_cause"] = (
            f"数据库约束错误: {code_info['type']} - {code_info['description']}"
        )
    elif findings["errors"]:
        # 优先取第一个有 type 的错误
        for err in findings["errors"]:
            if "type" in err:
                findings["likely_root_cause"] = f"{err['type']}: {err.get('description', err.get('message', 'Unknown'))}"
                break
    elif findings["exception_types"]:
        findings["likely_root_cause"] = (
            f"{findings['exception_types'][0]['type']}: {findings['exception_types'][0].get('description', '')}"
        )

    # 8. 提取时间信息
    time_matches = re.findall(
        r"\[(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+Z)\]", log
    )
    if time_matches:
        findings["timing"] = {
            "start": time_matches[0],
            "end": time_matches[-1],
            "total_entries": len(time_matches),
        }

    return findings


def analyze_build_failure(log: str, status: str) -> Dict[str, Any]:
    """
    综合分析 Build 失败原因

    Args:
        log: 构建日志
        status: 构建状态

    Returns:
        完整的失败分析报告
    """
    if status == "SUCCESS":
        return {
            "is_failure": False,
            "summary": "Build completed successfully",
        }

    diagnosis = diagnose_log(log)

    # 提取建议
    suggestions = []
    for code_info in diagnosis.get("sqlalchemy_codes", []):
        suggestions.extend(code_info.get("suggestions", []))
    for err in diagnosis.get("errors", []):
        if "suggestions" in err:
            suggestions.extend(err["suggestions"])
        elif "suggestion" in err:
            suggestions.append(err["suggestion"])

    # 去重建议
    suggestions = list(dict.fromkeys(suggestions))

    return {
        "is_failure": True,
        "status": status,
        "likely_root_cause": diagnosis.get("likely_root_cause"),
        "sqlalchemy_errors": diagnosis.get("sqlalchemy_codes", []),
        "exception_types": diagnosis.get("exception_types", []),
        "stages_executed": diagnosis.get("stages", []),
        "error_count": len(diagnosis.get("errors", [])),
        "warning_count": len(diagnosis.get("warnings", [])),
        "suggestions": suggestions[:10],  # 最多 10 条建议
        "timing": diagnosis.get("timing", {}),
    }


def explain_sqlalchemy_code(code: str) -> Optional[Dict[str, Any]]:
    """
    解释 SQLAlchemy 错误码

    Args:
        code: SQLAlchemy 错误码

    Returns:
        错误解释
    """
    code = code.lower()
    for pattern, info in SQLALCHEMY_ERROR_CODES.items():
        if pattern in code:
            return {"code": code, **info}
    return None
