# 配置说明

## 环境变量

Jenkins CLI 使用以下环境变量进行配置：

### 必需配置

| 变量 | 说明 | 示例 |
|-----|------|------|
| `JENKINS_URL` | Jenkins 服务器地址 | `http://jenkins:8080` |
| `JENKINS_USER` | Jenkins 用户名 | `admin` |
| `JENKINS_API_TOKEN` | Jenkins API Token | `11abcd1234...` |

### 可选配置

#### 连接配置

| 变量 | 默认值 | 说明 |
|-----|-------|------|
| `JENKINS_MAX_RETRIES` | 3 | 最大重试次数 |
| `JENKINS_RETRY_BASE_DELAY` | 1.0 | 重试基础延迟（秒） |
| `JENKINS_RETRY_MAX_DELAY` | 60.0 | 重试最大延迟（秒） |
| `JENKINS_RETRY_BACKOFF_MULTIPLIER` | 2.0 | 指数退避乘数 |
| `JENKINS_DEFAULT_TIMEOUT` | 10 | 请求超时（秒） |
| `JENKINS_HEALTH_TIMEOUT` | 5 | 健康检查超时（秒） |

#### 缓存配置

| 变量 | 默认值 | 说明 |
|-----|-------|------|
| `JENKINS_CRUMB_CACHE_MINUTES` | 30 | CSRF Token 缓存时间 |
| `JENKINS_CACHE_STATIC_TTL` | 3600 | 静态数据缓存 TTL（秒） |
| `JENKINS_CACHE_SEMI_STATIC_TTL` | 300 | 半静态数据缓存 TTL |
| `JENKINS_CACHE_DYNAMIC_TTL` | 30 | 动态数据缓存 TTL |
| `JENKINS_CACHE_SHORT_TTL` | 10 | 短生命周期数据缓存 TTL |

#### 缓存大小

| 变量 | 默认值 | 说明 |
|-----|-------|------|
| `JENKINS_CACHE_STATIC_SIZE` | 1000 | 静态缓存最大条目数 |
| `JENKINS_CACHE_SEMI_STATIC_SIZE` | 500 | 半静态缓存最大条目数 |
| `JENKINS_CACHE_DYNAMIC_SIZE` | 200 | 动态缓存最大条目数 |
| `JENKINS_CACHE_PERMANENT_SIZE` | 2000 | 永久缓存最大条目数 |
| `JENKINS_CACHE_SHORT_SIZE` | 100 | 短生命周期缓存最大条目数 |

#### 内容限制

| 变量 | 默认值 | 说明 |
|-----|-------|------|
| `JENKINS_MAX_LOG_SIZE` | 1000 | 日志内容最大字符数 |
| `JENKINS_MAX_CONTENT_SIZE` | 10000 | Artifact 内容最大字符数 |
| `JENKINS_MAX_ARTIFACT_SIZE_MB` | 50 | Artifact 下载最大大小（MB） |

#### 搜索配置

| 变量 | 默认值 | 说明 |
|-----|-------|------|
| `JENKINS_DEFAULT_MAX_DEPTH` | 10 | 默认最大递归深度 |
| `JENKINS_DEFAULT_MAX_BUILDS` | 10 | 默认最大 Build 数量 |

#### 日志配置

| 变量 | 默认值 | 说明 |
|-----|-------|------|
| `JENKINS_LOG_LEVEL` | `INFO` | 日志级别（DEBUG/INFO/WARNING/ERROR）|
| `JENKINS_LOG_MAX_BYTES` | `10485760` (10MB) | 日志文件最大字节数 |
| `JENKINS_LOG_BACKUP_COUNT` | `5` | 保留的日志备份数 |

## .env 文件

可以在项目目录创建 `.env` 文件：

```bash
# Jenkins 连接
JENKINS_URL=http://jenkins:8080
JENKINS_USER=your-username
JENKINS_API_TOKEN=your-api-token

# 重试配置
JENKINS_MAX_RETRIES=3

# 缓存配置
JENKINS_CACHE_STATIC_TTL=3600
```

## 配置优先级

1. **环境变量**（最高优先级）
2. **.env 文件**
3. **默认值**（最低优先级）

## 获取 API Token

1. 登录 Jenkins
2. 点击右上角用户名
3. 点击 "Configure"
4. 在 "API Token" 部分点击 "Add new Token"
5. 命名并生成 Token
6. 复制 Token 并妥善保存

## 验证配置

```bash
# 检查配置是否正确
python -m jenkins_cli server health

# 查看服务器信息
python -m jenkins_cli server info
```

## 多环境配置

可以使用多个 .env 文件管理不同环境：

```bash
# 生产环境
export JENKINS_URL=https://jenkins.prod.com
export JENKINS_USER=prod-bot
export JENKINS_API_TOKEN=xxx

# 开发环境
export JENKINS_URL=http://jenkins.dev.local
export JENKINS_USER=dev-user
export JENKINS_API_TOKEN=yyy
```
