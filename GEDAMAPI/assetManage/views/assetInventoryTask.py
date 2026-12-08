from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from baseinfo.models import ValueDictItem, ValueDict, AssetStatus, AssetCategory
# from warehouse.models import Address, Warehouse  # warehouse 模块已移除
from assetManage.models import *
from organization.models import Company, Department, Workteam
from customAuth.models import User
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin
# from myutils.about_asset_tools import generate_inventory_details, add_asset_record  # 源文件已随完整项目移除


# 资产盘点任务增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetinventorytask_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    # 检查用户是否有盘点任务相关权限
    has_inventory_permission = request.user.has_perm(perm_code='inventoryTask.add') or request.user.has_perm(perm_code='inventory.edit')
    
    if check_user_is_admin(request.user) or has_inventory_permission:
        # 管理员或有权限的用户可以看到所有任务
        data_query = AssetInventoryTask.objects.filter(
            company=request.user.company,
            is_delete=False,
            is_template=False,
        )
    else:
        # 普通用户只能看到自己负责或参与的盘点任务
        data_query = AssetInventoryTask.objects.filter(
            Q(company=request.user.company)
            & Q(is_delete=False)
            & Q(is_template=False)
            & Q(
                Q(
                    # 自己负责的
                    id__in=AssetInventoryTaskManager.objects.filter(
                        manager=request.user,
                    ).values_list('inventory_task__id', flat=True)
                )
                | Q(
                    # 自己参与的
                    id__in=AssetInventoryPersonnel.objects.filter(
                        personnel=request.user,
                    ).values_list('inventory_task__id', flat=True)
                )
                # 全员参与的
                | Q(all_personnel=True)
            )
        )

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            name__icontains=name
        )
    
    task_status_id = request.json.get("task_status_id")
    if task_status_id:
        data_query = data_query.filter(task_status__id=task_status_id)

    start_time = request.json.get("start_time")
    end_time = request.json.get("end_time")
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
        data_query = data_query.filter(created_at__lte=end_time)

    is_done = request.json.get("is_done")
    if type(is_done) == bool:
        if is_done:
            data_query = data_query.filter(
                task_status__value="done"
            )
        else:
            data_query = data_query.filter(
                task_status__value__in=["not_start", "ing"]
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
    task_ids = []
    for task in Paginator(data_query, limit).get_page(page):
        task_ids.append(task.id)
        data_i = {
            "id": task.id,
            "name": task.name,
            "code": task.code,
            "company_id": task.company.id if task.company else None,
            "company_name": task.company.name if task.company else None,
            "task_status_id": task.task_status.id if task.task_status else None,
            "task_status_label": task.task_status.label if task.task_status else None,
            "all_personnel": task.all_personnel,
            "start_time": datetime.strftime(task.start_time, '%Y-%m-%d %H:%M:%S') if task.start_time else None,
            "end_time": datetime.strftime(task.end_time, '%Y-%m-%d %H:%M:%S') if task.end_time else None,
            "description": task.description,
            "created_at": datetime.strftime(task.created_at, '%Y-%m-%d %H:%M:%S'),
            "updated_at": datetime.strftime(task.updated_at, '%Y-%m-%d %H:%M:%S') \
                if task.updated_at else None,
            # 负责人
            "managers": [],
            # 盘点人员
            "personnel": [],
            "wait_count": task.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="wait"
            ).count(),
            "done_count": task.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="done"
            ).count(),
            "fault_count": task.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="fault"
            ).count(),
            "surplus_count": task.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="surplus"
            ).count(),
            "loss_count": task.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="loss"
            ).count(),
        }
        data_list.append(data_i)
    
    # 批量查询相关数据
    # 负责人
    managers = AssetInventoryTaskManager.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('manager').all()
    manager_dict = {}
    for m in managers:
        if m.inventory_task_id not in manager_dict:
            manager_dict[m.inventory_task_id] = []
        manager_dict[m.inventory_task_id].append({
            "id": m.manager.id,
            "name": m.manager.nickname,
        })
    
    # 盘点人员
    personnel_list = AssetInventoryPersonnel.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('personnel').all()
    personnel_dict = {}
    for p in personnel_list:
        if p.inventory_task_id not in personnel_dict:
            personnel_dict[p.inventory_task_id] = []
        personnel_dict[p.inventory_task_id].append({
            "id": p.personnel.id,
            "name": p.personnel.nickname,
        })
    
    # 购置日期范围
    purchase_ranges = AssetInventoryPurchaseDateRange.objects.filter(
        inventory_task_id__in=task_ids
    ).all()
    purchase_dict = {}
    for pr in purchase_ranges:
        purchase_dict[pr.inventory_task_id] = {
            "start_date": datetime.strftime(pr.start_date, '%Y-%m-%d') if pr.start_date else None,
            "end_date": datetime.strftime(pr.end_date, '%Y-%m-%d') if pr.end_date else None
        }

    # 资产状态范围
    status_ranges = AssetInventoryStatusRange.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('assetstatus').all()
    status_dict = {}
    for sr in status_ranges:
        if sr.inventory_task_id not in status_dict:
            status_dict[sr.inventory_task_id] = []
        status_dict[sr.inventory_task_id].append({
            "id": sr.assetstatus.id,
            "name": sr.assetstatus.name
        })
    
    # 资产所属公司范围
    company_ranges = AssetInventoryCompanyRange.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('company').all()
    company_dict = {}
    for cr in company_ranges:
        if cr.inventory_task_id not in company_dict:
            company_dict[cr.inventory_task_id] = []
        company_dict[cr.inventory_task_id].append({
            "id": cr.company.id,
            "name": cr.company.name
        })

    # 资产使用组织范围
    organ_ranges = AssetInventoryOrganRange.objects.filter(
        inventory_task_id__in=task_ids
    ).all()
    organ_dict = {}
    for org in organ_ranges:
        if org.inventory_task_id not in organ_dict:
            organ_dict[org.inventory_task_id] = []
        organ_name = ""
        if org.utilization_organ_type == "company":
            try:
                company = Company.objects.get(id=org.utilization_organ_id)
                organ_name = company.name
            except Company.DoesNotExist:
                organ_name = "未知"
        elif org.utilization_organ_type == "department":
            try:
                dept = Department.objects.get(id=org.utilization_organ_id)
                organ_name = dept.name
            except Department.DoesNotExist:
                organ_name = "未知"
        elif org.utilization_organ_type == "workteam":
            try:
                wt = Workteam.objects.get(id=org.utilization_organ_id)
                organ_name = wt.name
            except Workteam.DoesNotExist:
                organ_name = "未知"
        organ_dict[org.inventory_task_id].append({
            "utilization_organ_id": org.utilization_organ_id,
            "utilization_organ_type": org.utilization_organ_type,
            "utilization_organ_name": organ_name
        })

    # 资产保管人范围
    holder_ranges = AssetInventoryHolderRange.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('holder').all()
    holder_dict = {}
    for hr in holder_ranges:
        if hr.inventory_task_id not in holder_dict:
            holder_dict[hr.inventory_task_id] = []
        holder_dict[hr.inventory_task_id].append({
            "id": hr.holder.id,
            "nickname": hr.holder.nickname,
        })
    
    # 资产分类范围
    category_ranges = AssetInventoryCategoryRange.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('category').all()
    category_dict = {}
    for cr in category_ranges:
        if cr.inventory_task_id not in category_dict:
            category_dict[cr.inventory_task_id] = []
        category_dict[cr.inventory_task_id].append({
            "id": cr.category.id,
            "name": cr.category.name
        })
    
    # 资产存放位置范围
#     address_ranges = AssetInventoryAddressRange.objects.filter(
#         inventory_task_id__in=task_ids
#     ).select_related('address').all()
    address_dict = {}
#     for ar in address_ranges:
#         if ar.inventory_task_id not in address_dict:
#             address_dict[ar.inventory_task_id] = []
#         address_dict[ar.inventory_task_id].append({
#             "id": ar.address.id,
#             "name": ar.address.full_name
#         })
    
    # 仓库范围
#     warehouse_ranges = AssetInventoryWarehouseRange.objects.filter(
#         inventory_task_id__in=task_ids
#     ).select_related('warehouse').all()
    warehouse_dict = {}
#     for wr in warehouse_ranges:
#         if wr.inventory_task_id not in warehouse_dict:
#             warehouse_dict[wr.inventory_task_id] = []
#         warehouse_dict[wr.inventory_task_id].append({
#             "id": wr.warehouse.id,
#             "name": wr.warehouse.full_name
#         })

    # 组装返回数据
    for data_i in data_list:
        managers = manager_dict.get(task.id, [])
        data_i["manager_ids"] = [m["id"] for m in managers]
        data_i["managers"] = managers
        personnel = personnel_dict.get(task.id, [])
        data_i["personnel_ids"] = [p["id"] for p in personnel]
        data_i["personnel"] = personnel
        purchase_date_range =  purchase_dict.get(task.id, {})
        if purchase_date_range:
            data_i["purchase_start_date"] = purchase_date_range.get("start_date")
            data_i["purchase_end_date"] = purchase_date_range.get("end_date")
        assetstatuses = status_dict.get(task.id, [])
        data_i["assetstatus_ids"] = [s["id"] for s in assetstatuses]
        data_i["assetstatuses"] = assetstatuses
        asset_companys = company_dict.get(task.id, [])
        data_i["assetcompany_ids"] = [c["id"] for c in asset_companys]
        data_i["asset_companys"] = asset_companys
        utilization_organs = organ_dict.get(task.id, [])
        data_i["utilization_organ_ids"] = [o["utilization_organ_id"] for o in utilization_organs]
        data_i["utilization_organs"] = utilization_organs
        asset_managers = holder_dict.get(task.id, [])
        data_i["asset_manager_ids"] = [m["id"] for m in asset_managers]
        data_i["asset_managers"] = asset_managers
        assetcategorys = category_dict.get(task.id, [])
        data_i["assetcategory_ids"] = [c["id"] for c in assetcategorys]
        data_i["assetcategorys"] = assetcategorys
        # addresses = address_dict.get(task.id, [])  # warehouse.Address 已移除
        # data_i["address_ids"] = [a["id"] for a in addresses]
        # data_i["addresses"] = addresses
        # warehouses = warehouse_dict.get(task.id, [])  # warehouse.Warehouse 已移除
        # data_i["warehouse_ids"] = [w["id"] for w in warehouses]
        # data_i["warehouses"] = warehouses

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_add(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    default_args = {
        "created_by": request.user.id
    }

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的数据")
        else:
            default_args["company"] = request.user.company
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(
                    id=request.json.get("company_id"),
                    is_delete=False,
                )
            except Company.DoesNotExist:
                return AjaxMsg(code=406, msg="公司不存在")
            else:
                default_args["company"] = company
                del request.json["company_id"]
        else:
            default_args["company"] = request.user.company

    try:
        task_status_dict = ValueDict.objects.get(
            company=default_args["company"],
            is_delete=False,
            code="task_status"
        )
        default_args["task_status"] = ValueDictItem.objects.get(
            value_dict=task_status_dict,
            value="not_start"
        )
    except ValueDict.DoesNotExist:
        task_status_dict = ValueDict.objects.create(
            company=default_args["company"],
            is_delete=False,
            name="任务状态",
            code="task_status"
        )
        default_args["task_status"] = ValueDictItem.objects.create(
            value_dict=task_status_dict,
            label="未开始",
            value="not_start"
        )
    except ValueDictItem.DoesNotExist:
        task_status_dict = ValueDict.objects.get(
            company=default_args["company"],
            is_delete=False,
            code="task_status"
        )
        default_args["task_status"] = ValueDictItem.objects.create(
            value_dict=task_status_dict,
            label="未开始",
            value="not_start"
        )

    # 提取盘点范围相关字段（不属于盘点任务表的字段）
    inventory_data = {}
    inventory_fields = [
        "manager_ids",
        "personnel_ids",
        "purchase_start_date",
        "purchase_end_date",
        "assetstatus_ids",
        "asset_company_ids",
        "asset_manager_ids",
        "utilization_organ_ids",
        "utilization_people_ids",
        "assetcategory_ids",
# "address_ids",  # warehouse.Address 已移除
# "warehouse_ids",  # warehouse.Warehouse 已移除
    ]
    
    for field in inventory_fields:
        if field in request.json:
            inventory_data[field] = request.json.pop(field)
    
    # 合并盘点任务表字段
    try:
        args = default_args | request.json
    except Exception as e:
        return AjaxMsg(code=500, msg=f"参数合并失败：{e}")
    
    try:
        with transaction.atomic():
            task = AssetInventoryTask.objects.create(**args)
            
            # 处理盘点范围数据并生成盘点明细
            # asset_count = generate_inventory_details(task, inventory_data)  # myutils.about_asset_tools 已移除
            asset_count = 0
            
            # 记录日志
            AssetInventoryLog.objects.create(
                company=task.company,
                inventory_task=task,
                operate_content=f"创建盘点任务：{task.name}",
                operation_person=request.user,
                log_note=f"盘点任务创建成功，共生成盘点明细数量：{asset_count}"
            )
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")
    
    return AjaxMsg(data={"id": task.id})

@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        task = AssetInventoryTask.objects.get(
            id=request.json.get("id"),
            is_delete=False,
        )
    except AssetInventoryTask.DoesNotExist:
        return AjaxMsg(code=400, msg="盘点任务不存在")

    if not request.user.is_superuser:
        if task.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的数据")

    if request.json.get("company_id"):
        try:
            company = Company.objects.get(
                id=request.json.get("company_id"),
                is_delete=False,
            )
        except Company.DoesNotExist:
            return AjaxMsg(code=400, msg="公司不存在")
        else:
            task.company = company
            del request.json["company_id"]

    if request.json.get("task_status_id"):
        try:
            task_status = ValueDictItem.objects.get(
                id=request.json.get("task_status_id"),
            )
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=400, msg="任务状态不存在")
        else:
            task.task_status = task_status
            del request.json["task_status_id"]

    # 处理时间字段
    if request.json.get("start_time"):
        try:
            task.start_time = datetime.strptime(request.json.get("start_time"), "%Y-%m-%d %H:%M:%S")
        except ValueError:
            try:
                task.start_time = datetime.strptime(request.json.get("start_time"), "%Y-%m-%d")
            except ValueError:
                return AjaxMsg(code=406, msg="开始时间格式错误")
        del request.json["start_time"]
    
    if request.json.get("end_time"):
        try:
            task.end_time = datetime.strptime(request.json.get("end_time"), "%Y-%m-%d %H:%M:%S")
        except ValueError:
            try:
                task.end_time = datetime.strptime(request.json.get("end_time"), "%Y-%m-%d")
            except ValueError:
                return AjaxMsg(code=406, msg="结束时间格式错误")
        del request.json["end_time"]

    # 提取盘点范围相关字段（不属于盘点任务表的字段）
    inventory_data = {}
    inventory_fields = [
        "manager_ids",
        "personnel_ids",
        "purchase_start_date",
        "purchase_end_date",
        "assetstatus_ids",
        "asset_company_ids",
        "asset_manager_ids",
        "utilization_organ_ids",
        "utilization_people_ids",
        "assetcategory_ids",
# "address_ids",  # warehouse.Address 已移除
# "warehouse_ids",  # warehouse.Warehouse 已移除
    ]
    
    for field in inventory_fields:
        if field in request.json:
            inventory_data[field] = request.json.pop(field)

    try:
        with transaction.atomic():
            # 更新基本信息
            task.name = request.json.get("name")
            task.code = request.json.get("code")
            task.all_personnel = request.json.get("all_personnel")
            task.description = request.json.get("description")
            task.updated_by = request.user.id
            task.save()
            
            # 重新生成盘点明细
            # generate_inventory_details(task, inventory_data)  # myutils.about_asset_tools 已移除
            
            # 记录日志
            AssetInventoryLog.objects.create(
                company=task.company,
                inventory_task=task,
                operate_content=f"修改盘点任务：{task.name}",
                operation_person=request.user,
                log_note=f"盘点任务修改成功，重新生成盘点明细"
            )
            
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    if request.user.is_superuser:
        tasks = AssetInventoryTask.objects.filter(id__in=id)
    else:
        tasks = AssetInventoryTask.objects.filter(
            Q(id__in=id)
            & Q(company=request.user.company)
        )
    
    if tasks.count() != len(id):
        return AjaxMsg(code=406, msg="只能删除当前用户所属公司的数据")
    
    try:
        with transaction.atomic():
            for task in tasks:
                # 记录日志
                AssetInventoryLog.objects.create(
                    company=task.company,
                    inventory_task=task,
                    operate_content=f"删除盘点任务：{task.name}",
                    operation_person=request.user,
                    log_note=f"盘点任务已删除"
                )
                task.is_delete = True
                task.save()
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_cancel(request):
    """
    撤销盘点任务
    只有未开始的任务才能被撤销
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    task_ids = request.json.get("task_id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(task_ids) != list:
        task_ids = [task_ids]
    
    if request.user.is_superuser:
        tasks = AssetInventoryTask.objects.filter(id__in=task_ids)
    else:
        tasks = AssetInventoryTask.objects.filter(
            Q(id__in=task_ids)
            & Q(company=request.user.company)
        )
    
    if tasks.count() != len(task_ids):
        return AjaxMsg(code=406, msg="只能撤销当前用户所属公司的数据")
    
    tasks = tasks.filter(task_status__value="not_start")
    if tasks.count() != len(task_ids):
        return AjaxMsg(code=406, msg="只有未开始的任务才能被撤销")
    
    try:
        task_status_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="task_status"
        )
        cancel_status = ValueDictItem.objects.get(
            value_dict=task_status_dict,
            value="cancel"
        )
    except ValueDict.DoesNotExist:
        task_status_dict = ValueDict.objects.create(
            company=request.user.company,
            is_delete=False,
            name="任务状态",
            code="task_status"
        )
        cancel_status = ValueDictItem.objects.create(
            value_dict=task_status_dict,
            label="取消",
            value="cancel"
        )
    except ValueDictItem.DoesNotExist:
        task_status_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="task_status"
        )
        cancel_status = ValueDictItem.objects.create(
            value_dict=task_status_dict,
            label="取消",
            value="cancel"
        )
    
    try:
        with transaction.atomic():
            for task in tasks:
                # 记录日志
                AssetInventoryLog.objects.create(
                    company=task.company,
                    inventory_task=task,
                    operate_content=f"撤销盘点任务：{task.name}",
                    operation_person=request.user,
                    log_note=f"盘点任务已撤销"
                )
                # 软删除
                task.task_status = cancel_status
                task.save()
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"撤销失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetinventorytask_selects(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    name = request.json.get("name")
    
    if request.user.is_superuser:
        if name:
            data_query = AssetInventoryTask.objects.filter(
                Q(is_delete=False)
                & Q(
                    Q(name__icontains=name)
                    | Q(code__icontains=name)
                )
            )
        else:
            data_query = AssetInventoryTask.objects.filter(
                is_delete=False
            )
    else:
        if name:
            data_query = AssetInventoryTask.objects.filter(
                Q(is_delete=False)
                & Q(company=request.user.company)
                & Q(
                    Q(name__icontains=name)
                    | Q(code__icontains=name)
                )
            )
        else:
            data_query = AssetInventoryTask.objects.filter(
                Q(is_delete=False)
                & Q(company=request.user.company)
            )

    data_query = data_query.order_by("-created_at").all()
    
    result_data = []
    for task in data_query:
        data_i = {
            "id": task.id,
            "name": task.name,
            "task_status_id": task.task_status.id if task.task_status else None,
            "task_status_label": task.task_status.label if task.task_status else None
        }
        result_data.append(data_i)
    return AjaxMsg(data=result_data)

# 根据盘点任务id获取盘点明细
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetinventorytask_detail_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)
    
    task_id = request.json.get("task_id")
    if not task_id:
        return AjaxMsg(code=400, msg="缺少参数task_id")
    
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    try:
        task = AssetInventoryTask.objects.get(
            id=task_id,
            is_delete=False
        )
    except AssetInventoryTask.DoesNotExist:
        return AjaxMsg(code=400, msg="盘点任务不存在")
    
    if not request.user.is_superuser and task.company != request.user.company:
        return AjaxMsg(code=406, msg="无权限访问该任务")
    
    data_query = AssetInventoryDetail.objects.filter(
        inventory_task=task
    )
    
    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "count": {
                "wait_count":0,
                "done_count":0,
                "fault_count":0,
                "surplus_count":0,
                "loss_count":0,
            },
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    result = {
        "count": {
            "wait_count": data_query.filter(
                inventory_status__value="wait"
            ).count(),
            "done_count": data_query.filter(
                inventory_status__value="done"
            ).count(),
            "fault_count": data_query.filter(
                inventory_status__value="fult"
            ).count(),
            "surplus_count": data_query.filter(
                inventory_status__value="surplus"
            ).count(),
            "loss_count": data_query.filter(
                inventory_status__value="loss"
            ).count(),
        },
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    }

    # 筛选条件
    inventory_status_id = request.json.get("inventory_status_id")
    if inventory_status_id:
        data_query = data_query.filter(inventory_status_id=inventory_status_id)

    status = request.json.get("status")
    if status:
        data_query = data_query.filter(
            inventory_status__value=status
        )

    data_query = data_query.order_by("-inventory_time", "asset__created_at")

    # 组装返回数据
    data_list = []
    detail_ids = []
    asset_ids = []
    for detail in Paginator(data_query, limit).get_page(page):
        detail_ids.append(detail.id)
        asset = detail.asset
        asset_ids.append(asset.id)
        # asset数据
        asset_data = {
            "id": asset.id,
            "name": asset.name,
            "code": asset.code,
            "sequence_number": asset.sequence_number,
            "assetstatus_id": asset.assetstatus.id if asset.assetstatus else None,
            "assetstatus_name": asset.assetstatus.name if asset.assetstatus else None,
            "rfid": asset.rfid,
            "description": asset.description,
            "asset_from_id": asset.asset_from.id if asset.asset_from else None,
            "asset_from_label": asset.asset_from.label if asset.asset_from else None,
            "model": asset.model,
            "unit": asset.unit,
            "process_status": "draft" if asset.is_draft else "done",
            "asset_value_level": asset.asset_value_level,
            "detail_address": asset.detail_address,
            "created_at": datetime.strftime(asset.created_at, "%Y-%m-%d %H:%M:%S"),
            "company_id": asset.company.id,
            "company_name": asset.company.name,
        }
        
        # 外键字段
        # if asset.iteminformation:  # warehouse.ItemInformation 已移除
        #     asset_data["iteminformation_id"] = asset.iteminformation.id
        #     asset_data["iteminformation_name"] = asset.iteminformation.name
        # else:
        #     asset_data["iteminformation_id"] = None
        #     asset_data["iteminformation_name"] = None
        
        if asset.assetcategory:
            asset_data["assetcategory_id"] = asset.assetcategory.id
            asset_data["assetcategory_name"] = asset.assetcategory.name
        else:
            asset_data["assetcategory_id"] = None
            asset_data["assetcategory_name"] = None
        
        if asset.assetvendor:
            asset_data["assetvendor_id"] = asset.assetvendor.id
            asset_data["assetvendor_name"] = asset.assetvendor.name
        else:
            asset_data["assetvendor_id"] = None
            asset_data["assetvendor_name"] = None
        
        if asset.assetbrand:
            asset_data["assetbrand_id"] = asset.assetbrand.id
            asset_data["assetbrand_name"] = asset.assetbrand.name
        else:
            asset_data["assetbrand_id"] = None
            asset_data["assetbrand_name"] = None
        
#         if asset.address:
#             asset_data["address_id"] = asset.address.id
#             asset_data["address_name"] = asset.address.name
#         else:
#             asset_data["address_id"] = None
#             asset_data["address_name"] = None
#         
#         if asset.storagelocation:
#             asset_data["storagelocation_id"] = asset.storagelocation.id
#             asset_data["storagelocation_code"] = f"{asset.storagelocation.warehouse.name}({asset.storagelocation.code})"
#         else:
#             asset_data["storagelocation_id"] = None
#             asset_data["storagelocation_code"] = None
        
        data_i = {
            "id": detail.id,
            "inventory_task_id": detail.inventory_task.id,
            "asset": asset_data,
            "inventory_status_id": detail.inventory_status.id if detail.inventory_status else None,
            "inventory_status_label": detail.inventory_status.label if detail.inventory_status else None,
            "inventory_time": datetime.strftime(detail.inventory_time, '%Y-%m-%d %H:%M:%S') if detail.inventory_time else None,
            "inventory_personnel_id": detail.inventory_personnel.id if detail.inventory_personnel else None,
            "inventory_personnel_name": detail.inventory_personnel.nickname if detail.inventory_personnel else None,
            "inventory_note": detail.inventory_note,
        }
        data_list.append(data_i)

    # 批量查询盘点明细图片
    images_query = AssetInventoryDetailImage.objects.filter(
        inventory_detail_id__in=detail_ids
    ).all()
    images_dict = {}
    for img in images_query:
        if img.inventory_detail.id not in images_dict:
            images_dict[img.inventory_detail.id] = []
        images_dict[img.inventory_detail.id].append({
            "name": img.name,
            "url": img.url
        })

    # 批量查询资产相关数据
    # 资产文件
    file_query = AssetFile.objects.filter(
        asset_id__in=asset_ids
    ).all()
    file_dict = {}
    for file in file_query:
        if file.asset_id not in file_dict:
            file_dict[file.asset_id] = []
        file_dict[file.asset_id].append({
            "name": file.name,
            "url": file.url
        })

    # 资产图片
    img_query = AssetImage.objects.filter(
        asset_id__in=asset_ids
    ).all()
    img_dict = {}
    for img in img_query:
        if img.asset_id not in img_dict:
            img_dict[img.asset_id] = []
        img_dict[img.asset_id].append({
            "name": img.name,
            "url": img.url
        })
    
    # 维保信息
    mainten_query = AssetMaintenanceInfo.objects.filter(
        asset_id__in=asset_ids
    ).all()
    mainten_dict = {
        mainten.asset_id: mainten for mainten in mainten_query
    }
    
    # 财务信息
    finance_query = AssetFinancialInfo.objects.filter(
        asset_id__in=asset_ids
    ).all()
    finance_dict = {
        finance.asset_id: finance for finance in finance_query
    }
    
    # 使用组织
    use_organ_dict = {}
    use_comp_query = AssetUtilizationCompany.objects.filter(
        asset_id__in=asset_ids,
        is_ing=True
    ).all()
    for use_comp in use_comp_query:
        if use_comp.asset_id not in use_organ_dict:
            use_organ_dict[use_comp.asset_id] = []
        use_organ_dict[use_comp.asset_id].append({
            "id": use_comp.company.id,
            "name": use_comp.company.name,
            "type": "company"
        })
    
    use_dept_query = AssetUtilizationDepartment.objects.filter(
        asset_id__in=asset_ids,
        is_ing=True
    ).all()
    for use_dept in use_dept_query:
        if use_dept.asset_id not in use_organ_dict:
            use_organ_dict[use_dept.asset_id] = []
        use_organ_dict[use_dept.asset_id].append({
            "id": use_dept.department.id,
            "name": use_dept.department.name,
            "type": "department"
        })
    
    use_wt_query = AssetUtilizationWorkteam.objects.filter(
        asset_id__in=asset_ids,
        is_ing=True
    ).all()
    for use_wt in use_wt_query:
        if use_wt.asset_id not in use_organ_dict:
            use_organ_dict[use_wt.asset_id] = []
        use_organ_dict[use_wt.asset_id].append({
            "id": use_wt.workteam.id,
            "name": use_wt.workteam.name,
            "type": "workteam"
        })
    
    # 使用人员
    use_people_query = AssetUtilizationPeople.objects.filter(
        asset_id__in=asset_ids,
        is_ing=True
    ).all()
    use_people_dict = {}
    for use_people in use_people_query:
        if use_people.asset_id not in use_people_dict:
            use_people_dict[use_people.asset_id] = []
        use_people_dict[use_people.asset_id].append({
            "id": use_people.user.id,
            "name": use_people.user.nickname
        })
    
    # 管理人员
    manager_query = AssetManager.objects.filter(
        asset_id__in=asset_ids
    ).all()
    manager_dict = {}
    for manager in manager_query:
        if manager.asset_id not in manager_dict:
            manager_dict[manager.asset_id] = []
        manager_dict[manager.asset_id].append({
            "id": manager.manager.id,
            "name": manager.manager.nickname
        })
    
    # 组装资产附表数据
    for data_i in data_list:
        data_i["images"] = images_dict.get(data_i["id"], [])
        # 附件和图片
        data_i["asset"]["files"] = file_dict.get(data_i["asset"]["id"], [])
        data_i["asset"]["imgs"] = img_dict.get(data_i["asset"]["id"], [])

        # 使用组织、使用人员、管理人员
        data_i["asset"]["utilization_organ"] = use_organ_dict.get(data_i["asset"]["id"], [])
        data_i["asset"]["utilization_people"] = use_people_dict.get(data_i["asset"]["id"], [])
        data_i["asset"]["managers"] = manager_dict.get(data_i["asset"]["id"], [])

        # 维保信息
        this_manten = mainten_dict.get(data_i["asset"]["id"], None)
        if this_manten:
            if this_manten.maintenance_status:
                data_i["asset"]["maintenance_status_id"] = this_manten.maintenance_status.id
                data_i["asset"]["maintenance_status_label"] = this_manten.maintenance_status.label
            else:
                data_i["asset"]["maintenance_status_id"] = None
                data_i["asset"]["maintenance_status_label"] = None
            
            if this_manten.maintenance_method:
                data_i["asset"]["maintenance_method_id"] = this_manten.maintenance_method.id
                data_i["asset"]["maintenance_method_label"] = this_manten.maintenance_method.label
            else:
                data_i["asset"]["maintenance_method_id"] = None
                data_i["asset"]["maintenance_method_label"] = None

            if this_manten.suggest_method:
                data_i["asset"]["suggest_method_id"] = this_manten.suggest_method.id
                data_i["asset"]["suggest_method_label"] = this_manten.suggest_method.label
            else:
                data_i["asset"]["suggest_method_id"] = None
                data_i["asset"]["suggest_method_label"] = None            
            
            if this_manten.maintenance_provider:
                data_i["asset"]["maintenance_provider_id"] = this_manten.maintenance_provider.id
                data_i["asset"]["maintenance_provider_name"] = this_manten.maintenance_provider.name
            else:
                data_i["asset"]["maintenance_provider_id"] = None
                data_i["asset"]["maintenance_provider_name"] = None

            data_i["asset"]["maintenance_manager"] = this_manten.maintenance_manager
            data_i["asset"]["maintenance_start_time"] = datetime.strftime(this_manten.maintenance_start_time, "%Y-%m-%d %H:%M:%S") \
                if this_manten.maintenance_start_time else None
            data_i["asset"]["maintenance_end_time"] = datetime.strftime(this_manten.maintenance_end_time, "%Y-%m-%d %H:%M:%S") \
                if this_manten.maintenance_end_time else None
            data_i["asset"]["maintenance_contact_person"] = this_manten.maintenance_contact_person
            data_i["asset"]["maintenance_contact_phone"] = this_manten.maintenance_contact_phone
            data_i["asset"]["maintenance_description"] = this_manten.maintenance_description
        else:
            data_i["asset"]["maintenance_status_id"] = None
            data_i["asset"]["maintenance_status_label"] = None
            data_i["asset"]["maintenance_method_id"] = None
            data_i["asset"]["maintenance_method_label"] = None
            data_i["asset"]["suggest_method_id"] = None
            data_i["asset"]["suggest_method_label"] = None
            data_i["asset"]["maintenance_manager_id"] = None
            data_i["asset"]["maintenance_manager_name"] = None
            data_i["asset"]["maintenance_provider_id"] = None
            data_i["asset"]["maintenance_provider_name"] = None
            data_i["asset"]["maintenance_manager"] = None
            data_i["asset"]["maintenance_start_time"] = None
            data_i["asset"]["maintenance_end_time"] = None
            data_i["asset"]["maintenance_contact_person"] = None
            data_i["asset"]["maintenance_contact_phone"] = None
            data_i["asset"]["maintenance_description"] = None

        # 财务信息
        this_finance = finance_dict.get(data_i["asset"]["id"], None)
        if this_finance:
            if this_finance.financial_category:
                data_i["asset"]["financial_category_id"] = this_finance.financial_category.id
                data_i["asset"]["financial_category_label"] = this_finance.financial_category.label
            else:
                data_i["asset"]["financial_category_id"] = None
                data_i["asset"]["financial_category_label"] = None

            if this_finance.financial_option:
                data_i["asset"]["financial_option_id"] = this_finance.financial_option.id
                data_i["asset"]["financial_option_label"] = this_finance.financial_option.label
            else:
                data_i["asset"]["financial_option_id"] = None
                data_i["asset"]["financial_option_label"] = None

            if this_finance.expense_item:
                data_i["asset"]["expense_item_id"] = this_finance.expense_item.id
                data_i["asset"]["expense_item_label"] = this_finance.expense_item.label
            else:
                data_i["asset"]["expense_item_id"] = None
                data_i["asset"]["expense_item_label"] = None
            data_i["asset"]["depreciation_code"] = this_finance.depreciation_code
            data_i["asset"]["present_value"] = this_finance.present_value
            data_i["asset"]["post_date"] = datetime.strftime(this_finance.post_date, "%Y-%m-%d") \
                if this_finance.post_date else None
            data_i["asset"]["tax_exclusive_cost"] = this_finance.tax_exclusive_cost
            data_i["asset"]["financial_description"] = this_finance.financial_description
        else:
            data_i["asset"]["financial_category_id"] = None
            data_i["asset"]["financial_category_label"] = None
            data_i["asset"]["financial_option_id"] = None
            data_i["asset"]["financial_option_label"] = None
            data_i["asset"]["expense_item_id"] = None
            data_i["asset"]["expense_item_label"] = None
            data_i["asset"]["depreciation_code"] = None
            data_i["asset"]["present_value"] = None
            data_i["asset"]["post_date"] = None
            data_i["asset"]["tax_exclusive_cost"] = None
            data_i["asset"]["financial_description"] = None
    
    result["list"] = data_list
    return AjaxMsg(data=result)

# 对盘点明细中的资产执行盘点操作
@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_detail_submit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    detail_id = request.json.get("detail_id")
    if not detail_id:
        return AjaxMsg(code=400, msg="缺少参数detail_id")
    
    try:
        detail = AssetInventoryDetail.objects.get(
            id=detail_id
        )
    except AssetInventoryDetail.DoesNotExist:
        return AjaxMsg(code=400, msg="盘点明细不存在")
    
    task = detail.inventory_task
    if not request.user.is_superuser and task.company != request.user.company:
        return AjaxMsg(code=406, msg="无权限操作该任务")
    
    try:
        with transaction.atomic():
            # 更新盘点状态
            if request.json.get("inventory_status_id"):
                inventory_status = ValueDictItem.objects.get(
                    id=request.json.get("inventory_status_id")
                )
                detail.inventory_status = inventory_status
            
            # 更新盘点时间
            detail.inventory_time = datetime.now()
            
            # 更新盘点人
            detail.inventory_personnel = request.user
            
            # 更新备注
            detail.inventory_note = request.json.get("inventory_note")
            
            detail.save()
            
            # 处理图片
            images = request.json.get("images", [])
            if images:
                # 删除旧图片
                AssetInventoryDetailImage.objects.filter(
                    inventory_detail=detail
                ).delete()
                # 添加新图片
                image_objects = []
                for img_path in images:
                    if isinstance(img_path, dict):
                        img_name = img_path.get("name")
                        img_url = img_path.get("url")
                    else:
                        # 兼容旧格式，从字符串中提取文件名
                        img_name = img_path.split("/")[-1] if img_path else None
                        img_url = img_path
                    image_objects.append(AssetInventoryDetailImage(
                        inventory_detail=detail,
                        name=img_name,
                        url=img_url
                    ))
                AssetInventoryDetailImage.objects.bulk_create(image_objects)
            
            # 记录日志
            AssetInventoryLog.objects.create(
                company=task.company,
                inventory_task=task,
                asset=detail.asset,
                operate_content=f"提交盘点明细：{detail.asset.name}",
                operation_person=request.user,
                log_note=f"盘点状态：{detail.inventory_status.label if detail.inventory_status else '未设置'}"
            )
            
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"提交失败：{e}")

# 手动添加需要盘点的资产
@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_add_asset(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    task_id = request.json.get("task_id")
    asset_ids = request.json.get("asset_ids", [])
    
    if not task_id:
        return AjaxMsg(code=400, msg="缺少参数task_id")
    if not asset_ids:
        return AjaxMsg(code=400, msg="缺少参数asset_ids")
    
    try:
        task = AssetInventoryTask.objects.get(
            id=task_id,
            is_delete=False
        )
    except AssetInventoryTask.DoesNotExist:
        return AjaxMsg(code=400, msg="盘点任务不存在")
    
    if not request.user.is_superuser and task.company != request.user.company:
        return AjaxMsg(code=406, msg="无权限操作该任务")
    
    # 检查任务状态，已完成的任务不允许修改
    if task.task_status and task.task_status.value == "done":
        return AjaxMsg(code=406, msg="已完成的任务不允许修改盘点明细")
    
    try:
        inventory_dict = ValueDict.objects.get(
            company=task.company,
            is_delete=False,
            code="inventory_status"
        )
        wait_status = ValueDictItem.objects.get(
            value_dict=inventory_dict,
            value="wait"
        )
    except ValueDict.DoesNotExist:
        inventory_dict = ValueDict.objects.create(
            company=task.company,
            name="盘点状态",
            code="inventory_status"
        )
        wait_status = ValueDictItem.objects.create(
            value_dict=inventory_dict,
            label="待盘点",
            value="wait"
        )
    except ValueDictItem.DoesNotExist:
        inventory_dict = ValueDict.objects.get(
            company=task.company,
            code="inventory_status"
        )
        wait_status = ValueDictItem.objects.create(
            value_dict=inventory_dict,
            label="待盘点",
            value="wait"
        )
    
    try:
        with transaction.atomic():
            # 检查资产是否存在且属于该公司
            assets = Asset.objects.filter(
                id__in=asset_ids,
                company=task.company,
                is_delete=False,
                is_machine=False
            )
            
            if assets.count() != len(asset_ids):
                return AjaxMsg(code=406, msg="部分资产不存在或不属于该公司")
            
            # 检查是否已经存在盘点明细
            existing_detail_ids = AssetInventoryDetail.objects.filter(
                inventory_task=task,
                asset_id__in=asset_ids
            ).values_list('asset_id', flat=True)
            
            # 过滤已存在的资产
            new_asset_ids = [aid for aid in asset_ids if aid not in existing_detail_ids]
            
            if not new_asset_ids:
                return AjaxMsg(data={"added_count": len(new_asset_ids)})
            
            # 批量创建盘点明细
            inventory_details = []
            for asset_id in new_asset_ids:
                inventory_details.append(AssetInventoryDetail(
                    inventory_task=task,
                    asset_id=asset_id,
                    inventory_status=wait_status,
                ))
            
            AssetInventoryDetail.objects.bulk_create(inventory_details)
            
            # 记录日志
            AssetInventoryLog.objects.create(
                company=task.company,
                inventory_task=task,
                operate_content=f"手动添加盘点资产：{len(new_asset_ids)}个",
                operation_person=request.user,
                log_note=f"资产ID：{''.join(new_asset_ids)}"
            )
            
        return AjaxMsg(data={"added_count": len(new_asset_ids)})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

# 删除盘点明细中的资产
@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_remove_asset(request):
    """
    从盘点明细中删除资产
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    task_id = request.json.get("task_id")
    asset_ids = request.json.get("asset_ids", [])
    
    if not task_id:
        return AjaxMsg(code=400, msg="缺少参数task_id")
    if not asset_ids:
        return AjaxMsg(code=400, msg="缺少参数asset_ids")
    
    if type(asset_ids) != list:
        asset_ids = [asset_ids]
    
    try:
        task = AssetInventoryTask.objects.get(
            id=task_id,
            is_delete=False
        )
    except AssetInventoryTask.DoesNotExist:
        return AjaxMsg(code=400, msg="盘点任务不存在")
    
    if not request.user.is_superuser and task.company != request.user.company:
        return AjaxMsg(code=406, msg="无权限操作该任务")
    
    # 检查任务状态，已完成的任务不允许修改
    if task.task_status and task.task_status.value == "done":
        return AjaxMsg(code=406, msg="已完成的任务不允许修改盘点明细")
    
    try:
        with transaction.atomic():
            # 查询要删除的盘点明细
            details = AssetInventoryDetail.objects.filter(
                asset__id__in=asset_ids,
                inventory_task=task
            )
            
            if details.count() != len(asset_ids):
                return AjaxMsg(code=406, msg="部分盘点明细不存在或不属于该任务")
            
            # 获取资产信息用于日志
            asset_names = [detail.asset.name for detail in details]
            
            # 删除盘点明细
            details.delete()
            
            # 记录日志
            AssetInventoryLog.objects.create(
                company=task.company,
                inventory_task=task,
                operate_content=f"删除盘点资产：{len(asset_ids)}个",
                operation_person=request.user,
                log_note=f"资产名称：{', '.join(asset_names)}"
            )
            
        return AjaxMsg(data={"removed_count": len(asset_ids)})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

# 增加盘盈数据
@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_add_surplus(request):
    """
    添加盘盈资产
    创建新的资产记录，并设置为软删除状态，同步时恢复
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    task_id = request.json.get("task_id")
    surplus_asset = request.json.get("surplus_asset", {})
    
    if not task_id:
        return AjaxMsg(code=400, msg="缺少参数task_id")
    if not surplus_asset:
        return AjaxMsg(code=400, msg="缺少参数surplus_asset")
    
    try:
        task = AssetInventoryTask.objects.get(
            id=task_id,
            is_delete=False
        )
    except AssetInventoryTask.DoesNotExist:
        return AjaxMsg(code=400, msg="盘点任务不存在")
    
    if not request.user.is_superuser and task.company != request.user.company:
        return AjaxMsg(code=406, msg="无权限操作该任务")
    
    # 检查任务状态，已完成的任务不允许修改
    if task.task_status and task.task_status.value == "done":
        return AjaxMsg(code=406, msg="已完成的任务不允许修改盘点明细")
    
    # 获取盘盈状态
    try:
        inventory_status_dict = ValueDict.objects.get(
            company=task.company,
            is_delete=False,
            code="inventory_status"
        )
        surplus_status = ValueDictItem.objects.get(
            value_dict=inventory_status_dict,
            value="surplus"
        )
    except ValueDict.DoesNotExist:
        inventory_status_dict = ValueDict.objects.create(
            company=task.company,
            is_delete=False,
            name="盘点状态",
            code="inventory_status"
        )
        surplus_status = ValueDictItem.objects.get(
            value_dict=inventory_status_dict,
            label="盘盈",
            value="surplus"
        )
    except ValueDictItem.DoesNotExist:
        inventory_status_dict = ValueDict.objects.get(
            company=task.company,
            is_delete=False,
            code="inventory_status"
        )
        surplus_status = ValueDictItem.objects.create(
            value_dict=inventory_status_dict,
            label="盘盈",
            value="surplus"
        )
    
    try:
        with transaction.atomic():
            # 添加 is_delete 默认值
            surplus_asset["is_delete"] = True
            
            # 调用 add_asset_record 函数创建资产（myutils.about_asset_tools 已移除）
            # new_asset, _ = add_asset_record(surplus_asset, request.user)
            return AjaxMsg(code=406, msg="盘盈资产创建功能暂不可用：myutils.about_asset_tools 模块已移除")

            # # 创建盘点明细并标记为盘盈
            # detail_obj =AssetInventoryDetail.objects.create(
            #     inventory_task=task,
            #     asset=new_asset,
            #     inventory_status=surplus_status,
            #     inventory_time=datetime.now(),
            #     inventory_personnel=request.user,
            #     inventory_note="盘盈资产"
            # )
            #
            # # 记录盘点任务日志
            # AssetInventoryLog.objects.create(
            #     company=task.company,
            #     inventory_task=task,
            #     operate_content=f"添加盘盈资产：{new_asset.name}",
            #     operation_person=request.user,
            #     log_note=f"创建资产并标记为软删除，同步时恢复"
            # )
            #
            # return AjaxMsg(data={"id": detail_obj.id, "asset_id": new_asset.id, "asset_name": new_asset.name})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

# 开始盘点任务
@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_start(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    task_ids = request.json.get("task_id")
    if not task_ids:
        return AjaxMsg(code=400, msg="缺少参数task_id")
    
    # 支持单个或多个任务ID
    if type(task_ids) != list:
        task_ids = [task_ids]

    tasks = AssetInventoryTask.objects.filter(
        id__in=task_ids,
        is_delete=False
    )
 
    if tasks.count() != len(task_ids):
        return AjaxMsg(code=406, msg="部分盘点任务不存在")
    
    # 检查权限
    tasks = tasks.filter(
        company=request.user.company
    )
    if tasks.count() != len(task_ids):
        return AjaxMsg(code=406, msg="无权限操作部分盘点任务")
    
    # 检查状态
    tasks = tasks.exclude(
        task_status__value__in=["done", "cancel"]
    )
    if tasks.count() != len(task_ids):
        return AjaxMsg(code=406, msg="部分盘点任务结束或取消")
    
    # 获取进行中状态
    try:
        task_status_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="task_status"
        )
        in_progress_status = ValueDictItem.objects.get(
            value_dict=task_status_dict,
            value="ing"
        )
    except ValueDict.DoesNotExist:
        task_status_dict = ValueDict.objects.create(
            company=request.user.company,
            is_delete=False,
            name="任务状态",
            code="task_status"
        )
        in_progress_status = ValueDictItem.objects.create(
            value_dict=task_status_dict,
            label="进行中",
            value="ing"
        )
    except ValueDictItem.DoesNotExist:
        task_status_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="task_status"
        )
        in_progress_status = ValueDictItem.objects.create(
            value_dict=task_status_dict,
            label="进行中",
            value="ing"
        )
    
    try:
        with transaction.atomic():
            started_count = 0
            failed_tasks = []
            
            for task in tasks:
                if task.task_status and task.task_status.value != "not_start":
                    continue
                try:
                    # 更新任务状态
                    task.task_status = in_progress_status
                    task.start_time = datetime.now()
                    task.save()
                    
                    # 记录日志
                    AssetInventoryLog.objects.create(
                        company=task.company,
                        inventory_task=task,
                        operate_content=f"开始盘点任务：{task.name}",
                        operation_person=request.user,
                        log_note=f"任务状态变更为：进行中"
                    )
                    started_count += 1
                except Exception as e:
                    failed_tasks.append(f"{task.name}: {str(e)}")
            
            if failed_tasks:
                return AjaxMsg(code=500, msg=f"部分任务启动失败：{'; '.join(failed_tasks)}")
            
        return AjaxMsg(data={
            "total_count": len(task_ids),
            "started_count": started_count
        })
    except Exception as e:
        return AjaxMsg(code=500, msg=f"启动失败：{e}")

# 结束盘点任务
@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_end(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    task_ids = request.json.get("task_id")
    if not task_ids:
        return AjaxMsg(code=400, msg="缺少参数task_id")
    
    # 支持单个或多个任务ID
    if type(task_ids) != list:
        task_ids = [task_ids]
    
    try:
        tasks = AssetInventoryTask.objects.filter(
            id__in=task_ids,
            is_delete=False
        )
    except AssetInventoryTask.DoesNotExist:
        return AjaxMsg(code=400, msg="盘点任务不存在")
    
    if tasks.count() != len(task_ids):
        return AjaxMsg(code=406, msg="部分盘点任务不存在")
    
    # 检查权限
    for task in tasks:
        if not request.user.is_superuser and task.company != request.user.company:
            return AjaxMsg(code=406, msg=f"无权限操作任务：{task.name}")
    
    # 检查任务状态
    for task in tasks:
        if task.task_status and task.task_status.value == "done":
            return AjaxMsg(code=406, msg=f"任务{task.name}已完成")
        
        if task.task_status and task.task_status.value == "not_start":
            return AjaxMsg(code=406, msg=f"任务{task.name}未开始，无法结束")
        
    wait_inventory = AssetInventoryDetail.objects.filter(
        Q(inventory_task__id__in=task_ids)
        & Q(inventory_status__isnull=False)
        & Q(inventory_status__value="wait")
    ).count()
    if wait_inventory > 0:
        return AjaxMsg(code=406, msg="存在未盘点的资产，无法结束盘点任务")
        
    try:
        task_status_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="task_status"
        )
        completed_status = ValueDictItem.objects.get(
            value_dict=task_status_dict,
            value="done"
        )
    except ValueDict.DoesNotExist:
        task_status_dict = ValueDict.objects.create(
            company=request.user.company,
            is_delete=False,
            name="任务状态",
            code="task_status"
        )
        completed_status = ValueDictItem.objects.create(
            value_dict=task_status_dict,
            label="完成",
            value="done"
        )
    except ValueDictItem.DoesNotExist:
        task_status_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="task_status"
        )
        completed_status = ValueDictItem.objects.create(
            value_dict=task_status_dict,
            label="完成",
            value="done"
        )
    
    try:
        with transaction.atomic():
            # 获取已完成状态
            
            ended_count = 0
            failed_tasks = []
            total_count = 0
            inventory_count = 0
            
            for task in tasks:
                try:
                    # 更新任务状态
                    task.task_status = completed_status
                    task.end_time = datetime.now()
                    task.save()
                    
                    # 统计盘点结果
                    task_total = AssetInventoryDetail.objects.filter(inventory_task=task).count()
                    task_inventory = AssetInventoryDetail.objects.filter(
                        inventory_task=task,
                        inventory_status__isnull=False
                    ).count()
                    
                    total_count += task_total
                    inventory_count += task_inventory
                    
                    # 记录日志
                    AssetInventoryLog.objects.create(
                        company=task.company,
                        inventory_task=task,
                        operate_content=f"结束盘点任务：{task.name}",
                        operation_person=request.user,
                        log_note=f"任务状态变更为：已完成，总计{task_total}个资产，已盘点{task_inventory}个"
                    )
                    ended_count += 1
                except Exception as e:
                    failed_tasks.append(f"{task.name}: {str(e)}")
            
            if failed_tasks:
                return AjaxMsg(code=500, msg=f"部分任务结束失败：{'; '.join(failed_tasks)}")
            
        return AjaxMsg(data={
            "total_count": len(task_ids),
            "ended_count": ended_count,
            "asset_total_count": total_count,
            "asset_inventory_count": inventory_count
        })
    except Exception as e:
        return AjaxMsg(code=500, msg=f"结束失败：{e}")

# 数据同步接口
@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_sync_data(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    task_ids = request.json.get("task_id")
    if not task_ids:
        return AjaxMsg(code=400, msg="缺少参数task_id")
    
    if type(task_id) != list:
        task_ids = [task_ids]
    
    task_query = AssetInventoryTask.objects.filter(
        id__in=task_ids,
        is_delete=False
    )

    task_query = task_query.filter(
        company=request.user.company
    )
    if task_query.count() != len(task_ids):
        return AjaxMsg(code=406, msg="部分数据不属于当前公司")
    
    task_query = task_query.filter(
        task_status__value="done"
    )
    if task_query.count() != len(task_ids):
        return AjaxMsg(code=406, msg="部分数据未完成盘点")
    
    details_query = AssetInventoryDetail.objects.filter(inventory_task__id__in=task_ids)
    if details_query.count() == 0:
        return AjaxMsg(data={
            "surplus_count": 0,
            "loss_count": 0,
            "sync_errors": 0
        })
    
    task_dict = {
        task.id: task for task in task_query
    }
    
    details_dict = {}
    for detail in details_query:
        if detail.inventory_task.id not in details_dict:
            details_dict[detail.inventory_task.id] = []
        details_dict[detail.inventory_task.id].append(detail)
    
    try:
        lost_status = AssetStatus.objects.get(
            company=request.user.company,
            code="loss"
        )
    except AssetStatus.DoesNotExist:
        lost_status = AssetStatus.objects.create(
            company=request.user.company,
            name="已损失",
            code="loss"
        )
    
    try:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        inventory_operation = ValueDictItem.objects.get(
            value_dict=operation_dict_obj,
            value="inventory"
        )
    except ValueDict.DoesNotExist:
        operation_dict_obj = ValueDict.objects.create(
            company=request.user.company,
            name="资产日志操作类型",
            code="asset_log_opreation_type"
        )
        inventory_operation = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="资产盘点",
            value="inventory"
        )
    except ValueDictItem.DoesNotExist:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        inventory_operation = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="资产盘点",
            value="inventory"
        )
    
    try:
        surplus_count = 0
        loss_count = 0
        sync_errors = 0
        with transaction.atomic():
            for task_id, details in details_dict.items():
                this_task = task_dict.get(task_id)
                if len(details) == 0:
                    continue
                for detail in details:
                    this_asset = detail.asset
                    inventory_status = detail.inventory_status
                    if this_asset is None or inventory_status is None:
                        continue

                    if inventory_status.value == "surplus":
                        this_asset.is_delete = True
                        this_asset.save()
                        AssetLog.objects.create(
                            asset=this_asset,
                            operation_type=inventory_operation,
                            operate_content=f"资产盘盈",
                            operator=request.user,
                            description=f"通过盘点任务【{this_task.name}】同步，新增资产"
                        )
                        surplus_count += 1
                    elif inventory_status.value == "loss":
                        this_asset.assetstatus = lost_status
                        this_asset.save()
                        AssetLog.objects.create(
                            asset=this_asset,
                            operation_type=inventory_operation,
                            operate_content=f"资产盘亏",
                            operator=request.user,
                            description=f"通过盘点任务【{this_task.name}】同步，资产状态变更为：已损失"
                        )
                        loss_count += 1
                    elif inventory_status.value == "fault":
                        sync_errors += 1
                    else:
                        continue
        return AjaxMsg(data={
            "surplus_count": surplus_count,
            "loss_count": loss_count,
            "sync_errors": sync_errors
        })
    except Exception as e:
        return AjaxMsg(code=500, msg=f"数据同步失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def assetinventorytask_all_personnel(request):
    """工作台：全员盘点任务"""
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list":[],
            "total":0,
            "pageNum":page,
            "pageSize":limit
        })
    
    company_id = request.json.get("company_id") or request.user.company.id
    data_query = AssetInventoryTask.objects.filter(
        company_id=company_id,
        is_delete=False,
        all_personnel=True
    )

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
    
    task_status_id = request.json.get("task_status_id")
    if task_status_id:
        data_query = data_query.filter(task_status__id=task_status_id)

    task_status = request.json.get("task_status")
    if task_status:
        data_query = data_query.filter(task_status__value=task_status)

    start_time = request.json.get("start_time")
    end_time = request.json.get("end_time")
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
        data_query = data_query.filter(created_at__lte=end_time)

    is_done = request.json.get("is_done")
    if type(is_done) == bool:
        if is_done:
            data_query = data_query.filter(
                task_status__value="done"
            )
        else:
            data_query = data_query.filter(
                task_status__value__in=["not_start", "ing"]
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
    task_ids = []
    for task in Paginator(data_query, limit).get_page(page):
        task_ids.append(task.id)
        data_i = {
            "id": task.id,
            "name": task.name,
            "company_id": task.company.id if task.company else None,
            "company_name": task.company.name if task.company else None,
            "task_status_id": task.task_status.id if task.task_status else None,
            "task_status_label": task.task_status.label if task.task_status else None,
            "all_personnel": task.all_personnel,
            "start_time": datetime.strftime(task.start_time, '%Y-%m-%d %H:%M:%S') if task.start_time else None,
            "end_time": datetime.strftime(task.end_time, '%Y-%m-%d %H:%M:%S') if task.end_time else None,
            "description": task.description,
            "created_at": datetime.strftime(task.created_at, '%Y-%m-%d %H:%M:%S'),
            "updated_at": datetime.strftime(task.updated_at, '%Y-%m-%d %H:%M:%S') \
                if task.updated_at else None,
            # 负责人
            "managers": [],
            # 盘点人员
            "personnel": [],
            "wait_count": task.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="wait"
            ).count(),
            "done_count": task.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="done"
            ).count(),
            "fault_count": task.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="fault"
            ).count(),
            "surplus_count": task.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="surplus"
            ).count(),
            "loss_count": task.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="loss"
            ).count(),
        }
        data_list.append(data_i)
    
    # 批量查询相关数据
    # 负责人
    managers = AssetInventoryTaskManager.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('manager').all()
    manager_dict = {}
    for m in managers:
        if m.inventory_task_id not in manager_dict:
            manager_dict[m.inventory_task_id] = []
        manager_dict[m.inventory_task_id].append({
            "id": m.manager.id,
            "name": m.manager.nickname,
        })
    
    # 盘点人员
    personnel_list = AssetInventoryPersonnel.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('personnel').all()
    personnel_dict = {}
    for p in personnel_list:
        if p.inventory_task_id not in personnel_dict:
            personnel_dict[p.inventory_task_id] = []
        personnel_dict[p.inventory_task_id].append({
            "id": p.personnel.id,
            "name": p.personnel.nickname,
        })
    
    # 购置日期范围
    purchase_ranges = AssetInventoryPurchaseDateRange.objects.filter(
        inventory_task_id__in=task_ids
    ).all()
    purchase_dict = {}
    for pr in purchase_ranges:
        purchase_dict[pr.inventory_task_id] = {
            "start_date": datetime.strftime(pr.start_date, '%Y-%m-%d') if pr.start_date else None,
            "end_date": datetime.strftime(pr.end_date, '%Y-%m-%d') if pr.end_date else None
        }

    # 资产状态范围
    status_ranges = AssetInventoryStatusRange.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('assetstatus').all()
    status_dict = {}
    for sr in status_ranges:
        if sr.inventory_task_id not in status_dict:
            status_dict[sr.inventory_task_id] = []
        status_dict[sr.inventory_task_id].append({
            "id": sr.assetstatus.id,
            "name": sr.assetstatus.name
        })
    
    # 资产所属公司范围
    company_ranges = AssetInventoryCompanyRange.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('company').all()
    company_dict = {}
    for cr in company_ranges:
        if cr.inventory_task_id not in company_dict:
            company_dict[cr.inventory_task_id] = []
        company_dict[cr.inventory_task_id].append({
            "id": cr.company.id,
            "name": cr.company.name
        })

    # 资产使用组织范围
    organ_ranges = AssetInventoryOrganRange.objects.filter(
        inventory_task_id__in=task_ids
    ).all()
    organ_dict = {}
    for org in organ_ranges:
        if org.inventory_task_id not in organ_dict:
            organ_dict[org.inventory_task_id] = []
        organ_name = ""
        if org.utilization_organ_type == "company":
            try:
                company = Company.objects.get(id=org.utilization_organ_id)
                organ_name = company.name
            except Company.DoesNotExist:
                organ_name = "未知"
        elif org.utilization_organ_type == "department":
            try:
                dept = Department.objects.get(id=org.utilization_organ_id)
                organ_name = dept.name
            except Department.DoesNotExist:
                organ_name = "未知"
        elif org.utilization_organ_type == "workteam":
            try:
                wt = Workteam.objects.get(id=org.utilization_organ_id)
                organ_name = wt.name
            except Workteam.DoesNotExist:
                organ_name = "未知"
        organ_dict[org.inventory_task_id].append({
            "utilization_organ_id": org.utilization_organ_id,
            "utilization_organ_type": org.utilization_organ_type,
            "utilization_organ_name": organ_name
        })

    # 资产保管人范围
    holder_ranges = AssetInventoryHolderRange.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('holder').all()
    holder_dict = {}
    for hr in holder_ranges:
        if hr.inventory_task_id not in holder_dict:
            holder_dict[hr.inventory_task_id] = []
        holder_dict[hr.inventory_task_id].append({
            "id": hr.holder.id,
            "nickname": hr.holder.nickname,
        })
    
    # 资产分类范围
    category_ranges = AssetInventoryCategoryRange.objects.filter(
        inventory_task_id__in=task_ids
    ).select_related('category').all()
    category_dict = {}
    for cr in category_ranges:
        if cr.inventory_task_id not in category_dict:
            category_dict[cr.inventory_task_id] = []
        category_dict[cr.inventory_task_id].append({
            "id": cr.category.id,
            "name": cr.category.name
        })
    
    # 资产存放位置范围
#     address_ranges = AssetInventoryAddressRange.objects.filter(
#         inventory_task_id__in=task_ids
#     ).select_related('address').all()
    address_dict = {}
#     for ar in address_ranges:
#         if ar.inventory_task_id not in address_dict:
#             address_dict[ar.inventory_task_id] = []
#         address_dict[ar.inventory_task_id].append({
#             "id": ar.address.id,
#             "name": ar.address.full_name
#         })
    
    # 仓库范围
#     warehouse_ranges = AssetInventoryWarehouseRange.objects.filter(
#         inventory_task_id__in=task_ids
#     ).select_related('warehouse').all()
    warehouse_dict = {}
#     for wr in warehouse_ranges:
#         if wr.inventory_task_id not in warehouse_dict:
#             warehouse_dict[wr.inventory_task_id] = []
#         warehouse_dict[wr.inventory_task_id].append({
#             "id": wr.warehouse.id,
#             "name": wr.warehouse.full_name
#         })

    # 组装返回数据
    for data_i in data_list:
        data_i["managers"] = manager_dict.get(task.id, [])
        data_i["personnel"] = personnel_dict.get(task.id, [])
        purchase_date_range =  purchase_dict.get(task.id, {})
        if purchase_date_range:
            data_i["purchase_start_date"] = purchase_date_range.get("start_date")
            data_i["purchase_end_date"] = purchase_date_range.get("end_date")
        data_i["assetstatuses"] = status_dict.get(task.id, [])
        data_i["asset_companys"] = company_dict.get(task.id, [])
        data_i["utilization_organs"] = organ_dict.get(task.id, [])
        data_i["asset_managers"] = holder_dict.get(task.id, [])
        data_i["assetcategorys"] = category_dict.get(task.id, [])
        # data_i["addresses"] = address_dict.get(task.id, [])  # warehouse.Address 已移除
        # data_i["warehouses"] = warehouse_dict.get(task.id, [])  # warehouse.Warehouse 已移除

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })