from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from organization.models import Company
from machineManage.models import SparePartAllotOrder
# from flow.models import MyApprovals  # flow 模块已移除
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def spare_part_allot_order_list(request):
    """备件调拨单列表查询"""
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = SparePartAllotOrder.objects.filter(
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
            #         approval__form_name="SparePartAllot"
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
            start_time = datetime.strptime(start_time, "%Y-%m-%d")
        data_query = data_query.filter(created_at__gte=start_time)
    if end_time:
        try:
            end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_time = datetime.strptime(end_time, "%Y-%m-%d")
            end_time += timedelta(days=1)
        data_query = data_query.filter(created_at__lte=end_time)

    # 筛选字段
    code = request.json.get("code")
    if code:
        data_query = data_query.filter(code__icontains=code)
    
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(name__icontains=name)

    # status = request.json.get("approval_status")  # flow.ApprovalRecord 已移除
    # if status:
    #     data_query = data_query.filter(
    #         approval__status=status
    #     )

    spare_part_id = request.json.get("spare_part_id")
    if spare_part_id:
        data_query = data_query.filter(spare_part__id=spare_part_id)

    # source_warehouse_id = request.json.get("source_warehouse_id")  # warehouse.Warehouse 已移除
    # if source_warehouse_id:
    #     data_query = data_query.filter(source_warehouse__id=source_warehouse_id)
    #
    # source_storage_location_id = request.json.get("source_storage_location_id")  # warehouse.StorageLocation 已移除
    # if source_storage_location_id:
    #     data_query = data_query.filter(source_storage_location__id=source_storage_location_id)
    #
    # target_warehouse_id = request.json.get("target_warehouse_id")  # warehouse.Warehouse 已移除
    # if target_warehouse_id:
    #     data_query = data_query.filter(target_warehouse__id=target_warehouse_id)
    #
    # target_storage_location_id = request.json.get("target_storage_location_id")  # warehouse.StorageLocation 已移除
    # if target_storage_location_id:
    #     data_query = data_query.filter(target_storage_location__id=target_storage_location_id)
    
    data_query = data_query.order_by('-created_at').distinct()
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
            "name": item.name,
            "code": item.code,
            "quantity": item.quantity,
            "description": item.description,
            "flow_initiator_id": item.flow_initiator.id,
            "flow_initiator": item.flow_initiator.nickname,
            "applicationDate": datetime.strftime(item.application_date, "%Y-%m-%d"),
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
            "is_done": item.is_done,
            "input_time": datetime.strftime(item.input_time, "%Y-%m-%d %H:%M:%S") \
                if item.input_time else None,
        }

        # 外键字段 - 备件
        if item.spare_part:
            data_i["spare_part_id"] = item.spare_part.id
            data_i["spare_part_code"] = item.spare_part.code
            data_i["spare_part_name"] = item.spare_part.name
            data_i["spare_part_model"] = item.spare_part.model
            data_i["spare_part_unit"] = item.spare_part.unit
            data_i["spare_part_price"] = item.spare_part.price
        else:
            data_i["spare_part_id"] = None
            data_i["spare_part_code"] = None
            data_i["spare_part_name"] = None
            data_i["spare_part_model"] = None
            data_i["spare_part_unit"] = None
            data_i["spare_part_price"] = None

        # 外键字段 - 源仓库（warehouse.Warehouse 已移除）
        # if item.source_warehouse:
        #     data_i["source_warehouse_id"] = item.source_warehouse.id
        #     data_i["source_warehouse_name"] = item.source_warehouse.name
        #     data_i["source_warehouse_code"] = item.source_warehouse.code
        # else:
        #     data_i["source_warehouse_id"] = None
        #     data_i["source_warehouse_name"] = None
        #     data_i["source_warehouse_code"] = None

        # 外键字段 - 源库位（warehouse.StorageLocation 已移除）
        # if item.source_storage_location:
        #     data_i["source_storage_location_id"] = item.source_storage_location.id
        #     data_i["source_storage_location_name"] = item.source_storage_location.name
        #     data_i["source_storage_location_code"] = item.source_storage_location.code
        # else:
        #     data_i["source_storage_location_id"] = None
        #     data_i["source_storage_location_name"] = None
        #     data_i["source_storage_location_code"] = None

        # 外键字段 - 目标仓库（warehouse.Warehouse 已移除）
        # if item.target_warehouse:
        #     data_i["target_warehouse_id"] = item.target_warehouse.id
        #     data_i["target_warehouse_name"] = item.target_warehouse.name
        #     data_i["target_warehouse_code"] = item.target_warehouse.code
        # else:
        #     data_i["target_warehouse_id"] = None
        #     data_i["target_warehouse_name"] = None
        #     data_i["target_warehouse_code"] = None

        # 外键字段 - 目标库位（warehouse.StorageLocation 已移除）
        # if item.target_storage_location:
        #     data_i["target_storage_location_id"] = item.target_storage_location.id
        #     data_i["target_storage_location_name"] = item.target_storage_location.name
        #     data_i["target_storage_location_code"] = item.target_storage_location.code
        # else:
        #     data_i["target_storage_location_id"] = None
        #     data_i["target_storage_location_name"] = None
        #     data_i["target_storage_location_code"] = None

        # 外键字段 - 审批记录（flow.ApprovalRecord 已移除）
        # if item.approval:
        #     data_i["approval_id"] = item.approval.id
        #     data_i["approval_status"] = item.approval.status
        #     data_i["approval_title"] = item.approval.title
        # else:
        #     data_i["approval_id"] = None
        #     data_i["approval_status"] = None
        #     data_i["approval_title"] = None

        data_list.append(data_i)

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })