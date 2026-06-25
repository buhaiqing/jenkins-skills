# 批量操作指南

## 概述

批量操作允许同时触发和监控多个 Jenkins Jobs。

## 批量触发

### 创建批量规格文件

```json
{
  "operations": [
    {
      "job_name": "build-frontend",
      "params": {"BRANCH": "main"},
      "priority": 1
    },
    {
      "job_name": "build-backend",
      "params": {"VERSION": "1.0.0"},
      "priority": 2
    },
    {
      "job_name": "integration-tests",
      "params": {},
      "priority": 3
    }
  ],
  "max_concurrent": 2,
  "fail_fast": false
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|-----|------|------|
| `operations` | Array | 要执行的操作列表 |
| `operations[].job_name` | String | Job 名称 |
| `operations[].params` | Object | Job 参数（可选） |
| `operations[].priority` | Integer | 优先级 1-10（1 最高） |
| `max_concurrent` | Integer | 最大并发数 |
| `fail_fast` | Boolean | 失败时是否停止 |

### 执行批量触发

```bash
python -m jenkins_cli batch trigger --spec batch.json
```

### 返回内容

```json
{
  "result": {
    "operation_id": "a1b2c3d4",
    "total_jobs": 3,
    "successful": 2,
    "failed": 1,
    "skipped": 0,
    "results": [
      {
        "job_name": "build-frontend",
        "success": true,
        "queue_url": "http://jenkins/queue/item/123/",
        "build_number": 42,
        "execution_time": 2.5,
        "timestamp": 1719232320000
      }
    ],
    "total_execution_time": 5.2,
    "started_at": 1719232300000,
    "completed_at": 1719232352000
  }
}
```

## 监控批量操作

使用返回的 `operation_id` 监控进度：

```bash
python -m jenkins_cli batch monitor <operation-id>
```

### 返回内容

```json
{
  "result": {
    "operation_id": "a1b2c3d4",
    "jobs_status": [
      {
        "job_name": "build-frontend",
        "build_number": 42,
        "status": "SUCCESS",
        "duration": 120000,
        "url": "http://jenkins/job/build-frontend/42/"
      },
      {
        "job_name": "build-backend",
        "build_number": 38,
        "status": "BUILDING",
        "duration": null,
        "url": "http://jenkins/job/build-backend/38/"
      }
    ],
    "overall_status": "running",
    "progress_percentage": 33.3
  }
}
```

### 批量操作状态

| 状态 | 说明 |
|-----|------|
| `running` | 批量操作正在执行中 |
| `completed` | 全部完成 |
| `partial` | 部分完成（有失败） |

## 取消批量操作

### 仅标记取消

```bash
python -m jenkins_cli batch cancel <operation-id>
```

### 取消并停止运行中的 Builds

```bash
python -m jenkins_cli batch cancel <operation-id> --cancel-running
```

## 完整工作流

```bash
#!/bin/bash

# 1. 触发批量操作
echo "Triggering batch operation..."
RESULT=$(python -m jenkins_cli batch trigger --spec batch.json)
OP_ID=$(echo $RESULT | jq -r '.data.result.operation_id')
echo "Operation ID: $OP_ID"

# 2. 轮询监控
while true; do
    MONITOR=$(python -m jenkins_cli batch monitor $OP_ID)
    STATUS=$(echo $MONITOR | jq -r '.data.result.overall_status')
    PROGRESS=$(echo $MONITOR | jq -r '.data.result.progress_percentage')

    echo "[$(date)] Status: $STATUS, Progress: $PROGRESS%"

    if [ "$STATUS" == "completed" ] || [ "$STATUS" == "partial" ]; then
        echo "Batch operation finished"
        echo $MONITOR | jq '.data.result'
        break
    fi

    sleep 30
done
```

## 高级用法

### CI/CD 流水线场景

```json
{
  "operations": [
    {"job_name": "1-build", "priority": 1},
    {"job_name": "2-unit-tests", "priority": 2},
    {"job_name": "3-integration-tests", "priority": 3},
    {"job_name": "4-deploy-staging", "priority": 4}
  ],
  "max_concurrent": 1,
  "fail_fast": true
}
```

### 并行构建不同配置

```json
{
  "operations": [
    {"job_name": "build", "params": {"CONFIG": "debug"}, "priority": 1},
    {"job_name": "build", "params": {"CONFIG": "release"}, "priority": 1},
    {"job_name": "build", "params": {"CONFIG": "profile"}, "priority": 1}
  ],
  "max_concurrent": 3
}
```

## 注意事项

1. **状态不持久化**：CLI 模式下批量操作状态存储在内存中，重启后丢失
2. **并发控制**：`max_concurrent` 控制同时触发的 Job 数量
3. **权限**：确保有触发所有目标 Job 的权限
