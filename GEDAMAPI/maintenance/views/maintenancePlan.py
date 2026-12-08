from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from baseinfo.models import ValueDict, ValueDictItem
from maintenance.models import *
from maintenance.signals import maintenance_task_created
from organization.models import Company, Workteam, User2Workteam
from assetManage.models import AssetUtilizationCompany, AssetUtilizationDepartment, AssetUtilizationWorkteam, AssetUtilizationPeople
from myutils.response import AjaxMsg
from myutils.tool import generate_id


# 保养计划增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def maintenance_plan_list(request):
    """
    保养计划列表接口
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

    data_query = MaintenancePlan.objects.filter(
        is_delete=False,
    ).select_related('workteam', 'maintenance_type')
    if not request.user.is_superuser:
        data_query = data_query.filter(company=request.user.company)

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
        )

    status = request.json.get("status")
    if status:
        data_query = data_query.filter(
            status=status
        )

    maintenance_type_id = request.json.get("maintenance_type_id")
    if maintenance_type_id:
        data_query = data_query.filter(
            maintenance_type_id=maintenance_type_id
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
    all_machine_ids = []
    for item in Paginator(data_query, limit).get_page(page):
        # 获取保养计划设备列表
        plan_machines = MaintenancePlanMachine.objects.filter(
            plan=item,
        ).select_related('machine').order_by('id')

        machines_list = []
        machine_ids = []
        for plan_machine in plan_machines:
            machine_ids.append(plan_machine.machine.id)
            machines_list.append({
                "id": plan_machine.machine.id,
                "name": plan_machine.machine.name,
                "code": plan_machine.machine.code,
                "model": plan_machine.machine.model,
                "sequence_number": plan_machine.machine.sequence_number,
                "assetstatus_id": plan_machine.machine.assetstatus.id if plan_machine.machine.assetstatus else None,
                "assetstatus_name": plan_machine.machine.assetstatus.name if plan_machine.machine.assetstatus else None,
                "assetcategory_id": plan_machine.machine.assetcategory.id if plan_machine.machine.assetcategory else None,
                "assetcategory_name": plan_machine.machine.assetcategory.name if plan_machine.machine.assetcategory else None,
                "address_id": plan_machine.machine.address.id if plan_machine.machine.address else None,
                "address_name": plan_machine.machine.address.name if plan_machine.machine.address else None,
                "company_id": plan_machine.machine.company.id if plan_machine.machine.company else None,
                "company_name": plan_machine.machine.company.name if plan_machine.machine.company else None,
            })

        # 获取保养计划项列表
        plan_items = MaintenancePlanItem.objects.filter(
            plan=item,
        ).select_related('item').order_by('id')

        items_list = []
        item_ids = []
        for plan_item in plan_items:
            item_ids.append(plan_item.item.id)
            items_list.append({
                "id": plan_item.item.id,
                "name": plan_item.item.name,
                "code": plan_item.item.code,
                "enabled": plan_item.item.enabled,
                "maintenance_type_id": plan_item.item.maintenance_type.id if plan_item.item.maintenance_type else None,
                "maintenance_type_label": plan_item.item.maintenance_type.label if plan_item.item.maintenance_type else None,
                "work_hours": plan_item.item.work_hours,
                "content": plan_item.item.content,
                "description": plan_item.item.description,
                "files": [
                    {"name": file.name, "url": file.url}
                    for file in plan_item.item.files.all()
                ]
            })

        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "enabled": item.enabled,
            "status": item.status,
            "start_time": item.start_time.strftime('%Y-%m-%d %H:%M:%S') if item.start_time else None,
            "end_time": item.end_time.strftime('%Y-%m-%d %H:%M:%S') if item.end_time else None,
            "first_start_time": item.first_start_time.strftime('%Y-%m-%d %H:%M:%S') if item.first_start_time else None,
            "cycle_value": item.cycle_value,
            "cycle_type": item.cycle_type,
            "cycle_type_name": item.get_cycle_type_display() if item.cycle_type else None,
            "lead_time": item.lead_time,
            "use_time": item.use_time,
            "outtime_handle_id": item.outtime_handle.id if item.outtime_handle else None,
            "outtime_handle_label": item.outtime_handle.label if item.outtime_handle else None,
            "instruction": item.instruction,
            "description": item.description,
            "maintenance_type_id": item.maintenance_type.id if item.maintenance_type else None,
            "maintenance_type_label": item.maintenance_type.label if item.maintenance_type else None,
            "workteam_id": item.workteam.id if item.workteam else None,
            "workteam_name": item.workteam.name if item.workteam else None,
            "machines": machines_list,
            "machine_ids": machine_ids,
            "items": items_list,
            "item_ids": item_ids,
            "item_count": len(item_ids),
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
            "created_at": datetime.strftime(item.created_at, '%Y-%m-%d %H:%M:%S'),
            "last_execute_time": datetime.strftime(item.last_execute_time, '%Y-%m-%d %H:%M:%S') if item.last_execute_time else None,
            "next_execute_time": datetime.strftime(item.next_execute_time, '%Y-%m-%d %H:%M:%S') if item.next_execute_time else None,
        }
        data_list.append(data_i)
        all_machine_ids.extend(machine_ids)

    all_machine_ids = list(set(all_machine_ids))
    utilization_organ_dict = {}
    utilization_comp_query = AssetUtilizationCompany.objects.filter(
        asset__id__in=all_machine_ids,
        company__isnull=False,
        is_ing=True,
    ).all()
    for item in utilization_comp_query:
        if item.asset.id not in utilization_organ_dict:
            utilization_organ_dict[item.asset.id] = []
        utilization_organ_dict[item.asset.id].append({
            "id": item.company.id,
            "name": item.company.name,
            "type": item.company.type,
        })

    utilization_dep_query = AssetUtilizationDepartment.objects.filter(
        asset__id__in=all_machine_ids,
        department__isnull=False,
        is_ing=True,
    ).all()
    for item in utilization_dep_query:
        if item.asset.id not in utilization_organ_dict:
            utilization_organ_dict[item.asset.id] = []
        utilization_organ_dict[item.asset.id].append({
            "id": item.department.id,
            "name": item.department.name,
            "type": "department",
        })
    
    utilization_wt_query = AssetUtilizationWorkteam.objects.filter(
        asset__id__in=all_machine_ids,
        workteam__isnull=False,
        is_ing=True,
    ).all()
    for item in utilization_wt_query:
        if item.asset.id not in utilization_organ_dict:
            utilization_organ_dict[item.asset.id] = []
        utilization_organ_dict[item.asset.id].append({
            "id": item.workteam.id,
            "name": item.workteam.name,
            "type": "workteam",
        })
    
    utilization_people_query = AssetUtilizationPeople.objects.filter(
        asset__id__in=all_machine_ids,
        user__isnull=False,
        is_ing=True,
    ).all()
    utilization_people_dict = {}
    for item in utilization_people_query:
        if item.asset.id not in utilization_people_dict:
            utilization_people_dict[item.asset.id] = []
        utilization_people_dict[item.asset.id].append({
            "id": item.user.id,
            "name": item.user.nickname,
        })
    
    for data_i in data_list:
        for i in range(len(data_i["machines"])):
            this_machine = data_i["machines"][i]
            data_i["machines"][i]["utilization_organ"] = utilization_organ_dict.get(this_machine["id"], [])
            data_i["machines"][i]["utilization_people"] = utilization_people_dict.get(this_machine["id"], [])
    
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def maintenance_plan_add(request):
    """
    添加保养计划接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "code": generate_id(),
        "created_by": request.user.id
    }

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的保养计划")
        else:
            default_args["company"] = request.user.company
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                default_args["company"] = company
                del request.json["company_id"]
        else:
            default_args["company"] = request.user.company

    if request.json.get("workteam_id"):
        try:
            workteam = Workteam.objects.get(
                id=request.json.get("workteam_id"),
                is_delete=False
            )
        except Workteam.DoesNotExist:
            return AjaxMsg(code=406, msg="保养班组不存在")
        if workteam.company != default_args["company"]:
            return AjaxMsg(code=406, msg="保养班组不属于当前用户所属公司")
        elif not workteam.enabled:
            return AjaxMsg(code=406, msg="保养班组已禁用, 不可选择")
        else:
            default_args["workteam"] = workteam
            del request.json["workteam_id"]

    if request.json.get("maintenance_type_id"):
        try:
            maintenance_type = ValueDictItem.objects.get(
                id=request.json.get("maintenance_type_id"),
            )
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=406, msg="保养类型不存在")
        default_args["maintenance_type"] = maintenance_type
        del request.json["maintenance_type_id"]
    
    if request.json.get("outtime_handle_id"):
        try:
            outtime_handle = ValueDictItem.objects.get(
                id=request.json.get("outtime_handle_id"),
            )
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=406, msg="超时处理方式不存在")
        default_args["outtime_handle"] = outtime_handle
        del request.json["outtime_handle_id"]
    
    # 提取设备列表
    machine_ids = request.json.get("machine_ids", [])
    if "machine_ids" in request.json:
        del request.json["machine_ids"]
        try:
            del request.json["machines"]
        except KeyError:
            pass

    # 提取保养项列表
    item_ids = request.json.get("item_ids", [])
    if "item_ids" in request.json:
        del request.json["item_ids"]
        try:
            del request.json["items"]
        except KeyError:
            pass

    # 处理时间字段
    time_fields = ['start_time', 'end_time', 'first_start_time']
    for field in time_fields:
        if field in request.json and request.json.get(field):
            try:
                default_args[field] = datetime.strptime(request.json.get(field), '%Y-%m-%d %H:%M:%S')
            except ValueError:
                try:
                    default_args[field] = datetime.strptime(request.json.get(field), '%Y-%m-%d')
                except ValueError:
                    return AjaxMsg(code=406, msg=f"{field}字段格式错误，请使用YYYY-MM-DD或YYYY-MM-DD HH:MM:SS格式")
            del request.json[field]

    if "first_start_time" in default_args:
        default_args["next_execute_time"] = default_args["first_start_time"]

    try:
        with transaction.atomic():
            args = default_args | request.json
            obj = MaintenancePlan.objects.create(**args)

            # 添加保养计划设备
            if machine_ids:
                for machine_id in machine_ids:
                    MaintenancePlanMachine.objects.create(
                        company=obj.company,
                        plan=obj,
                        machine_id=machine_id,
                    )
            
            # 添加保养计划项
            if item_ids:
                for item_id in item_ids:
                    MaintenancePlanItem.objects.create(
                        company=obj.company,
                        plan=obj,
                        item_id=item_id,
                    )
        
        return AjaxMsg(data={"id": obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def maintenance_plan_edit(request):
    """
    修改保养计划接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = MaintenancePlan.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except MaintenancePlan.DoesNotExist:
        return AjaxMsg(code=400, msg="保养计划不存在")

    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的保养计划")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的保养计划")
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                request.json["company"] = company
                del request.json["company_id"]
        else:
            request.json["company"] = this_obj.company

    if request.json.get("workteam_id"):
        try:
            workteam = Workteam.objects.get(
                id=request.json.get("workteam_id"),
                is_delete=False
            )
        except Workteam.DoesNotExist:
            return AjaxMsg(code=400, msg="保养班组不存在")
        if workteam.company != request.json.get("company", this_obj.company):
            return AjaxMsg(code=406, msg="保养班组不属于当前用户所属公司")
        elif not workteam.enabled:
            return AjaxMsg(code=406, msg="保养班组已禁用, 不可选择")
        else:
            request.json["workteam"] = workteam
            del request.json["workteam_id"]

    if request.json.get("maintenance_type_id"):
        try:
            maintenance_type = ValueDictItem.objects.get(
                id=request.json.get("maintenance_type_id"),
            )
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=406, msg="保养类型不存在")
        request.json["maintenance_type"] = maintenance_type
        del request.json["maintenance_type_id"]

    # 提取设备列表
    machine_ids = request.json.get("machine_ids", None)
    if "machine_ids" in request.json:
        del request.json["machine_ids"]

    # 提取保养项列表
    item_ids = request.json.get("item_ids", None)
    if "item_ids" in request.json:
        del request.json["item_ids"]

    # 处理时间字段
    time_fields = ['start_time', 'end_time', 'first_start_time']
    for field in time_fields:
        if field in request.json and request.json.get(field):
            try:
                request.json[field] = datetime.strptime(request.json.get(field), '%Y-%m-%d %H:%M:%S')
            except ValueError:
                try:
                    request.json[field] = datetime.strptime(request.json.get(field), '%Y-%m-%d')
                except ValueError:
                    return AjaxMsg(code=400, msg=f"{field}字段格式错误，请使用YYYY-MM-DD或YYYY-MM-DD HH:MM:SS格式")

    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["id", "code", "created_at", "updated_at", "created_by", "is_delete"]:
                    continue
                setattr(this_obj, key, value)
            
            if this_obj.maintenancetask_set.filter(status="done").count() <= 0:
                this_obj.next_execute_time = this_obj.first_start_time

            # 更新保养计划设备
            if machine_ids is not None:
                # 删除旧的设备关联
                MaintenancePlanMachine.objects.filter(
                    plan=this_obj
                ).delete()
                
                # 添加新的设备关联
                for machine_id in machine_ids:
                    MaintenancePlanMachine.objects.create(
                        company=this_obj.company,
                        plan=this_obj,
                        machine_id=machine_id,
                    )

            # 更新保养计划项
            if item_ids is not None:
                # 删除旧的项关联
                MaintenancePlanItem.objects.filter(
                    plan=this_obj
                ).delete()
                
                # 添加新的项关联
                for item_id in item_ids:
                    MaintenancePlanItem.objects.create(
                        company=this_obj.company,
                        plan=this_obj,
                        item_id=item_id,
                    )
            
            this_obj.save()
        
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def maintenance_plan_delete(request):
    """
    删除保养计划接口
    """
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    if request.user.is_superuser:
        objs = MaintenancePlan.objects.filter(
            id__in=id
        )
    else:
        objs = MaintenancePlan.objects.filter(
            id__in=id,
            company=request.user.company
        )
    
    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的保养计划")
    
    try:
        objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def maintenance_plan_selects(request):
    """
    保养计划下拉选项框接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])

    data_query = MaintenancePlan.objects.filter(
        company=request.user.company,
        is_delete=False,
    )
    
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
        )
    
    enabled = request.json.get("enabled")
    if enabled is not None:
        data_query = data_query.filter(enabled=enabled)
    
    maintenance_type_id = request.json.get("maintenance_type_id")
    if maintenance_type_id:
        data_query = data_query.filter(maintenance_type_id=maintenance_type_id)
    
    # 是否包含保养班组
    include_workteams = request.json.get("include_workteams", False)
    if include_workteams:
        data_query = data_query.select_related('workteam')

    # 是否包含设备
    include_machines = request.json.get("include_machines", False)
    if include_machines:
        data_query = data_query.prefetch_related('maintenanceplanmachine_set__machine')
    
    # 是否包含保养项
    include_items = request.json.get("include_items", False)
    if include_items:
        data_query = data_query.prefetch_related('maintenanceplanitem_set__item')
    
    data_query = data_query.order_by("-created_at").distinct()

    result_data = []
    for item in data_query:
        data_i = {
            "id": item.id,
            "name": item.name,
            "enabled": item.enabled,
            "status": item.status,
            "start_time": item.start_time.strftime('%Y-%m-%d %H:%M:%S') if item.start_time else None,
            "end_time": item.end_time.strftime('%Y-%m-%d %H:%M:%S') if item.end_time else None,
            "cycle_value": item.cycle_value,
            "cycle_type": item.cycle_type,
            "cycle_type_name": item.get_cycle_type_display() if item.cycle_type else None,
            "maintenance_type_id": item.maintenance_type.id if item.maintenance_type else None,
            "maintenance_type_name": item.maintenance_type.label if item.maintenance_type else None,
            "workteam_id": item.workteam.id if item.workteam else None,
            "workteam_name": item.workteam.name if item.workteam else None,
        }

        # 如果需要包含设备
        if include_machines:
            plan_machines = MaintenancePlanMachine.objects.filter(
                plan=item
            ).select_related('machine').order_by('id')
            
            machines_list = []
            for plan_machine in plan_machines:
                machines_list.append({
                    "id": plan_machine.id,
                    "machine_id": plan_machine.machine.id,
                    "machine_name": plan_machine.machine.name,
                    "machine_code": plan_machine.machine.code,
                })
            data_i["machines"] = machines_list
        
        # 如果需要包含保养项
        if include_items:
            plan_items = MaintenancePlanItem.objects.filter(
                plan=item
            ).select_related('item').order_by('id')
            
            items_list = []
            for plan_item in plan_items:
                items_list.append({
                    "id": plan_item.id,
                    "item_id": plan_item.item.id,
                    "item_name": plan_item.item.name,
                    "item_code": plan_item.item.code,
                })
            data_i["items"] = items_list
        
        result_data.append(data_i)
    
    return AjaxMsg(data=result_data)

@require_http_methods(['POST'])
@csrf_exempt
def maintenance_create_task(request):
    """
    根据计划ID立即创建保养任务接口
    参数：id（保养计划ID）
    功能：立即生成一条该计划下的保养任务，开始时间为当前时间
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    plan_id = request.json.get("id")
    if not plan_id:
        return AjaxMsg(code=400, msg="缺少参数id")
    
    # 查询保养计划
    try:
        plan = MaintenancePlan.objects.get(
            id=plan_id,
            is_delete=False
        )
    except MaintenancePlan.DoesNotExist:
        return AjaxMsg(code=406, msg="保养计划不存在")
    
    # 权限检查：只能操作当前用户所属公司的计划
    if plan.company != request.user.company:
        return AjaxMsg(code=406, msg="只能操作当前用户所属公司的保养计划")
    
    # 检查计划是否启用
    if not plan.enabled:
        return AjaxMsg(code=406, msg="保养计划未启用")
    
    # 获取计划下的设备和保养项
    plan_machines = MaintenancePlanMachine.objects.filter(
        plan=plan
    )
    
    plan_items = MaintenancePlanItem.objects.filter(
        plan=plan
    ).select_related('item')
    
    if plan_machines.count() == 0:
        return AjaxMsg(code=406, msg="保养计划下没有设备，无法创建保养任务")
    
    if plan_items.count() == 0:
        return AjaxMsg(code=406, msg="保养计划下没有保养项，无法创建保养任务")
    
    try:
        with transaction.atomic():
            # 计算任务时间
            current_time = datetime.now()
            end_time = current_time + timedelta(hours=plan.use_time)
            
            # 创建保养任务（只包含基本信息）
            task = MaintenanceTask.objects.create(
                company=plan.company,
                plan=plan,
                name=f"{plan.name}-{current_time.strftime('%Y-%m-%d %H:%M')}",
                code=generate_id(),
            )
            
            # 创建保养任务设备（包含执行相关字段）
            for plan_machine in plan_machines:
                task_machine = MaintenanceTaskMachine.objects.create(
                    company=plan.company,
                    task=task,
                    machine=plan_machine.machine,
                    name=f"{task.name}-{plan_machine.machine.name}",
                    code=generate_id(),
                    workteam=plan.workteam,
                    status="wait",
                    start_time=current_time,
                    end_time=end_time,
                    lead_time=plan.lead_time,
                    use_time=plan.use_time,
                    outtime_handle=plan.outtime_handle,
                    total_count=plan_items.count(),
                    wait_count=plan_items.count(),
                    cost=0,
                    created_by=request.user.id,
                    description=plan.description,
                )

                # 触发维保任务创建信号
                maintenance_task_created.send(
                    sender=MaintenanceTaskMachine,
                    task_type="maintenance",
                    task_id=task_machine.id,
                    task_name=task_machine.name,
                    company=plan.company,
                    workteam=task_machine.workteam,
                    execute_user=task_machine.execute_user,
                    start_time=task_machine.start_time,
                    end_time=task_machine.end_time,
                    description=task_machine.description
                )

                # 为每个设备创建保养项
                for plan_item in plan_items:
                    MaintenanceTaskMachineItem.objects.create(
                        company=plan.company,
                        task_machine=task_machine,
                        item=plan_item.item,
                        status="wait",
                    )
            
            # 记录任务日志
            try:
                log_dict = ValueDict.objects.get(
                    company=plan.company,
                    is_delete=False,
                    code="maintenance_task_log_operation_type"
                )
                operation_type = ValueDictItem.objects.get(
                    value_dict=log_dict,
                    value="create"
                )
            except ValueDict.DoesNotExist:
                log_dict = ValueDict.objects.create(
                    company=plan.company,
                    name="保养任务日志操作类型",
                    code="maintenance_task_log_operation_type"
                )
                operation_type = ValueDictItem.objects.create(
                    value_dict=log_dict,
                    label="创建",
                    value="create"
                )
            except ValueDictItem.DoesNotExist:
                log_dict = ValueDict.objects.get(
                    company=plan.company,
                    is_delete=False,
                    code="maintenance_task_log_operation_type"
                )
                operation_type = ValueDictItem.objects.create(
                    value_dict=log_dict,
                    label="创建",
                    value="create"
                )
            
            # 创建任务日志
            MaintenanceTaskLog.objects.create(
                company=plan.company,
                task=task,
                operation_type=operation_type,
                operate_content=f"手动创建保养任务：{task.name}",
                operator=request.user,
                description=f"根据计划 {plan.name} 立即创建保养任务"
            )
            
        return AjaxMsg(data={"id": task.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"创建保养任务失败：{e}")