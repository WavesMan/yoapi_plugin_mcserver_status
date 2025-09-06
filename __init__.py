"""
yoapi_plugin_mcserver-status - Minecraft 服务器状态查询插件
基于 yoapi_plugin_openapi_base 构建
"""

import os
import asyncio
from typing import Optional, Dict, Any
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, Query, Path
from mcstatus import JavaServer, BedrockServer
from mcstatus.status_response import JavaStatusResponse, BedrockStatusResponse

# 加载环境变量
env_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(env_path):
    load_dotenv(env_path)

# 全局日志服务实例
_log_service = None
_openapi_service = None
_openapi_utils = None

router = APIRouter(prefix="/mcserver-status", tags=["mcserver-status"])

@router.get("/")
async def root():
    """插件根端点"""
    logger = get_log_service().get_logger(__name__)
    logger.info("Minecraft 服务器状态查询插件端点被调用")
    return {"message": "Minecraft Server Status Query Plugin", "status": "ok"}

async def query_java_server(host: str, port: int, timeout: float = 10.0) -> Dict[str, Any]:
    """查询 Java 版 Minecraft 服务器"""
    logger = get_log_service().get_logger(__name__)
    try:
        logger.debug(f"开始查询Java服务器: {host}:{port}, 超时: {timeout}s")
        server = JavaServer(host, port, timeout=timeout)
        status: JavaStatusResponse = await server.async_status()
        
        # 提取所有可用的 Java 服务器信息
        result = {
            "server_type": "java",
            "version": {
                "name": status.version.name,
                "protocol": status.version.protocol
            },
            "players": {
                "online": status.players.online,
                "max": status.players.max,
                "sample": [
                    {"name": player.name, "id": str(player.id)} 
                    for player in (status.players.sample or [])
                ]
            },
            "description": {
                "text": status.description.get("text", "") if isinstance(status.description, dict) else str(status.description),
                "raw": str(status.description)
            },
            "icon": status.icon,
            "latency": status.latency,
            "raw": status.raw
        }
        
        # 尝试获取查询信息（如果可用）
        try:
            logger.debug(f"尝试查询Java服务器详细信息: {host}:{port}")
            query = await server.async_query()
            result["query_info"] = {
                "hostname": query.hostname,
                "game_type": query.game_type,
                "game_id": query.game_id,
                "version": query.version,
                "plugins": query.plugins,
                "map": query.map,
                "players": {
                    "online": query.players.online,
                    "max": query.players.max,
                    "names": query.players.names
                },
                "raw": query.raw
            }
            logger.debug(f"Java服务器查询信息获取成功: {host}:{port}")
        except Exception as e:
            logger.warning(f"Java服务器查询信息获取失败: {host}:{port}, 错误: {str(e)}")
            result["query_info"] = None
            
        logger.info(f"Java服务器查询成功: {host}:{port}, 在线玩家: {status.players.online}/{status.players.max}")
        return result
        
    except Exception as e:
        logger.error(f"Java服务器查询失败: {host}:{port}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Java服务器查询失败: {str(e)}")

async def query_bedrock_server(host: str, port: int, timeout: float = 10.0) -> Dict[str, Any]:
    """查询 Bedrock 版 Minecraft 服务器"""
    logger = get_log_service().get_logger(__name__)
    try:
        logger.debug(f"开始查询Bedrock服务器: {host}:{port}, 超时: {timeout}s")
        server = BedrockServer(host, port, timeout=timeout)
        status: BedrockStatusResponse = await server.async_status()
        
        # 提取所有可用的 Bedrock 服务器信息
        result = {
            "server_type": "bedrock",
            "version": {
                "name": status.version.name,
                "protocol": status.version.protocol,
                "brand": status.version.brand
            },
            "players": {
                "online": status.players.online,
                "max": status.players.max
            },
            "motd": {
                "raw": status.motd,
                "clean": status.motd.clean if hasattr(status.motd, 'clean') else str(status.motd)
            },
            "map_name": status.map_name,
            "game_mode": status.gamemode,
            "latency": status.latency
        }
        
        # 添加额外的 Bedrock 特定信息
        if hasattr(status, 'edition'):
            result["edition"] = status.edition
        if hasattr(status, 'nvps'):
            result["nvps"] = status.nvps
            
        logger.info(f"Bedrock服务器查询成功: {host}:{port}, 在线玩家: {status.players.online}/{status.players.max}")
        return result
        
    except Exception as e:
        logger.error(f"Bedrock服务器查询失败: {host}:{port}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Bedrock服务器查询失败: {str(e)}")

@router.get("/{server_ip}")
async def get_server_status(
    server_ip: str,
    port: int = Query(25565, ge=1, le=65535, description="服务器端口"),
    timeout: float = Query(10.0, ge=1.0, le=30.0, description="查询超时时间(秒)"),
    server_type: Optional[str] = Query(None, description="服务器类型: java 或 bedrock")
):
    """
    获取 Minecraft 服务器状态信息
    
    支持 Java 版和 Bedrock 版服务器，自动检测或手动指定服务器类型
    """
    logger = get_log_service().get_logger(__name__)
    logger.info(f"查询服务器状态: {server_ip}:{port}, 类型: {server_type or 'auto'}")
    
    try:
        # 自动检测服务器类型或使用指定类型
        if server_type == "java":
            result = await query_java_server(server_ip, port, timeout)
        elif server_type == "bedrock":
            result = await query_bedrock_server(server_ip, port, timeout)
        else:
            # 自动检测：先尝试 Java，再尝试 Bedrock
            try:
                result = await query_java_server(server_ip, port, timeout)
            except Exception:
                result = await query_bedrock_server(server_ip, port, timeout)
        
        # 使用 OpenAPI 服务创建成功响应
        if _openapi_service:
            return _openapi_service.create_success_response(
                data=result,
                message="服务器状态查询成功"
            )
        else:
            return {
                "success": True,
                "message": "服务器状态查询成功",
                "data": result
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"服务器查询失败: {str(e)}")
        if _openapi_service:
            return _openapi_service.create_error_response(
                error_message=f"服务器查询失败: {str(e)}",
                status_code=500
            )
        else:
            raise HTTPException(status_code=500, detail=f"服务器查询失败: {str(e)}")

def get_log_service():
    """获取日志服务实例"""
    global _log_service
    if _log_service is None:
        raise RuntimeError("日志服务未初始化")
    return _log_service

def register(app, **dependencies):
    """
    插件注册函数
    初始化 OpenAPI 服务和日志服务
    """
    global _log_service, _openapi_service, _openapi_utils
    
    # 通过依赖注入获取服务
    _log_service = dependencies.get('log_service')
    _openapi_service = dependencies.get('openapi_service')
    _openapi_utils = dependencies.get('openapi_utils', {})
    
    if _log_service is None:
        raise RuntimeError("日志服务依赖未找到")
    
    logger = _log_service.get_logger(__name__)
    
    # 注册路由
    app.include_router(router)
    
    # 使用 OpenAPI 装饰器（如果可用）
    if _openapi_utils:
        openapi_operation = _openapi_utils.get('openapi_operation')
        validate_response = _openapi_utils.get('validate_response')
        
        if openapi_operation and validate_response:
            # 为端点添加 OpenAPI 文档
            get_server_status.__doc__ = """
            获取 Minecraft 服务器状态信息
            
            支持 Java 版和 Bedrock 版服务器，自动检测或手动指定服务器类型
            
            参数:
            - server_ip: 服务器IP地址或域名
            - port: 服务器端口 (默认: 25565)
            - timeout: 查询超时时间，单位秒 (默认: 10.0)
            - server_type: 服务器类型，可选 'java' 或 'bedrock'，不指定则自动检测
            """
            
            # 应用装饰器
            get_server_status = openapi_operation(
                summary="获取Minecraft服务器状态",
                description="查询Minecraft服务器状态信息，支持Java版和Bedrock版",
                tags=["mcserver-status", "minecraft"],
                responses={
                    "200": {"description": "成功获取服务器状态"},
                    "400": {"description": "参数验证失败"},
                    "500": {"description": "服务器查询失败"}
                }
            )(get_server_status)
    
    logger.info("Minecraft服务器状态查询插件已成功注册")
