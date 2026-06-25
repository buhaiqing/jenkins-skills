# Jenkins Server Skill

Jenkins CI/CD Server management and automation tool, providing complete Jenkins operation capabilities via CLI.

[中文版](README_ZN.md)

## Features

| Feature Module | Description | Documentation |
|---------|------|---------|
| Job Management | Trigger, search, view Job info | [references/job-management.md](references/job-management.md) |
| Build Monitoring | View build status, logs, history | [references/build-monitoring.md](references/build-monitoring.md) |
| Pipeline Tracking | Pipeline stage status tracking | [references/pipeline-stages.md](references/pipeline-stages.md) |
| Artifact Operations | List, download build artifacts | [references/artifact-operations.md](references/artifact-operations.md) |
| Batch Operations | Batch trigger, monitor multiple Jobs | [references/batch-operations.md](references/batch-operations.md) |
| Cache Management | Static resource cache optimization | [references/configuration.md](references/configuration.md) |

## Quick Start

### 1. Environment Configuration

```bash
# Required environment variables
export JENKINS_URL="http://jenkins-server:8080"
export JENKINS_USER="your-username"
export JENKINS_API_TOKEN="your-api-token"

# Optional configuration
export JENKINS_MAX_RETRIES=3
export JENKINS_CACHE_STATIC_TTL=3600
```

### 2. Install Dependencies

```bash
cd scripts/
pip install -r requirements.txt
```

### 3. Basic Usage

```bash
# Job Management
python -m jenkins_cli job trigger <job-name>
python -m jenkins_cli job info <job-name>
python -m jenkins_cli job list

# Build Monitoring
python -m jenkins_cli build status <job-name> <build-number>
python -m jenkins_cli build log <job-name> <build-number>

# Pipeline Tracking
python -m jenkins_cli pipeline status <job-name> <build-number>

# Artifact Download
python -m jenkins_cli artifact download <job-name> <build-number> <artifact-path>
```

## Directory Structure

```
skills/jenkins-server/
├── README.md              # This file: skill overview
├── README_ZN.md           # Chinese version: skill overview
├── SKILL.md               # Skill definition (YAML frontmatter)
├── references/            # Detailed documentation
│   ├── README.md          # CLI command reference index
│   ├── commands-index.md  # Complete command reference
│   ├── job-management.md  # Job management guide
│   ├── build-monitoring.md# Build monitoring guide
│   ├── pipeline-stages.md # Pipeline stage tracking
│   ├── artifact-operations.md
│   ├── batch-operations.md
│   ├── error-codes.md     # Error codes and troubleshooting
│   └── configuration.md   # Configuration guide
└── scripts/               # CLI implementation
    ├── jenkins_cli/       # Python package
    │   ├── cli.py         # Main entry point
    │   ├── client.py      # Jenkins API client
    │   ├── commands/      # Feature command modules
    │   └── ...
    └── requirements.txt   # Dependencies
```

## Documentation Navigation

- **Getting Started**: [SKILL.md](SKILL.md) - Skill definition and basic usage
- **Command Reference**: [references/commands-index.md](references/commands-index.md) - Complete command list
- **Troubleshooting**: [references/error-codes.md](references/error-codes.md) - Common errors and solutions
- **Configuration**: [references/configuration.md](references/configuration.md) - Environment variables and advanced configuration

## Triggers

Agent automatically invokes this skill when recognizing the following keywords:

- Jenkins
- Trigger Job
- Check Build Status
- Pipeline
- Artifact
- Batch Operations

## Version History

| Version | Date | Changes |
|------|------|----------|
| 1.0.0 | 2026-06-24 | Initial release: complete Jenkins CLI toolset |
