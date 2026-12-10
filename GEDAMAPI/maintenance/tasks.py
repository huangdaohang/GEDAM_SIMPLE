import logging

from celery import shared_task
from django.db import IntegrityError

from aiGateway import (
    FaultDiagnosisInput,
    OpenAIClient,
    diagnose_fault,
    get_config,
)
from maintenance.models import (
    FaultReason,
    RepairApplicationOrder,
    RepairApplicationOrderDetail,
    RepairAIDiagnosis,
)

logger = logging.getLogger(__name__)


@shared_task
def get_ai_diagnosis_opinion(order_id):
    """
    AI 诊断意见生成任务（异步）：
    只处理明确需要调用 AI 大模型推理的诊断逻辑——
    由信号层完成已有故障原因/已验证诊断的检索，检索未命中才会触发本任务。
    """
    try:
        order = RepairApplicationOrder.objects.filter(
            id=order_id,
            is_delete=False,
        ).first()
        if not order:
            logger.warning(f"AI诊断任务：报修单 {order_id} 不存在或已删除，跳过")
            return None

        # 安全网：报修单已选择故障类别或故障原因，故障清晰可知，无需 AI 诊断
        if order.fault_category or order.fault_reason:
            logger.info(
                f"AI诊断任务：报修单 {order.code} 已选择故障类别/故障原因，无需 AI 诊断，跳过"
            )
            return None

        # 同一报修单可能涉及多个设备：拼接全部设备名称与型号（去重）
        details = RepairApplicationOrderDetail.objects.filter(
            application_order=order
        ).select_related("asset")
        names = list(dict.fromkeys(
            d.asset.name for d in details if d.asset and d.asset.name
        ))
        models = list(dict.fromkeys(
            d.asset.model for d in details if d.asset and d.asset.model
        ))
        machine_name = "、".join(names) if names else None
        machine_model = "、".join(models) if models else None

        # 调用 aiGateway 适配层获取 AI 诊断意见（失败时抛出，由 Celery 标记任务失败）
        diagnosis_result = diagnose_fault(FaultDiagnosisInput(
            fault_description=order.description or "无故障描述",
            machine_name=machine_name,
            machine_model=machine_model,
        ))
        fault_reason = diagnosis_result.fault_reason
        fault_category = diagnosis_result.fault_category
        solution = diagnosis_result.solution

        # 同一报修单始终只保留一条最新诊断记录（OneToOne + update_or_create）
        # 并发场景（如连续点击 AI 诊断按钮）下 create 冲突时退化为更新
        diagnosis_defaults = {
            "company": order.company,
            "machine_name": machine_name,
            "machine_model": machine_model,
            "fault_reason": fault_reason,
            "fault_category": fault_category,
            "solution": solution,
            # 重新诊断时新结果直接覆盖旧结果，同时清空旧反馈与知识沉淀状态
            "final_fault_reason": None,
            "final_fault_category": None,
            "final_solution": None,
            "is_adopted": False,
            "knowledge_status": "raw",
        }
        try:
            diagnosis, created = RepairAIDiagnosis.objects.update_or_create(
                application_order=order,
                defaults=diagnosis_defaults,
            )
        except IntegrityError:
            # 并发创建冲突：记录已被其他请求创建，改为更新该记录
            diagnosis = RepairAIDiagnosis.objects.get(application_order=order)
            for k, v in diagnosis_defaults.items():
                setattr(diagnosis, k, v)
            diagnosis.save()
            created = False
        action = "创建" if created else "更新"
        logger.info(
            f"AI诊断任务完成：报修单 {order.code} -> {action}诊断记录 {diagnosis.id}"
            f"（设备：{machine_name}）"
        )
        return str(diagnosis.id)
    except Exception as e:
        logger.error(f"AI诊断任务失败（报修单 {order_id}）：{e}")
        raise


@shared_task
def sync_chroma_embeddings():
    """
    Chroma 向量同步任务（异步）：
    将故障原因数据和已被验证但未晋升的 AI 诊断数据转换为向量写入 Chroma：
    - fault_reason collection：全部未删除的故障原因（按 id upsert，幂等）
    - verified_diagnosis collection：knowledge_status=verified 的诊断记录（按 id upsert，幂等）
    """
    from aiGateway.chroma_store import (
        get_fault_reason_collection,
        get_verified_diagnosis_collection,
    )

    ai_client = OpenAIClient(get_config())

    # 1. 故障原因数据
    fault_col = get_fault_reason_collection()
    reason_count = 0
    for r in FaultReason.objects.filter(is_delete=False):
        text = " ".join(filter(None, [r.name, r.content, r.solution]))
        if not text:
            continue
        fault_col.upsert(
            ids=[str(r.id)],
            embeddings=[ai_client.embed(text)],
            documents=[text],
            metadatas=[{
                "name": r.name or "",
                "code": r.code or "",
                "fault_category_id": str(r.fault_category_id) if r.fault_category_id else "",
            }],
        )
        reason_count += 1

    # 2. 已验证未晋升的诊断数据
    diag_col = get_verified_diagnosis_collection()
    diag_count = 0
    for d in RepairAIDiagnosis.objects.filter(knowledge_status="verified"):
        text = " ".join(filter(None, [d.fault_reason, d.fault_category, d.solution]))
        if not text:
            continue
        diag_col.upsert(
            ids=[str(d.id)],
            embeddings=[ai_client.embed(text)],
            documents=[text],
            metadatas=[{
                "machine_name": d.machine_name or "",
                "machine_model": d.machine_model or "",
            }],
        )
        diag_count += 1

    logger.info(f"Chroma 同步完成：故障原因 {reason_count} 条，已验证诊断 {diag_count} 条")
    return {"fault_reason": reason_count, "verified_diagnosis": diag_count}
