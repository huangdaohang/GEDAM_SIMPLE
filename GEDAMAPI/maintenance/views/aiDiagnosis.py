"""
AI 诊断接口
根据故障申请记录 id 直接调用 AI 大模型推理，生成一条 AI 诊断记录（RepairAIDiagnosis）
"""
import logging

from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from maintenance.models import RepairApplicationOrder, RepairAIDiagnosis
from myutils.response import AjaxMsg

logger = logging.getLogger(__name__)


@require_http_methods(['POST'])
@csrf_exempt
def ai_diagnosis_by_order(request):
    """
    根据故障申请 id 直接调用 AI 诊断并生成诊断记录
    入参：{"id": 报修单ID}
    同步执行 AI 推理（复用 get_ai_diagnosis_opinion 任务函数），返回生成的诊断记录
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    order_id = request.json.get("id")
    if not order_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    try:
        order = RepairApplicationOrder.objects.get(
            id=order_id,
            company=request.user.company,
            is_delete=False,
        )
    except RepairApplicationOrder.DoesNotExist:
        return AjaxMsg(code=400, msg="报修单不存在")

    # 复用 AI 诊断任务函数（同步执行）
    from maintenance.tasks import get_ai_diagnosis_opinion

    try:
        diagnosis_id = get_ai_diagnosis_opinion(str(order.id))
    except Exception as e:
        logger.error(f"AI 诊断接口调用失败（报修单 {order.code}）：{e}")
        return AjaxMsg(code=500, msg=f"AI 诊断失败：{e}")

    if not diagnosis_id:
        return AjaxMsg(code=406, msg="未生成诊断记录（报修单已选择故障类别/原因）")

    diagnosis = RepairAIDiagnosis.objects.filter(id=diagnosis_id).first()
    if diagnosis is None:
        return AjaxMsg(code=500, msg="诊断记录生成异常")

    return AjaxMsg(data={
        "id": diagnosis.id,
        "fault_reason": diagnosis.fault_reason,
        "fault_category": diagnosis.fault_category,
        "solution": diagnosis.solution,
        "knowledge_status": diagnosis.knowledge_status,
    })
