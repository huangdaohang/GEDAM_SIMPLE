from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from baseinfo.models import ValueDict, ValueDictItem
from maintenance.models import *
from machineManage.models import Machine
from maintenance.signals import (
    maintenance_task_created, 
    maintenance_task_edited, 
    maintenance_task_started, 
    maintenance_task_done, 
    maintenance_task_deleted
)
from customAuth.models import User
from organization.models import Company, Workteam, User2Workteam
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin, generate_id


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def maintenance_task_machine_list(request):
    """
    保养任务设备列表接口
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

    data_query = MaintenanceTaskMachine.objects.filter(
        company=request.user.company,
        is_delete=False,
    ).select_related('task', 'machine', 'execute_user')

    # 权限控制：管理员或有maintenancePlan.list权限的用户可查看全部数据，其他用户只能查看自己班组的任务
    if not check_user_is_admin(request.user) and not request.user.has_perm('maintenancePlan.list'):
        # 获取用户所在的班组
        user_workteams = User2Workteam.objects.filter(
            user=request.user
        ).values_list('workteam_id', flat=True)

        if user_workteams:
            # 只显示保养班组包含用户所在班组的任务
            data_query = data_query.filter(workteam_id__in=user_workteams)
        else:
            # 用户不在任何班组，返回空数据
            return AjaxMsg(data={
                "list": [],
                "total": 0,
                "pageNum": page,
                "pageSize": limit
            })

    # 按任务状态
    status = request.json.get("status")
    if status:
        data_query = data_query.filter(status=status)
    is_done = request.json.get("is_done")
    if type(is_done) == bool:
        if is_done:
            data_query = data_query.filter(
                status="done"
            )
        else:
            data_query = data_query.filter(
                status__in=["wait", "ing"]
            )

    maintenance_type_value = request.json.get("maintenance_type_id")
    if maintenance_type_value:
        data_query = data_query.filter(
            maintenance_type__value=maintenance_type_value
        )

    # 按设备id筛选
    machine_id = request.json.get("machine_id")
    if machine_id:
        data_query = data_query.filter(machine__id=machine_id)

    # 按班组id筛选
    workteam_id = request.json.get("workteam_id")
    if workteam_id:
        data_query = data_query.filter(workteam__id=workteam_id)
        
    # 按名称筛选
    task_code = request.json.get("task_code")
    if task_code:
        data_query = data_query.filter(
            Q(task__code__icontains=task_code)
            | Q(task__name__icontains=task_code)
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
    for item in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": item.id,
            "task_id": item.task.id if item.task else None,
            "task_name": item.task.name if item.task else None,
            "task_code": item.task.code if item.task else None,
            "name": item.name,
            "code": item.code,
            "machine_id": item.machine.id if item.machine else None,
            "machine_name": item.machine.name if item.machine else None,
            "machine_code": item.machine.code if item.machine else None,
            "machine_model": item.machine.model if item.machine else None,
            "machine_status": item.machine.assetstatus.name if item.machine and item.machine.assetstatus else None,
            "status": item.status,
            "start_time": item.start_time.strftime('%Y-%m-%d %H:%M:%S') if item.start_time else None,
            "end_time": item.end_time.strftime('%Y-%m-%d %H:%M:%S') if item.end_time else None,
            "actual_start_time": item.actual_start_time.strftime('%Y-%m-%d %H:%M:%S') if item.actual_start_time else None,
            "actual_end_time": item.actual_end_time.strftime('%Y-%m-%d %H:%M:%S') if item.actual_end_time else None,
            "actual_use_time": item.actual_use_time,
            "total_count": item.total_count,
            "wait_count": item.wait_count,
            "lead_time": item.lead_time,
            "use_time": item.use_time,
            "outtime_handle_id": item.outtime_handle.id if item.outtime_handle else None,
            "outtime_handle_label": item.outtime_handle.label if item.outtime_handle else None,
            "maintenance_type_id": item.maintenance_type.id if item.maintenance_type else None,
            "maintenance_type_label": item.maintenance_type.label if item.maintenance_type else None,
            "cost": item.cost,
            "description": item.description,
            "workteam_id": item.workteam.id if item.workteam else None,
            "workteam_name": item.workteam.name if item.workteam else None,
            "execute_user_id": item.execute_user.id if item.execute_user else None,
            "execute_user_name": item.execute_user.nickname if item.execute_user else None,
            "result": item.result,
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
            "created_at": datetime.strftime(item.created_at, '%Y-%m-%d %H:%M:%S'),
            "item_ids": [],
            "items": []
        }
        for obj in item.items.filter(item__isnull=False).all():
            data_i["item_ids"].append(obj.item.id)
            data_i["items"].append({
                "id": obj.id,
                "item_id": obj.item.id,
                "name": obj.item.name,
                "code": obj.item.code,
                "content": obj.item.content,
                "work_hours": obj.item.work_hours,
                "maintenance_type_id": obj.item.maintenance_type.id if obj.item.maintenance_type else None,
                "maintenance_type_label": obj.item.maintenance_type.label if obj.item.maintenance_type else None,
                "status": obj.status,
            })
        data_list.append(data_i)
    
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def maintenance_task_machine_add(request):
    """
    新增保养任务设备接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    # 准备保养任务基本信息
    task_args = {
        "name": request.json.get("name"),
        "code": generate_id(),
    }

    # 准备保养任务设备信息
    task_machine_args = {
        "name": request.json.get("name", ""),  # 使用任务名称
        "code": generate_id(),
        "use_time": int(request.json.get("use_time", 1)),
        "lead_time": int(request.json.get("lead_time", 1)),
        "cost": float(request.json.get("cost", 0)),
        "description": request.json.get("description"),
    }

    start_time = request.json.get("start_time")
    if not start_time:
        return AjaxMsg(code=406, msg="缺少参数任务应开始时间：start_time")
    task_machine_args["start_time"] = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
    task_machine_args["end_time"] = task_machine_args["start_time"] + timedelta(hours=task_machine_args["use_time"])

    itme_ids = request.json.get("item_ids", [])
    if not itme_ids:
        return AjaxMsg(code=406, msg="缺少参数保养项目：item_ids")
    task_machine_args["total_count"] = len(itme_ids)
    task_machine_args["wait_count"] = len(itme_ids)
    
    machine_id = request.json.get("machine_id")
    if not machine_id:
        return AjaxMsg(code=406, msg="缺少参数保养设备：machine_id")

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的数据")
        else:
            task_args["company"] = request.user.company
            task_machine_args["company"] = request.user.company
    else:
        if "company_id" in request.json:
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                task_args["company"] = company
                task_machine_args["company"] = company
                del request.json["company_id"]
        else:
            task_args["company"] = request.user.company
            task_machine_args["company"] = request.user.company

    if request.json.get("outtime_handle_id"):
        try:
            outtime_handle = ValueDictItem.objects.get(id=request.json.get("outtime_handle_id"))
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=406, msg="超时处理方式不存在")
        else:
            task_machine_args["outtime_handle"] = outtime_handle
            del request.json["outtime_handle_id"]

    if request.json.get("maintenance_type_id"):
        try:
            maintenance_type = ValueDictItem.objects.get(id=request.json.get("maintenance_type_id"))
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=406, msg="保养类型不存在")
        else:
            task_machine_args["maintenance_type"] = maintenance_type
            del request.json["maintenance_type_id"]

    if request.json.get("workteam_id"):
        try:
            workteam = Workteam.objects.get(id=request.json.get("workteam_id"))
        except Workteam.DoesNotExist:
            return AjaxMsg(code=406, msg="保养班组不存在")
        if workteam.company != request.json.get("company", this_obj.company):
            return AjaxMsg(code=406, msg="保养班组不属于当前用户所属公司")
        elif not workteam.enabled:
            return AjaxMsg(code=406, msg="保养班组已禁用, 不可选择")
        else:
            task_machine_args["workteam"] = workteam
            del request.json["workteam_id"]
    
    # 处理执行人
    if request.json.get("execute_user_id"):
        try:
            execute_user = User.objects.get(id=request.json.get("execute_user_id"))
        except User.DoesNotExist:
            return AjaxMsg(code=406, msg="执行人不存在")
        else:
            task_machine_args["execute_user"] = execute_user
            del request.json["execute_user_id"]
    
    try:
        with transaction.atomic():
            # 创建保养任务（只包含基本信息）
            task = MaintenanceTask.objects.create(**task_args)

            # 创建保养任务设备（包含执行相关字段）
            this_obj = MaintenanceTaskMachine.objects.create(
                task=task,
                machine_id=machine_id,
                **task_machine_args
            )

            # 触发维保任务创建信号
            maintenance_task_created.send(
                sender=MaintenanceTaskMachine,
                task_type="maintenance",
                task_id=this_obj.id,
                task_name=this_obj.name,
                company=this_obj.company,
                workteam=this_obj.workteam,
                execute_user=this_obj.execute_user,
                start_time=this_obj.start_time
            )

            items = []
            for item_id in itme_ids:
                task_machine_item = MaintenanceTaskMachineItem.objects.create(
                    company=this_obj.company,
                    task_machine=this_obj,
                    item_id=item_id
                )
                items.append({
                    "id": task_machine_item.id,
                    "item_id": task_machine_item.item_id,
                    "item_name": task_machine_item.item.name,
                    "item_code": task_machine_item.item.code,
                    "work_hours": task_machine_item.item.work_hours,
                    "content": task_machine_item.item.content,
                })
        return AjaxMsg(data={
            "id": this_obj.id,
            "items": items
        })
    except Exception as e:
        return AjaxMsg(code=500, msg=f"新增失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def maintenance_task_machine_edit(request):
    """
    编辑保养任务设备接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    id = request.json.get("id")
    if not id:
        return AjaxMsg(code=406, msg="缺少参数id")
    try:
        this_obj = MaintenanceTaskMachine.objects.get(
            id=id,
            is_delete=False
        )
    except MaintenanceTaskMachine.DoesNotExist:
        return AjaxMsg(code=400, msg="保养任务设备不存在")

    # 权限检查
    if this_obj.company != request.user.company:
        return AjaxMsg(code=406, msg="只能修改当前用户所属公司的保养任务设备")

    if this_obj.status != "wait" and this_obj.status != "cancel":
        return AjaxMsg(code=406, msg="任务已经开始，不能修改")

    task = this_obj.task
    task_args = {
        "name": request.json.get("name", task.name),
    }
    task_machine_args = {
        "name": request.json.get("name", this_obj.name),
        "lead_time": float(request.json.get("lead_time", this_obj.lead_time)),
        "use_time": float(request.json.get("lead_time", this_obj.use_time)),
        "cost": request.json.get("lead_time", this_obj.cost),
        "description": request.json.get("lead_time", this_obj.description),
    }

    machine_id = request.json.get("machine_id")
    if not machine_id:
        return AjaxMsg(code=406, msg="缺少参数保养设备：machine_id")

    # 处理任务起止时间
    if request.json.get("start_time"):
        start_time = datetime.strptime(request.json.get("start_time"), '%Y-%m-%d %H:%M:%S')
        task_args["start_time"] = start_time
        task_machine_args["start_time"] = start_time

        end_time = task_machine_args["start_time"] + timedelta(hours=task_machine_args["use_time"])
        task_args["end_time"] = end_time
        task_machine_args["end_time"] = end_time

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的保养计划")
        else:
            task_args["company"] = request.user.company
            task_machine_args["company"] = request.user.company
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                task_args["company"] = company
                task_machine_args["company"] = company
                del request.json["company_id"]
        else:
            task_args["company"] = this_obj.company
            task_machine_args["company"] = this_obj.company

    # 处理超时处理方式
    if request.json.get("outtime_handle_id"):
        try:
            outtime_handle = ValueDictItem.objects.get(id=request.json.get("outtime_handle_id"))
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=406, msg="超时处理方式不存在")
        else:
            task_machine_args["outtime_handle"] = outtime_handle

    # 处理保养类型
    if request.json.get("maintenance_type_id"):
        try:
            maintenance_type = ValueDictItem.objects.get(id=request.json.get("maintenance_type_id"))
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=406, msg="保养类型不存在")
        else:
            task_machine_args["maintenance_type"] = maintenance_type

    # 处理班组
    if request.json.get("workteam_id"):
        try:
            workteam = Workteam.objects.get(id=request.json.get("workteam_id"))
        except Workteam.DoesNotExist:
            return AjaxMsg(code=406, msg="保养班组不存在")
        if workteam.company != request.json.get("company", this_obj.company):
            return AjaxMsg(code=406, msg="保养班组不属于当前用户所属公司")
        elif not workteam.enabled:
            return AjaxMsg(code=406, msg="保养班组已禁用, 不可选择")
        else:
            task_machine_args["workteam"] = workteam

    # 处理执行人
    if request.json.get("execute_user_id"):
        try:
            execute_user = User.objects.get(
                id=request.json.get("execute_user_id"),
                is_delete=False
            )
        except User.DoesNotExist:
            return AjaxMsg(code=406, msg="执行人不存在")
        else:
            task_machine_args["execute_user"] = execute_user

    # 处理结果
    if "result" in request.json:
        task_machine_args["result"] = request.json.get("result")

    # 处理保养项列表
    item_ids = request.json.get("item_ids", None)
    item_count = len(item_ids) if item_ids is not None else None
    if item_ids is not None and item_count <= 0:
        return AjaxMsg(code=406, msg="保养项不能为空")

    try:
        with transaction.atomic():
            # 更新保养任务基本信息
            if task_args:
                for key, value in task_args.items():
                    setattr(task, key, value)
                task.save()
            # 更新保养任务设备信息
            if task_machine_args:
                for key, value in task_machine_args.items():
                    setattr(this_obj, key, value)
            # 如果传入了保养项列表，重新创建保养项
            if item_ids is not None:
                task_machine_args["total_count"] = item_count
                task_machine_args["wait_count"] = item_count
                this_obj.total_count = item_count
                this_obj.wait_count = item_count

                # 删除原有的保养项
                MaintenanceTaskMachineItem.objects.filter(task_machine=this_obj).delete()
                items = []
                for item_id in item_ids:
                    task_machine_item = MaintenanceTaskMachineItem.objects.create(
                        company=this_obj.company,
                        task_machine=this_obj,
                        item_id=item_id
                    )
                    items.append({
                        "id": task_machine_item.id,
                        "item_id": task_machine_item.item_id,
                        "item_name": task_machine_item.item.name,
                        "item_code": task_machine_item.item.code,
                        "work_hours": task_machine_item.item.work_hours,
                        "content": task_machine_item.item.content,
                    })
            else:
                # 如果没有传入保养项列表，返回现有的保养项
                items = []
                for task_machine_item in MaintenanceTaskMachineItem.objects.filter(task_machine=this_obj):
                    items.append({
                        "id": task_machine_item.id,
                        "item_id": task_machine_item.item_id,
                        "item_name": task_machine_item.item.name,
                        "item_code": task_machine_item.item.code,
                        "work_hours": task_machine_item.item.work_hours,
                        "content": task_machine_item.item.content,
                    })
            this_obj.save()

            # 更新mytask
            maintenance_task_edited.send(
                sender=MaintenanceTaskMachine,
                task_type="maintenance",
                task_id=this_obj.id,
                task_name=this_obj.name,
                company=this_obj.company,
                workteam=this_obj.workteam,
                execute_user=this_obj.execute_user,
                start_time=this_obj.start_time,
                end_time=this_obj.end_time,
                description=this_obj.description
            )

        return AjaxMsg(data={
            "id": this_obj.id,
            "items": items
        })
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def maintenance_task_machine_delete(request):
    """
    删除保养任务设备接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]

    objs = MaintenanceTaskMachine.objects.filter(
        id__in=id,
        company=request.user.company
    )
    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的数据")
    
    try:
        with transaction.atomic():
            for obj in objs:
                task = obj.task
                obj.is_delete = True
                obj.save()

                # 触发删除信号，删除对应的MyMaintenanceTask记录
                maintenance_task_deleted.send(
                    sender=MaintenanceTaskMachine,
                    task_id=obj.id
                )

                # 如果该任务下没有其他设备了，也删除任务
                remaining_machines = MaintenanceTaskMachine.objects.filter(
                    task=task,
                    is_delete=False
                ).count()

                if remaining_machines == 0:
                    task.is_delete = True
                    task.save()
        
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def maintenance_task_machine_detail(request):
    """
    保养任务设备明细接口（用于移动端获取任务详情）
    根据任务id获取任务下的所有巡检点以及巡检点下的所有巡检项数据
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    task_machine_id = request.json.get("id")
    if not task_machine_id:
        return AjaxMsg(code=406, msg="缺少参数id")
    
    try:
        this_obj = MaintenanceTaskMachine.objects.get(
            id=task_machine_id,
            is_delete=False
        )
    except MaintenanceTaskMachine.DoesNotExist:
        return AjaxMsg(code=406, msg="保养任务设备不存在")

    # 获取用户所在的班组
    # user_workteams = User2Workteam.objects.filter(
    #     user=request.user
    # ).values_list('workteam_id', flat=True)

    # if not user_workteams:
    #     return AjaxMsg(code=406, msg="只能查看所属班组的保养任务")

    # # 检查任务是否包含用户所在班组
    # if this_obj.workteam_id not in user_workteams:
    #     return AjaxMsg(code=406, msg="只能查看所属班组的保养任务")

    task_machine_items = MaintenanceTaskMachineItem.objects.filter(
        task_machine=this_obj,
    ).distinct()

    result = {
        "id": this_obj.id,
        "name": this_obj.name,
        "code": this_obj.code,
        "lead_time": this_obj.lead_time,
        "use_time": this_obj.use_time,
        "outtime_handle_id": this_obj.outtime_handle.id if this_obj.outtime_handle else None,
        "outtime_handle_label": this_obj.outtime_handle.label if this_obj.outtime_handle else None,
        "status": this_obj.status,
        "maintenance_type_id": this_obj.maintenance_type.id if this_obj.maintenance_type else None,
        "maintenance_type_label": this_obj.maintenance_type.label if this_obj.maintenance_type else None,
        
        "start_time": datetime.strftime(this_obj.start_time, '%Y-%m-%d %H:%M:%S'),
        "end_time": datetime.strftime(this_obj.end_time, '%Y-%m-%d %H:%M:%S') if this_obj.end_time else None,
        "actual_start_time": datetime.strftime(this_obj.actual_start_time, '%Y-%m-%d %H:%M:%S') if this_obj.actual_start_time else None,
        "actual_end_time": datetime.strftime(this_obj.actual_end_time, '%Y-%m-%d %H:%M:%S') if this_obj.actual_end_time else None,
        "actual_use_time": this_obj.actual_use_time,
        "cost": this_obj.cost,
        "description": this_obj.description,
        "total_count": this_obj.total_count,
        "wait_count": this_obj.wait_count,
        "workteam_id": this_obj.workteam.id if this_obj.workteam else None,
        "workteam_name": this_obj.workteam.name if this_obj.workteam else None,
        "execute_user_id": this_obj.execute_user.id if this_obj.execute_user else None,
        "execute_user_name": this_obj.execute_user.username if this_obj.execute_user else None,
        "result": this_obj.result,
    }
    if this_obj.task:
        result["task_id"] = this_obj.task.id
        result["task_name"] = this_obj.task.name
        result["task_code"] = this_obj.task.code
    else:
        result["task_id"] = None
        result["task_name"] = None
        result["task_code"] = None
    if this_obj.machine:
        result["machine_id"] = this_obj.machine.id
        result["machine_name"] = this_obj.machine.name
        result["machine_code"] = this_obj.machine.code
        result["machine_model"] = this_obj.machine.model
        if this_obj.machine.address:
            result["machine_address_id"] = this_obj.machine.address.id
            result["machine_address_name"] = this_obj.machine.address.name
        else:
            result["machine_address_id"] = None
            result["machine_address_name"] = None
    else:
        result["machine_id"] = None
        result["machine_name"] = None
        result["machine_code"] = None
        result["machine_model"] = None
        result["machine_address_id"] = None
        result["machine_address_name"] = None
    
    itmes = [
        {
            "id": item.id,
            "item_id": item.item.id,
            "item_name": item.item.name,
            "item_code": item.item.code,
            "item_content": item.item.content,
            "item_work_hours": item.item.work_hours,
            "item_description": item.item.description,
            "status": item.status,
        }
        for item in task_machine_items
    ]
    result["items"] = itmes
    return AjaxMsg(data=result)

@require_http_methods(['POST'])
@csrf_exempt
def maintenance_task_machine_execute(request):
    """
    执行保养任务设备接口
    参数：id（保养任务设备的id）
    功能：开始执行保养任务设备，将状态从"wait"改为"ing"，并设置实际开始时间
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    task_machine_id = request.json.get("id")
    if not task_machine_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    try:
        this_obj = MaintenanceTaskMachine.objects.get(
            id=task_machine_id,
            is_delete=False
        )
    except MaintenanceTaskMachine.DoesNotExist:
        return AjaxMsg(code=406, msg="保养任务设备不存在")

    if this_obj.company != request.user.company:
        return AjaxMsg(code=406, msg="只能操作当前用户所属公司的保养任务设备")

    # 检查任务状态
    if this_obj.status == "done":
        return AjaxMsg(code=406, msg="任务已完成，无法执行")
    if this_obj.status == "cancel":
        return AjaxMsg(code=406, msg="任务已取消，无法执行")
    
    # 添加任务日志
    try:
        log_dict = ValueDict.objects.get(
            company=this_obj.company,
            is_delete=False,
            code="maintenance_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.get(
            value_dict=log_dict,
            value="execute"
        )
    except ValueDict.DoesNotExist:
        log_dict = ValueDict.objects.create(
            company=this_obj.company,
            name="保养任务日志操作类型",
            code="maintenance_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="执行",
            value="execute"
        )
    except ValueDictItem.DoesNotExist:
        log_dict = ValueDict.objects.get(
            company=this_obj.company,
            is_delete=False,
            code="maintenance_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="执行",
            value="execute"
        )

    actual_start_time = request.json.get("actual_start_time")
    if actual_start_time:
        actual_start_time = datetime.strptime(actual_start_time, '%Y-%m-%d %H:%M:%S')
    else:
        actual_start_time = this_obj.actual_start_time or datetime.now()
    actual_end_time = request.json.get("actual_end_time")
    if actual_end_time:
        actual_end_time = datetime.strptime(actual_end_time, '%Y-%m-%d %H:%M:%S')
    else:
        actual_end_time = this_obj.actual_end_time

    item_value = request.json.get("item_value", [])
    item_value_dict = {}
    item_ids = []
    for value_i in item_value:
        item_ids.append(value_i["item_id"])
        item_value_dict[value_i["item_id"]] = value_i["value"]

    item_query = MaintenanceTaskMachineItem.objects.filter(
        task_machine=this_obj,
        item_id__in=item_ids
    ).all()
    item_dict = {item.item.id: item for item in item_query}
    
    try:
        with transaction.atomic():
            # 更新任务信息
            # 判断是否首次开始任务
            is_first_start = this_obj.status == "wait"
            this_obj.status = "ing"
            this_obj.actual_start_time = actual_start_time
            this_obj.actual_end_time = actual_end_time
            if this_obj.actual_end_time:
                use_time = (this_obj.actual_end_time - this_obj.actual_start_time).total_seconds()
                this_obj.actual_use_time = round(use_time / 3600, 2)

            this_obj.execute_user = request.user
            this_obj.result = request.json.get("result")

            # 如果是首次开始任务，触发维保任务开始信号
            if is_first_start:
                maintenance_task_started.send(
                    sender=MaintenanceTaskMachine,
                    task_id=this_obj.id,
                    task_type="maintenance",
                    executor=request.user
                )
            
            item_logs = []
            if item_value_dict:
                for item in this_obj.items.all():
                    this_item_value = item_value_dict.get(item.item.id)
                    this_item_obj = item_dict.get(item.item.id)
                    if this_item_value is None or this_item_value == "wait":
                        continue
                    else:
                        if this_item_obj.status == "wait":
                            this_obj.wait_count -= 1
                            this_item_obj.status = this_item_value
                        this_item_obj.save()
                        item_name = this_item_obj.item.name if this_item_obj.item else "未知"
                        item_log = f"{item_name} 完成" if this_item_value == "done" else f"{item_name} 不保养"
                        item_logs.append(item_log)

            this_obj.save()
            item_logs_str = ",".join(item_logs)
            machine_name = this_obj.machine.name if this_obj.machine else "未知设备"
            # 创建任务日志
            MaintenanceTaskLog.objects.create(
                company=this_obj.company,
                task=this_obj.task,
                machine=this_obj.machine,
                operation_type=operation_type,
                operate_content=f"{machine_name}保养: {item_logs_str}",
                operator=request.user,
                description=f"设备：{this_obj.machine.name if this_obj.machine else '无'}"
            )

        result = {
            "id": this_obj.id,
            "status": this_obj.status,
            "actual_start_time": datetime.strftime(this_obj.actual_start_time, '%Y-%m-%d %H:%M:%S')
        }

        return AjaxMsg(data=result)
    except Exception as e:
        return AjaxMsg(code=500, msg=f"执行失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def maintenance_task_machine_execute_item(request):
    """
    执行保养任务设备接口（PC端更新单个保养项）
    参数：id（保养任务设备项的id）
    功能：开始执行保养任务设备，将状态从"wait"改为"ing"，并设置实际开始时间
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    task_machine_item_id = request.json.get("id")
    if not task_machine_item_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    try:
        this_obj = MaintenanceTaskMachineItem.objects.get(
            id=task_machine_item_id,
        )
    except MaintenanceTaskMachineItem.DoesNotExist:
        return AjaxMsg(code=406, msg="数据不存在")

    task_machine = this_obj.task_machine
    if task_machine.company != request.user.company:
        return AjaxMsg(code=406, msg="只能操作当前用户所属公司的保养任务")

    # 检查任务状态
    if task_machine.status == "cancel":
        return AjaxMsg(code=406, msg="任务已取消，无法执行")
    if task_machine.status == "done":
        return AjaxMsg(code=406, msg="任务已完成，无需执行")
    
    # 添加任务日志
    try:
        log_dict = ValueDict.objects.get(
            company=this_obj.company,
            is_delete=False,
            code="maintenance_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.get(
            value_dict=log_dict,
            value="execute"
        )
    except ValueDict.DoesNotExist:
        log_dict = ValueDict.objects.create(
            company=this_obj.company,
            name="保养任务日志操作类型",
            code="maintenance_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="执行",
            value="execute"
        )
    except ValueDictItem.DoesNotExist:
        log_dict = ValueDict.objects.get(
            company=this_obj.company,
            is_delete=False,
            code="maintenance_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="执行",
            value="execute"
        )
    
    execute_status = request.json.get("status")
    execute_result = request.json.get("result")
    try:
        with transaction.atomic():
            if task_machine.actual_start_time is None:
                task_machine.actual_start_time = datetime.now()
                task_machine.status = "ing"
                # 触发维保任务开始信号
                maintenance_task_started.send(
                    sender=MaintenanceTaskMachine,
                    task_id=task_machine.id,
                    task_type="maintenance",
                    executor=request.user
                )
            task_machine.execute_user = request.user
            if execute_status != "wait":
                task_machine.wait_count -= 1
                this_obj.status = execute_status
                machine_name = task_machine.machine.name if task_machine.machine else "未知设备"
                item_name = this_obj.item.name if this_obj.item else "未知"
                log_str = f"{item_name} 完成" if execute_status == "done" else f"{this_obj.item.name} 不保养"
                log = MaintenanceTaskLog(
                    company=task_machine.company,
                    task=task_machine.task,
                    machine=task_machine.machine,
                    operation_type=operation_type,
                    operate_content=f"{machine_name}保养: {log_str}",
                    operator=request.user
                )
            this_obj.save()
            task_machine.result = execute_result
            task_machine.save()
            log.save()

        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"执行失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def maintenance_task_machine_done(request):
    """
    完成保养任务设备接口
    参数：id（保养任务设备的id）
    功能：完成保养任务设备，将状态改为"done"，并设置实际结束时间和实际用时
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    task_machine_id = request.json.get("id")
    if not task_machine_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    try:
        this_obj = MaintenanceTaskMachine.objects.get(
            id=task_machine_id,
            is_delete=False
        )
    except MaintenanceTaskMachine.DoesNotExist:
        return AjaxMsg(code=406, msg="保养任务设备不存在")

    if this_obj.company != request.user.company:
        return AjaxMsg(code=406, msg="只能操作当前用户所属公司的保养任务设备")

    # 检查任务状态
    if this_obj.status == "cancel":
        return AjaxMsg(code=406, msg="任务已取消")
    
    # 添加任务日志
    try:
        log_dict = ValueDict.objects.get(
            company=this_obj.company,
            is_delete=False,
            code="maintenance_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.get(
            value_dict=log_dict,
            value="done"
        )
    except ValueDict.DoesNotExist:
        log_dict = ValueDict.objects.create(
            company=this_obj.company,
            name="保养任务日志操作类型",
            code="maintenance_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="完成",
            value="done"
        )
    except ValueDictItem.DoesNotExist:
        log_dict = ValueDict.objects.get(
            company=this_obj.company,
            is_delete=False,
            code="maintenance_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="完成",
            value="done"
        )

    try:
        with transaction.atomic():
            this_obj.status = "done"
            if not this_obj.actual_end_time:
                this_obj.actual_end_time = datetime.now()

            # 如果任务还没有实际开始时间，则设置为现在
            if not this_obj.actual_start_time:
                this_obj.actual_start_time = datetime.now()

            # 计算实际用时（小时）
            use_time = (this_obj.actual_end_time - this_obj.actual_start_time).total_seconds()
            this_obj.actual_use_time = round(use_time / 3600, 2)
            this_obj.save()

            # 更新所属任务的状态
            task = this_obj.task
            if task is not None:
                wait_count = MaintenanceTaskMachine.filter(
                    is_delete=False,
                    task=task,
                    status="wait"
                ).count()
                if wait_count == 0:
                    task.status = "done"
                    task.save()
                    
                    # 更新计划的执行时间
                    if task.plan is not None:
                        task.plan.last_execute_time = this_obj.actual_start_time
                        next_time = MaintenanceTask.objects.filter(
                            plan=task.plan,
                            status="wait"
                        ).order_by("start_time")
                        if next_time.exists():
                            task.plan.next_execute_time = next_time.first().start_time
                        else:
                            task.plan.next_execute_time = None
                        task.plan.save()

            # 触发维保任务结束信号
            maintenance_task_done.send(
                sender=MaintenanceTaskMachine,
                task_id=this_obj.id
            )

            # 统计保养项的完成情况
            done_items = this_obj.items.filter(status="done")
            done_item_name = [item.item.name for item in done_items]
            done_item_str = ";".join(done_item_name)

            # 创建任务日志
            MaintenanceTaskLog.objects.create(
                company=this_obj.company,
                task=this_obj.task,
                machine=this_obj.machine,
                operation_type=operation_type,
                operate_content=f"完成保养任务设备：{this_obj.name}",
                operator=request.user,
                description=f"设备：{this_obj.machine.name if this_obj.machine else '无'}，完成保养项：{done_item_str}"
            )

        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"完成失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def maintenance_task_machine_logs(request):
    """
    通过任务设备id获取保养任务日志接口
    """
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    task_machine_id = request.json.get("id")
    if not task_machine_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    try:
        task_machine = MaintenanceTaskMachine.objects.get(
            id=task_machine_id,
            is_delete=False
        )
    except MaintenanceTaskMachine.DoesNotExist:
        return AjaxMsg(code=406, msg="保养任务设备不存在")

    if not request.user.is_superuser and task_machine.company != request.user.company:
        return AjaxMsg(code=406, msg="只能查看当前用户所属公司的保养任务日志")

    # 查询日志数据
    log_query = MaintenanceTaskLog.objects.filter(
        task=task_machine.task
    ).order_by('-operate_time')

    data_count = log_query.count()

    data_list = []
    for log in Paginator(log_query, limit).get_page(page):
        data_list.append({
            "id": log.id,
            "task_id": log.task.id,
            "task_name": log.task.name,
            "machine_id": log.machine.id if log.machine else None,
            "machine_name": log.machine.name if log.machine else None,
            "operation_type_id": log.operation_type.id if log.operation_type else None,
            "operation_type_label": log.operation_type.label if log.operation_type else None,
            "operate_content": log.operate_content,
            "operator_id": log.operator.id if log.operator else None,
            "operator_name": log.operator.nickname if log.operator else None,
            "operate_time": datetime.strftime(log.operate_time, '%Y-%m-%d %H:%M:%S') if log.operate_time else None,
            "description": log.description,
        })

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def maintenance_task_machine_get_logs_by_machine(request):
    """
    通过设备id获取保养任务日志接口
    """
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    machine_id = request.json.get("id")
    if not machine_id:
        return AjaxMsg(code=400, msg="缺少参数设备id")

    try:
        machine = Machine.objects.get(
            id=machine_id,
            is_delete=False
        )
    except Machine.DoesNotExist:
        return AjaxMsg(code=406, msg="设备不存在")

    if not request.user.is_superuser and machine.company != request.user.company:
        return AjaxMsg(code=406, msg="只能查看当前用户所属公司的设备日志")

    # 查询日志数据
    log_query = MaintenanceTaskLog.objects.filter(
        machine=machine
    ).order_by('-operate_time')

    data_count = log_query.count()

    data_list = []
    for log in Paginator(log_query, limit).get_page(page):
        data_list.append({
            "id": log.id,
            "task_id": log.task.id,
            "task_name": log.task.name,
            "machine_id": log.machine.id if log.machine else None,
            "machine_name": log.machine.name if log.machine else None,
            "operation_type_id": log.operation_type.id if log.operation_type else None,
            "operation_type_label": log.operation_type.label if log.operation_type else None,
            "operate_content": log.operate_content,
            "operator_id": log.operator.id if log.operator else None,
            "operator_name": log.operator.nickname if log.operator else None,
            "operate_time": datetime.strftime(log.operate_time, '%Y-%m-%d %H:%M:%S') if log.operate_time else None,
            "description": log.description,
        })

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })