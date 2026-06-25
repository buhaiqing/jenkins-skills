# Job Management Guide

## Overview

Jenkins Job management is the most commonly used feature, including triggering Jobs, viewing Job information, and searching Jobs.

## Trigger Job

### Basic Trigger

```bash
python -m jenkins_cli job trigger <job-name>
```

### Trigger with Parameters

```bash
python -m jenkins_cli job trigger <job-name> --params '{"BRANCH":"main","VERSION":"1.0.0"}'
```

### Nested Path Jobs

Supports nested paths in `folder1/subfolder/jobname` format:

```bash
python -m jenkins_cli job trigger "backend/services/build"
```

## View Job Info

### Basic Info

```bash
python -m jenkins_cli job info <job-name>
```

Returns:
- Job name and description
- Parameter definitions
- Last build number and status

### Disable Auto Search

If you don't want auto-search when Job doesn't exist:

```bash
python -m jenkins_cli job info <job-name> --no-auto-search
```

## List Jobs

### Recursive List

```bash
python -m jenkins_cli job list --recursive
```

### With Depth Limit

```bash
python -m jenkins_cli job list --recursive --depth 5
```

### Filter by Status

```bash
python -m jenkins_cli job list --filter building  # currently building
python -m jenkins_cli job list --filter idle       # idle
python -m jenkins_cli job list --filter disabled   # disabled
```

### Include Folders

```bash
python -m jenkins_cli job list --include-folders
```

## Search Jobs

### Wildcard Search

```bash
python -m jenkins_cli job search "build-*"
python -m jenkins_cli job search "*-test"
```

### Regular Expression Search

```bash
python -m jenkins_cli job search "build-[0-9]+" --regex
```

## Search and Trigger

When you're not sure of the complete Job name, you can search first then trigger:

```bash
python -m jenkins_cli job search-trigger "backend" --params '{"BRANCH":"main"}'
```

- If a unique match is found, triggers automatically
- If multiple matches are found, returns match list for selection
- If no match is found, returns suggestions

## Folder Operations

### View Folder Contents

```bash
python -m jenkins_cli folder info <folder-path>
```

## Parameter Handling

Jenkins Job parameters automatically handle the following types:

| Parameter Type | Input Format | Converted To |
|---------|---------|--------|
| Boolean | `true` / `false` | `true` / `false` (lowercase) |
| List | `["a", "b", "c"]` | `a,b,c` (comma-separated) |
| String | `"value"` | `value` |

## Best Practices

1. **Use Full Paths**: Prefer using complete Job paths to avoid ambiguity
2. **Check Job Parameters**: Run `job info` first to understand required parameters before triggering
3. **Set Timeout**: If a Job runs for a long time, consider setting an appropriate timeout
