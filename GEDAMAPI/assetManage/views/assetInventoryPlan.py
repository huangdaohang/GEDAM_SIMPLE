from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from baseinfo.models import ValueDictItem, ValueDict
from assetManage.models import *
from organization.models import Company, Department, Workteam
from myutils.tool import generate_id
# from myutils.about_asset_tools import generate_inventory_details  # 源文件已随完整项目移除
from myutils.response import AjaxMsg


# 资产盘点计划增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetinventoryplan_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    if request.user.is_superuser:
        data_query = AssetInventoryPlan.objects.filter(
            is_delete=False
        )
    else:
        data_query = AssetInventoryPlan.objects.filter(
            is_delete=False,
            company=request.user.company
        )

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            name__icontains=name
        )
    
    plan_type_id = request.json.get("plan_type_id")
    if plan_type_id:
        data_query = data_query.filter(plan_type_id=plan_type_id)
    
    enabled = request.json.get("enabled")
    if enabled is not None:
        data_query = data_query.filter(enabled=enabled)

    data_query = data_query.order_by("-created_at").all()
    data_count = data_query.count()

    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_list = []
    plan_ids = []
    for plan in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": plan.id,
            "name": plan.name,
            "company_id": plan.company.id if plan.company else None,
            "company_name": plan.company.name if plan.company else None,
            "plan_type_id": plan.plan_type.id if plan.plan_type else None,
            "plan_type_label": plan.plan_type.label if plan.plan_type else None,
            "enabled": plan.enabled,
            "description": plan.description,
            "created_at": datetime.strftime(plan.created_at, '%Y-%m-%d %H:%M:%S'),
            "updated_at": datetime.strftime(plan.updated_at, '%Y-%m-%d %H:%M:%S') \
                if plan.updated_at else None
        }
        data_list.append(data_i)
        plan_ids.append(plan.id)

    template_query = AssetInventoryTask.objects.filter(
        plan__id__in=plan_ids,
        is_delete=False,
        is_template=True
    ).order_by("-created_at").all()
    template_dict = {}
    task_ids = []
    for template in template_query:
        if template.plan.id in template_dict:
            continue
        task_ids.append(template.id)
        template_data = {
            "id": template.id,
            "name": template.name,
            "code": template.code,
            "task_status_id": template.task_status.id if template.task_status else None,
            "task_status_label": template.task_status.label if template.task_status else None,
            "all_personnel": template.all_personnel,
            "start_time": datetime.strftime(template.start_time, '%Y-%m-%d %H:%M:%S') if template.start_time else None,
            "end_time": datetime.strftime(template.end_time, '%Y-%m-%d %H:%M:%S') if template.end_time else None,
            "description": template.description,
            "created_at": datetime.strftime(template.created_at, '%Y-%m-%d %H:%M:%S'),
            "updated_at": datetime.strftime(template.updated_at, '%Y-%m-%d %H:%M:%S') \
                if template.updated_at else None,
            # 负责人
            "managers": [],
            # 盘点人员
            "personnel": [],
            "wait_count": template.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="wait"
            ).count(),
            "done_count": template.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="done"
            ).count(),
            "fault_count": template.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="fault"
            ).count(),
            "surplus_count": template.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="surplus"
            ).count(),
            "loss_count": template.detail_assets.filter(
                asset__isnull=False,
                inventory_status__value="loss"
            ).count(),
        }
        template_dict[template.plan.id] = template_data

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
    
    # 资产存放位置范围（warehouse.Address 已移除）
    # address_ranges = AssetInventoryAddressRange.objects.filter(
    #     inventory_task_id__in=task_ids
    # ).select_related('address').all()
    address_dict = {}
    # for ar in address_ranges:
    #     if ar.inventory_task_id not in address_dict:
    #         address_dict[ar.inventory_task_id] = []
    #     address_dict[ar.inventory_task_id].append({
    #         "id": ar.address.id,
    #         "name": ar.address.full_name
    #     })

    # 仓库范围（warehouse.Warehouse 已移除）
    # warehouse_ranges = AssetInventoryWarehouseRange.objects.filter(
    #     inventory_task_id__in=task_ids
    # ).select_related('warehouse').all()
    warehouse_dict = {}
    # for wr in warehouse_ranges:
    #     if wr.inventory_task_id not in warehouse_dict:
    #         warehouse_dict[wr.inventory_task_id] = []
    #     warehouse_dict[wr.inventory_task_id].append({
    #         "id": wr.warehouse.id,
    #         "name": wr.warehouse.full_name
    #     })

    # 组装模板数据
    for template_data in template_dict.values():
        managers = manager_dict.get(template_data["id"], [])
        template_data["manager_ids"] = [m["id"] for m in managers]
        template_data["managers"] = managers
        personnel = personnel_dict.get(template_data["id"], [])
        template_data["personnel_ids"] = [p["id"] for p in personnel]
        purchase_date_range =  purchase_dict.get(template_data["id"], {})
        if purchase_date_range:
            template_data["purchase_start_date"] = purchase_date_range.get("start_date")
            template_data["purchase_end_date"] = purchase_date_range.get("end_date")
        assetstatuses = status_dict.get(template_data["id"], [])
        template_data["assetstatus_ids"] = [a["id"] for a in assetstatuses]
        template_data["assetstatuses"] = assetstatuses
        asset_companys = company_dict.get(template_data["id"], [])
        template_data["asset_company_ids"] = [c["id"] for c in asset_companys]
        template_data["asset_companys"] = asset_companys
        utilization_organs = organ_dict.get(template_data["id"], [])
        template_data["utilization_organ_ids"] = [o["utilization_organ_id"] for o in utilization_organs]
        template_data["utilization_organs"] = utilization_organs
        asset_managers = holder_dict.get(template_data["id"], [])
        template_data["asset_manager_ids"] = [m["id"] for m in asset_managers]
        template_data["asset_managers"] = asset_managers
        assetcategorys = category_dict.get(template_data["id"], [])
        template_data["assetcategory_ids"] = [c["id"] for c in assetcategorys]
        template_data["assetcategorys"] = assetcategorys
        # addresses = address_dict.get(template_data["id"], [])  # warehouse.Address 已移除
        # template_data["address_ids"] = [a["id"] for a in addresses]
        # template_data["addresses"] = addresses
        # warehouses = warehouse_dict.get(template_data["id"], [])  # warehouse.Warehouse 已移除
        # template_data["warehouse_ids"] = [w["id"] for w in warehouses]
        # template_data["warehouses"] = warehouses

    # 组装返回数据
    for data_i in data_list:
        data_i["template"] = template_dict.get(data_i["id"], {})

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def assetinventoryplan_add(request):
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

    if request.json.get("type"):
        try:
            plan_type = ValueDictItem.objects.get(
                id=request.json.get("type")
            )
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=406, msg="计划类型不存在")
        else:
            default_args["plan_type"] = plan_type
            del request.json["type"]

    try:
        with transaction.atomic():
            args = default_args | request.json
            plan = AssetInventoryPlan.objects.create(**args)
        return AjaxMsg(data={"id": plan.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def assetinventoryplan_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = AssetInventoryPlan.objects.get(
            id=request.json.get("id"),
            is_delete=False,
        )
    except AssetInventoryPlan.DoesNotExist:
        return AjaxMsg(code=400, msg="盘点计划不存在")

    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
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
            request.json["company"] = company
            del request.json["company_id"]

    if request.json.get("type"):
        try:
            plan_type = ValueDictItem.objects.get(
                id=request.json.get("type")
            )
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=400, msg="计划类型不存在")
        else:
            request.json["plan_type"] = plan_type
            del request.json["type"]

    try:
        with transaction.atomic():
            this_obj.name = request.json.get("name")
            this_obj.enabled = request.json.get("enabled")
            if request.json.get("plan_type"):
                this_obj.plan_type = request.json.get("plan_type")
            if request.json.get("company"):
                this_obj.company = request.json.get("company")
            this_obj.description = request.json.get("description")
            this_obj.updated_by = request.user.id
            this_obj.save()
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def assetinventoryplan_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    if request.user.is_superuser:
        plans = AssetInventoryPlan.objects.filter(id__in=id)
    else:
        plans = AssetInventoryPlan.objects.filter(
            Q(id__in=id)
            & Q(company=request.user.company)
        )
    
    if plans.count() != len(id):
        return AjaxMsg(code=406, msg="只能删除当前用户所属公司的数据")
    
    try:
        plans.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetinventoryplan_selects(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    name = request.json.get("name")
    enabled = request.json.get("enabled")
    
    if request.user.is_superuser:
        if name:
            data_query = AssetInventoryPlan.objects.filter(
                Q(is_delete=False)
                & Q(name__icontains=name)
            )
        else:
            data_query = AssetInventoryPlan.objects.filter(
                is_delete=False
            )
    else:
        if name:
            data_query = AssetInventoryPlan.objects.filter(
                Q(is_delete=False)
                & Q(company=request.user.company)
                & Q(name__icontains=name)
            )
        else:
            data_query = AssetInventoryPlan.objects.filter(
                Q(is_delete=False)
                & Q(company=request.user.company)
            )

    if enabled is not None:
        data_query = data_query.filter(enabled=enabled)

    data_query = data_query.order_by("-created_at").all()
    
    result_data = []
    for plan in data_query:
        data_i = {
            "id": plan.id,
            "name": plan.name,
            "plan_type_id": plan.plan_type.id if plan.plan_type else None,
            "plan_type_name": plan.plan_type.label if plan.plan_type else None,
            "enabled": plan.enabled
        }
        result_data.append(data_i)
    return AjaxMsg(data=result_data)

@require_http_methods(['POST'])
@csrf_exempt
def assetinventoryplan_apply_template(request):
    """
    根据模板创建资产盘点任务
    接收参数：template_id (模板任务ID)
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    template_id = request.json.get("template_id")
    if not template_id:
        return AjaxMsg(code=400, msg="缺少参数 template_id")
    
    try:
        # 查找模板任务
        template = AssetInventoryTask.objects.get(
            id=template_id,
        )
    except AssetInventoryTask.DoesNotExist:
        return AjaxMsg(code=400, msg="模板不存在或不是模板")
    
    # 权限检查
    if not request.user.is_superuser and template.company != request.user.company:
        return AjaxMsg(code=406, msg="只能使用当前用户所属公司的模板")
    
    try:
        with transaction.atomic():
            # 创建新任务（复制模板数据）
            new_task = AssetInventoryTask.objects.create(
                company=template.company,
                plan=template.plan,
                name=f"{template.plan.name}（{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}）",
                code=generate_id(),
                task_status=template.task_status,
                all_personnel=template.all_personnel,
                start_time=template.start_time,
                end_time=template.end_time,
                description=template.description,
                is_template=False,
                created_by=request.user.id
            )
            
            # 复制负责人
            managers = AssetInventoryTaskManager.objects.filter(
                inventory_task=template
            )
            for manager in managers:
                AssetInventoryTaskManager.objects.create(
                    inventory_task=new_task,
                    manager=manager.manager
                )
            
            # 复制盘点人员
            personnel_list = AssetInventoryPersonnel.objects.filter(
                inventory_task=template
            )
            for personnel in personnel_list:
                AssetInventoryPersonnel.objects.create(
                    inventory_task=new_task,
                    personnel=personnel.personnel
                )
            
            # 复制购置日期范围
            purchase_range = AssetInventoryPurchaseDateRange.objects.filter(
                inventory_task=template
            ).first()
            if purchase_range:
                AssetInventoryPurchaseDateRange.objects.create(
                    inventory_task=new_task,
                    start_date=purchase_range.start_date,
                    end_date=purchase_range.end_date
                )
            
            # 复制资产状态范围
            status_ranges = AssetInventoryStatusRange.objects.filter(
                inventory_task=template
            )
            for status_range in status_ranges:
                AssetInventoryStatusRange.objects.create(
                    inventory_task=new_task,
                    assetstatus=status_range.assetstatus
                )
            
            # 复制资产所属公司范围
            company_ranges = AssetInventoryCompanyRange.objects.filter(
                inventory_task=template
            )
            for company_range in company_ranges:
                AssetInventoryCompanyRange.objects.create(
                    inventory_task=new_task,
                    company=company_range.company
                )
            
            # 复制资产使用组织范围
            organ_ranges = AssetInventoryOrganRange.objects.filter(
                inventory_task=template
            )
            for organ_range in organ_ranges:
                AssetInventoryOrganRange.objects.create(
                    inventory_task=new_task,
                    utilization_organ_id=organ_range.utilization_organ_id,
                    utilization_organ_type=organ_range.utilization_organ_type
                )
            
            # 复制资产保管人范围
            holder_ranges = AssetInventoryHolderRange.objects.filter(
                inventory_task=template
            )
            for holder_range in holder_ranges:
                AssetInventoryHolderRange.objects.create(
                    inventory_task=new_task,
                    holder=holder_range.holder
                )
            
            # 复制资产分类范围
            category_ranges = AssetInventoryCategoryRange.objects.filter(
                inventory_task=template
            )
            for category_range in category_ranges:
                AssetInventoryCategoryRange.objects.create(
                    inventory_task=new_task,
                    category=category_range.category
                )
            
            # 复制资产存放位置范围（warehouse.Address 已移除）
            # address_ranges = AssetInventoryAddressRange.objects.filter(
            #     inventory_task=template
            # )
            # for address_range in address_ranges:
            #     AssetInventoryAddressRange.objects.create(
            #         inventory_task=new_task,
            #         address=address_range.address
            #     )

            # 复制仓库范围（warehouse.Warehouse 已移除）
            # warehouse_ranges = AssetInventoryWarehouseRange.objects.filter(
            #     inventory_task=template
            # )
            # for warehouse_range in warehouse_ranges:
            #     AssetInventoryWarehouseRange.objects.create(
            #         inventory_task=new_task,
            #         warehouse=warehouse_range.warehouse
            #     )
            
            # 生成盘点明细
            inventory_data = {}
            if purchase_range:
                inventory_data["purchase_start_date"] = datetime.strftime(purchase_range.start_date, "%Y-%m-%d")
                inventory_data["purchase_end_date"] = datetime.strftime(purchase_range.end_date, "%Y-%m-%d")
            inventory_data["assetstatus_ids"] = list(status_ranges.values_list("assetstatus_id", flat=True))
            inventory_data["asset_company_ids"] = list(company_ranges.values_list("company_id", flat=True))
            inventory_data["utilization_organ_ids"] = list(organ_ranges.values_list("utilization_organ_id", flat=True))
            inventory_data["asset_manager_ids"] = list(holder_ranges.values_list("holder_id", flat=True))
            inventory_data["assetcategory_ids"] = list(category_ranges.values_list("category_id", flat=True))
            # inventory_data["address_ids"] = list(address_ranges.values_list("address_id", flat=True))  # warehouse.Address 已移除
            # inventory_data["warehouse_ids"] = list(warehouse_ranges.values_list("warehouse_id", flat=True))  # warehouse.Warehouse 已移除
            inventory_data["manager_ids"] = list(managers.values_list("manager_id", flat=True))
            inventory_data["personnel_ids"] = list(personnel_list.values_list("personnel_id", flat=True))
            # asset_count = generate_inventory_details(new_task, inventory_data)  # myutils.about_asset_tools 已移除
            asset_count = 0
            
            # 记录日志
            AssetInventoryLog.objects.create(
                company=new_task.company,
                inventory_task=new_task,
                operate_content=f"从模板创建盘点任务：{template.name}",
                operation_person=request.user,
                log_note=f"根据模板创建盘点任务成功，共生成盘点明细数量：{asset_count}"
            )
            
        return AjaxMsg(data={"id": new_task.id, "name": new_task.name})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"应用模板失败：{e}")