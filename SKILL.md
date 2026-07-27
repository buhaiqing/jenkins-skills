---
name: jenkins-skills
description: Jenkins CI/CD Server management and automation tool. Supports job triggering, build monitoring, pipeline stage tracking, artifact operations, batch operations, and cache management. Triggers: Jenkins, trigger Job, check Build status, Pipeline, Artifact, batch operations.
---

# Jenkins Server Skill

Jenkins Server is a powerful CI/CD management tool that provides complete Jenkins operation capabilities via CLI.

## Quick Start

### Environment Configuration

Environment variables can be set via `export` or declared in a `.env` file in the project root (automatically loaded by `python-dotenv`, priority: existing env vars > .env).

```bash
# Required environment variables
export JENKINS_URL="http://jenkins-server:8080"
export JENKINS_USER="your-username"

# Authentication — choose one of the following two methods:
#
# Method 1: API Token (recommended)
#   Generate a token at: Jenkins → User → Configure → API Token
#   export JENKINS_API_TOKEN="your-api-token"
#
# Method 2: Real password (also works via HTTP Basic Auth)
#   export JENKINS_API_TOKEN="your-password"

# Optional configuration
export JENKINS_MAX_RETRIES=3
export JENKINS_CACHE_STATIC_TTL=3600
```

> **Note on `JENKINS_API_TOKEN`**: This variable holds the credential's secret value regardless of whether you use a Jenkins API token or your actual password. Jenkins authenticates both identically via HTTP Basic Auth. API tokens are recommended because they are scoped to a user and can be revoked without changing the password.

`.env` example:

```dotenv
JENKINS_URL=http://jenkins-server:8080
JENKINS_USER=your-username

# Authentication — uncomment one of the following:
# Method 1: API Token (recommended)
JENKINS_API_TOKEN=your-api-token

# Method 2: Real password
# JENKINS_API_TOKEN=your-password
```

### Installation

```bash
cd /path/to/agent_skills/skills/jenkins-server/scripts
pip install -r requirements.txt
```

### Basic Usage

```bash
# Job Management
python -m jenkins_cli job trigger <job-name> [--params '{"KEY":"VALUE"}']
python -m jenkins_cli job info <job-name>
python -m jenkins_cli job list [--recursive]
python -m jenkins_cli job search <pattern>
python -m jenkins_cli job delete <job-name> [--force]  # Dangerous operation, requires confirmation by default

# Build Monitoring
python -m jenkins_cli build status <job-name> <build-number>
python -m jenkins_cli build log <job-name> <build-number> [--tail 100]

# Pipeline
python -m jenkins_cli pipeline status <job-name> <build-number>

# Artifact
python -m jenkins_cli artifact list <job-name> <build-number>
python -m jenkins_cli artifact download <job-name> <build-number> <artifact-path>

# Batch Operations
python -m jenkins_cli batch trigger --spec batch.json

# Server / Cache
python -m jenkins_cli server info
python -m jenkins_cli cache stats
```

## Complete Command Reference

See `references/commands-index.md` for detailed command documentation.

## Typical Usage Scenarios

### Scenario 1: Trigger Job and Monitor Build

```bash
# Trigger Job
python -m jenkins_cli job trigger "backend/build-service" \
  --params '{"BRANCH":"feature/login","VERSION":"2.1.0"}'

# Check Build Status
python -m jenkins_cli build status "backend/build-service" 152

# Check Console Log
python -m jenkins_cli build log "backend/build-service" 152 --tail 100

# Check Pipeline Stages
python -m jenkins_cli pipeline status "backend/build-service" 152
```

### Scenario 2: Batch Trigger Jobs

```bash
# Create batch spec file
cat > /tmp/batch.json << 'EOF'
{
  "operations": [
    {"job_name": "build-frontend", "priority": 10},
    {"job_name": "build-backend", "priority": 10},
    {"job_name": "integration-tests", "priority": 5}
  ],
  "max_concurrent": 2
}
EOF

# Execute batch trigger
python -m jenkins_cli batch trigger --spec /tmp/batch.json
```

### Scenario 3: Find and Operate Artifacts

```bash
# List Build Artifacts
python -m jenkins_cli artifact list "backend/build-service" 152

# Search Artifacts
python -m jenkins_cli artifact search "backend/build-service" "*.war"
```

### Scenario 4: Delete Job (Dangerous Operation)

```bash
# Delete Job (Interactive confirmation, shows Job info and requires y to confirm)
python -m jenkins_cli job delete "old/test-job"

# Force delete (for non-interactive environments, skips confirmation)
python -m jenkins_cli job delete "old/test-job" --force
```

**Security Mechanisms:**
- Requires human confirmation by default, showing Job name, description, and last build number
- Non-interactive environments (like pipelines) must use `--force` flag
- Deleted Jobs and their build history are not recoverable

## Execution Rules (Mandatory)

> All Jenkins interactions must be done exclusively through `jenkins_cli`.

| Rule | Description |
|------|-------------|
| **J-1** | **Jenkins operations must use `jenkins_cli` first**, completed only via `python -m jenkins_cli <command>` (status queries, triggers, logs, artifacts, batch, cache, etc.) — this rule is mandatory and cannot be bypassed |
| **J-2** | Forbidden to use `curl`, direct `requests`, or raw Jenkins URL calls to Jenkins API |
| **J-3** | Forbidden to use shell tools (`grep`/`awk`/`sed`/`jq` with `curl`) to assemble Jenkins requests |
| **J-4** | For polling Build status, use `python -m jenkins_cli build status <job> <n>` with a sleep loop; do not `curl http://.../job/.../n/api/json` |
| **J-5** | Credentials are passed via environment variables `JENKINS_URL` / `JENKINS_USER` / `JENKINS_API_TOKEN`; **do not** echo tokens in plain text in shell commands, JSON output, or Markdown reports |
| **J-6** | Parse CLI output with `python -c "import sys, json; ..."` to read stdin/pipe; do not use `jq` or text processing tools to parse structured JSON |

**Polling Example** (stops when status changes, max N attempts):

```bash
# One-time credential injection (won't end up in shell history; placeholder is illustrative only)
export JENKINS_URL='<url>' JENKINS_USER='<user>' JENKINS_API_TOKEN='<token>'

for i in $(seq 1 20); do
  python -m jenkins_cli build status argocd_etl 695 2>/dev/null \
    | python -c "import sys, json; d=json.load(sys.stdin); s=d['data']; print(s['status']); sys.exit(0 if s['status'] in ('SUCCESS','FAILURE','UNSTABLE','ABORTED') else 1)"
  sleep 10
done
```

## Output Format

All commands output structured JSON by default:

```json
{
  "_meta": {
    "command": "job trigger",
    "timestamp": "2026-06-24T14:32:00Z",
    "jenkins_url": "http://jenkins:8080",
    "duration_ms": 245
  },
  "status": "success",
  "data": {
    "build_number": 152,
    "queue_url": "..."
  }
}
```

Error output:

```json
{
  "_meta": {
    "command": "job trigger",
    "timestamp": "2026-06-24T14:32:00Z"
  },
  "status": "error",
  "error": {
    "type": "JenkinsNotFoundError",
    "message": "Job 'xxx' not found",
    "suggestion": "Use 'jenkins_cli job search' to find available jobs"
  }
}
```

## Runtime State Management

Runtime-generated data is stored in `~/.jenkins_cli/.runtime/`:

```
~/.jenkins_cli/.runtime/
├── batch/                    # Batch operation state
│   ├── a1b2c3d4.json        # One file per batch operation
│   └── ...
└── logs/                     # Detailed logs (auto-rotated)
    ├── jenkins_cli_20260624.log      # Date-based naming
    ├── jenkins_cli_20260624.log.1    # Rotated backup
    └── ...
```

### Runtime Commands

```bash
# View runtime state
python -m jenkins_cli runtime info

# List all batch operations
python -m jenkins_cli runtime list

# Clean up expired batch operations (default 24 hours)
python -m jenkins_cli runtime cleanup --max-age 48
```

### Log Commands

```bash
# View log system info
python -m jenkins_cli log info

# List all log files
python -m jenkins_cli log list

# Read logs (default 100 lines)
python -m jenkins_cli log read --lines 200
python -m jenkins_cli log read --file jenkins_cli_20260624.log.1

# Clean up expired logs (default 7 days)
python -m jenkins_cli log cleanup --max-age 30
```

### Features

- **Persistent Storage**: Batch operation state is saved to files, survives restarts
- **Independent Management**: View runtime state without Jenkins connection
- **Auto Cleanup**: Supports time-based cleanup of expired data
- **Detailed Diagnostic Logs**: Includes request_id, HTTP duration, bytes transferred, etc.
- **Auto Rotation**: Logs rotate by size (default 10MB), named by date
- **Multi-level Retention**: Keeps 5 rotated backups for historical tracing

### Log Format

```
2026-06-24 15:00:00 | INFO     | jenkins_cli.client | abc-123 | HTTP GET .../job/.../api/json -> 200 (45ms, 1234 bytes)
2026-06-24 15:00:01 | ERROR    | jenkins_cli.client | def-456 | Request failed: ...
```

Customizable via environment variables:

```bash
export JENKINS_LOG_LEVEL=DEBUG  # DEBUG/INFO/WARNING/ERROR
export JENKINS_LOG_MAX_BYTES=20971520  # 20MB
export JENKINS_LOG_BACKUP_COUNT=10
```
