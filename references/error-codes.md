# Error Codes and Troubleshooting Guide

## Overview

This document lists possible error types and solutions for Jenkins CLI.

## Error Response Format

All errors are returned in a unified format:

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
    "suggestion": "Use 'jenkins_cli job search' to find available jobs",
    "http_status": 404
  }
}
```

## Error Types

### JenkinsConnectionError

**Cause**: Unable to connect to Jenkins server

**Possible Reasons**:
- Incorrect Jenkins URL configuration
- Network connectivity issues
- Jenkins service not started

**Solutions**:
```bash
# Check URL configuration
echo $JENKINS_URL

# Test connectivity
curl -I $JENKINS_URL

# Check Jenkins service status
curl -u $JENKINS_USER:$JENKINS_API_TOKEN $JENKINS_URL/api/json
```

### JenkinsAuthenticationError

**Cause**: Authentication failed

**Possible Reasons**:
- Incorrect username or API Token
- Token expired or revoked
- Insufficient user permissions

**Solutions**:
```bash
# Regenerate API Token
# Jenkins UI -> User -> Configure -> API Token

# Verify credentials
export JENKINS_USER="your-username"
export JENKINS_API_TOKEN="your-new-token"
curl -u $JENKINS_USER:$JENKINS_API_TOKEN $JENKINS_URL/api/json
```

### JenkinsNotFoundError

**Cause**: Resource does not exist

**Possible Reasons**:
- Job name typo
- Job was deleted
- Build number does not exist

**Solutions**:
```bash
# Search available Jobs
python -m jenkins_cli job list --recursive

# Search for specific Job
python -m jenkins_cli job search "partial-name"

# View Job info to confirm
python -m jenkins_cli job info <correct-job-name>
```

### JenkinsValidationError

**Cause**: Request parameter validation failed

**Possible Reasons**:
- Missing required parameters
- Incorrect parameter type
- Invalid parameter value

**Solutions**:
```bash
# Check Job parameter requirements
python -m jenkins_cli job info <job-name>

# Pass parameters with correct format
python -m jenkins_cli job trigger <job-name> --params '{"REQUIRED_PARAM":"value"}'
```

### HTTP Status Code Errors

| Status Code | Meaning | Common Causes |
|-------|------|---------|
| 400 | Bad Request | Invalid parameter format |
| 401 | Unauthorized | Authentication failed |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Job or Build does not exist |
| 429 | Too Many Requests | Too frequent requests |
| 500 | Internal Error | Jenkins server internal error |
| 502/503/504 | Server Error | Jenkins service unavailable |

## Common Issues

### Issue: No response after triggering Job

**Troubleshooting Steps**:
1. Check if `queue_url` is returned
2. Use `job info` to confirm if Build is queued
3. Check `queue info` for queue status

### Issue: Build status is always BUILDING

**Troubleshooting Steps**:
1. Check `build log` to confirm if Build is actually running
2. Check Jenkins server resources (memory, disk)
3. View Jenkins logs

### Issue: Pipeline status unavailable

**Troubleshooting Steps**:
1. Confirm it is a Pipeline Job (not FreeStyle)
2. Check if Pipeline is complete
3. Confirm Jenkins Pipeline plugin is installed

### Issue: Artifact download failed

**Troubleshooting Steps**:
1. Confirm Build exists and has finished
2. Check if Artifact exists (use `artifact list`)
3. Confirm file size is within limits
4. Check download permissions

## Debugging Tips

### Enable Detailed Logging

```bash
# Set environment variable
export JENKINS_DEBUG=1

# Or view raw errors
python -m jenkins_cli job trigger <name> 2>&1
```

### Verify Jenkins Connection

```bash
# Health check
python -m jenkins_cli server health

# Server info
python -m jenkins_cli server info
```

### Check Cache Status

```bash
# View cache statistics
python -m jenkins_cli cache stats

# Clear all cache
python -m jenkins_cli cache clear --type all
```
