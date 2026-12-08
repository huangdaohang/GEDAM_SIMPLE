from django.db import transaction
from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from baseinfo.models import MaintenanceProvider
from myutils.response import AjaxMsg
from myutils.tool import generate_id


# 维保厂商数据增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def maintenanceprovider_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = MaintenanceProvider.objects.filter(
        is_delete=False
    )
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
    
    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = data_query.order_by('-created_at')
    data_list = [
        {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "order": item.order,
            "address": item.address,
            "social_credit_code": item.social_credit_code,
            "description": item.description,
            "bussness_contact_person": item.bussness_contact_person,
            "bussness_contact_phone": item.bussness_contact_phone,
            "aftersale_contact_person": item.aftersale_contact_person,
            "aftersale_contact_phone": item.aftersale_contact_phone,
            "created_at": datetime.strftime(item.created_at, '%Y-%m-%d %H:%M:%S'),
        }
        for item in Paginator(data_query, limit).get_page(page)
    ]
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def maintenanceprovider_add(request):
    if request.user.is_anonymous:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id,
        "code": generate_id(),
    }

    if request.json.get("code"):
        try:
            exist_obj = MaintenanceProvider.objects.get(code=request.json.get("code"))
        except MaintenanceProvider.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    try:
        args = default_args | request.json
        this_obj = MaintenanceProvider.objects.create(**args)
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def maintenanceprovider_edit(request):
    if request.user.is_anonymous:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = MaintenanceProvider.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except MaintenanceProvider.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")
    
    if request.json.get("code"):
        try:
            exist_obj = MaintenanceProvider.objects.get(code=request.json.get("code"))
        except MaintenanceProvider.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete and exist_obj.id != this_obj.id:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()
    
    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["created_at", "updated_at", "id", "created_by", "is_delete"]:
                    continue
                setattr(this_obj, key, value)
            this_obj.save()
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def maintenanceprovider_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    objs = MaintenanceProvider.objects.filter(
        id__in=id
    )
    
    try:
        with transaction.atomic():
            objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def maintenanceprovider_selects(request):
    """维保厂商下拉选项框"""
    if request.user.is_anonymous:
        return AjaxMsg(data=[])
    
    name = request.json.get("name")
    data_query = MaintenanceProvider.objects.filter(
        is_delete=False
    )
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
    
    result_data = [
        {
            "id": item.id,
            "name": item.name,
            "code": item.code,
        }
        for item in data_query
    ]
    return AjaxMsg(data=result_data)