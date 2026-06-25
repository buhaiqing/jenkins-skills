# Pipeline 阶段追踪指南

## 概述

Jenkins Pipeline 是声明式或脚本式的自动化流程。`pipeline status` 命令可以查看各阶段的执行详情。

## 查看 Pipeline 状态

### 基本用法

```bash
python -m jenkins_cli pipeline status <job-name> <build-number>
```

### 返回内容

```json
{
  "_meta": {
    "command": "pipeline status",
    "timestamp": "2026-06-24T14:32:00Z"
  },
  "status": "success",
  "data": {
    "result": {
      "job_name": "my-pipeline",
      "build_number": 42,
      "pipeline_status": "SUCCESS",
      "stages": [
        {
          "id": "1",
          "name": "Checkout",
          "status": "SUCCESS",
          "start_time": 1719232320000,
          "duration": 5000
        },
        {
          "id": "2",
          "name": "Build",
          "status": "SUCCESS",
          "start_time": 1719232325000,
          "duration": 30000
        },
        {
          "id": "3",
          "name": "Test",
          "status": "SUCCESS",
          "start_time": 1719232355000,
          "duration": 60000
        }
      ],
      "total_duration": 95000,
      "estimated_duration": 100000
    }
  }
}
```

## Pipeline 阶段状态

| 状态 | 说明 |
|-----|------|
| IN_PROGRESS | 阶段正在执行 |
| SUCCESS | 阶段成功完成 |
| FAILED | 阶段执行失败 |
| UNSTABLE | 阶段完成但有不稳定因素 |
| ABORTED | 阶段被取消 |
| NOT_EXECUTED | 阶段未执行（条件跳过） |

## 查看失败的阶段

```bash
# 获取 Pipeline 状态
STATUS=$(python -m jenkins_cli pipeline status <job> <build>)

# 使用 jq 过滤失败阶段
echo $STATUS | jq '.data.result.stages[] | select(.status == "FAILED")'
```

## 追踪长时间运行的 Pipeline

```bash
#!/bin/bash
JOB=$1
BUILD=$2

while true; do
    PIPELINE_STATUS=$(python -m jenkins_cli pipeline status $JOB $BUILD)

    OVERALL=$(echo $PIPELINE_STATUS | jq -r '.data.result.pipeline_status')
    RUNNING_STAGES=$(echo $PIPELINE_STATUS | jq -r '.data.result.stages[] | select(.status == "IN_PROGRESS") | .name')

    echo "[$(date)] Overall: $OVERALL"
    if [ -n "$RUNNING_STAGES" ]; then
        echo "Running stages: $RUNNING_STAGES"
    fi

    if [ "$OVERALL" != "IN_PROGRESS" ]; then
        echo "Pipeline completed: $OVERALL"
        break
    fi

    sleep 10
done
```

## 与 Build 日志结合

Pipeline 阶段可能包含详细日志，结合 `build log` 使用：

```bash
# 查看整体 Pipeline 状态
python -m jenkins_cli pipeline status <job> <build>

# 查看特定阶段的日志（需要从 Jenkins UI 获取阶段 ID）
# 然后使用 build log 查看该阶段的详细日志
python -m jenkins_cli build log <job> <build> --tail 200
```

## 注意事项

1. **Pipeline Job 专用**：`pipeline status` 只对 Pipeline Job 有效
2. **阶段日志**：阶段日志需要通过 Jenkins API 单独获取
3. **嵌套 Pipeline**：嵌套的 Pipeline 会展平显示
