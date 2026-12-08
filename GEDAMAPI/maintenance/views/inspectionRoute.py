from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from maintenance.models import InspectionRoute, InspectionPoint
from organization.models import Company
from myutils.response import AjaxMsg
from myutils.tool import generate_id


# 巡检路线增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_route_list(request):
    """
    巡检路线列表接口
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

    data_query = InspectionRoute.objects.filter(
        is_delete=False,
    ).prefetch_related('points')
    if not request.user.is_superuser:
        data_query = data_query.filter(company=request.user.company)

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )

    data_query = data_query.order_by("order", "-created_at").distinct()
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
        # 获取关联的巡检点位
        points_list = []
        point_ids = []
        if item.points.exists():
            for point in item.points.all():
                point_ids.append(point.id)
                points_list.append({
                    "id": point.id,
                    "name": point.name,
                    "code": point.code,
                    "rfid": point.rfid,
                    "order": point.order,
                    "enabled": point.enabled,
                    "address_id": point.address.id if point.address else None,
                    "address_name": point.address.full_name if point.address else None,
                    "longi": point.longi,
                    "lati": point.lati,
                    "detail_address": point.detail_address,
                    "content": point.content,
                    "description": point.description,
                    "machine_id": point.machine.id if point.machine else None,
                    "machine_name": point.machine.name if point.machine else None,
                    "order": point.order,
                    "item_count": point.items.count(),
                    "unenable_item_count": point.items.filter(enabled=False).count(),
                })

        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "order": item.order,
            "description": item.description,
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
def inspection_route_add(request):
    """
    添加巡检路线接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id,
        "code": generate_id()
    }

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的巡检路线")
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

    if request.json.get("code"):
        try:
            exist_obj = InspectionRoute.objects.get(
                company=default_args["company"],
                code=request.json.get("code")
            )
        except InspectionRoute.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    # 提取巡检点位ID列表
    point_ids = request.json.get("point_ids", [])
    if "point_ids" in request.json:
        del request.json["point_ids"]

    try:
        args = default_args | request.json
        obj = InspectionRoute.objects.create(**args)

        # 添加巡检点位关联
        if point_ids:
            points = InspectionPoint.objects.filter(
                id__in=point_ids,
                is_delete=False
            )
            if points.count() > 0:
                obj.points.add(*points)

        return AjaxMsg(data={"id": obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def inspection_route_edit(request):
    """
    修改巡检路线接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = InspectionRoute.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except InspectionRoute.DoesNotExist:
        return AjaxMsg(code=400, msg="巡检路线不存在")

    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的巡检路线")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的巡检路线")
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

    if request.json.get("code"):
        try:
            exist_obj = InspectionRoute.objects.get(
                company=request.json["company"],
                code=request.json.get("code")
            )
        except InspectionRoute.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete and exist_obj.id != this_obj.id:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    # 提取巡检点位ID列表
    point_ids = request.json.get("point_ids", [])
    if "point_ids" in request.json:
        del request.json["point_ids"]

    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["id", "created_at", "updated_at", "created_by", "is_delete"]:
                    continue
                setattr(this_obj, key, value)

            this_obj.save()

            # 更新巡检点位关联
            if point_ids is not None:
                this_obj.points.clear()
                if point_ids:
                    points = InspectionPoint.objects.filter(
                        id__in=point_ids,
                        is_delete=False
                    )
                    if points.count() > 0:
                        this_obj.points.add(*points)

        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def inspection_route_delete(request):
    """
    删除巡检路线接口
    """
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    if request.user.is_superuser:
        objs = InspectionRoute.objects.filter(
            id__in=id
        )
    else:
        objs = InspectionRoute.objects.filter(
            id__in=id,
            company=request.user.company
        )
    
    if objs.count() != len(id):
        return AjaxMsg(code=400, msg="当前用户只能删除所属公司的巡检路线")
    
    try:
        objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_route_selects(request):
    """
    巡检路线下拉选项框接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])

    data_query = InspectionRoute.objects.filter(
        company=request.user.company,
        is_delete=False,
    )
    
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
    
    # 是否包含巡检点位
    include_points = request.json.get("include_points", False)
    if include_points:
        data_query = data_query.prefetch_related('points')
    
    data_query = data_query.order_by("order", "-created_at").distinct()

    result_data = []
    for item in data_query:
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "order": item.order,
            "description": item.description,
        }
        
        # 如果需要包含巡检点位
        if include_points:
            points_list = []
            if item.points.exists():
                for point in item.points.all():
                    points_list.append({
                        "id": point.id,
                        "name": point.name,
                        "code": point.code,
                        "order": point.order,
                        "address_id": point.address.id if point.address else None,
                        "address_name": point.address.full_name if point.address else None,
                    })
            data_i["points"] = points_list
        
        result_data.append(data_i)
    
    return AjaxMsg(data=result_data)