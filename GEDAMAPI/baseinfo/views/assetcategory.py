from django.db import transaction
from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from baseinfo.models import AssetCategory
from myutils.response import AjaxMsg
from myutils.about_data_tools import get_all_children
from myutils.tool import generate_id
import pandas as pd


# 资产分类数据增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetcategory_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = AssetCategory.objects.filter(
        is_delete=False
    )
    specific_flag = False
    name = request.json.get("name")
    asset_value_level = request.json.get("asset_value_level")
    tag = request.json.get("tag")
    if any([name, asset_value_level, tag]):
        specific_flag = True
        if name:
            data_query = data_query.filter(
                Q(name__icontains=name)
                | Q(code__icontains=name)
            )
        if asset_value_level:
            data_query = data_query.filter(
                asset_value_level=asset_value_level
            )
        if tag:
            data_query = data_query.filter(
                tag=tag
            )
    else:
        data_query = data_query.filter(
            parent__isnull=True
        )
    
    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_query = data_query.order_by('code')
    data_list = []
    ids = []
    for item in Paginator(data_query, limit).get_page(page):
        data_list.append({
            "id": item.id,
            "name": f"{item.name}({item.code})",
            "code": item.code,
            "asset_value_level": item.asset_value_level,
            "use_cycle": item.use_cycle,
            "residual_value_rate": item.residual_value_rate,
            "unit": item.unit,
            "tag": item.tag,
            "utilization": item.utilization,
            "description": item.description,
            "parent_id": item.parent.id if item.parent else None,
            "created_at": item.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        })
        if not specific_flag:
            ids.append(item.id)
        else:
            if item.basic_parent:
                ids.append(item.basic_parent.id)
            else:
                ids.append(item.id)

    child_query = AssetCategory.objects.filter(
        basic_parent__id__in=ids,
        is_delete=False
    ).order_by('-created_at').values(
        "id", 
        "name", 
        "code", 
        "asset_value_level", 
        "use_cycle", 
        "residual_value_rate", 
        "unit", 
        "tag", 
        "utilization",
        "description", 
        "parent__id", 
        "created_at"
    ).all()
    df_children = pd.DataFrame(child_query, columns=[
        "id", 
        "name", 
        "code", 
        "asset_value_level", 
        "use_cycle", 
        "residual_value_rate", 
        "unit", 
        "tag", 
        "utilization",
        "description", 
        "parent__id", 
        "created_at"
    ])
    df_children.rename(columns={"parent__id": "parent_id"}, inplace=True)
    df_children.fillna("", inplace=True)
    df_children["name"] = df_children[["name", "code"]].apply(
        lambda x: f"{x['name']}({x['code']})", axis=1
    )
    df_children.sort_values(by="code", ascending=True, inplace=True)
    df_children["created_at"] = df_children["created_at"].map(
        lambda x: datetime.strftime(x, '%Y-%m-%d %H:%M:%S') \
            if x and not isinstance(x,type(pd.NaT)) else ""
    )
    for item in data_list:
        item["children"] = get_all_children(df_children, item["id"])

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def assetcategory_add(request):
    if request.user.is_anonymous:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id,
        "name": "新分类",
        "code": generate_id()
    }

    if request.json.get("parent_id"):
        try:
            parent = AssetCategory.objects.get(id=request.json.get("parent_id"))
        except AssetCategory.DoesNotExist:
            return AjaxMsg(code=400, msg="上级数据不存在")
        else:
            default_args["parent"] = parent
            if parent.basic_parent:
                default_args["basic_parent"] = parent.basic_parent
            else:
                default_args["basic_parent"] = parent
            del request.json["parent_id"]
            try:
                del request.json["basic_parent_id"]
            except:
                pass
    
    if request.json.get("code"):
        try:
            exist_obj = AssetCategory.objects.get(code=request.json.get("code"))
        except AssetCategory.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    try:
        args = default_args | request.json
        this_obj = AssetCategory.objects.create(**args)
        return AjaxMsg(data={
            "id": this_obj.id,
            "name": this_obj.name,
            "code": this_obj.code,
            "asset_value_level": this_obj.asset_value_level,
            "use_cycle": this_obj.use_cycle,
            "residual_value_rate": this_obj.residual_value_rate,
            "unit": this_obj.unit,
            "tag": this_obj.tag,
            "description": this_obj.description,
            "parent_id": this_obj.parent.id if this_obj.parent else None,
        })
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def assetcategory_edit(request):
    if request.user.is_anonymous:
        return AjaxMsg(code=401, msg="请先登录")
    
    try:
        this_obj = AssetCategory.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except AssetCategory.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")
    
    if request.json.get("parent_id"):
        try:
            parent = AssetCategory.objects.get(id=request.json.get("parent_id"))
        except AssetCategory.DoesNotExist:
            return AjaxMsg(code=400, msg="上级数据不存在")
        else:
            this_obj.parent = parent
            if parent.basic_parent:
                this_obj.basic_parent = parent.basic_parent
            else:
                this_obj.basic_parent = parent
            del request.json["parent_id"]
            try:
                del request.json["basic_parent_id"]
            except:
                pass

    if request.json.get("code"):
        try:
            exist_obj = AssetCategory.objects.get(code=request.json.get("code"))
        except AssetCategory.DoesNotExist:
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
            if this_obj.parent:
                AssetCategory.objects.filter(
                    parent=this_obj
                ).update(basic_parent=this_obj.basic_parent)
            else:
                AssetCategory.objects.filter(
                    parent=this_obj
                ).update(basic_parent=this_obj)
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def assetcategory_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    objs = AssetCategory.objects.filter(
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
def assetcategory_selects(request):
    """分类下拉框"""
    if request.user.is_anonymous:
        return AjaxMsg(data=[])
    
    data_query = AssetCategory.objects.filter(
        is_delete=False
    )

    specific_flag = False
    name = request.json.get("name")
    if name:
        specific_flag = True
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
    else:
        data_query = data_query.filter(
            parent__isnull=True
        )

    data_query = data_query.order_by('code')
    data_list = []
    ids = []
    for item in data_query:
        data_list.append({
            "id": item.id,
            "name": f"{item.name}({item.code})",
            "code": item.code,
            "asset_value_level": item.asset_value_level,
            "parent_id": item.parent.id if item.parent else None,
            "created_at": item.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        })
        if not specific_flag:
            ids.append(item.id)
        else:
            if item.basic_parent:
                ids.append(item.basic_parent.id)
            else:
                ids.append(item.id)

    child_query = AssetCategory.objects.filter(
        basic_parent__id__in=ids,
        is_delete=False
    ).order_by('-created_at').values(
        "id", 
        "name", 
        "code",
        "asset_value_level",
        "parent__id", 
        "created_at"
    ).all()
    df_children = pd.DataFrame(child_query, columns=[
        "id", 
        "name", 
        "code",
        "asset_value_level",
        "parent__id", 
        "created_at"
    ])
    df_children.rename(columns={
        "parent__id": "parent_id"
    }, inplace=True)
    df_children.fillna("", inplace=True)
    df_children["name"] = df_children[["name", "code"]].apply(
        lambda x: f"{x['name']}({x['code']})", axis=1
    )
    df_children.sort_values(by="code", ascending=True, inplace=True)
    df_children["created_at"] = df_children["created_at"].map(
        lambda x: datetime.strftime(x, '%Y-%m-%d %H:%M:%S') \
            if x and not isinstance(x,type(pd.NaT)) else ""
    )
    for item in data_list:
        item["children"] = get_all_children(df_children, item["id"])

    return AjaxMsg(data=data_list)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetcategory_flat_selects(request):
    """分类下拉框"""
    if request.user.is_anonymous:
        return AjaxMsg(data=[])
    
    data_query = AssetCategory.objects.filter(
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
        return AjaxMsg(data=[])
    
    data_query = data_query.order_by("code").all()
    data_list = []
    for item in data_query:
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "asset_value_level": item.asset_value_level,
        }
        if item.parent and item.parent.id != item.basic_parent.id:
            data_i["full_name"] = f"{item.basic_parent.name}/{item.parent.name}/{item.name}"
        elif item.parent and item.parent.id == item.basic_parent.id:
            data_i["full_name"] = f"{item.basic_parent.name}/{item.name}"
        else:
            data_i["full_name"] = item.name
        data_list.append(data_i)

    return AjaxMsg(data=data_list)