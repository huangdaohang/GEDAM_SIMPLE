from django.db import transaction
from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from baseinfo.models import AssetStatus, AssetDisposalWay
from myutils.response import AjaxMsg
from myutils.tool import generate_id


# 资产处置方式数据增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetdisposalway_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = AssetDisposalWay.objects.filter(
        is_delete=False
    )
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            name__icontains=name
        )
    code = request.json.get("code")
    if code:
        data_query = data_query.filter(
            code__icontains=code
        )
    enabled = request.json.get("enabled")
    if enabled is not None:
        data_query = data_query.filter(
            enabled=enabled
        )
    is_clear = request.json.get("is_clear")
    if is_clear is not None:
        data_query = data_query.filter(
            is_clear=is_clear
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
            "status_id": item.status.id if item.status else None,
            "status_name": item.status.name if item.status else None,
            "enabled": item.enabled,
            "is_clear": item.is_clear,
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
def assetdisposalway_add(request):
    if request.user.is_anonymous:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id,
        "code": generate_id(),
    }

    if request.json.get("status_id"):
        try:
            status = AssetStatus.objects.get(id=request.json.get("status_id"))
        except AssetStatus.DoesNotExist:
            return AjaxMsg(code=400, msg="资产状态数据不存在")
        else:
            default_args["status"] = status
            del request.json["status_id"]

    if request.json.get("code"):
        try:
            exist_obj = AssetDisposalWay.objects.get(code=request.json.get("code"))
        except AssetDisposalWay.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    try:
        args = default_args | request.json
        this_obj = AssetDisposalWay.objects.create(**args)
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def assetdisposalway_edit(request):
    if request.user.is_anonymous:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = AssetDisposalWay.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except AssetDisposalWay.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")
    
    if request.json.get("status_id"):
        try:
            status = AssetStatus.objects.get(id=request.json.get("status_id"))
        except AssetStatus.DoesNotExist:
            return AjaxMsg(code=400, msg="资产状态数据不存在")
        else:
            this_obj.status = status
            del request.json["status_id"]

    if request.json.get("code"):
        try:
            exist_obj = AssetDisposalWay.objects.get(code=request.json.get("code"))
        except AssetDisposalWay.DoesNotExist:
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
def assetdisposalway_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    objs = AssetDisposalWay.objects.filter(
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
def assetdisposalway_selects(request):
    """资产处置方式下拉选项框"""
    if request.user.is_anonymous:
        return AjaxMsg(data=[])
    
    name = request.json.get("name")
    data_query = AssetDisposalWay.objects.filter(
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