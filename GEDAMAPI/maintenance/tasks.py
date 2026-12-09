import logging

from celery import shared_task

from aiGateway import FaultDiagnosisInput, diagnose_fault
from maintenance.models import (
    RepairApplicationOrder,
    RepairApplicationOrderDetail,
    RepairAIDiagnosis,
)

logger = logging.getLogger(__name__)


@shared_task
def get_ai_diagnosis_opinion(order_id):
    """
    获取 AI 诊断意见任务（异步）：
    报修单提交后，调用 AI 推理能力生成故障原因与解决方案，
    写入 AI 诊断记录（RepairAIDiagnosis），为后期 RAG 项目做数据沉淀。
    """
    try:
        order = RepairApplicationOrder.objects.filter(
            id=order_id,
            is_delete=False,
        ).first()
        if not order:
            logger.warning(f"AI诊断任务：报修单 {order_id} 不存在或已删除，跳过")
            return None

        # 任务仅在报修单首次创建保存（提交）时由信号触发，此处直接执行

        # 报修单已选择故障类别或故障原因，故障清晰可知，无需 AI 诊断
        if order.fault_category or order.fault_reason:
            logger.info(
                f"AI诊断任务：报修单 {order.code} 已选择故障类别/故障原因"
                f"（{order.fault_category.name if order.fault_category else '无'}"
                f"/{order.fault_reason.name if order.fault_reason else '无'}），无需 AI 诊断，跳过"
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

        diagnosis, created = RepairAIDiagnosis.objects.update_or_create(
            application_order=order,
            defaults={
                "company": order.company,
                "machine_name": machine_name,
                "machine_model": machine_model,
                "fault_reason": diagnosis_result.fault_reason,
                "fault_category": diagnosis_result.fault_category,
                "solution": diagnosis_result.solution,
                # 重新诊断时新结果直接覆盖旧结果，同时清空旧反馈与知识沉淀状态
                "final_fault_reason": None,
                "final_fault_category": None,
                "final_solution": None,
                "is_adopted": False,
                "knowledge_status": "raw",
            }
        )
        action = "创建" if created else "更新"
        logger.info(
            f"AI诊断任务完成：报修单 {order.code} -> {action}诊断记录 {diagnosis.id}"
            f"（设备：{machine_name}）"
        )
        return str(diagnosis.id)
    except Exception as e:
        logger.error(f"AI诊断任务失败（报修单 {order_id}）：{e}")
        raise
