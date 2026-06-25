# Artifact 操作指南

## 概述

Artifact 是 Jenkins Build 产生的输出文件，如 JAR、WAR、ZIP 等。

## 列出 Artifacts

### 基本用法

```bash
python -m jenkins_cli artifact list <job-name> <build-number>
```

### 返回内容

```json
{
  "result": {
    "job_name": "backend/build",
    "build_number": 42,
    "artifacts": [
      {
        "filename": "app.jar",
        "display_path": "build/libs",
        "relative_path": "build/libs/app.jar",
        "size": 15728640,
        "timestamp": 1719232320000,
        "download_url": "http://jenkins:8080/job/backend/build/42/artifact/build/libs/app.jar"
      }
    ],
    "total_artifacts": 1,
    "total_size": 15728640
  }
}
```

## 下载 Artifact

### 基本下载

```bash
python -m jenkins_cli artifact download <job-name> <build-number> <artifact-path>
```

### 示例

```bash
# 下载特定 Artifact
python -m jenkins_cli artifact download "backend/build" 42 "build/libs/app.jar"

# 下载并设置最大大小
python -m jenkins_cli artifact download "backend/build" 42 "dist.zip" --max-size 100
```

### 返回内容

**文本文件**：返回文件内容
```json
{
  "result": {
    "artifact_info": {...},
    "content": "文件内容...",
    "content_truncated": false,
    "content_length": 1234,
    "content_type": "text/plain"
  }
}
```

**二进制文件**：返回下载链接
```json
{
  "result": {
    "artifact_info": {...},
    "message": "Binary artifact cannot be displayed as text",
    "download_url": "http://jenkins:8080/...",
    "content_type": "application/zip"
  }
}
```

## 搜索 Artifacts

在多个 Build 中搜索 Artifacts：

```bash
python -m jenkins_cli artifact search <job-name> <pattern>
```

### 示例

```bash
# 搜索所有 JAR 文件
python -m jenkins_cli artifact search "backend/build" "*.jar"

# 搜索包含 version 的文件
python -m jenkins_cli artifact search "backend/build" "*version*"

# 使用正则表达式
python -m jenkins_cli artifact search "backend/build" "app-[0-9]+\.jar" --regex
```

### 返回内容

```json
{
  "result": {
    "job_name": "backend/build",
    "pattern": "*.jar",
    "matching_artifacts": [
      {
        "filename": "app-1.0.0.jar",
        "relative_path": "dist/app-1.0.0.jar",
        "build_number": 42,
        "build_result": "SUCCESS",
        "build_timestamp": 1719232320000
      },
      {
        "filename": "app-1.1.0.jar",
        "relative_path": "dist/app-1.1.0.jar",
        "build_number": 45,
        "build_result": "SUCCESS",
        "build_timestamp": 1719300000000
      }
    ],
    "builds_searched": 10,
    "total_matches": 2
  }
}
```

## 常见使用场景

### 获取最新成功 Build 的 Artifact

```bash
#!/bin/bash
JOB="backend/build"

# 获取最后一次成功 Build 的编号
INFO=$(python -m jenkins_cli job info $JOB)
LAST_BUILD=$(echo $INFO | jq -r '.data.job_info.last_build_number')

# 列出 Artifacts
python -m jenkins_cli artifact list $JOB $LAST_BUILD
```

### 批量下载 Artifacts

```bash
#!/bin/bash
JOB="backend/build"
BUILD=42
OUTPUT_DIR="./artifacts"

mkdir -p $OUTPUT_DIR

# 获取 Artifact 列表
ARTIFACTS=$(python -m jenkins_cli artifact list $JOB $BUILD | jq -r '.data.result.artifacts[].download_url')

for URL in $ARTIFACTS; do
    FILENAME=$(basename $URL)
    echo "Downloading $FILENAME..."
    curl -u $JENKINS_USER:$JENKINS_API_TOKEN -o "$OUTPUT_DIR/$FILENAME" $URL
done
```

## 注意事项

1. **大小限制**：默认最大下载 50MB，可通过 `--max-size` 参数调整
2. **仅文本文件**：CLI 直接返回内容，二进制文件返回下载链接
3. **权限**：需要 Jenkins 用户有下载 Artifacts 的权限
