import json
from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.core.paginator import Paginator
from datetime import datetime, timedelta, date
from calendar import monthrange
from baseinfo.models import ValueDict, ValueDictItem, CalenderHoliday
from machineManage.models import Machine
from maintenance.models import *
from maintenance.signals import (
    inspection_fault_signal, 
    maintenance_task_created, 
    maintenance_task_edited, 
    maintenance_task_started, 
    maintenance_task_done, 
    maintenance_task_cancel, 
    maintenance_task_deleted
)
from organization.models import Company, Workteam, User2Workteam
from myutils.tool import check_user_is_admin, generate_id
from myutils.response import AjaxMsg


# 巡检任务列表接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_task_list(request):
    """
    巡检任务列表接口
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

    data_query = InspectionTask.objects.filter(
        company=request.user.company,
        is_delete=False,
    ).select_related('workteam')

    # 权限控制：管理员或有inspectionPlan.list权限的用户可查看全部数据，其他用户只能查看自己班组的任务
    if not check_user_is_admin(request.user) and not request.user.has_perm('inspectionPlan.list'):
        # 获取用户所在的班组
        user_workteams = User2Workteam.objects.filter(
            user=request.user
        ).values_list('workteam_id', flat=True)

        if user_workteams:
            # 只显示巡检班组包含用户所在班组的任务
            data_query = data_query.filter(workteam_id__in=user_workteams)
        else:
            # 用户不在任何班组，返回空数据
            return AjaxMsg(data={
                "list": [],
                "total": 0,
                "pageNum": page,
                "pageSize": limit
            })

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
        )
    
    workteam_id = request.json.get("workteam_id")
    if workteam_id:
        data_query = data_query.filter(
            workteam__id=workteam_id
        )

    status = request.json.get("status")
    if status:
        data_query = data_query.filter(
            status=status
        )

    is_done = request.json.get("is_done")
    if type(is_done) == bool:
        if is_done == True:
            data_query = data_query.filter(
                status="done"
            )
        else:
            data_query = data_query.filter(
                status__in=["wait", "ing"]
            )

    plan_id = request.json.get("plan_id")
    if plan_id:
        data_query = data_query.filter(
            plan__id=plan_id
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
    for item in Paginator(data_query, limit).get_page(page):
        # 获取巡检任务点位
        task_ids.append(item.id)
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "status": item.status,
            "start_time": item.start_time.strftime('%Y-%m-%d %H:%M:%S') if item.start_time else None,
            "end_time": item.end_time.strftime('%Y-%m-%d %H:%M:%S') if item.end_time else None,
            "lead_time": item.lead_time,
            "outtime_handle_id": item.outtime_handle.id if item.outtime_handle else None,
            "outtime_handle_label": item.outtime_handle.label if item.outtime_handle else None,
            "actual_start_time": item.actual_start_time.strftime('%Y-%m-%d %H:%M:%S') if item.actual_start_time else None,
            "actual_end_time": item.actual_end_time.strftime('%Y-%m-%d %H:%M:%S') if item.actual_end_time else None,
            "actual_use_time": item.actual_use_time,
            "wait_count": item.wait_count,
            "normal_count": item.normal_count,
            "fault_count": item.fault_count,
            "is_sequence": item.is_sequence,
            "lead_time": item.lead_time,
            "outtime_handle_id": item.outtime_handle.id if item.outtime_handle else None,
            "outtime_handle_name": item.outtime_handle.label if item.outtime_handle else None,
            "actual_use_time": item.actual_use_time,
            # "plan_id": item.plan.id if item.plan else None,
            # "plan_name": item.plan.name if item.plan else None,
            # "plan_code": item.plan.code if item.plan else None,
            "workteam_id": item.workteam.id if item.workteam else None,
            "workteam_name": item.workteam.name if item.workteam else None,
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
            "description": item.description,
            "created_at": datetime.strftime(item.created_at, '%Y-%m-%d %H:%M:%S'),
            "updated_at": datetime.strftime(item.updated_at, '%Y-%m-%d %H:%M:%S') \
                if item.updated_at else None
        }
        if item.plan:
            data_i["plan_id"] = item.plan.id
            data_i["plan_name"] = item.plan.name
            data_i["plan_code"] = item.plan.code
            data_i["plan_use_time"] = item.plan.use_time
            data_i["plan_description"] = item.plan.description
        else:
            data_i["plan_id"] = None
            data_i["plan_name"] = None
            data_i["plan_code"] = None
            data_i["plan_use_time"] = None
            data_i["plan_description"] = None
        data_list.append(data_i)

    task_point_query = InspectionTaskPoint.objects.filter(
        task__id__in=task_ids
    ).order_by('task_id', 'sequence')
    task_point_dict = {}
    for task_point in task_point_query:
        if task_point.task_id not in task_point_dict:
            task_point_dict[task_point.task_id] = []
        this_task_point = {
            "id": task_point.id,
            "point_id": task_point.point.id,
            "point_name": task_point.point.name,
            "point_code": task_point.point.code,
            "status": task_point.status,
            "handle_method_id": task_point.handle_method.id if task_point.handle_method else None,
            "handle_method_name": task_point.handle_method.name if task_point.handle_method else None,
            "address_id": task_point.point.address.id if task_point.point.address else None,
            "address_name": task_point.point.address.name if task_point.point.address else None,
            "machine_id": task_point.machine.id if task_point.machine else None,
            "machine_name": task_point.machine.name if task_point.machine else None,
            "sequence": task_point.sequence,
            "execute_time": datetime.strftime(task_point.execute_time, '%Y-%m-%d %H:%M:%S') if task_point.execute_time else None,
            "execute_user_id": task_point.execute_user.id if task_point.execute_user else None,
            "execute_user_name": task_point.execute_user.nickname if task_point.execute_user else None,
            "result": task_point.result,
            "items": [],
            "item_ids": []
        }
        for item in task_point.items.all():
            if not item.item:
                continue
            this_task_point["items"].append({
                "id": item.item.id,
                "name": item.item.name,
                "code": item.item.code,
                "widget_type": item.item.widget_type,
                "widget_config": item.item.widget_config,
                "widget_default_value": item.execute_value or item.item.widget_default_value,
                "description": item.item.description,
                "note": item.item.note
            })
            this_task_point["item_ids"].append(item.item.id)
        this_task_point["item_count"] = len(this_task_point["items"])
        task_point_dict[task_point.task_id].append(this_task_point)

    for data_i in data_list:
        task_points = task_point_dict.get(data_i["id"], [])
        data_i["task_points"] = task_points
        data_i["point_ids"] = [item["point_id"] for item in task_points]
    
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def inspection_task_edit(request):
    """
    修改巡检任务接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = InspectionTask.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except InspectionTask.DoesNotExist:
        return AjaxMsg(code=400, msg="巡检任务不存在")
    
    if this_obj.status != "wait":
        return AjaxMsg(code=406, msg="只能修改待执行状态的巡检任务")

    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的巡检任务")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的巡检任务")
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
            return AjaxMsg(code=400, msg="巡检班组不存在")
        if workteam.company != request.json.get("company", this_obj.company):
            return AjaxMsg(code=406, msg="巡检班组不属于当前用户所属公司")
        elif not workteam.enabled:
            return AjaxMsg(code=406, msg="巡检班组已禁用, 不可选择")
        else:
            request.json["workteam"] = workteam
            del request.json["workteam_id"]

    # 处理 outtime_handle 字段
    if request.json.get("outtime_handle_id"):
        try:
            outtime_handle = ValueDictItem.objects.get(
                id=request.json.get("outtime_handle_id"),
                is_delete=False
            )
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=400, msg="超时处理方式不存在")
        else:
            request.json["outtime_handle"] = outtime_handle
            del request.json["outtime_handle_id"]

    if request.json.get("point_ids"):
        point_ids = request.json.pop("point_ids")
    else:
        point_ids = []

    if point_ids:
        point_query = InspectionPoint.objects.filter(
            id__in=point_ids,
            company=request.json.get("company", this_obj.company),
            is_delete=False
        )
        point_count = point_query.count()
        if point_count != len(point_ids):
            return AjaxMsg(code=406, msg="某些巡检点不存在或不属于当前公司")
        points = {
            point.id: point for point in point_query
        }
    else:
        points = {}

    # 处理时间字段
    if request.json.get("start_time"):
        start_time = request.json.get("start_time")
        try:
            request.json["start_time"] = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                request.json["start_time"] = datetime.strptime(start_time, '%Y-%m-%d')
            except ValueError:
                return AjaxMsg(code=406, msg=f"start_time字段格式错误，请使用YYYY-MM-DD或YYYY-MM-DD HH:MM:SS格式")
    
    if request.json.get("end_time"):
        end_time = request.json.get("end_time")
        try:
            request.json["end_time"] = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                request.json["end_time"] = datetime.strptime(end_time, '%Y-%m-%d')
            except ValueError:
                return AjaxMsg(code=406, msg=f"end_time字段格式错误，请使用YYYY-MM-DD或YYYY-MM-DD HH:MM:SS格式")

    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["id", "code", "created_at", "updated_at", "created_by", "is_delete", "plan_id", ""]:
                    continue
                setattr(this_obj, key, value)
            # 任务结束时间 = 任务开始时间 + 计划使用时间
            this_obj.end_time = this_obj.start_time + timedelta(hours=this_obj.plan.use_time)
            
            # 更新巡检点
            InspectionTaskPoint.objects.filter(task=this_obj).delete()
            order = 0
            if point_ids:
                for point_id in point_ids:
                    point = points.get(point_id)
                    if not point:
                        continue
                    order += 1
                    InspectionTaskPoint.objects.create(
                        task=this_obj,
                        point=point,
                        machine=point.machine,
                        sequence=order,
                    )
            this_obj.wait_count = order
            this_obj.save()
            
            # 更新mytask数据
            maintenance_task_edited(
                sender=InspectionTask, 
                task_id=this_obj.id, 
                task_name=this_obj.name, 
                company=this_obj.company, 
                workteam=this_obj.workteam, 
                execute_user=this_obj.excutor,
                start_time=this_obj.start_time,
                end_time=this_obj.end_time,
                description=this_obj.description,
            )
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def inspection_task_delete(request):
    """
    删除巡检任务接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]

    if request.user.is_superuser:
        objs = InspectionTask.objects.filter(
            id__in=id
        )
    else:
        objs = InspectionTask.objects.filter(
            id__in=id,
            company=request.user.company
        )
    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的数据")

    # 权限控制：管理员或有inspectionPlan.list权限的用户可删除全部数据，其他用户只能删除自己班组的任务
    if not check_user_is_admin(request.user) and not request.user.has_perm('inspectionPlan.list'):
        # 获取用户所在的班组
        user_workteams = User2Workteam.objects.filter(
            user=request.user
        ).values_list('workteam_id', flat=True)
        
        if user_workteams:
            # 只能删除巡检班组包含用户所在班组的任务
            objs = objs.filter(
                workteam_id__in=user_workteams
            )
        else:
            # 用户不在任何班组，不能删除任何任务
            return AjaxMsg(code=400, msg="当前用户只能删除所属班组的巡检任务")

    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属班组的巡检任务")

    try:
        tasks_to_delete = list(objs)
        for task in tasks_to_delete:
            # 触发删除信号，删除对应的MyMaintenanceTask记录
            maintenance_task_deleted.send(
                sender=InspectionTask,
                task_id=task.id
            )

        # 然后删除任务
        objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def inspection_task_done(request):
    """
    完成巡检任务接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    try:
        this_obj = InspectionTask.objects.get(
            id=task_id,
            is_delete=False
        )
    except InspectionTask.DoesNotExist:
        return AjaxMsg(code=406, msg="巡检任务不存在")
    
    if this_obj.company != request.user.company:
        return AjaxMsg(code=406, msg="只能操作当前用户所属公司的巡检任务")

    # 权限控制：管理员或有inspectionPlan.list权限的用户可完成全部任务，其他用户只能完成自己班组的任务
    if not check_user_is_admin(request.user) and not request.user.has_perm('inspectionPlan.list'):
        # 获取用户所在的班组
        user_workteams = User2Workteam.objects.filter(
            user=request.user
        ).values_list('workteam_id', flat=True)

        if not user_workteams:
            return AjaxMsg(code=406, msg="用户不在任何班组，无法完成任务")

        # 检查任务是否包含用户所在班组
        if this_obj.workteam_id not in user_workteams:
            return AjaxMsg(code=406, msg="只能完成所属班组的巡检任务")

    # 检查任务状态
    if this_obj.status == "cancel":
        return AjaxMsg(code=406, msg="任务已取消")

    try:
        with transaction.atomic():
            this_obj.status = "done"
            this_obj.actual_end_time = datetime.now()
            
            # 如果任务还没有实际开始时间，则设置为现在
            if not this_obj.actual_start_time:
                this_obj.actual_start_time = datetime.now()

            use_time = (this_obj.actual_end_time - this_obj.actual_start_time).total_seconds()
            this_obj.actual_use_time = round(use_time / 3600, 2)
            
            # 统计任务点位的完成情况
            task_points = InspectionTaskPoint.objects.filter(
                task=this_obj,
            )
            
            this_obj.wait_count = task_points.filter(status="wait").count()
            this_obj.normal_count = task_points.filter(status="normal").count()
            this_obj.fault_count = task_points.filter(status="fault").count()
            
            # 检查是否有漏检
            this_obj.have_missed = this_obj.wait_count > 0
            
            this_obj.save()

            # 更新所属计划的执行时间
            if this_obj.plan is not None:
                this_obj.plan.last_execute_time = this_obj.actual_start_time

                next_time = InspectionTask.objects.filter(
                    is_delete=False,
                    plan=this_obj.plan,
                    status="wait"
                ).order_by("start_time")
                if next_time.exists():
                    this_obj.plan.next_execute_time = next_time.first().start_time
                else:
                    this_obj.plan.next_execute_time = None
                this_obj.plan.save()

            # 触发维保任务结束信号
            maintenance_task_done.send(
                sender=InspectionTask,
                task_id=this_obj.id
            )

        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"完成失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def inspection_task_cancel(request):
    """
    取消巡检任务接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    try:
        this_obj = InspectionTask.objects.get(
            id=task_id,
            is_delete=False
        )
    except InspectionTask.DoesNotExist:
        return AjaxMsg(code=406, msg="巡检任务不存在")
    
    if this_obj.company != request.user.company:
        return AjaxMsg(code=406, msg="只能操作当前用户所属公司的巡检任务")

    # 权限控制：管理员或有inspectionPlan.list权限的用户可取消全部任务，其他用户只能取消自己班组的任务
    if not check_user_is_admin(request.user) and not request.user.has_perm('inspectionPlan.list'):
        # 获取用户所在的班组
        user_workteams = User2Workteam.objects.filter(
            user=request.user
        ).values_list('workteam_id', flat=True)

        if not user_workteams:
            return AjaxMsg(code=406, msg="用户不在任何班组，无法取消任务")

        # 检查任务是否包含用户所在班组
        if this_obj.workteam_id not in user_workteams:
            return AjaxMsg(code=406, msg="只能取消所属班组的巡检任务")

    # 检查任务状态
    if this_obj.status == "done":
        return AjaxMsg(code=400, msg="任务已完成，无法取消")

    try:
        with transaction.atomic():
            this_obj.status = "cancel"
            this_obj.actual_end_time = datetime.now()
            this_obj.save()

            # 触发维保任务取消信号
            maintenance_task_cancel.send(
                sender=InspectionTask,
                task_id=this_obj.id
            )

        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"取消失败：{e}")
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_task_detail_info(request):
    """
    巡检任务明细接口（用于PC端展示）
    根据任务id获取任务下的所有巡检点以及巡检点下的所有巡检项数据
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    try:
        this_obj = InspectionTask.objects.get(
            id=task_id,
            is_delete=False
        )
    except InspectionTask.DoesNotExist:
        return AjaxMsg(code=406, msg="巡检任务不存在")
    
    if this_obj.workteam:
        team_name = this_obj.workteam.name
        team_admin = User2Workteam.objects.filter(
            workteam=this_obj.workteam,
            is_admin=True
        ).first()
        if team_admin:
            team_admin_id = team_admin.user.id
            team_admin_name = team_admin.user.nickname
        else:
            team_admin_id = None
            team_admin_name = None
    else:
        team_name = None
        team_admin_id = None
        team_admin_name = None

    finish_rate = 1 - (this_obj.wait_count / this_obj.total_count) \
        if this_obj.total_count > 0 else 0
    finish_rate = round(finish_rate, 2)
    
    result = {
        "baseinfo": {
            "workteam_name": team_name,
            "team_admin_id": team_admin_id,
            "team_admin_name": team_admin_name,
            "actual_start_time": datetime.strftime(this_obj.actual_start_time, '%Y-%m-%d %H:%M:%S') \
                if this_obj.actual_start_time else None,
            "actual_end_time": datetime.strftime(this_obj.actual_end_time, '%Y-%m-%d %H:%M:%S') \
                if this_obj.actual_end_time else None,
            "address_range": this_obj.plan.address_range if this_obj.plan else None,
            "description": this_obj.description
        },
        "execute_info": {
            "status": this_obj.status,
            "total_count": this_obj.total_count,
            "wait_count": this_obj.wait_count,
            "normal_count": this_obj.normal_count,
            "inspection_method": "顺序" if this_obj.is_sequence else "随机",
            "finish_rate": finish_rate
        },
        # 前端饼图展示数据
        "chart_data":{
            "wait_count": this_obj.wait_count,
            "normal_count": this_obj.normal_count,
            "fault_count": this_obj.fault_count
        }
    }

    # 获取任务下的所有巡检点位
    task_points = InspectionTaskPoint.objects.filter(
        task=this_obj,
    )
    pointdata_list = []
    for task_point in task_points:
        data_i = {
            "id": task_point.id,
            "point_id": task_point.point.id,
            "point_name": task_point.point.name,
            "point_code": task_point.point.code,
            "status": task_point.status,
            "sequence": task_point.sequence,
            "execute_time": datetime.strftime(task_point.execute_time, '%Y-%m-%d %H:%M:%S') \
                if task_point.execute_time else None,
            "execute_user_id": task_point.execute_user.id if task_point.execute_user else None,
            "execute_user_name": task_point.execute_user.nickname if task_point.execute_user else None,
            "execute_user_name": task_point.execute_user.nickname if task_point.execute_user else None,
        }
        point = task_point.point
        if point.address:
            data_i["address_id"] = point.address.id
            data_i["address_name"] = point.address.name
        else:
            data_i["address_id"] = None
            data_i["address_name"] = None
        if point.machine:
            data_i["machine_id"] = point.machine.id
            data_i["machine_name"] = point.machine.name
            data_i["machine_code"] = point.machine.code
            data_i["machine_model"] = point.machine.model
        else:
            data_i["machine_id"] = None
            data_i["machine_name"] = None
            data_i["machine_code"] = None
            data_i["machine_model"] = None
        pointdata_list.append(data_i)
    result["point_info"] = pointdata_list

    return AjaxMsg(data=result)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_task_detail(request):
    """
    巡检任务明细接口（用于移动端获取任务详情）
    根据任务id获取任务下的所有巡检点以及巡检点下的所有巡检项数据
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    try:
        this_obj = InspectionTask.objects.get(
            id=task_id,
            is_delete=False
        )
    except InspectionTask.DoesNotExist:
        return AjaxMsg(code=406, msg="巡检任务不存在")

    # 获取用户所在的班组
    # user_workteams = User2Workteam.objects.filter(
    #     user=request.user
    # ).values_list('workteam_id', flat=True)

    # if not user_workteams:
    #     return AjaxMsg(code=406, msg="只能查看所属班组的巡检任务")

    # # 检查任务是否包含用户所在班组
    # if this_obj.workteam_id not in user_workteams:
    #     return AjaxMsg(code=406, msg="只能查看所属班组的巡检任务")

    # 获取任务下的所有巡检点位
    task_points = InspectionTaskPoint.objects.filter(
        task=this_obj,
    )
    status = request.json.get("status")
    if status:
        task_points = task_points.filter(status=status)
    
    task_points = task_points.order_by("sequence").distinct()
    data_count = task_points.count()
    
    data_list = []
    for task_point in Paginator(task_points, limit).get_page(page):
        data_i = {
            "id": task_point.id,
            "point_id": task_point.point.id,
            "point_name": task_point.point.name,
            "point_code": task_point.point.code,
            "status": task_point.status,
            "sequence": task_point.sequence,
            "handle_method_id": task_point.handle_method.id if task_point.handle_method else None,
            "handle_method_name": task_point.handle_method.name if task_point.handle_method else None,
            "execute_time": datetime.strftime(task_point.execute_time, '%Y-%m-%d %H:%M:%S') \
                if task_point.execute_time else None,
            "execute_user_id": task_point.execute_user.id if task_point.execute_user else None,
            "execute_user_name": task_point.execute_user.nickname if task_point.execute_user else None,
            "result": task_point.result,
            "items": [],
        }
        for item in task_point.items.all():
            item_i = {
                "item_id": item.item.id,
                "item_name": item.item.name,
                "widget_type": item.item.widget_type,
                "widget_config": item.item.widget_config,
                "widget_default_value": item.execute_value or item.item.widget_default_value,
                "description": item.item.description,
                "note": item.item.note,
            }
            data_i["items"].append(item_i)
        point = task_point.point
        if point.address:
            data_i["address_id"] = point.address.id
            data_i["address_name"] = point.address.name
        else:
            data_i["address_id"] = None
            data_i["address_name"] = None
        if point.machine:
            data_i["machine_id"] = point.machine.id
            data_i["machine_name"] = point.machine.name
            data_i["machine_code"] = point.machine.code
            data_i["machine_model"] = point.machine.model
        else:
            data_i["machine_id"] = None
            data_i["machine_name"] = None
            data_i["machine_code"] = None
            data_i["machine_model"] = None
        data_list.append(data_i)
    
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def inspection_task_execute(request):
    """
    执行巡检任务接口
    参数：任务明细的id和对应巡检点的巡检结果信息
    执行逻辑：
    1、根据id找到对应的任务，判断当前用户所在的班组是否是任务的执行班组
    2、查看这个巡检任务是否是必须按顺序执行，如果是需要判断当前巡检点是否为第一个节点或者在该节点前的所有节点的is_done值均为True
    3、根据前端请求提供的参数，更新任务明细的信息并添加任务日志数据
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    task_point_id = request.json.get("id")
    if not task_point_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    # 获取巡检任务点位
    try:
        task_point = InspectionTaskPoint.objects.get(
            id=task_point_id,
        )
    except InspectionTaskPoint.DoesNotExist:
        return AjaxMsg(code=406, msg="巡检任务点位不存在")

    # 获取巡检任务
    task = task_point.task

    # 权限检查：当前用户所在的班组是否是任务的执行班组
    # user_workteams = User2Workteam.objects.filter(
    #     user=request.user
    # ).values_list('workteam_id', flat=True)

    # if not user_workteams:
    #     return AjaxMsg(code=406, msg="用户不在任何班组，无法执行任务")

    # # 检查任务是否包含用户所在班组
    # if task.workteam_id not in user_workteams:
    #     return AjaxMsg(code=406, msg="只能执行所属班组的巡检任务")

    # 检查任务状态
    if task.status == "done":
        return AjaxMsg(code=406, msg="任务已完成，无法执行")
    if task.status == "cancel":
        return AjaxMsg(code=406, msg="任务已取消，无法执行")

    # 检查任务是否按顺序执行
    if task.is_sequence:
        # 获取当前任务的所有点位，按序号排序
        done_point_count = InspectionTaskPoint.objects.filter(
            task=task,
            is_done=True
        ).count()
        before_count = task_point.sequence - 1
        if done_point_count != before_count:
            return AjaxMsg(code=406, msg="当前任务为按序号执行，请先完成前面的点位巡检")
        
    # 获取前端传递的参数
    status = request.json.get("status", "normal")  # 默认为正常
    is_done = request.json.get("is_done", True)
    is_fault = status.lower() == "fault"
    item_value = request.json.get("item_value", [])
    # item_value = json.dumps(item_value)
    result = request.json.get("result", None)

    # 更新处理方法
    if request.json.get("handle_method_id"):
        try:
            handle_method = InspectionHandleMethod.objects.get(
                id=request.json.get("handle_method_id"),
                is_delete=False
            )
        except InspectionHandleMethod.DoesNotExist:
            return AjaxMsg(code=400, msg="处理方法不存在")
    else:
        handle_method = None
    
    # 验证状态值
    valid_statuses = ["wait", "normal", "fault", "skip"]
    if status not in valid_statuses:
        return AjaxMsg(code=400, msg=f"状态值错误，可选值为：{', '.join(valid_statuses)}")
    
    try:
        log_dict = ValueDict.objects.get(
            company=task_point.company,
            is_delete=False,
            code="inspection_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.get(
            value_dict=log_dict,
            value="execute"
        )
    except ValueDict.DoesNotExist:
        log_dict = ValueDict.objects.create(
            company=task_point.company,
            name="巡检任务日志操作类型",
            code="inspection_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="执行",
            value="execute"
        )
    except ValueDictItem.DoesNotExist:
        log_dict = ValueDict.objects.get(
            company=task_point.company,
            is_delete=False,
            code="inspection_task_log_operation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="执行",
            value="execute"
        )
    
    try:
        with transaction.atomic():
            # 更新任务点位信息
            task_point.status = status
            task_point.is_done = is_done
            task_point.is_fault = is_fault
            task_point.result = result
            task_point.execute_time = datetime.now()
            task_point.execute_user = request.user
            task_point.handle_method = handle_method
            task_point.save()

            # 如果状态为异常，触发巡检异常信号
            if is_fault:
                inspection_fault_signal.send(sender=InspectionTaskPoint, task_point=task_point)

            # 更新任务信息
            task.wait_count -= 1
            if task_point.is_fault:
                task.fault_count += 1
            else:
                task.normal_count += 1
            # 更新任务状态为进行中
            if task.status == "wait":
                task.status = "ing"
                task.actual_start_time = datetime.now()

                # 更新我的任务状态
                maintenance_task_started.send(
                    sender=InspectionTask,
                    task_id=task.id,
                    task_type="inspection",
                    executor=request.user
                )
            task.save()

            item_value_dict = {}
            for value_i in item_value:
                item_value_dict[value_i["item_id"]] = value_i["value"]
            for item in task_point.items.all():
                this_item_value = item_value_dict.get(item.item.id, None)
                item.execute_value = this_item_value
                item.save()

            # 添加任务日志
            InspectionTaskLog.objects.create(
                company=task.company,
                task=task,
                point=task_point.point,
                machine=task_point.machine,
                operation_type=operation_type,
                operate_content=f"执行巡检点：{task_point.point.name}，状态：{task_point.get_status_display()}",
                operator=request.user,
                description=f"巡检结果：{result if result else '无'}"
            )

        result = {
            "id": task_point.id,
            "execute_time": datetime.strftime(task_point.execute_time, '%Y-%m-%d %H:%M:%S'),
            "execute_user_id": task_point.execute_user.id if task_point.execute_user else None,
            "execute_user_name": task_point.execute_user.nickname if task_point.execute_user else None,
            "handle_method_id": task_point.handle_method.id if task_point.handle_method else None,
            "handle_method_name": task_point.handle_method.name if task_point.handle_method else None
        }

        return AjaxMsg(data=result)
    except Exception as e:
        return AjaxMsg(code=500, msg=f"执行失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_task_logs(request):
    """
    通过任务id获取巡检任务日志接口
    """
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="缺少参数巡检工单id")

    try:
        task = InspectionTask.objects.get(
            id=task_id,
            is_delete=False
        )
    except InspectionTask.DoesNotExist:
        return AjaxMsg(code=406, msg="巡检任务不存在")

    if not request.user.is_superuser and task.company != request.user.company:
        return AjaxMsg(code=406, msg="只能查看当前用户所属公司的巡检任务日志")

    # 查询日志数据
    log_query = InspectionTaskLog.objects.filter(
        task=task,
    ).order_by('-operate_time')

    data_count = log_query.count()

    data_list = []
    for log in Paginator(log_query, limit).get_page(page):
        data_list.append({
            "id": log.id,
            "task_id": log.task.id,
            "task_name": log.task.name,
            "point_id": log.point.id if log.point else None,
            "point_name": log.point.name if log.point else None,
            "point_code": log.point.code if log.point else None,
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
def inspection_task_get_logs_by_machine(request):
    """
    通过设备id获取巡检任务日志接口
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
    log_query = InspectionTaskLog.objects.filter(
        machine=machine,
    ).order_by('-operate_time')

    data_count = log_query.count()

    data_list = []
    for log in Paginator(log_query, limit).get_page(page):
        data_list.append({
            "id": log.id,
            "task_id": log.task.id,
            "task_name": log.task.name,
            "point_id": log.point.id if log.point else None,
            "point_name": log.point.name if log.point else None,
            "point_code": log.point.code if log.point else None,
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
def inspection_task_missed_points(request):
    """
    漏检点位查询接口
    查询所有任务已完成但下属点位没有巡检的数据，或任务点位状态为不检查的数据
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

    # 构建查询：查找漏检点位
    # 1. 任务已完成（status="done"）但点位状态为待检（status="wait"）
    # 2. 或点位状态为不检查（status="skip"）
    data_query = InspectionTaskPoint.objects.filter(
        Q(company=request.user.company)
        & Q(
            Q(
                Q(task__status="done")
                & Q(status="wait")
            ) 
            | Q(status="skip")
        )
    )

    # 按巡检点id筛选
    point_id = request.json.get("point_id")
    if point_id:
        data_query = data_query.filter(point_id=point_id)

    # 按编码筛选
    point_code = request.json.get("point_code")
    if point_code:
        data_query = data_query.filter(
            point__code__icontains=point_code
        )

    point_name = request.json.get("point_name")
    if point_name:
        data_query = data_query.filter(
            point__name__icontains=point_name
        )

    # 按任务完成时间范围过滤
    start_time = request.json.get("start_time")
    if start_time:
        try:
            start_time = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                start_time = datetime.strptime(start_time, '%Y-%m-%d')
            except ValueError:
                return AjaxMsg(code=406, msg="start_time格式错误，请使用YYYY-MM-DD HH:MM:SS格式")
        data_query = data_query.filter(task__actual_end_time__gte=start_time)

    end_time = request.json.get("end_time")
    if end_time:
        try:
            end_time = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                end_time = datetime.strptime(end_time, '%Y-%m-%d')
            except ValueError:
                return AjaxMsg(code=406, msg="end_time格式错误，请使用YYYY-MM-DD HH:MM:SS格式")
        data_query = data_query.filter(task__actual_end_time__lte=end_time)

    data_query = data_query.order_by('-execute_time')
    data_count = data_query.count()

    data_list = []
    for task_point in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": task_point.id,
            "task_id": task_point.task.id,
            "task_name": task_point.task.name,
            "task_code": task_point.task.code,
            "task_created_at": datetime.strftime(task_point.task.created_at, '%Y-%m-%d %H:%M:%S'),
            "status": task_point.status,
            "execute_time": datetime.strftime(task_point.execute_time, '%Y-%m-%d %H:%M:%S') if task_point.execute_time else None,
            "execute_user_id": task_point.execute_user.id if task_point.execute_user else None,
            "execute_user_name": task_point.execute_user.nickname if task_point.execute_user else None,
            "handle_method_id": task_point.handle_method.id if task_point.handle_method else None,
            "handle_method_name": task_point.handle_method.name if task_point.handle_method else None,
            "result": task_point.result,
        }
        if task_point.point:
            data_i["point_id"] = task_point.point.id
            data_i["point_name"] = task_point.point.name
            data_i["point_code"] = task_point.point.code
            data_i["detail_address"] = task_point.point.detail_address
            data_i["longi"] = task_point.point.longi
            data_i["lati"] = task_point.point.lati
            data_i["description"] = task_point.point.description
            if task_point.point.address:
                data_i["point_addrss_id"] = task_point.point.address.id
                data_i["point_address_name"] = task_point.point.address.name
            else:
                data_i["point_addrss_id"] = None
                data_i["point_address_name"] = None
        else:
            data_i["point_id"] = None
            data_i["point_name"] = None
            data_i["point_code"] = None
            data_i["detail_address"] = None
            data_i["longi"] = None
            data_i["lati"] = None
            data_i["description"] = None
            data_i["point_addrss_id"] = None
            data_i["point_address_name"] = None
        data_list.append(data_i)

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_task_get_calendars(request):
    """
    获取指定月份的巡检任务日历接口
    查询和预测指定月份所有巡检任务
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])

    month_str = request.json.get("month")
    if not month_str:
        return AjaxMsg(code=400, msg="缺少参数month，格式如：2026-03")

    # 获取status参数，用于过滤任务状态
    status_filter = request.json.get("status")

    try:
        # 解析月份参数
        year, month = map(int, month_str.split('-'))
        month_start = datetime(year, month, 1)
        month_end = datetime(year, month, monthrange(year, month)[1], 23, 59, 59)
    except Exception:
        return AjaxMsg(code=400, msg="month参数格式错误，请使用YYYY-MM格式")

    # 获取该月的所有日期
    days_in_month = monthrange(year, month)[1]
    date_list = []
    for day in range(1, days_in_month + 1):
        current_date = datetime(year, month, day)
        date_list.append({
            "date": current_date.strftime('%Y-%m-%d'),
            "is_holiday": False,
            "tasks": []
        })

    # 查询节假日数据
    holidays = CalenderHoliday.objects.filter(
        company=request.user.company,
        date__month=month,
        date__year=year
    ).values_list('date', flat=True)
    
    holiday_dates = set(holidays)
    
    # 如果没有节假日数据，默认周末为节假日
    if not holiday_dates:
        for day in date_list:
            date_obj = datetime.strptime(day["date"], '%Y-%m-%d')
            if date_obj.weekday() >= 5:  # 5=周六, 6=周日
                day["is_holiday"] = True
    else:
        for day in date_list:
            date_obj = datetime.strptime(day["date"], '%Y-%m-%d')
            if date_obj.date() in holiday_dates:
                day["is_holiday"] = True

    # 查询该月的实际巡检任务
    actual_tasks_query = InspectionTask.objects.filter(
        company=request.user.company,
        is_delete=False,
        start_time__gte=month_start,
        start_time__lte=month_end
    )

    # 如果传递了status参数，过滤实际任务
    if status_filter:
        actual_tasks_query = actual_tasks_query.filter(status=status_filter)

    actual_tasks = actual_tasks_query.select_related('plan').values('id', 'name', 'start_time', 'plan__name', 'status')

    # 按日期组织实际任务
    actual_tasks_by_date = {}
    for task in actual_tasks:
        task_date = task['start_time'].strftime('%Y-%m-%d')
        if task_date not in actual_tasks_by_date:
            actual_tasks_by_date[task_date] = []
        actual_tasks_by_date[task_date].append({
            "id": task['id'],
            "name": task['name'],
            "status": task['status']
        })

    # 查询启用的巡检计划
    plans = InspectionPlan.objects.filter(
        company=request.user.company,
        enabled=True,
        is_delete=False
    ).values('id', 'name', 'first_start_time', 'cycle_type', 'cycle_value', 
              'last_execute_time', 'end_time')

    # 预测未来任务
    predicted_tasks = []
    for plan in plans:
        # 如果计划已过期，跳过
        if plan['end_time'] and plan['end_time'] < month_start:
            continue
        
        # 计算预测任务
        if plan['first_start_time']:
            current_date = plan['first_start_time']
            
            # 如果计划已经开始执行，从上次执行时间开始预测
            if plan['last_execute_time']:
                current_date = plan['last_execute_time']
            
            # 预测到该月结束
            while current_date <= month_end:
                # 跳过过去的日期
                if current_date < month_start:
                    # 根据周期计算下一个执行日期
                    if plan['cycle_type'] == 1:  # 天
                        current_date += timedelta(days=plan['cycle_value'])
                    elif plan['cycle_type'] == 2:  # 周
                        current_date += timedelta(weeks=plan['cycle_value'])
                    elif plan['cycle_type'] == 3:  # 月
                        current_date += timedelta(days=32)  # 加一个多月确保跨到下月
                        current_date = current_date.replace(day=1)
                        for _ in range(plan['cycle_value'] - 1):
                            # 获取下个月的天数
                            next_month = current_date.month + 1 if current_date.month < 12 else 1
                            next_year = current_date.year + 1 if next_month == 1 else current_date.year
                            current_date = current_date.replace(year=next_year, month=next_month)
                    elif plan['cycle_type'] == 4:  # 年
                        current_date = current_date.replace(year=current_date.year + plan['cycle_value'])
                    continue
                
                date_str = current_date.strftime('%Y-%m-%d')
                
                # 检查该日期是否在查询月份内
                if month_start <= current_date <= month_end:
                    predicted_tasks.append({
                        "date": date_str,
                        "plan_id": plan['id'],
                        "plan_name": plan['name']
                    })
                
                # 根据周期计算下一个执行日期
                if plan['cycle_type'] == 1:  # 天
                    current_date += timedelta(days=plan['cycle_value'])
                elif plan['cycle_type'] == 2:  # 周
                    current_date += timedelta(weeks=plan['cycle_value'])
                elif plan['cycle_type'] == 3:  # 月
                    # 计算下个月的同一天
                    if current_date.month == 12:
                        next_month = 1
                        next_year = current_date.year + 1
                    else:
                        next_month = current_date.month + 1
                        next_year = current_date.year
                    
                    # 检查下个月是否有这一天
                    max_day = monthrange(next_year, next_month)[1]
                    if current_date.day > max_day:
                        next_day = max_day
                    else:
                        next_day = current_date.day
                    
                    current_date = datetime(next_year, next_month, next_day)
                elif plan['cycle_type'] == 4:  # 年
                    current_date = current_date.replace(year=current_date.year + plan['cycle_value'])

    # 按日期组织预测任务
    predicted_tasks_by_date = {}
    for task in predicted_tasks:
        date_str = task['date']
        
        # 如果传递了status参数且不是wait，则跳过预测任务
        if status_filter and status_filter != "wait":
            continue
            
        if date_str not in predicted_tasks_by_date:
            predicted_tasks_by_date[date_str] = []
        predicted_tasks_by_date[date_str].append({
            "id": None,  # 预测任务没有ID
            "name": f"{task['plan_name']}-{task['date']}",
            "status": "wait"  # 预测任务的状态视为wait
        })

    # 合并实际任务和预测任务
    for day_data in date_list:
        date_str = day_data["date"]
        
        # 添加实际任务
        if date_str in actual_tasks_by_date:
            day_data["tasks"].extend(actual_tasks_by_date[date_str])
        
        # 添加预测任务（如果该日期没有实际任务）
        if date_str in predicted_tasks_by_date:
            day_data["tasks"].extend(predicted_tasks_by_date[date_str])

    return AjaxMsg(data=date_list)

@require_http_methods(['POST'])
@csrf_exempt
def inspection_task_create_from_plan(request):
    """
    根据计划ID立即创建巡检任务接口
    参数：plan_id（巡检计划ID）
    功能：立即生成一条该计划下的巡检任务，开始时间为当前时间
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    plan_id = request.json.get("id")
    if not plan_id:
        return AjaxMsg(code=400, msg="缺少参数id")
    
    # 查询巡检计划
    try:
        plan = InspectionPlan.objects.get(
            id=plan_id,
            is_delete=False
        )
    except InspectionPlan.DoesNotExist:
        return AjaxMsg(code=406, msg="巡检计划不存在")
    
    # 权限检查：只能操作当前用户所属公司的计划
    if plan.company != request.user.company:
        return AjaxMsg(code=406, msg="只能操作当前用户所属公司的巡检计划")
    
    # 检查计划是否启用
    if not plan.enabled:
        return AjaxMsg(code=406, msg="巡检计划未启用")
    
    try:
        with transaction.atomic():
            # 获取计划下的所有巡检点位
            plan_points = InspectionPlanPoint.objects.filter(
                plan=plan
            ).order_by('sequence')
            
            # 计算任务时间
            current_time = datetime.now()
            end_time = current_time + timedelta(hours=plan.use_time)
            
            # 创建巡检任务
            task = InspectionTask.objects.create(
                company=plan.company,
                plan=plan,
                workteam=plan.workteam,
                name=f"{plan.name}-{current_time.strftime('%Y-%m-%d %H:%M')}",
                code=generate_id(),
                status="wait",
                start_time=current_time,
                end_time=end_time,
                total_count=plan_points.count(),
                wait_count=plan_points.count(),
                normal_count=0,
                fault_count=0,
                is_sequence=plan.is_sequence,
                have_missed=False,
                lead_time=plan.lead_time,
                outtime_handle=plan.outtime_handle,
                actual_use_time=0,
                created_by=request.user.id,
                description=plan.description,
            )

            # 触发维保任务创建信号
            maintenance_task_created.send(
                sender=InspectionTask,
                task_type="inspection",
                task_id=task.id,
                task_name=task.name,
                company=task.company,
                workteam=task.workteam,
                execute_user=task.excutor,
                start_time=task.start_time,
                end_time=task.end_time,
                description=task.description,
            )

            # 创建巡检任务点位
            for plan_point in plan_points:
                task_point = InspectionTaskPoint.objects.create(
                    company=plan.company,
                    task=task,
                    point=plan_point.point,
                    machine=plan_point.point.machine,
                    sequence=plan_point.sequence,
                    status="wait",
                    is_done=False,
                    is_fault=False,
                )

                for item in plan_point.point.items.all():
                    InspectionTaskPointItem.objects.create(
                        company=plan.company,
                        task_point=task_point,
                        item=item,
                        execute_value=item.widget_default_value
                    )
            
            # 记录任务日志
            try:
                log_dict = ValueDict.objects.get(
                    company=plan.company,
                    is_delete=False,
                    code="inspection_task_log_operation_type"
                )
                operation_type = ValueDictItem.objects.get(
                    value_dict=log_dict,
                    value="create"
                )
            except ValueDict.DoesNotExist:
                log_dict = ValueDict.objects.create(
                    company=plan.company,
                    name="巡检任务日志操作类型",
                    code="inspection_task_log_operation_type"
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
                    code="inspection_task_log_operation_type"
                )
                operation_type = ValueDictItem.objects.create(
                    value_dict=log_dict,
                    label="创建",
                    value="create"
                )
            
            # 创建任务日志
            InspectionTaskLog.objects.create(
                company=plan.company,
                task=task,
                operation_type=operation_type,
                operate_content=f"手动创建巡检任务：{task.name}",
                operator=request.user,
                description=f"根据计划 {plan.name} 立即创建巡检任务"
            )
            
        return AjaxMsg(data={"id": task.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"创建巡检任务失败：{e}")