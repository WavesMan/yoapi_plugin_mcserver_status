# yoapi_plugin_mcserver-status

Minecraft 服务器状态查询插件

基于 `yoapi_plugin_openapi_base` 构建，提供完整的 Minecraft 服务器状态查询功能。

## 功能描述

- ✅ 支持 Java 版 Minecraft 服务器状态查询
- ✅ 支持 Bedrock 版 Minecraft 服务器状态查询  
- ✅ 自动检测服务器类型（Java/Bedrock）
- ✅ 完整的服务器信息提取（mcstatus 提供的所有信息）
- ✅ 基于 OpenAPI 的标准响应格式
- ✅ 详细的错误处理和日志记录

## 安装

插件会自动被 WaveYo-API 核心检测和加载。确保已安装以下依赖：

```bash
pip install mcstatus aiohttp
```

## 配置

在插件目录下创建 `.env` 文件配置环境变量：

```env
# 查询超时设置（秒）
MC_QUERY_TIMEOUT=10.0

# 默认服务器端口
MC_DEFAULT_PORT=25565

# 日志级别
LOG_LEVEL=INFO
```

## API端点

### 主查询端点
```
GET /mcserver-status/{server_ip}:{port}
```

**参数：**
- `server_ip`: 服务器IP地址或域名（必需）
- `port`: 服务器端口（可选，默认：25565）
- `timeout`: 查询超时时间，单位秒（可选，默认：10.0）
- `server_type`: 服务器类型，可选 'java' 或 'bedrock'（可选，不指定则自动检测）

**示例：**
```bash
# 查询Java服务器（自动检测）
curl http://localhost:8000/mcserver-status/java.example.com?port=25565

# 查询Bedrock服务器（指定类型）
curl http://localhost:8000/mcserver-status/bedrock.example.com?port=19132&server_type=bedrock

# 使用自定义超时
curl http://localhost:8000/mcserver-status/mc.example.com:25565?timeout=5.0
```

### 响应格式

**成功响应：**
```json
{
  "success": true,
  "message": "服务器状态查询成功",
  "data": {
    "server_type": "java",
    "version": {
      "name": "1.20.1",
      "protocol": 763
    },
    "players": {
      "online": 5,
      "max": 20,
      "sample": [
        {"name": "Player1", "id": "uuid1"}
      ]
    },
    "description": {
      "text": "Welcome to my server!",
      "raw": "§aWelcome to my server!"
    },
    "icon": "data:image/png;base64,...",
    "latency": 45,
    "raw": {...},
    "query_info": {...}
  }
}
```

**错误响应：**
```json
{
  "success": false,
  "error": "服务器查询失败: connection timeout",
  "message": "服务器查询失败: connection timeout",
  "code": 500
}
```

## 支持的信息字段

### Java 版服务器
- 服务器类型和版本信息
- 玩家信息（在线数、最大数、玩家列表）
- 服务器描述（MOTD）
- 服务器图标（icon）
- 网络延迟
- 查询信息（插件列表、地图名称等）
- 原始响应数据

### Bedrock 版服务器
- 服务器类型和版本信息
- 玩家信息（在线数、最大数）
- 服务器消息（MOTD）
- 地图名称和游戏模式
- 网络延迟
- 版本品牌和编辑信息

## 开发说明

### 依赖关系
- 依赖 `yoapi_plugin_openapi_base` 提供标准化API响应
- 依赖 `yoapi-plugin-log` 提供日志服务
- 使用 `mcstatus` 库进行服务器状态查询

### 扩展功能
可以扩展以下功能：
- 服务器状态缓存
- 批量查询多个服务器
- 历史状态记录
- 服务器监控和告警

## 故障排除

### 常见问题
1. **查询超时**: 检查服务器网络连通性和防火墙设置
2. **服务器无响应**: 确认服务器正在运行且端口正确
3. **版本不兼容**: 某些旧版本服务器可能不支持状态查询

### 调试模式
启用调试日志查看详细查询过程：
```bash
LOG_LEVEL=DEBUG python main.py
```
