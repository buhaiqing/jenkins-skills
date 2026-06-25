# Jenkins CLI

纯 Python 实现的 Jenkins 命令行工具，去除了 MCP 框架依赖。

## 安装

```bash
pip install -r requirements.txt
```

## 环境配置

```bash
export JENKINS_URL="http://jenkins-server:8080"
export JENKINS_USER="your-username"
export JENKINS_API_TOKEN="your-api-token"
```

## 使用方式

```bash
# 作为模块调用
python -m jenkins_cli <command> [args]

# 或直接运行
python -m jenkins_cli <command> [args]
```

## 命令列表

### Job 管理
- `job trigger <name>` - 触发 Job
- `job info <name>` - 获取 Job 信息
- `job list` - 列出所有 Jobs
- `job search <pattern>` - 搜索 Jobs

### Build 监控
- `build status <job> <number>` - Build 状态
- `build log <job> <number>` - 控制台日志
- `build log-summary <job> <number>` - 日志摘要

### Pipeline
- `pipeline status <job> <number>` - Pipeline 阶段状态

### Artifact
- `artifact list <job> <number>` - 列出 Artifacts
- `artifact download <job> <number> <path>` - 下载 Artifact
- `artifact search <job> <pattern>` - 搜索 Artifacts

### 批量操作
- `batch trigger --spec <file>` - 批量触发
- `batch monitor <operation-id>` - 监控批量操作
- `batch cancel <operation-id>` - 取消批量操作

### Server / Cache
- `server info` - 服务器信息
- `server health` - 健康检查
- `cache stats` - 缓存统计
- `cache clear` - 清除缓存
- `cache warm` - 预热缓存

## 输出格式

所有命令输出 JSON 格式，可通过 `--format table` 选项切换为表格格式（如果支持）。
