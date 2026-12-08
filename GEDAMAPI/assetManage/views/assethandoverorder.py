from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from assetManage.models import *
# from flow.models import MyApprovals  # flow 模块已移除
from organization.models import Company, Department, Workteam
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assethandoverorder_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = AssetHandoverOrder.objects.filter(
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
            #         approval__form_name="HandoverApplication"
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

    data_list = []
    comp_ids = []
    dept_ids = []
    wt_ids = []
    for item in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "approval_id": item.approval_id,
            # "approval_status": item.approval.status,  # flow.ApprovalRecord 已移除
            "flow_initiator_id": item.flow_initiator.id,
            "flow_initiator": item.flow_initiator.nickname,
            "applicationDate": datetime.strftime(item.application_date, "%Y-%m-%d"),
            "utilization_people_id": item.utilization_people.id if item.utilization_people else None,
            "utilization_people_name": item.utilization_people.nickname if item.utilization_people else None,
            "description": item.description,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
            "handover_time": datetime.strftime(item.handover_time, "%Y-%m-%d %H:%M:%S") \
                if item.handover_time else None,
            "application_organ_id": item.application_organ_id,
            "application_organ_type": item.application_organ_type,
            "receive_organ_id": item.receive_organ_id,
            "receive_organ_type": item.receive_organ_type,
        }
        data_list.append(data_i)
        if item.application_organ_type == "company":
            comp_ids.append(item.application_organ_id)
        elif item.application_organ_type == "department":
            dept_ids.append(item.application_organ_id)
        elif item.application_organ_type == "workteam":
            wt_ids.append(item.application_organ_id)

        if item.receive_organ_type == "company":
            comp_ids.append(item.receive_organ_id)
        elif item.receive_organ_type == "department":
            dept_ids.append(item.receive_organ_id)
        elif item.receive_organ_type == "workteam":
            wt_ids.append(item.receive_organ_id)

    comp_query = Company.objects.filter(id__in=comp_ids).all()
    comp_dict = {item.id: item.name for item in comp_query}
    dept_query = Department.objects.filter(id__in=dept_ids).all()
    dept_dict = {item.id: item.name for item in dept_query}
    wt_query = Workteam.objects.filter(id__in=wt_ids).all()
    wt_dict = {item.id: item.name for item in wt_query}

    for item in data_list:
        if item["application_organ_id"] is None:
            item["application_organ_name"] = None
        if item["receive_organ_id"] is None:
            item["receive_organ_name"] = None
        
        if item["application_organ_type"] == "company":
            item["application_organ_name"] = comp_dict.get(item["application_organ_id"], "未知")
        elif item["application_organ_type"] == "department":
            item["application_organ_name"] = dept_dict.get(item["application_organ_id"], "未知")
        elif item["application_organ_type"] == "workteam":
            item["application_organ_name"] = wt_dict.get(item["application_organ_id"], "未知")
        else:
            item["application_organ_name"] = "未知"

        if item["receive_organ_type"] == "company":
            item["receive_organ_name"] = comp_dict.get(item["receive_organ_id"], "未知")
        elif item["receive_organ_type"] == "department":
            item["receive_organ_name"] = dept_dict.get(item["receive_organ_id"], "未知")
        elif item["receive_organ_type"] == "workteam":
            item["receive_organ_name"] = wt_dict.get(item["receive_organ_id"], "未知")
        else:
            item["receive_organ_name"] = "未知"

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })