from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from rbac.models import *
from organization.models import Company
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin


# 角色数据增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def role_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list":[],
            "total":0,
            "pageNum":page,
            "pageSize":limit
        })
    if request.user.is_superuser:
        data_query = Role.objects.filter(is_delete=False)
    else:
        data_query = Role.objects.filter(
            Q(is_delete=False)
            & Q(
                Q(company__id=request.user.company.id)
                | Q(company__parent__id=request.user.company.id)
            )
        )

    company_id = request.json.get("company_id")
    if company_id:
        data_query = data_query.filter(company__id=company_id)
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )

    data_count = data_query.count()
    data_query = data_query.order_by("-created_at").all()
    result = [
        {
            "id": r.id,
            "company_id": r.company.id if r.company is not None else None,
            "company":{
                "id": r.company.id,
                "name": r.company.name
            } if r.company is not None else {},
            "name": r.name,
            "code": r.code,
            "is_admin": r.is_admin,
            "enabled": r.enabled,
            "menus": [m["id"] for m in r.menus.values("id").all()] if r.menus.count() > 0 else [],
            "permissions": [p["id"] for p in r.permissions.values("id").all()] if r.permissions.count() > 0 else [],
        }
        for r in Paginator(data_query, limit).get_page(page)
    ] if data_count > 0 else []
    return AjaxMsg(data={
        "list": result,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def role_add(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id,
        "company": request.user.company
    }
    if not check_user_is_admin(request.user) and request.json.get("is_admin", False):
        return AjaxMsg(code=400, msg="当前用户不能创建管理员角色")
    if request.json.get("company_id"):
        try:
            company = Company.objects.get(
                id=request.json.get("company_id"),
                is_delete=False
            )
        except Company.DoesNotExist:
            return AjaxMsg(code=400, msg="公司不存在")
        if company != request.user.company and company.parent != request.user.company:
            return AjaxMsg(code=406, msg="只能创建当前用户所属公司及子公司的角色")
        request.json["company"] = company
        try:
            del request.json["company_id"]
        except KeyError:
            pass
    try:
        with transaction.atomic():
            args = default_args | request.json
            role = Role.objects.create(**args)
        return AjaxMsg(data={"id": role.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"创建失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def role_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    try:
        this_role = Role.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except Role.DoesNotExist:
        return AjaxMsg(code=400, msg="角色不存在")
    
    is_admin = check_user_is_admin(request.user)
    if request.json.get("company_id"):
        try:
            company = Company.objects.get(
                id=request.json.get("company_id"),
                is_delete=False
            )
        except Company.DoesNotExist:
            return AjaxMsg(code=400, msg="公司不存在")
        else:
            this_role.company = company
            del request.json["company_id"]

    if not is_admin and this_role.is_admin:
        return AjaxMsg(code=400, msg="当前用户不能修改管理员角色")
    try:
        with transaction.atomic():
            this_role.name = request.json.get("name", this_role.name)
            this_role.code = request.json.get("code", this_role.code)
            this_role.enabled = request.json.get("enabled", this_role.enabled)
            this_role.updated_by = request.user.id
            this_role.save()
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=400, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def role_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    if request.user.is_superuser:
        roles = Role.objects.filter(
            id__in=id
        )
    else:
        roles = Role.objects.filter(
            id__in=id,
            company=request.user.company,
        )
    if roles.count() != len(id):
        return AjaxMsg(code=400, msg="只能删除当前用户所属公司的角色")
    try:
        roles.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

# 编辑角色权限
@require_http_methods(['POST'])
@csrf_exempt
def role_edit_permission(request):
    role_id = request.json.get("id")
    menu_ids = request.json.get("menu_ids", [])
    permission_ids = request.json.get("permission_ids", [])

    try:
        this_role = Role.objects.get(
            id=role_id,
            is_delete=False
        )
    except Role.DoesNotExist:
        return AjaxMsg(code=400, msg="角色不存在")
    
    if request.user.is_superuser:
        pass
    elif this_role.company != request.user.company \
        and this_role.company.parent != request.user.company:
        return AjaxMsg(code=406, msg="只能修改当前用户所属公司及子公司的角色")
    
    menu_query = Menu.objects.filter(id__in=menu_ids).all()
    permission_query = Permission.objects.filter(id__in=permission_ids).all()
    
    try:
        with transaction.atomic():
            this_role.menus.clear()
            this_role.menus.set(menu_query)
            this_role.permissions.clear()
            this_role.permissions.set(permission_query)
            this_role.save()
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def role_selects(request):
    """
    角色下拉选项框
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    company_id = request.json.get("company_id") or request.user.company.id
    is_admin = check_user_is_admin(request.user)

    if is_admin:
        data_query = Role.objects.filter(
            is_delete=False,
            company__id=company_id
        ).order_by("-created_at").all()
    else:
        data_query = Role.objects.filter(
            is_delete=False,
            company__id=company_id,
            is_admin=False
        ).order_by("-created_at").all()

    data_list = [
        {
            "id": r.id,
            "name": r.name,
            "code": r.code,
            "enabled": r.enabled,
            "is_admin": r.is_admin,
            "company": {
                "id": r.company.id,
                "name": r.company.name
            } if r.company else None
        }
        for r in data_query
    ]
    return AjaxMsg(data=data_list)