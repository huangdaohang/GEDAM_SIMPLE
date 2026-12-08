from django.db import transaction
from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from maintenance.models import FaultCategory
from organization.models import Company
from myutils.response import AjaxMsg
from myutils.about_data_tools import get_all_children
from myutils.tool import generate_id
import pandas as pd


# 故障类别数据增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def faultcategory_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_query = FaultCategory.objects.filter(
        company=request.user.company,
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

    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_query = data_query.order_by('order', '-created_at')
    data_list = []
    ids = []
    for item in Paginator(data_query, limit).get_page(page):
        data_list.append({
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "order": item.order,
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

    child_query = FaultCategory.objects.filter(
        company=request.user.company,
        basic_parent__id__in=ids,
        is_delete=False
    ).order_by('order', '-created_at').values(
        "id",
        "name",
        "code",
        "order",
        "description",
        "parent__id",
        "created_at"
    ).all()
    df_children = pd.DataFrame(child_query, columns=[
        "id",
        "name",
        "code",
        "order",
        "description",
        "parent__id",
        "created_at"
    ])
    df_children.rename(columns={"parent__id": "parent_id"}, inplace=True)
    df_children.fillna("", inplace=True)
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
def faultcategory_add(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id,
        "name": "新故障类别",
        "code": generate_id()
    }

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的数据")
        else:
            default_args["company"] = request.user.company
    else:
        if "company_id" in request.json:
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
            exist_obj = FaultCategory.objects.get(
                company=default_args["company"],
                code=request.json.get("code")
            )
        except FaultCategory.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    if request.json.get("parent_id"):
        try:
            parent = FaultCategory.objects.get(id=request.json.get("parent_id"))
        except FaultCategory.DoesNotExist:
            return AjaxMsg(code=400, msg="上级数据不存在")
        if parent.company != default_args.get("company"):
            return AjaxMsg(code=406, msg="上级数据与所属公司不符")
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

    try:
        args = default_args | request.json
        obj = FaultCategory.objects.create(**args)
        return AjaxMsg(data={
            "id": obj.id,
            "name": obj.name,
            "code": obj.code,
            "description": obj.description,
            "parent_id": obj.parent.id if obj.parent else None,
        })
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def faultcategory_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = FaultCategory.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except FaultCategory.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")

    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的数据")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的数据")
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
            exist_obj = FaultCategory.objects.get(
                company=request.json["company"],
                code=request.json.get("code")
            )
        except FaultCategory.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete and exist_obj.id != this_obj.id:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    if request.json.get("parent_id"):
        try:
            parent = FaultCategory.objects.get(id=request.json.get("parent_id"))
        except FaultCategory.DoesNotExist:
            return AjaxMsg(code=400, msg="上级数据不存在")
        if parent.company != this_obj.company:
            return AjaxMsg(code=406, msg="上级数据与所属公司不符")
        else:
            request.json["parent"] = parent
            if parent.basic_parent:
                request.json["basic_parent"] = parent.basic_parent
            else:
                request.json["basic_parent"] = parent
            del request.json["parent_id"]
            try:
                del request.json["basic_parent_id"]
            except:
                pass

    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["created_at", "updated_at", "id", "created_by", "is_delete"]:
                    continue
                setattr(this_obj, key, value)
            this_obj.save()
            if this_obj.parent:
                FaultCategory.objects.filter(
                    parent=this_obj
                ).update(basic_parent=this_obj.basic_parent)
            else:
                FaultCategory.objects.filter(
                    parent=this_obj
                ).update(basic_parent=this_obj)
        return AjaxMsg(data={
            "id": this_obj.id,
            "name": this_obj.name,
            "code": this_obj.code,
            "description": this_obj.description,
            "parent_id": this_obj.parent.id if this_obj.parent else None,
        })
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def faultcategory_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    if request.user.is_superuser:
        objs = FaultCategory.objects.filter(
            id__in=id
        )
    else:
        objs = FaultCategory.objects.filter(
            id__in=id,
            company=request.user.company
        )

    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的数据")

    try:
        with transaction.atomic():
            objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def faultcategory_selects(request):
    """故障类别下拉框"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])

    data_query = FaultCategory.objects.filter(
        company=request.user.company,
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

    data_list = []
    ids = []
    for item in data_query:
        data_list.append({
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "order": item.order,
            "parent_id": item.parent.id if item.parent else None,
        })
        if not specific_flag:
            ids.append(item.id)
        else:
            if item.basic_parent:
                ids.append(item.basic_parent.id)
            else:
                ids.append(item.id)

    child_query = FaultCategory.objects.filter(
        company=request.user.company,
        basic_parent__id__in=ids,
        is_delete=False
    ).order_by('order', '-created_at').values(
        "id",
        "name",
        "code",
        "order",
        "parent__id",
        "created_at"
    ).all()
    df_children = pd.DataFrame(child_query, columns=[
        "id",
        "name",
        "code",
        "order",
        "parent__id",
        "created_at"
    ])
    df_children.rename(columns={
        "parent__id": "parent_id"
    }, inplace=True)
    df_children.fillna("", inplace=True)
    df_children["created_at"] = df_children["created_at"].map(
        lambda x: datetime.strftime(x, '%Y-%m-%d %H:%M:%S') \
            if x and not isinstance(x,type(pd.NaT)) else ""
    )
    for item in data_list:
        item["children"] = get_all_children(df_children, item["id"])

    return AjaxMsg(data=data_list)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def faultcategory_flat_selects(request):
    """故障类别下拉框（扁平结构）"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])

    data_query = FaultCategory.objects.filter(
        company=request.user.company,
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

    data_query = data_query.order_by("order", "created_at").all()
    data_list = []
    for item in data_query:
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "order": item.order,
        }
        if item.parent and item.parent.id != item.basic_parent.id:
            data_i["full_name"] = f"{item.basic_parent.name}/{item.parent.name}/{item.name}"
        elif item.parent and item.parent.id == item.basic_parent.id:
            data_i["full_name"] = f"{item.basic_parent.name}/{item.name}"
        else:
            data_i["full_name"] = item.name
        data_list.append(data_i)

    return AjaxMsg(data=data_list)