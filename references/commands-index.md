# CLI Command Reference

## Job Management

| CLI Command | Description | MCP Tool Mapping |
|-------------|------|--------------|
| `job trigger <name> [--params JSON]` | Trigger Jenkins Job | `trigger_job` |
| `job info <name>` | Get Job details | `get_job_info` |
| `job list [--recursive]` | List all Jobs | `list_jobs` |
| `job search <pattern>` | Search Jobs | `search_jobs` |
| `job search-trigger <pattern>` | Search and trigger | `search_and_trigger` |
| `folder info <path>` | Folder info | `get_folder_info` |

### job trigger

```bash
python -m jenkins_cli job trigger <job-name> [--params '{"KEY":"VALUE"}']
```

**Parameters:**
- `job-name`: Job name or path (supports nested paths like `folder1/subfolder/job`)
- `--params`: Job parameters in JSON format

**Example:**
```bash
python -m jenkins_cli job trigger "backend/build" --params '{"BRANCH":"main","VERSION":"1.0.0"}'
```

### job info

```bash
python -m jenkins_cli job info <job-name>
```

**Parameters:**
- `job-name`: Job name or path
- `--auto-search`: Whether to auto-search when not found (default true)

### job list

```bash
python -m jenkins_cli job list [--recursive] [--filter STATUS] [--depth N]
```

**Parameters:**
- `--recursive`: Recursively traverse folders
- `--filter`: Status filter (building/queued/idle/disabled)
- `--depth`: Maximum traversal depth

## Build Monitoring

| CLI Command | Description | MCP Tool Mapping |
|-------------|------|--------------|
| `build status <job> <number>` | Build status | `get_build_status` |
| `build log <job> <number>` | Console log | `get_console_log` |
| `build log-summary <job> <number>` | Log summary | `summarize_build_log` |

### build status

```bash
python -m jenkins_cli build status <job-name> <build-number>
```

### build log

```bash
python -m jenkins_cli build log <job-name> <build-number> [--tail N]
```

**Parameters:**
- `--tail`: Show only last N lines

## Pipeline

| CLI Command | Description | MCP Tool Mapping |
|-------------|------|--------------|
| `pipeline status <job> <number>` | Pipeline stage status | `get_pipeline_status` |

### pipeline status

```bash
python -m jenkins_cli pipeline status <job-name> <build-number>
```

## Artifact Operations

| CLI Command | Description | MCP Tool Mapping |
|-------------|------|--------------|
| `artifact list <job> <number>` | List Artifacts | `list_build_artifacts` |
| `artifact download <job> <number> <path>` | Download Artifact | `download_build_artifact` |
| `artifact search <job> <pattern>` | Search Artifacts | `search_build_artifacts` |

### artifact list

```bash
python -m jenkins_cli artifact list <job-name> <build-number>
```

### artifact download

```bash
python -m jenkins_cli artifact download <job-name> <build-number> <artifact-path>
```

### artifact search

```bash
python -m jenkins_cli artifact search <job-name> <pattern>
```

## Batch Operations

| CLI Command | Description | MCP Tool Mapping |
|-------------|------|--------------|
| `batch trigger --spec <file>` | Batch trigger | `batch_trigger_jobs` |
| `batch monitor <operation-id>` | Monitor batch operation | `batch_monitor_jobs` |
| `batch cancel <operation-id>` | Cancel batch operation | `batch_cancel_jobs` |

### batch trigger

```bash
python -m jenkins_cli batch trigger --spec batch.json [--max-concurrent N]
```

**batch.json format:**
```json
{
  "operations": [
    {"job_name": "job1", "params": {}, "priority": 1},
    {"job_name": "job2", "params": {"KEY": "VAL"}, "priority": 2}
  ],
  "max_concurrent": 5,
  "fail_fast": false
}
```

## Server / Cache

| CLI Command | Description | MCP Tool Mapping |
|-------------|------|--------------|
| `server info` | Server info | `server_info` |
| `server health` | Health check | `get_health` |
| `cache stats` | Cache statistics | `get_cache_statistics` |
| `cache clear` | Clear cache | `clear_cache` |
| `cache warm` | Warm cache | `warm_cache` |

### cache clear

```bash
python -m jenkins_cli cache clear [--type TYPE] [--job JOB]
```

**Parameters:**
- `--type`: Cache type (all/static/semi_static/dynamic/permanent/short)
- `--job`: Clear cache for specific Job

### cache warm

```bash
python -m jenkins_cli cache warm [--ops server_info,job_list,queue_info]
```

## Runtime Management

| CLI Command | Description |
|------------|------|
| `runtime info` | Runtime state info |
| `runtime list` | List all batch operations |
| `runtime cleanup` | Clean up expired batch operations |

### runtime info

```bash
python -m jenkins_cli runtime info
```

Displays runtime directory state:

```json
{
  "runtime_dir": "~/.jenkins_cli/.runtime",
  "exists": true,
  "batch": {
    "dir": "~/.jenkins_cli/.runtime/batch",
    "operation_count": 3,
    "operations": ["a1b2c3d4", "e5f6g7h8"]
  }
}
```

### runtime list

```bash
python -m jenkins_cli runtime list
```

### runtime cleanup

```bash
python -m jenkins_cli runtime cleanup [--max-age 24]
```

Cleans up batch operation state files older than the specified hours.

## Runtime Directory

All runtime-generated data is stored in:

```
~/.jenkins_cli/.runtime/
├── batch/                    # Batch operation state
│   ├── {operation_id}.json  # One JSON file per operation
│   └── ...
```

Features:
- **Persistent**: Data saved to filesystem, recoverable after restart
- **Hierarchical Management**: batch/ subdirectory stores batch operation data
- **Auto Cleanup**: Supports time-based cleanup of expired data
