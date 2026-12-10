"""
向量检索工具（myutils）
- 相似度计算：向量余弦相似度、字符串（设备型号）相似度
- Chroma 检索：按文本检索故障原因数据 / 已验证诊断知识数据
- 业务检索：为报修单检索合适的已验证诊断记录
"""
import logging
import math
from difflib import SequenceMatcher

from aiGateway import OpenAIClient, get_config
from aiGateway.chroma_store import (
    get_fault_reason_collection,
    get_verified_diagnosis_collection,
)

logger = logging.getLogger(__name__)

# 型号相似度阈值（0~1，1 为完全一致）
MODEL_SIMILARITY_THRESHOLD = 0.6
# 向量相似度阈值（0~1）
VECTOR_SIMILARITY_THRESHOLD = 0.70

_client = None


def get_ai_client() -> OpenAIClient:
    """获取 AI 网关客户端（单例，用于文本向量化）"""
    global _client
    if _client is None:
        _client = OpenAIClient(get_config())
    return _client


# -------------------- 相似度计算 --------------------

def cosine_similarity(a, b):
    """向量余弦相似度（0~1）"""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def model_similarity(m1, m2):
    """设备型号相似度：相同=1，互相包含=0.9，否则编辑相似度"""
    if not m1 or not m2:
        return 0.0
    if m1 == m2:
        return 1.0
    if m1 in m2 or m2 in m1:
        return 0.9
    return SequenceMatcher(None, m1, m2).ratio()


def _query_collection(collection, query_text, top_k, similarity_threshold=None):
    """按文本查询指定 Chroma collection，返回 [{id, similarity, document, metadata}]"""
    if collection.count() == 0:
        return []
    vec = get_ai_client().embed(query_text)
    res = collection.query(
        query_embeddings=[vec],
        n_results=min(top_k, collection.count()),
    )
    ids = res.get("ids", [[]])[0]
    distances = res.get("distances", [[]])[0]
    documents = res.get("documents", [[]])[0]
    metadatas = res.get("metadatas", [[]])[0]

    results = []
    for i, cid in enumerate(ids):
        similarity = 1.0 - float(distances[i])  # 余弦距离转相似度
        if similarity_threshold is not None and similarity < similarity_threshold:
            continue
        results.append({
            "id": cid,
            "similarity": similarity,
            "document": documents[i] if documents else None,
            "metadata": metadatas[i] if metadatas else {},
        })
    return results


# -------------------- Chroma 检索 --------------------

def search_fault_reasons(query_text, top_k=3, similarity_threshold=None):
    """按文本检索故障原因数据（fault_reason collection）"""
    return _query_collection(
        get_fault_reason_collection(), query_text, top_k, similarity_threshold
    )


def search_verified_diagnoses(query_text, top_k=3, similarity_threshold=None):
    """按文本检索已验证未晋升的诊断知识（verified_diagnosis collection）"""
    return _query_collection(
        get_verified_diagnosis_collection(), query_text, top_k, similarity_threshold
    )


# -------------------- 业务检索 --------------------

def get_fault_reason_by_retrieval(query_text, top_k=3, similarity_threshold=VECTOR_SIMILARITY_THRESHOLD):
    """
    根据向量检索结果获取对应的故障原因数据对象
    返回 (FaultReason 对象, 相似度)；未命中返回 (None, 0.0)
    """
    from maintenance.models import FaultReason

    hits = search_fault_reasons(query_text, top_k=top_k, similarity_threshold=similarity_threshold)
    if not hits:
        return None, 0.0
    hit = hits[0]
    try:
        obj = FaultReason.objects.filter(id=hit["id"], is_delete=False).first()
    except FaultReason.DoesNotExist:
        return None, 0.0
    if obj is None:
        return None, 0.0
    return obj, hit["similarity"]


def retrieve_verified_diagnosis_for_order(order, machine_name, machine_model,
                                          top_k=10,
                                          similarity_threshold=VECTOR_SIMILARITY_THRESHOLD):
    """
    为报修单检索合适的已验证诊断知识：
    1. 从 Chroma verified_diagnosis 集合按故障描述向量检索 top 候选
    2. 按设备型号相似度粗筛（相同或相似型号）
    3. 返回 (相似度最高且达阈值的诊断记录对象, 相似度)；未命中返回 (None, 0.0)
    """
    from maintenance.models import RepairAIDiagnosis

    query_text = order.description or machine_name or ""
    hits = search_verified_diagnoses(query_text, top_k=top_k)
    if not hits:
        logger.info(f"向量检索：verified_diagnosis 集合无候选")
        return None, 0.0

    best_obj, best_score = None, 0.0
    for hit in hits:
        meta = hit.get("metadata") or {}
        hit_model = meta.get("machine_model") or ""
        if model_similarity(machine_model, hit_model) < MODEL_SIMILARITY_THRESHOLD:
            continue
        if hit["similarity"] < similarity_threshold:
            continue
        if hit["similarity"] > best_score:
            try:
                obj = RepairAIDiagnosis.objects.filter(id=hit["id"]).first()
            except RepairAIDiagnosis.DoesNotExist:
                obj = None
            if obj is not None:
                best_obj, best_score = obj, hit["similarity"]

    if best_obj:
        logger.info(f"向量检索命中：相似度 {best_score:.3f}，来源诊断记录 {best_obj.id}")
    else:
        logger.info(
            f"向量检索未命中：候选 {len(hits)} 条，最高相似度 {max((h['similarity'] for h in hits), default=0.0):.3f}"
            f"（阈值 {similarity_threshold}）"
        )
    return best_obj, best_score
