from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from maintenance.models import EmergencyDegree
from organization.models import Company
from myutils.response import AjaxMsg


# emergency_degree表增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def emergency_degree_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_query = EmergencyDegree.objects.filter(
        is_delete=False,
    )
    if not request.user.is_superuser:
        data_query = data_query.filter(company=request.user.company)

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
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
    for emergency_degree in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": emergency_degree.id,
            "name": emergency_degree.name,
            "code": emergency_degree.code,
            "order": emergency_degree.order,
            "description": emergency_degree.description,
            "company_id": emergency_degree.company.id if emergency_degree.company else None,
            "company_name": emergency_degree.company.name if emergency_degree.company else None,
            "created_at": datetime.strftime(emergency_degree.created_at, '%Y-%m-%d %H:%M:%S'),
            "updated_at": datetime.strftime(emergency_degree.updated_at, '%Y-%m-%d %H:%M:%S') \
                if emergency_degree.updated_at else None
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
def emergency_degree_add(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id
    }

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的紧急程度")
        else:
            default_args["company"] = request.user.company
    else:
        if request.json.get("company_id"):
            try:
                from organization.models import Company
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                default_args["company"] = company
                del request.json["company_id"]
        else:
            default_args["company"] = request.user.company

    try:
        args = default_args | request.json
        obj = EmergencyDegree.objects.create(**args)
        return AjaxMsg(data={"id": obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def emergency_degree_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = EmergencyDegree.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except EmergencyDegree.DoesNotExist:
        return AjaxMsg(code=400, msg="紧急程度不存在")

    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的紧急程度")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的紧急程度")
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

    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["id", "created_at", "updated_at", "created_by", "is_delete"]:
                    continue
                setattr(this_obj, key, value)
            this_obj.save()
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def emergency_degree_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    if request.user.is_superuser:
        objs = EmergencyDegree.objects.filter(
            id__in=id
        )
    else:
        objs = EmergencyDegree.objects.filter(
            id__in=id,
            company=request.user.company
        )
    if objs.count() != len(id):
        return AjaxMsg(code=400, msg="当前用户只能删除所属公司的紧急程度")
    try:
        objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def emergency_degree_selects(request):
    """
    紧急程度下拉选项框
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])

    data_query = EmergencyDegree.objects.filter(
        company=request.user.company,
        is_delete=False,
    )
    
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
    
    data_query = data_query.order_by("order", "-created_at").distinct()

    result_data = []
    for emergency_degree in data_query:
        data_i = {
            "id": emergency_degree.id,
            "name": emergency_degree.name,
            "code": emergency_degree.code,
        }
        result_data.append(data_i)
    return AjaxMsg(data=result_data)