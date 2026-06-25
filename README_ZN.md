# Jenkins Server Skill

Jenkins CI/CD Server 管理与自动化工具，通过 CLI 提供完整的 Jenkins 操作能力。

[English Version](README.md)

## 功能特性

| 功能模块 | 说明 | 对应文档 |
|---------|------|---------|
| Job 管理 | 触发、搜索、查看 Job 信息 | [references/job-management.md](references/job-management.md) |
| Build 监控 | 查看构建状态、日志、历史 | [references/build-monitoring.md](references/build-monitoring.md) |
| Pipeline 追踪 | Pipeline 阶段状态追踪 | [references/pipeline-stages.md](references/pipeline-stages.md) |
| Artifact 操作 | 列出、下载构建产物 | [references/artifact-operations.md](references/artifact-operations.md) |
| 批量操作 | 批量触发、监控多个 Job | [references/batch-operations.md](references/batch-operations.md) |
| 缓存管理 | 静态资源缓存优化 | [references/configuration.md](references/configuration.md) |

## 快速开始

### 1. 环境配置

```bash
# 必需的环境变量
export JENKINS_URL="http://jenkins-server:8080"
export JENKINS_USER="your-username"
export JENKINS_API_TOKEN="your-api-token"

# 可选配置
export JENKINS_MAX_RETRIES=3
export JENKINS_CACHE_STATIC_TTL=3600
```

### 2. 安装依赖

```bash
cd scripts/
pip install -r requirements.txt
```

### 3. 基本使用

```bash
# Job 管理
python -m jenkins_cli job trigger <job-name>
python -m jenkins_cli job info <job-name>
python -m jenkins_cli job list

# Build 监控
python -m jenkins_cli build status <job-name> <build-number>
python -m jenkins_cli build log <job-name> <build-number>

# Pipeline 追踪
python -m jenkins_cli pipeline status <job-name> <build-number>

# Artifact 下载
python -m jenkins_cli artifact download <job-name> <build-number> <artifact-path>
```

## 目录结构

```
skills/jenkins-server/
├── README.md              # 英文版：技能概述
├── README_ZN.md           # 中文版：技能概述
├── SKILL.md               # Skill 定义（YAML frontmatter）
├── references/            # 详细文档
│   ├── README.md          # CLI 命令参考索引
│   ├── commands-index.md  # 全部命令速查表
│   ├── job-management.md  # Job 管理指南
│   ├── build-monitoring.md# Build 监控指南
│   ├── pipeline-stages.md # Pipeline 阶段追踪
│   ├── artifact-operations.md
│   ├── batch-operations.md
│   ├── error-codes.md     # 错误码与排障
│   └── configuration.md   # 配置说明
└── scripts/               # CLI 实现
    ├── jenkins_cli/       # Python 包
    │   ├── cli.py         # 主入口
    │   ├── client.py      # Jenkins API 客户端
    │   ├── commands/      # 各功能命令模块
    │   └── ...
    └── requirements.txt   # 依赖
```

## 文档导航

- **入门**: [SKILL.md](SKILL.md) - Skill 定义与基本用法
- **命令参考**: [references/commands-index.md](references/commands-index.md) - 完整命令列表
- **错误排查**: [references/error-codes.md](references/error-codes.md) - 常见错误与解决方案
- **配置说明**: [references/configuration.md](references/configuration.md) - 环境变量与高级配置

## 触发词

Agent 识别以下关键词时自动调用此技能：

- Jenkins
- 触发 Job
- 查看 Build 状态
- Pipeline
- Artifact
- 批量操作

## 版本历史

| 版本 | 日期 | 修改内容 |
|------|------|----------|
| 1.0.0 | 2026-06-24 | 初版：完整 Jenkins CLI 工具集 |
