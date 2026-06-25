# Build 监控指南

## 概述

Build 监控帮助您追踪 Jenkins Job 的执行状态和控制台输出。

## Build 状态

### 查看 Build 状态

```bash
python -m jenkins_cli build status <job-name> <build-number>
```

返回内容包括：
- `status`: BUILDING / SUCCESS / FAILURE / UNSTABLE / ABORTED
- `timestamp`: 开始时间戳
- `duration`: 持续时间（毫秒）
- `url`: Build URL

### Build 状态说明

| 状态 | 说明 |
|-----|------|
| BUILDING | Build 正在执行中 |
| SUCCESS | Build 成功完成 |
| FAILURE | Build 执行失败 |
| UNSTABLE | Build 成功但有测试失败或警告 |
| ABORTED | Build 被手动取消 |
| NOT_BUILT | Build 未执行（依赖条件未满足） |

## 控制台日志

### 查看完整日志

```bash
python -m jenkins_cli build log <job-name> <build-number>
```

### 只看最后 N 行

```bash
python -m jenkins_cli build log <job-name> <build-number> --tail 100
```

### 日志响应字段

- `log`: 日志文本内容
- `has_more`: 是否还有更多内容未返回
- `log_size`: 日志总大小

## 日志摘要

生成构建日志的摘要（需要 LLM 集成）：

```bash
python -m jenkins_cli build log-summary <job-name> <build-number>
```

## 轮询 Build 状态

对于长时间运行的 Build，可以使用以下脚本轮询：

```bash
#!/bin/bash
JOB=$1
BUILD=$2
INTERVAL=30

while true; do
    STATUS=$(python -m jenkins_cli build status $JOB $BUILD | jq -r '.data.status')
    echo "[$(date)] Build status: $STATUS"

    if [ "$STATUS" != "BUILDING" ]; then
        echo "Build completed with status: $STATUS"
        break
    fi

    sleep $INTERVAL
done
```

## Pipeline Build

对于 Pipeline Job，可以使用 Pipeline 专用命令查看阶段状态：

```bash
python -m jenkins_cli pipeline status <job-name> <build-number>
```

详见 [pipeline-stages.md](pipeline-stages.md)

## 监控多个 Builds

监控多个并行 Builds 的状态：

```bash
#!/bin/bash
for build in 100 101 102; do
    python -m jenkins_cli build status "my-job" $build &
done
wait
```

## 常见问题

### Build 找不到

确保使用正确的 Job 名称和 Build 编号。可用以下命令确认：

```bash
python -m jenkins_cli job info <job-name>
```

### 日志太长

使用 `--tail` 参数限制返回的行数：

```bash
python -m jenkins_cli build log <job-name> <build-number> --tail 500
```
