"""
aiGateway Chroma 向量库
创建 Chroma 客户端和两个 collection：
- fault_reason：保存故障原因数据的向量（FaultReason）
- verified_diagnosis：保存已被验证但未晋升的 AI 诊断数据向量（RepairAIDiagnosis knowledge_status=verified）
"""
import logging

import chromadb
from django.conf import settings

logger = logging.getLogger(__name__)

# collection 名称常量
FAULT_REASON_COLLECTION = "fault_reason"
VERIFIED_DIAGNOSIS_COLLECTION = "verified_diagnosis"

_client = None
_collections = {}


def get_chroma_client():
    """获取 Chroma 客户端（本地持久化，单例）"""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=settings.AI_GATEWAY_CHROMA_PATH)
        logger.info(f"Chroma 客户端已初始化：{settings.AI_GATEWAY_CHROMA_PATH}")
    return _client


def get_collection(name: str):
    """获取指定名称的 collection（不存在则创建，余弦距离）"""
    global _collections
    if name not in _collections:
        _collections[name] = get_chroma_client().get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(f"Chroma collection 已就绪：{name}")
    return _collections[name]


def get_fault_reason_collection():
    """故障原因向量 collection"""
    return get_collection(FAULT_REASON_COLLECTION)


def get_verified_diagnosis_collection():
    """已验证未晋升诊断向量 collection"""
    return get_collection(VERIFIED_DIAGNOSIS_COLLECTION)
