from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from organization.models import Company
from baseinfo.models import AssetCategory
# from warehouse.models import ItemInformation  # warehouse 模块已移除
from machineManage.models import SparePart
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin


# 备件数据增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def spare_part_list(request):
    """备件列表查询"""
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = SparePart.objects.filter(
        is_delete=False
    )
    # 管理员 可查看当前公司及上下级公司的数据，否则只能查看当前公司数据
    if check_user_is_admin(request.user):
        if request.user.company.parent is not None:
            data_query = data_query.filter(
                Q(company=request.user.company)
                | Q(company__parent=request.user.company)
                | Q(company=request.user.company.parent)
            )
        else:
            data_query = data_query.filter(
                Q(company=request.user.company)
                | Q(company__parent=request.user.company)
            )
    else:
        data_query = data_query.filter(
            company=request.user.company
        )

    start_time = request.json.get("startTime") or None
    end_time = request.json.get("endTime") or None
    if start_time:
        try:
            start_time = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            start_time = datetime.strptime(start_time, "%Y-%m-%d")
        data_query = data_query.filter(created_at__gte=start_time)
    if end_time:
        try:
            end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_time = datetime.strptime(end_time, "%Y-%m-%d")
            end_time += timedelta(days=1)
        data_query = data_query.filter(created_at__lte=end_time)

    # 筛选字段
    # iteminformation_id = request.json.get("iteminformation_id")  # warehouse.ItemInformation 已移除
    # if iteminformation_id:
    #     data_query = data_query.filter(item_information__id=iteminformation_id)
    
    code = request.json.get("code")
    if code:
        data_query = data_query.filter(
            Q(code__icontains=code)
            | Q(model__icontains=code)
        )
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(name__icontains=name)
    model = request.json.get("model")
    if model:
        data_query = data_query.filter(model__icontains=model)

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
    for item in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "assetcategory_id": item.assetcategory.id if item.assetcategory else None,
            "assetcategory_name": item.assetcategory.name if item.assetcategory else None,
            "model": item.model,
            "specification": item.specification,
            "unit": item.unit,
            "price": item.price,
            "description": item.description,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
            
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
def spare_part_add(request):
    """备件登记"""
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
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                default_args["company"] = company
                del request.json["company_id"]
        else:
            default_args["company"] = request.user.company

    # 检查编码是否已存在
    if request.json.get("code"):
        try:
            exist_obj = SparePart.objects.get(
                company=default_args["company"],
                code=request.json.get("code")
            )
        except SparePart.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()
                default_args["code"] = request.json.get("code")
    
    if request.json.get("assetcategory_id"):
        try:
            assetcategory = AssetCategory.objects.get(
                id=request.json.get("assetcategory_id"),
                is_delete=False
            )
        except AssetCategory.DoesNotExist:
            return AjaxMsg(code=406, msg="资产类别不存在")
        default_args["assetcategory"] = assetcategory
        del request.json["assetcategory_id"]
    else:
        request.json["assetcategory"] = None
    
    args = default_args | request.json
    try:
        with transaction.atomic():
            this_obj = SparePart.objects.create(**args)
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"创建失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def spare_part_edit(request):
    """备件编辑"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    id = request.json.get("id")
    if not id:
        return AjaxMsg(code=400, msg="缺少参数id")
    
    try:
        this_obj = SparePart.objects.get(
            id=id,
            is_delete=False
        )
    except SparePart.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")
    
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
                return AjaxMsg(code=406, msg="公司不存在")
            else:
                request.json["company"] = company
                del request.json["company_id"]
        else:
            request.json["company"] = this_obj.company
    
    # 检查编码是否重复
    if request.json.get("code"):
        try:
            exist_obj = SparePart.objects.get(
                company=request.json.get("company"),
                code=request.json.get("code")
            )
        except SparePart.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete and exist_obj.id != this_obj.id:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    if request.json.get("assetcategory_id"):
        try:
            assetcategory = AssetCategory.objects.get(
                id=request.json.get("assetcategory_id"),
                is_delete=False
            )
        except AssetCategory.DoesNotExist:
            return AjaxMsg(code=406, msg="资产类别不存在")
        request.json["assetcategory"] = assetcategory
        del request.json["assetcategory_id"]
    else:
        request.json["assetcategory"] = None

    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["created_at", "updated_at", "id", "created_by", "is_delete"]:
                    continue
                setattr(this_obj, key, value)
            this_obj.save()
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"更新失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def spare_part_delete(request):
    """备件删除"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    if request.user.is_superuser:
        objs = SparePart.objects.filter(
            id__in=id,
            is_delete=False
        )
    else:
        objs = SparePart.objects.filter(
            id__in=id,
            company=request.user.company,
            is_delete=False
        )

    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的数据")
    
    try:
        with transaction.atomic():
            objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def spare_part_selects(request):
    """备件下拉框"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    data_query = SparePart.objects.filter(
        is_delete=False
    )
    # 管理员 可查看当前公司及上下级公司的数据，否则只能查看当前公司数据
    if check_user_is_admin(request.user):
        if request.user.company.parent is not None:
            data_query = data_query.filter(
                Q(company=request.user.company)
                | Q(company__parent=request.user.company)
                | Q(company=request.user.company.parent)
            )
        else:
            data_query = data_query.filter(
                Q(company=request.user.company)
                | Q(company__parent=request.user.company)
            )
    else:
        data_query = data_query.filter(
            company=request.user.company
        )
    
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
            | Q(model__icontains=name)
        )

    data_query = data_query.distinct()
    data_list = [
        {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "model": item.model,
            "specification": item.specification,
            "unit": item.unit,
            "price": item.price,
        }
        for item in data_query
    ]
    return AjaxMsg(data=data_list)