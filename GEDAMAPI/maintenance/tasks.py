import logging

from celery import shared_task

from maintenance.models import RepairApplicationOrder, RepairTaskDraft

logger = logging.getLogger(__name__)


@shared_task
def generate_ai_repair_draft(order_id):
    """
    AI 维修工单草稿生成任务（异步）：
    根据报修单信息调用 AI 推理能力，判断故障具体原因和解决方案，
    生成/更新 AI 维修工单草稿（RepairTaskDraft）记录。
    """
    try:
        order = RepairApplicationOrder.objects.filter(
            id=order_id,
            is_delete=False,
        ).first()
        if not order:
            logger.warning(f"AI草稿任务：报修单 {order_id} 不存在或已删除，跳过")
            return None

        # TODO: 调用 AI 推理能力
        # 根据 order.description（故障现象描述）、资产信息等，
        # 推理出故障原因（匹配 FaultReason）与解决方案
        fault_reason = None  # 待 AI 推理后匹配故障原因档案
        solution = f"【AI占位】待接入 AI 推理后生成解决方案（报修单：{order.name}，描述：{order.description or '无'}）"

        draft, created = RepairTaskDraft.objects.update_or_create(
            application_order=order,
            defaults={
                "company": order.company,
                "fault_reason": fault_reason,
                "solution": solution,
                "is_adopted": False,
            }
        )
        action = "创建" if created else "更新"
        logger.info(f"AI草稿任务完成：报修单 {order.code} -> {action}草稿 {draft.id}")
        return str(draft.id)
    except Exception as e:
        logger.error(f"AI草稿任务失败（报修单 {order_id}）：{e}")
        raise
