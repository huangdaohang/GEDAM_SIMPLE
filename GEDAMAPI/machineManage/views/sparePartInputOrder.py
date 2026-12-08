from django.utils import timezone
from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from machineManage.models import *
# from flow.models import MyApprovals  # flow 模块已移除
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def spare_part_input_order_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = SparePartInputOrder.objects.filter(
        company=request.user.company,
        is_delete=False
    )

    if check_user_is_admin(request.user):
        pass
    else:
        data_query = data_query.filter(
            Q(flow_initiator=request.user)
            # | Q(  # flow.MyApprovals 已移除
            #     Q(approval__id__in=MyApprovals.objects.filter(
            #         user=request.user,
            #         approval__form_name="SparePartsStorage"
            #     ).values_list("approval_id", flat=True))
            #     & Q(approval__is_delete=False)
            #     & Q(approval__status__in=["submit", "ing", "refuse", "pass"])
            # )
        )

    start_time = request.json.get("startTime") or None
    end_time = request.json.get("endTime") or None
    if start_time:
        try:
            start_time = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            start_time = datetime.strftime(start_time, "%Y-%m-%d")
        data_query = data_query.filter(
            created_at__gte=start_time
        )
    if end_time:
        try:
            end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_time = datetime.strftime(end_time, "%Y-%m-%d")
            end_time += timedelta(days=1)
        data_query = data_query.filter(
            created_at__lte=end_time
        )
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
            # | Q(approval__title__icontains=name)  # flow.ApprovalRecord 已移除
        )

    # status = request.json.get("approval_status")  # flow.ApprovalRecord 已移除
    # if status:
    #     data_query = data_query.filter(
    #         approval__status=status
    #     )

    supplier_id = request.json.get("supplier_id")
    if supplier_id:
        data_query = data_query.filter(
            supplier__id=supplier_id
        )

    data_query = data_query.order_by("-created_at").distinct()
    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_list = [
        {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            # "approval_id": item.approval.id,  # flow.ApprovalRecord 已移除
            # "approval_status": item.approval.status,
            "input_type_id": item.input_type.id if item.input_type else None,
            "input_type_label": item.input_type.label if item.input_type else None,
            "supplier_id": item.supplier.id if item.supplier else None,
            "supplier": item.supplier.name if item.supplier else None,
            "flow_initiator_id": item.flow_initiator.id,
            "flow_initiator": item.flow_initiator.nickname,
            "applicationDate": datetime.strftime(item.application_date, "%Y-%m-%d"),
            "description": item.description,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
            "is_done": item.is_done,
            "input_time": datetime.strftime(item.input_time, "%Y-%m-%d %H:%M:%S") \
                if item.input_time else None,
        }
        for item in Paginator(data_query, limit).get_page(page)
    ]

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })