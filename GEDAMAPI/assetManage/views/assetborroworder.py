from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from assetManage.models import *
# from flow.models import MyApprovals  # flow 模块已移除
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetborroworder_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = AssetBorrowOrder.objects.filter(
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
            #         approval__form_name="AssetBorrowing"
            #     ).values_list("approval_id", flat=True))
            #     & Q(approval__is_delete=False)
            #     & Q(approval__status__in=["submit", "ing", "refuse", "pass"])
            # )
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

    # status = request.json.get("approval_status")
    # if status:
    #     data_query = data_query.filter(
    #         approval__status=status
    #     )
    #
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
            "approval_id": item.approval_id,
            # "approval_status": item.approval.status,  # flow.ApprovalRecord 已移除
            "flow_initiator_id": item.flow_initiator.id if item.flow_initiator else None,
            "flow_initiator": item.flow_initiator.nickname if item.flow_initiator else None,
            "applicationDate": datetime.strftime(item.application_date, "%Y-%m-%d"),
            "borrow_pepole_id": item.borrow_pepole.id if item.borrow_pepole else None,
            "borrow_pepole_name": item.borrow_pepole.nickname if item.borrow_pepole else None,
            "borrow_status_id": item.borrow_status.id if item.borrow_status else None,
            "borrow_status_label": item.borrow_status.label if item.borrow_status else None,
            "description": item.description,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
            "borrow_time": datetime.strftime(item.borrow_time, "%Y-%m-%d %H:%M:%S") if item.borrow_time else None,
            "scheduled_return_time": datetime.strftime(item.scheduled_return_time, "%Y-%m-%d %H:%M:%S") if item.scheduled_return_time else None,
            "actual_return_time": datetime.strftime(item.actual_return_time, "%Y-%m-%d %H:%M:%S") if item.actual_return_time else None,
        }
        for item in Paginator(data_query, limit).get_page(page)
    ]

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })