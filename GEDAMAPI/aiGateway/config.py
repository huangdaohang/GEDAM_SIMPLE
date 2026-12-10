"""
aiGateway 配置（本模块唯一的 Django 触点）
从 Django settings.py 中集中读取 AI_GATEWAY_* 配置，供模块内其他文件使用
"""
from dataclasses import dataclass

from django.conf import settings


@dataclass(frozen=True)
class AIGatewayConfig:
    """AI 网关配置契约"""
    base_url: str
    api_key: str
    model: str
    embedding_model: str
    timeout: float


def get_config() -> AIGatewayConfig:
    """从 settings 读取本模块所需的全部配置"""
    return AIGatewayConfig(
        base_url=settings.AI_GATEWAY_BASE_URL,
        api_key=settings.AI_GATEWAY_API_KEY,
        model=settings.AI_GATEWAY_MODEL,
        embedding_model=settings.AI_GATEWAY_EMBEDDING_MODEL,
        timeout=settings.AI_GATEWAY_TIMEOUT,
    )
