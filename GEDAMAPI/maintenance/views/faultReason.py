from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from maintenance.models import *
from myutils.response import AjaxMsg


# fault_reason表增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def fault_reason_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_query = FaultReason.objects.filter(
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

    fault_category_id = request.json.get("fault_category_id")
    if fault_category_id:
        data_query = data_query.filter(fault_category_id=fault_category_id)

    enabled = request.json.get("enabled")
    if enabled is not None:
        data_query = data_query.filter(enabled=enabled)

    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_query = data_query.order_by("-created_at").all()

    data_list = []
    for item in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "standard_time_limit": item.standard_time_limit,
            "content": item.content,
            "solution": item.solution,
            "enabled": item.enabled,
            "description": item.description,
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
            "fault_category_id": item.fault_category.id if item.fault_category else None,
            "fault_category_name": item.fault_category.name if item.fault_category else None,
            "created_at": datetime.strftime(item.created_at, '%Y-%m-%d %H:%M:%S')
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
def fault_reason_add(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id
    }

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的故障档案")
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

    if request.json.get("fault_category_id"):
        try:
            fault_category = FaultCategory.objects.get(id=request.json.get("fault_category_id"))
        except FaultCategory.DoesNotExist:
            return AjaxMsg(code=400, msg="故障类别不存在")
        else:
            default_args["fault_category"] = fault_category
            del request.json["fault_category_id"]

    try:
        args = default_args | request.json
        obj = FaultReason.objects.create(**args)
        # 新增故障原因 → 异步同步向量到 Chroma
        try:
            from django.db import transaction
            from maintenance.tasks import sync_chroma_embeddings
            transaction.on_commit(lambda: sync_chroma_embeddings.delay())
        except Exception:
            pass
        return AjaxMsg(data={"id": obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def fault_reason_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = FaultReason.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except FaultReason.DoesNotExist:
        return AjaxMsg(code=400, msg="故障档案不存在")

    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的故障档案")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的故障档案")
    else:
        if request.json.get("company_id"):
            try:
                from organization.models import Company
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                request.json["company"] = company
                del request.json["company_id"]
        else:
            request.json["company"] = this_obj.company

    if request.json.get("fault_category_id"):
        try:
            fault_category = FaultCategory.objects.get(id=request.json.get("fault_category_id"))
        except FaultCategory.DoesNotExist:
            return AjaxMsg(code=400, msg="故障类别不存在")
        else:
            request.json["fault_category"] = fault_category
            del request.json["fault_category_id"]

    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["id", "created_at", "updated_at", "created_by", "is_delete"]:
                    continue
                setattr(this_obj, key, value)
            this_obj.updated_by = request.user.id
            this_obj.save()
        # 故障原因修改 → 异步同步向量到 Chroma
        try:
            from maintenance.tasks import sync_chroma_embeddings
            transaction.on_commit(lambda: sync_chroma_embeddings.delay())
        except Exception:
            pass
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def fault_reason_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    if request.user.is_superuser:
        objs = FaultReason.objects.filter(
            id__in=id
        )
    else:
        objs = FaultReason.objects.filter(
            id__in=id,
            company=request.user.company
        )
    if objs.count() != len(id):
        return AjaxMsg(code=400, msg="当前用户只能删除所属公司的故障档案")
    try:
        objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def fault_reason_selects(request):
    """
    故障档案下拉选项框
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])

    company_id = request.json.get("company_id")
    name = request.json.get("name")
    fault_category_id = request.json.get("fault_category_id")
    enabled = request.json.get("enabled")

    if company_id:
        data_query = FaultReason.objects.filter(
            is_delete=False,
            company__id=company_id
        )
        if name:
            data_query = data_query.filter(
                Q(name__icontains=name)
                | Q(code__icontains=name)
            )
        if fault_category_id:
            data_query = data_query.filter(fault_category_id=fault_category_id)
        if enabled is not None:
            data_query = data_query.filter(enabled=enabled)
    else:
        data_query = FaultReason.objects.filter(
            is_delete=False,
            company__id=request.user.company.id
        )
        if name:
            data_query = data_query.filter(
                Q(name__icontains=name)
                | Q(code__icontains=name)
            )
        if fault_category_id:
            data_query = data_query.filter(fault_category_id=fault_category_id)
        if enabled is not None:
            data_query = data_query.filter(enabled=enabled)

    data_query = data_query.order_by("created_at").all()

    result_data = []
    for item in data_query:
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "standard_time_limit": item.standard_time_limit,
            "fault_category_id": item.fault_category.id if item.fault_category else None,
            "fault_category_name": item.fault_category.name if item.fault_category else None,
        }
        result_data.append(data_i)
    return AjaxMsg(data=result_data)