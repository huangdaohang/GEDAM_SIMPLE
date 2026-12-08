from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from maintenance.models import InspectionRoute, InspectionPlan, InspectionPlanPoint
from organization.models import Company, Workteam
from myutils.response import AjaxMsg
from myutils.tool import generate_id


# 巡检计划增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_plan_list(request):
    """
    巡检计划列表接口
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

    data_query = InspectionPlan.objects.filter(
        is_delete=False,
    ).select_related('workteam')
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
        # 获取巡检计划详情
        plan_points = InspectionPlanPoint.objects.filter(
            plan=item,
        ).select_related('point').order_by('sequence')

        points_list = []
        point_ids = []
        for plan_point in plan_points:
            point_ids.append(plan_point.point.id)
            points_list.append({
                # "id": plan_point.id,
                "id": plan_point.point.id,
                "name": plan_point.point.name,
                "code": plan_point.point.code,
                "enabled": plan_point.point.enabled,
                # "sequence": plan_point.sequence,
                "address_id": plan_point.point.address.id if plan_point.point.address else None,
                "address_name": plan_point.point.address.name if plan_point.point.address else None,
                "machine_id": plan_point.point.machine.id if plan_point.point.machine else None,
                "machine_name": plan_point.point.machine.name if plan_point.point.machine else None,
                "item_count": plan_point.point.items.count(),
                "unenable_item_count": plan_point.point.items.filter(enabled=False).count()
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
            "lead_time": item.lead_time,
            "use_time": item.use_time,
            "is_sequence": item.is_sequence,
            "outtime_handle_id": item.outtime_handle.id if item.outtime_handle else None,
            "outtime_handle_label": item.outtime_handle.label if item.outtime_handle else None,
            "address_range": item.address_range,
            "description": item.description,
            "workteam_id": item.workteam.id if item.workteam else None,
            "workteam_name": item.workteam.name if item.workteam else None,
            "points": points_list,
            "point_ids": point_ids,
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
            "created_at": datetime.strftime(item.created_at, '%Y-%m-%d %H:%M:%S'),
            "updated_at": datetime.strftime(item.updated_at, '%Y-%m-%d %H:%M:%S') \
                if item.updated_at else None
        }
        data_list.append(data_i)
    
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def inspection_plan_add(request):
    """
    添加巡检计划接口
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
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的巡检计划")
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
            return AjaxMsg(code=400, msg="巡检班组不存在")
        if workteam.company != default_args["company"]:
            return AjaxMsg(code=406, msg="巡检班组不属于当前用户所属公司")
        elif not workteam.enabled:
            return AjaxMsg(code=406, msg="巡检班组已禁用, 不可选择")
        else:
            default_args["workteam"] = workteam
            del request.json["workteam_id"]

    # 提取巡检点位列表
    points = request.json.get("point_ids", [])
    if "point_ids" in request.json:
        del request.json["point_ids"]

    route_id = request.json.get("route_id", None)
    if route_id:
        try:
            route = InspectionRoute.objects.get(id=route_id)
        except InspectionRoute.DoesNotExist:
            return AjaxMsg(code=406, msg="巡检路线不存在")
        points = points or route.points.distinct().values_list('id', flat=True)
        del request.json["route_id"]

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
                    return AjaxMsg(code=400, msg=f"{field}字段格式错误，请使用YYYY-MM-DD或YYYY-MM-DD HH:MM:SS格式")
            del request.json[field]

    if "first_start_time" in default_args:
        default_args["next_execute_time"] = default_args["first_start_time"]

    try:
        args = default_args | request.json
        obj = InspectionPlan.objects.create(**args)

        # 添加巡检点位详情
        if points:
            order = 0
            for point_id in points:
                order += 1
                InspectionPlanPoint.objects.create(
                    company=obj.company,
                    plan=obj,
                    point_id=point_id,
                    sequence=order,
                )
        
        return AjaxMsg(data={"id": obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def inspection_plan_edit(request):
    """
    修改巡检计划接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = InspectionPlan.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except InspectionPlan.DoesNotExist:
        return AjaxMsg(code=400, msg="巡检计划不存在")

    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的巡检计划")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的巡检计划")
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

    # 提取巡检点位列表
    points = request.json.get("point_ids", None)
    if "point_ids" in request.json:
        del request.json["point_ids"]

    route_id = request.json.get("route_id", None)
    if route_id:
        try:
            route = InspectionRoute.objects.get(id=route_id)
        except InspectionRoute.DoesNotExist:
            return AjaxMsg(code=406, msg="巡检路线不存在")
        points = points or route.points.all().values_list('id', flat=True)
        del request.json["route_id"]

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
            
            if this_obj.inspectiontask_set.filter(status="done").count() <= 0:
                this_obj.next_execute_time = this_obj.first_start_time
            
            this_obj.save()

            # 更新巡检点位详情
            if points is not None:
                # 删除旧的详情
                InspectionPlanPoint.objects.filter(
                    plan=this_obj
                ).delete()
                
                # 添加新的详情
                order = 0
                for point_id in points:
                    order += 1
                    InspectionPlanPoint.objects.create(
                        company=this_obj.company,
                        plan=this_obj,
                        point_id=point_id,
                        sequence=order,
                    )
        
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def inspection_plan_delete(request):
    """
    删除巡检计划接口
    """
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    if request.user.is_superuser:
        objs = InspectionPlan.objects.filter(
            id__in=id
        )
    else:
        objs = InspectionPlan.objects.filter(
            id__in=id,
            company=request.user.company
        )
    
    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的巡检计划")
    
    try:
        objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_plan_selects(request):
    """
    巡检计划下拉选项框接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])

    data_query = InspectionPlan.objects.filter(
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
    
    # 是否包含巡检班组
    include_workteams = request.json.get("include_workteams", False)
    if include_workteams:
        data_query = data_query.select_related('workteam')

    # 是否包含巡检点位
    include_points = request.json.get("include_points", False)
    if include_points:
        data_query = data_query.prefetch_related('inspectionplanpoint_set__point')
    
    data_query = data_query.order_by("-created_at").distinct()

    result_data = []
    for item in data_query:
        data_i = {
            "id": item.id,
            "name": item.name,
            "enabled": item.enabled,
            "start_time": item.start_time.strftime('%Y-%m-%d %H:%M:%S') if item.start_time else None,
            "end_time": item.end_time.strftime('%Y-%m-%d %H:%M:%S') if item.end_time else None,
            "cycle_value": item.cycle_value,
            "cycle_type": item.cycle_type,
            "cycle_type_name": item.get_cycle_type_display() if item.cycle_type else None,
            "workteam_id": item.workteam.id if item.workteam else None,
            "workteam_name": item.workteam.name if item.workteam else None,
        }

        # 如果需要包含巡检点位
        if include_points:
            plan_points = InspectionPlanPoint.objects.filter(
                plan=item
            ).select_related('point').order_by('sequence')
            
            points_list = []
            for plan_point in plan_points:
                points_list.append({
                    "id": plan_point.id,
                    "point_id": plan_point.point.id,
                    "point_name": plan_point.point.name,
                    "point_code": plan_point.point.code,
                    "sequence": plan_point.sequence,
                })
            data_i["points"] = points_list
        
        result_data.append(data_i)
    
    return AjaxMsg(data=result_data)