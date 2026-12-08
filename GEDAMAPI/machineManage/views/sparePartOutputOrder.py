from django.utils import timezone
from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from organization.models import Company, Department, Workteam
from machineManage.models import *
# from flow.models import MyApprovals  # flow 模块已移除
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def spare_part_output_order_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = SparePartOutputOrder.objects.filter(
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
            #         approval__form_name="SparePartsOutbound"
            #     ).values_list("approval_id", flat=True))
            #     & Q(approval__is_delete=False)
            #     & Q(approval__status__in=["submit", "ing", "refuse", "pass"])
            # )
        )

    start_time = request.json.get("startTime") or None
    end_time = request.json.get("endTime") or None
    if start_time:
        if isinstance(start_time, str):
            try:
                start_time = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                try:
                    start_time = datetime.strptime(start_time, "%Y-%m-%d")
                except ValueError:
                    pass
        elif isinstance(start_time, datetime):
            pass
        if isinstance(start_time, datetime):
            data_query = data_query.filter(
                created_at__gte=start_time
            )
    if end_time:
        if isinstance(end_time, str):
            try:
                end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                try:
                    end_time = datetime.strptime(end_time, "%Y-%m-%d")
                except ValueError:
                    pass
        elif isinstance(end_time, datetime):
            pass
        if isinstance(end_time, datetime):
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

    output_type_id = request.json.get("output_type_id")
    if output_type_id:
        data_query = data_query.filter(
            output_type__id=output_type_id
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
    data_list = []
    comp_ids = []
    dept_ids = []
    wt_ids = []
    for item in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            # "approval_id": item.approval.id,  # flow.ApprovalRecord 已移除
            # "approval_status": item.approval.status,
            "output_type_id": item.output_type.id if item.output_type else None,
            "output_type_label": item.output_type.label if item.output_type else None,
            "flow_initiator_id": item.flow_initiator.id,
            "flow_initiator": item.flow_initiator.nickname,
            "utilization_people_id": item.utilization_people.id if item.utilization_people else None,
            "utilization_people_name": item.utilization_people.nickname if item.utilization_people else None,
            "applicationDate": datetime.strftime(item.application_date, "%Y-%m-%d"),
            "description": item.description,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
            "is_done": item.is_done,
            "output_time": datetime.strftime(item.output_time, "%Y-%m-%d %H:%M:%S") \
                if item.output_time else None,
            "utilization_organ_id": item.utilization_organ_id,
            "utilization_organ_type": item.utilization_organ_type,
        }
        data_list.append(data_i)
        if item.utilization_organ_type == "company":
            comp_ids.append(item.utilization_organ_id)
        elif item.utilization_organ_type == "department":
            dept_ids.append(item.utilization_organ_id)
        elif item.utilization_organ_type == "workteam":
            wt_ids.append(item.utilization_organ_id)
    
    comp_query = Company.objects.filter(id__in=comp_ids).all()
    comp_dict = {item.id: item.name for item in comp_query}
    dept_query = Department.objects.filter(id__in=dept_ids).all()
    dept_dict = {item.id: item.name for item in dept_query}
    wt_query = Workteam.objects.filter(id__in=wt_ids).all()
    wt_dict = {item.id: item.name for item in wt_query}

    for item in data_list:
        if item["utilization_organ_id"] is None:
            item["utilization_organ_name"] = None
            continue
        if item["utilization_organ_type"] == "company":
            item["utilization_organ_name"] = comp_dict.get(item["utilization_organ_id"], "未知")
        elif item["utilization_organ_type"] == "department":
            item["utilization_organ_name"] = dept_dict.get(item["utilization_organ_id"], "未知")
        elif item["utilization_organ_type"] == "workteam":
            item["utilization_organ_name"] = wt_dict.get(item["utilization_organ_id"], "未知")
        else:
            item["utilization_organ_name"] = "未知"

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def spare_part_output_detail_my_list(request):
    """
    查询备件出库明细列表
    筛选条件：出库申请人或领用人员是当前员工，且剩余数量大于0
    """
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = SparePartOutputDetail.objects.filter(
        Q(company=request.user.company)
        & Q(order__is_delete=False)
        & Q(order__is_done=True)
        & Q(spare_part__isnull=False)
        & Q(ramain_quantity__gt=0)
        & Q(
            Q(order__flow_initiator=request.user)
            | Q(order__utilization_people=request.user)
        )
    ).order_by("output_time")

    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_list = []
    for item in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": item.id,
            # "warehouse_id": item.warehouse.id if item.warehouse else None,  # warehouse.Warehouse 已移除
            # "warehouse_name": item.warehouse.name if item.warehouse else None,
            # "storage_location_id": item.storage_location.id if item.storage_location else None,  # warehouse.StorageLocation 已移除
            # "storage_location_name": item.storage_location.name if item.storage_location else None,
            # "storage_location_code": item.storage_location.code if item.storage_location else None,
            "spare_part_id": item.spare_part.id,
            "spare_part_name": item.spare_part.name,
            "spare_part_code": item.spare_part.code,
            "spare_part_model": item.spare_part.model,
            "spare_part_unit": item.spare_part.unit,
            "order_name": item.order.name if item.order else None,
            "order_code": item.order.code if item.order else None,
            "output_time": datetime.strftime(item.output_time, "%Y-%m-%d %H:%M:%S") if item.output_time else None,
            "quantity": item.quantity,
            "ramain_quantity": item.ramain_quantity,
        }
        data_list.append(data_i)

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })