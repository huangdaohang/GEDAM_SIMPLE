from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from organization.models import *
from rbac.models import Role, Menu
from customAuth.models import User
from myutils.response import AjaxMsg
from myutils.tool import generate_id
from myutils.about_data_tools import get_all_children
import pandas as pd


# company表增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def company_list(request):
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
        data_query = Company.objects.filter(
            is_delete=False,
            parent__isnull=True
        )
    else:
        data_query = Company.objects.filter(
            is_delete=False,
            id=request.user.company.id
        )

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(name__icontains=name)
        )

    data_query = data_query.order_by("-created_at").all()
    data_count = data_query.count()

    if data_count <= 0:
        return AjaxMsg(data={
            "list":[],
            "total":0,
            "pageNum":page,
            "pageSize":limit
        })
    else:
        children_query = Company.objects.filter(
            is_delete=False,
            parent__isnull=False
        ).values(
            "id", "name", "code", "logo", "parent__id", "created_at", "updated_at"
        ).all()
        df_children = pd.DataFrame(children_query, columns=[
            "id", "name", "code", "logo", "parent__id", "created_at", "updated_at"
        ])
        df_children.rename(columns={"parent__id": "parent_id"}, inplace=True)
        df_children["created_at"] = df_children["created_at"].map(
            lambda x: datetime.strftime(x, '%Y-%m-%d %H:%M:%S') \
                if x and not isinstance(x,type(pd.NaT)) else ""
        )
        df_children["updated_at"] = df_children["updated_at"].map(
            lambda x: datetime.strftime(x, '%Y-%m-%d %H:%M:%S') \
                if x and not isinstance(x,type(pd.NaT)) else ""
        )
        data_list = []
        for company in Paginator(data_query, limit).get_page(page):
            data_i = {
                "id": company.id,
                "name": company.name,
                "code": company.code,
                "logo": company.logo,
                "parent_id": company.parent_id,
                "created_at": datetime.strftime(company.created_at, '%Y-%m-%d %H:%M:%S'),
                "updated_at": datetime.strftime(company.updated_at, '%Y-%m-%d %H:%M:%S')\
                    if company.updated_at else None
            }
            data_i["children"] = get_all_children(df_children, company.id)
            data_list.append(data_i)
        return AjaxMsg(data={
            "list": data_list,
            "total": data_count,
            "pageNum": page,
            "pageSize": limit
        })

@require_http_methods(['POST'])
@csrf_exempt
def company_add(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id
    }

    if not request.user.is_superuser:
        if "parent_id" in request.json and \
            request.json["parent_id"] != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的子公司")
        else:
            default_args["parent"] = request.user.company
    else:
        if request.json.get("parent_id"):
            try:
                parent = Company.objects.get(
                    id=request.json.get("parent_id"),
                    is_delete=False,
                )
            except Company.DoesNotExist:
                return AjaxMsg(code=406, msg="上级公司不存在")
            else:
                default_args["parent"] = parent
                del request.json["parent_id"]

    if request.json.get("code"):
        try:
            exist_obj = Company.objects.get(code=request.json.get("code"))
        except Company.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    try:
        args = default_args | request.json
        company = Company.objects.create(**args)
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")
    
    try:
        init_role = Role.objects.create(
            company=company,
            name="企业管理员",
            code=f"{company.code}_admin",
            is_admin=True,
        )
        uid = generate_id()
        init_user = User.objects.create(
            id=uid,
            username=uid,
            nickname="企业管理员",
            email=f"{company.code}@admin.com",
            company=company,
        )
        init_user.set_password("111111")
        init_user.roles.set([init_role])
        init_user.save()
    except Exception as e:
        try:
            init_user.delete()
            init_role.delete()
            company.delete()
        except:
            pass
        return AjaxMsg(code=500, msg=f"添加初始角色用户失败：{e}")
    
    try:
        default_menus = [
            "user", "role", "permissions", 
            "company", "department", "workteam"
        ]
        init_role.menus.set(Menu.objects.filter(code__in=default_menus).all())
        init_role.save()
    except:
        return AjaxMsg(code=206, data={"id": company.id}, msg="初始角色添加权限失败，请手动添加")
    
    return AjaxMsg(data={"id": company.id})
    
@require_http_methods(['POST'])
@csrf_exempt
def company_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        company = Company.objects.get(
            id=request.json.get("id"),
            is_delete=False,
        )
    except Company.DoesNotExist:
        return AjaxMsg(code=400, msg="公司不存在")

    if not request.user.is_superuser:
        if company != request.user.company and company.parent != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司及子公司")

    if request.json.get("parent_id"):
        try:
            parent = Company.objects.get(
                id=request.json.get("parent_id"),
                is_delete=False,
            )
        except Company.DoesNotExist:
            return AjaxMsg(code=400, msg="上级公司不存在")
        else:
            company.parent = parent

    if request.json.get("code"):
        try:
            exist_obj = Company.objects.get(code=request.json.get("code"))
        except Company.DoesNotExist:
            pass
        else:
            if not exist_obj.is_delete and exist_obj.id != company.id:
                return AjaxMsg(code=406, msg="编码已存在")
            else:
                exist_obj.delete()

    try:
        company.name = request.json.get("name")
        company.code = request.json.get("code")
        company.logo = request.json.get("logo")
        company.updated_by = request.user.id
        company.save()
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def company_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    if request.user.is_superuser:
        companys = Company.objects.filter(id__in=id)
    else:
        companys = Company.objects.filter(
            Q(id__in=id)
            & (
                Q(id=request.user.company.id)
                | Q(parent=request.user.company)
            )
        )
    if companys.count() != len(id):
        return AjaxMsg(code=406, msg="只能删除当前用户所属公司及子公司")
    try:
        companys.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def company_selects(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    name = request.json.get("name")
    if request.user.is_superuser:
        if name:
            data_query = Company.objects.filter(
                Q(is_delete=False)
                & Q(
                    Q(name__icontains=name)
                    | Q(code__icontains=name)
                )
            )
        else:
            data_query = Company.objects.filter(
                is_delete=False,
                parent__isnull=True
            )
    else:
        if name:
            data_query = data_query.filter(
                Q(name__icontains=name)
                | Q(code__icontains=name)
            )
        else:
            data_query = Company.objects.filter(
                Q(is_delete=False)
                & Q(id=request.user.company.id)
            )

    data_query = data_query.order_by("-created_at").all()
    child_query = Company.objects.filter(
        is_delete=False,
        parent__isnull=False
    ).order_by("-created_at").values(
        "id", "name", "code", "logo", "parent__id"
    ).all()
    df_children = pd.DataFrame(child_query, columns=[
        "id", "name", "code", "logo", "parent__id"
    ])
    df_children.rename(columns={"parent__id": "parent_id"}, inplace=True)
    df_children.fillna("", inplace=True)

    result_data = []
    for company in data_query:
        data_i = {
            "id": company.id,
            "name": company.name,
            "code": company.code,
            "logo": company.logo,
            "parent_id": None
        }
        data_i["children"] = get_all_children(df_children, company.id)
        result_data.append(data_i)
    return AjaxMsg(data=result_data)