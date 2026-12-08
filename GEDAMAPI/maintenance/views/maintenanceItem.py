from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from maintenance.models import MaintenanceItem, MaintenanceFile
from organization.models import Company
from baseinfo.models import ValueDictItem
from myutils.response import AjaxMsg
from myutils.tool import generate_id


# 保养项目增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def maintenance_item_list(request):
    """
    保养项目列表接口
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

    data_query = MaintenanceItem.objects.filter(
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

    enabled = request.json.get("enabled")
    if enabled is not None:
        data_query = data_query.filter(enabled=enabled)

    maintenance_type_id = request.json.get("maintenance_type_id")
    if maintenance_type_id:
        data_query = data_query.filter(maintenance_type__id=maintenance_type_id)

    code = request.json.get("code")
    if code:
        data_query = data_query.filter(code__icontains=code)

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
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "enabled": item.enabled,
            "maintenance_type_id": item.maintenance_type.id if item.maintenance_type else None,
            "maintenance_type_label": item.maintenance_type.label if item.maintenance_type else None,
            "work_hours": item.work_hours,
            "content": item.content,
            "description": item.description,
            "files": [
                {"name": obj.name, "url": obj.url}
                for obj in item.files.all()
            ],
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
            "created_at": datetime.strftime(item.created_at, '%Y-%m-%d %H:%M:%S'),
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
def maintenance_item_add(request):
    """
    添加保养项目接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id,
        "code": generate_id()
    }

    # 提取保养手册数据
    files_data = request.json.pop("files", [])

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的保养项目")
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
            exist_obj = MaintenanceItem.objects.get(
                company=default_args["company"],
                code=request.json.get("code")
            )
        except MaintenanceItem.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    # 处理保养类型
    if request.json.get("maintenance_type_id"):
        try:
            maintenance_type = ValueDictItem.objects.get(
                id=request.json.get("maintenance_type_id")
            )
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=400, msg="保养类型不存在")
        else:
            request.json["maintenance_type"] = maintenance_type
            del request.json["maintenance_type_id"]

    try:
        with transaction.atomic():
            args = default_args | request.json
            obj = MaintenanceItem.objects.create(**args)

            # 创建保养手册
            for file_data in files_data:
                if isinstance(file_data, dict):
                    file_name = file_data.get("name")
                    file_url = file_data.get("url")
                else:
                    # 兼容旧格式，从字符串中提取文件名
                    file_name = file_data.split("/")[-1] if file_data else None
                    file_url = file_data
                MaintenanceFile.objects.create(
                    company=request.user.company,
                    item=obj,
                    name=file_name,
                    url=file_url
                )

        return AjaxMsg(data={"id": obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def maintenance_item_edit(request):
    """
    修改保养项目接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = MaintenanceItem.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except MaintenanceItem.DoesNotExist:
        return AjaxMsg(code=400, msg="保养项目不存在")

    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的保养项目")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的保养项目")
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
            exist_obj = MaintenanceItem.objects.get(
                company=request.json["company"],
                code=request.json.get("code")
            )
        except MaintenanceItem.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete and exist_obj.id != this_obj.id:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    # 提取保养手册数据
    files_data = request.json.pop("files", [])

    # 处理保养类型
    if request.json.get("maintenance_type_id"):
        try:
            maintenance_type = ValueDictItem.objects.get(
                id=request.json.get("maintenance_type_id")
            )
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=400, msg="保养类型不存在")
        else:
            request.json["maintenance_type"] = maintenance_type
            del request.json["maintenance_type_id"]

    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["id", "created_at", "updated_at", "created_by", "is_delete"]:
                    continue
                setattr(this_obj, key, value)
            this_obj.save()

            # 处理保养手册更新
            if files_data:
                MaintenanceFile.objects.filter(item=this_obj).delete()
                for file_data in files_data:
                    if isinstance(file_data, dict):
                        file_name = file_data.get("name")
                        file_url = file_data.get("url")
                    else:
                        # 兼容旧格式，从字符串中提取文件名
                        file_name = file_data.split("/")[-1] if file_data else None
                        file_url = file_data
                    MaintenanceFile.objects.create(
                        company=request.user.company,
                        item=this_obj,
                        name=file_name,
                        url=file_url
                    )

        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def maintenance_item_delete(request):
    """
    删除保养项目接口
    """
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    if request.user.is_superuser:
        objs = MaintenanceItem.objects.filter(
            id__in=id
        )
    else:
        objs = MaintenanceItem.objects.filter(
            id__in=id,
            company=request.user.company
        )
    
    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的保养项目")
    
    try:
        with transaction.atomic():
            # 删除保养项目
            objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def maintenance_item_selects(request):
    """
    保养项目下拉选项框接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])

    data_query = MaintenanceItem.objects.filter(
        company=request.user.company,
        is_delete=False,
    )
    
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
    
    enabled = request.json.get("enabled")
    if enabled is not None:
        data_query = data_query.filter(enabled=enabled)

    maintenance_type_id = request.json.get("maintenance_type_id")
    if maintenance_type_id:
        data_query = data_query.filter(maintenance_type__id=maintenance_type_id)
    
    data_query = data_query.order_by("-created_at").distinct()

    result_data = []
    for item in data_query:
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "enabled": item.enabled,
            "maintenance_type_id": item.maintenance_type.id if item.maintenance_type else None,
            "maintenance_type_name": item.maintenance_type.name if item.maintenance_type else None,
            "work_hours": item.work_hours,
            "content": item.content,
            "description": item.description,
        }
        result_data.append(data_i)
    
    return AjaxMsg(data=result_data)