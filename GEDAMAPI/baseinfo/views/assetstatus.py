from django.db import transaction
from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from baseinfo.models import AssetStatus
from myutils.response import AjaxMsg
from myutils.tool import generate_id


# 资产状态数据增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetstatus_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = AssetStatus.objects.filter(
        is_delete=False
    )
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )

    status_type = request.json.get("status_type")
    if status_type:
        data_query = data_query.filter(
            status_type=status_type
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
            "status_type": item.status_type,
            "description": item.description,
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
def assetstatus_add(request):
    if request.user.is_anonymous:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id,
        "code": generate_id()
    }

    if request.json.get("code"):
        try:
            exist_obj = AssetStatus.objects.get(code=request.json.get("code"))
        except AssetStatus.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    try:
        args = default_args | request.json
        this_obj = AssetStatus.objects.create(**args)
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def assetstatus_edit(request):
    if request.user.is_anonymous:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = AssetStatus.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except AssetStatus.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")
    
    if request.json.get("code"):
        try:
            exist_obj = AssetStatus.objects.get(code=request.json.get("code"))
        except AssetStatus.DoesNotExist:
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
def assetstatus_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    objs = AssetStatus.objects.filter(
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
def assetstatus_selects(request):
    """资产状态下拉选项框"""
    if request.user.is_anonymous:
        return AjaxMsg(data=[])
    
    name = request.json.get("name")
    data_query = AssetStatus.objects.filter(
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