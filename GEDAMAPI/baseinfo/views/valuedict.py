from django.db import transaction
from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from baseinfo.models import ValueDict, ValueDictItem
from organization.models import Company
from myutils.response import AjaxMsg
from myutils.tool import generate_id


# 数据字典数据增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def valuedict_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = ValueDict.objects.filter(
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
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = data_query.order_by('-created_at')
    data_list = []
    ids = []
    for item in Paginator(data_query, limit).get_page(page):
        ids.append(item.id)
        data_list.append({
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "order": item.order,
            "enabled": item.enabled,
            "description": item.description,
            "created_at": datetime.strftime(item.created_at, '%Y-%m-%d %H:%M:%S')
        })

    items_query = ValueDictItem.objects.filter(
        value_dict__in=ids
    ).all()
    items_dict = {}
    for item in items_query:
        if item.value_dict_id not in items_dict:
            items_dict[item.value_dict_id] = []
        items_dict[item.value_dict_id].append({
            "valuedictitem_id": item.id,
            "label": item.label,
            "value": item.value
        })

    for data_i in data_list:
        data_i["items"] = items_dict.get(data_i["id"], [])
        
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def valuedict_add(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id,
        "code": generate_id(),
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
            exist_obj = ValueDict.objects.get(
                company=default_args["company"],
                code=request.json.get("code")
            )
        except ValueDict.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                ValueDictItem.objects.filter(value_dict=exist_obj).delete()
                exist_obj.delete()

    if "items" in request.json:
        items = request.json.pop("items") or []
        if type(items) != list:
            items = [items]
        all_values = []
        for item in items:
            if item.get("value") not in all_values:
                all_values.append(item.get("value"))
        if len(items) != len(all_values):
            return AjaxMsg(code=406, msg="字典项的值不能重复")
    else:
        items = []

    try:
        with transaction.atomic():
            args = default_args | request.json
            this_obj = ValueDict.objects.create(**args)
            exist_label = {}
            for item in items:
                if item.get("value") in exist_label:
                    continue
                exist_label[item.get("value")] = ValueDictItem(
                    value_dict=this_obj,
                    label=item.get("label"),
                    value=item.get("value")
                )
            for item in exist_label.values():
                item.save()
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def valuedict_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = ValueDict.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except ValueDict.DoesNotExist:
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
            exist_obj = ValueDict.objects.get(
                company=request.json["company"],
                code=request.json.get("code")
            )
        except ValueDict.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete and exist_obj.id != this_obj.id:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                ValueDictItem.objects.filter(value_dict=exist_obj).delete()
                exist_obj.delete()

    if "items" in request.json:
        items = request.json.pop("items") or []
        if type(items) != list:
            items = [items]
        all_ids = []
        all_values = []
        for item in items:
            if "valuedictitem_id" in item:
                all_ids.append(item.get("valuedictitem_id"))
            if item.get("value") not in all_values:
                all_values.append(item.get("value"))
        if len(items) != len(all_values):
            return AjaxMsg(code=406, msg="字典项的值不能重复")
    else:
        items = []
        all_ids = []

    exist_items = ValueDictItem.objects.filter(
        value_dict=this_obj
    ).all()
    
    exist_item_dict = {}
    exist_item_ids = []
    for item_obj in exist_items:
        exist_item_dict[item_obj.id] = item_obj
        exist_item_ids.append(item_obj.id)

    edit_ids = set(all_ids) & set(exist_item_ids)
    del_ids = set(exist_item_ids) - edit_ids
    edit_ids = list(edit_ids)
    
    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["created_at", "updated_at", "id", "created_by", "is_delete"]:
                    continue
                setattr(this_obj, key, value)
            this_obj.save()

            # 更新字典项
            try:
                ValueDictItem.objects.filter(
                    id__in=del_ids
                ).delete()
            except:
                raise Exception("某些即将删除的字典项已被引用")

            for item in items:
                if item.get("valuedictitem_id") in exist_item_dict:
                    item_obj_i = exist_item_dict[item.get("valuedictitem_id")]
                    item_obj_i.label = item.get("label")
                    item_obj_i.value = item.get("value")
                    item_obj_i.save()
                else:
                    ValueDictItem.objects.create(
                        value_dict=this_obj,
                        label=item.get("label"),
                        value=item.get("value")
                    )
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")
    
    return AjaxMsg(data={"id": this_obj.id})
    
@require_http_methods(['POST'])
@csrf_exempt
def valuedict_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    if request.user.is_superuser:
        objs = ValueDict.objects.filter(
            id__in=id
        )
    else:
        objs = ValueDict.objects.filter(
            id__in=id,
            company=request.user.company
        )

    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的数据")
    
    try:
        with transaction.atomic():
            # ValueDictItem.objects.filter(
            #     value_dict__id__in=id
            # ).delete()
            objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def valuedict_get_items(request):
    """获取数据字典项"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    code = request.json.get("code")
    try:
        dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code=code,
            is_delete=False
        )
    except ValueDict.DoesNotExist:
        return AjaxMsg(data=[])
    
    data_query = dict_obj.valuedictitem_set.all()
    
    result_data = [
        {
            "id": item.id,
            "label": item.label,
            "value": item.value
        }
        for item in data_query
    ]
    return AjaxMsg(data=result_data)