from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from maintenance.models import RepairTaskMaterial, RepairTask, RepairApplicationOrder
from machineManage.models import SparePart
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def spare_part_used_list(request):
    """备件使用明细列表查询"""
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = RepairTaskMaterial.objects.filter(
        company=request.user.company
    )
    
    # # 管理员可查看当前公司及上下级公司的数据
    # if check_user_is_admin(request.user):
    #     if request.user.company.parent is not None:
    #         data_query = data_query.filter(
    #             Q(company=request.user.company)
    #             | Q(company__parent=request.user.company)
    #             | Q(company=request.user.company.parent)
    #         )
    #     else:
    #         data_query = data_query.filter(
    #             Q(company=request.user.company)
    #             | Q(company__parent=request.user.company)
    #         )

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
    spare_part_id = request.json.get("spare_part_id")
    if spare_part_id:
        data_query = data_query.filter(spare_part__id=spare_part_id)

    spare_part_code = request.json.get("spare_part_code")
    if spare_part_code:
        data_query = data_query.filter(spare_part__code__icontains=spare_part_code)

    spare_part_name = request.json.get("spare_part_name")
    if spare_part_name:
        data_query = data_query.filter(spare_part__name__icontains=spare_part_name)
    
    repair_task_id = request.json.get("repair_task_id")
    if repair_task_id:
        data_query = data_query.filter(repair_task__id=repair_task_id)

    repair_task_name = request.json.get("repair_task_name")
    if repair_task_name:
        data_query = data_query.filter(repair_task__name__icontains=repair_task_name)

    asset_id = request.json.get("asset_id")
    if asset_id:
        data_query = data_query.filter(asset__id=asset_id)

    asset_code = request.json.get("asset_code")
    if asset_code:
        data_query = data_query.filter(asset__code__icontains=asset_code)

    asset_name = request.json.get("asset_name")
    if asset_name:
        data_query = data_query.filter(asset__name__icontains=asset_name)

    machine_id = request.json.get("machine_id")
    if machine_id:
        data_query = data_query.filter(
            asset__id=machine_id,
            asset_is_machine=True,
        )

    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = data_query.order_by('-repair_task__end_time')
    data_list = []
    for item in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": item.id,
            "quantity": item.quantity,
            "description": item.description,
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
        }

        # 资产名称
        if item.asset:
            data_i["asset_id"] = item.asset.id
            data_i["asset_name"] = item.asset.name
            data_i["asset_code"] = item.asset.code
        else:
            data_i["asset_id"] = None
            data_i["asset_name"] = None
            data_i["asset_code"] = None

        # 备件信息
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

        # 维修工单信息
        if item.repair_task:
            data_i["repair_task_id"] = item.repair_task.id
            data_i["repair_task_code"] = item.repair_task.code
            data_i["repair_task_name"] = item.repair_task.name
            data_i["repair_task_start_time"] = datetime.strftime(item.repair_task.start_time, "%Y-%m-%d %H:%M:%S") if item.repair_task.start_time else None
            data_i["repair_task_end_time"] = datetime.strftime(item.repair_task.end_time, "%Y-%m-%d %H:%M:%S") if item.repair_task.end_time else None
            
            # 维修工单执行人
            if item.repair_task.excutor:
                data_i["repair_task_excutor_id"] = item.repair_task.excutor.id
                data_i["repair_task_excutor_name"] = item.repair_task.excutor.nickname
            else:
                data_i["repair_task_excutor_id"] = None
                data_i["repair_task_excutor_name"] = None
    
        else:
            data_i["repair_task_id"] = None
            data_i["repair_task_code"] = None
            data_i["repair_task_name"] = None
            data_i["repair_task_start_time"] = None
            data_i["repair_task_end_time"] = None
            data_i["repair_task_excutor_id"] = None
            data_i["repair_task_excutor_name"] = None
        data_list.append(data_i)

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })