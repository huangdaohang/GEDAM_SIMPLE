from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from datetime import datetime
from organization.models import *
from myutils.response import AjaxMsg
from myutils.about_data_tools import get_all_children
import pandas as pd


# department表增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def department_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    company_id = request.json.get("company_id") or request.user.company.id
    data_query = Department.objects.filter(
        company__id=company_id,
        is_delete=False,
    )

    name = request.json.get("name")
    if name:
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
    
    data_query = data_query.order_by("-created_at").all()
    child_query = Department.objects.filter(
        is_delete=False,
        company=request.user.company,
        parent__isnull=False,
    ).order_by("created_at").values(
        "id", "name", "code", "parent__id", "company__id"
    ).all()
    df_children = pd.DataFrame(child_query, columns=[
        "id", "name", "code", "parent__id", "company__id"
    ])
    df_children.rename(columns={
        "parent__id": "parent_id",
        "company__id": "company_id"
    }, inplace=True)
    df_children.fillna("", inplace=True)
    child_ids = df_children["id"].unique().tolist()

    data_list = []
    dept_ids = []
    for dept in Paginator(data_query, limit).get_page(page):
        dept_ids.append(dept.id)
        data_i = {
            "id": dept.id,
            "name": dept.name,
            "code": dept.code,
            "company_id": dept.company.id if dept.company else None,
            "company": {
                "id": dept.company.id,
                "name": dept.company.name,
            } if dept.company else None,
            "parent_id": dept.parent.id if dept.parent else None,
            "description": dept.description,
            "created_at": datetime.strftime(dept.created_at, '%Y-%m-%d %H:%M:%S'),
            "updated_at": datetime.strftime(dept.updated_at, '%Y-%m-%d %H:%M:%S')\
                if dept.updated_at else None
        }
        data_list.append(data_i)

    dept_ids += child_ids
    dept_ids = list(set(dept_ids))
    members_query = User2Department.objects.filter(
        department__id__in=dept_ids,
    )
    member_dict = {}
    leader_dict = {}
    for item in members_query:
        if item.department_id not in member_dict:
            member_dict[item.department_id] = []
        if item.department_id not in leader_dict:
            leader_dict[item.department_id] = []
        
        member_dict[item.department_id].append({
            "id": item.user.id,
            "name": item.user.nickname,
        })
        if item.is_admin:
            leader_dict[item.department_id].append({
                "id": item.user.id,
                "name": item.user.nickname,
            })
    
    df_children["leaders"] = df_children["id"].apply(lambda x: leader_dict.get(x, []))
    df_children["members"] = df_children["id"].apply(lambda x: member_dict.get(x, []))

    for data_i in data_list:
        data_i["children"] = get_all_children(
            df_children, 
            dept.id, 
            default_cols={"company": data_i["company"]}
        )
        this_members = member_dict.get(data_i["id"], [])
        this_leaders = leader_dict.get(data_i["id"], [])
        data_i["members"] = [m["id"] for m in this_members]
        data_i["leaders"] = [m["id"] for m in this_leaders]
        data_i["member_info"] = this_members
        data_i["leader_info"] = this_leaders

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def department_add(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id
    }

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的部门")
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

    if request.json.get("parent_id"):
        try:
            parent = Department.objects.get(id=request.json.get("parent_id"))
        except Department.DoesNotExist:
            return AjaxMsg(code=400, msg="上级部门不存在")
        if parent.company != default_args.get("company"):
            return AjaxMsg(code=406, msg="上级部门与所属公司不符")
        else:
            default_args["parent"] = parent
            del request.json["parent_id"]

    # 处理部门成员参数
    leaders = request.json.get("leaders", [])
    members = request.json.get("members", [])
    try:
        del request.json["leaders"]
    except KeyError:
        pass
    try:
        del request.json["members"]
    except KeyError:
        pass

    # 验证部门成员
    all_users = []
    if leaders or members:
        User = get_user_model()
        # 合并去重所有用户ID
        all_user_ids = list(set(leaders + members))
        users = User.objects.filter(
            id__in=all_user_ids,
            is_delete=False
        )
        if users.count() != len(all_user_ids):
            return AjaxMsg(code=406, msg="某些部门成员不存在")
        users = users.filter(company=default_args["company"])
        if users.count() != len(all_user_ids):
            return AjaxMsg(code=406, msg="某些部门成员不属于当前公司")
        all_users = users.distinct()

    try:
        args = default_args | request.json
        dept = Department.objects.create(**args)

        if all_users:
            for user in all_users:
                if user.id in leaders:
                    User2Department.objects.create(
                        user=user,
                        is_admin=True,
                        department=dept
                    )
                else:
                    User2Department.objects.create(
                        user=user,
                        is_admin=False,
                        department=dept
                    )

        return AjaxMsg(data={"id": dept.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def department_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    try:
        dept = Department.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except Department.DoesNotExist:
        return AjaxMsg(code=400, msg="部门不存在")
    
    if not request.user.is_superuser:
        if dept.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的部门")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的部门")
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                dept.company = company
                del request.json["company_id"]
    if request.json.get("parent_id"):
        try:
            parent = Department.objects.get(id=request.json.get("parent_id"))
        except Department.DoesNotExist:
            return AjaxMsg(code=400, msg="上级部门不存在")
        if parent.company != dept.company:
            return AjaxMsg(code=406, msg="上级部门与所属公司不符")
        else:
            dept.parent = parent
            del request.json["parent_id"]
    
    # 处理部门成员参数
    leaders = request.json.get("leaders", [])
    members = request.json.get("members", [])
    try:
        del request.json["leaders"]
    except KeyError:
        pass
    try:
        del request.json["members"]
    except KeyError:
        pass

    # 验证部门成员
    all_users = []
    if leaders or members:
        # 合并去重所有用户ID
        all_user_ids = list(set((leaders or []) + (members or [])))
        # 验证用户是否存在
        users = User.objects.filter(
            id__in=all_user_ids,
            is_delete=False
        )
        if users.count() != len(all_user_ids):
            return AjaxMsg(code=406, msg="某些部门成员不存在")
        # 验证用户是否属于同一公司
        users = users.filter(company=dept.company)
        if users.count() != len(all_user_ids):
            return AjaxMsg(code=406, msg="某些部门成员不属于当前公司")
        all_users = users.distinct()

    try:
        dept.name = request.json.get("name")
        dept.code = request.json.get("code")
        dept.description = request.json.get("description")
        dept.updated_by = request.user.id
        dept.save()

        # 更新班组成员关系
        if all_users:
            User2Department.objects.filter(department=dept).delete()
            for user in all_users:
                if user.id in leaders:
                    User2Department.objects.create(
                        user=user,
                        is_admin=True,
                        department=dept
                    )
                else:
                    User2Department.objects.create(
                        user=user,
                        is_admin=False,
                        department=dept
                    )
        
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def department_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    if request.user.is_superuser:
        depts = Department.objects.filter(
            id__in=id
        )
    else:
        depts = Department.objects.filter(
            id__in=id,
            company=request.user.company
        )
    if depts.count() != len(id):
        return AjaxMsg(code=400, msg="当前用户只能删除所属公司的部门")
    try:
        depts.update(is_delete=True)
        childs = Department.objects.filter(
            parent__in=depts
        ).all()
        for dept in childs:
            dept.parent = None
            dept.save()
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def department_selects(request):
    """
    部门下拉选项框
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    company_id = request.json.get("company_id") or request.user.company.id
    name = request.json.get("name")

    data_query = Department.objects.filter(
        is_delete=False,
        company__id=company_id
    )
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
    else:
        data_query = data_query.filter(
            parent__isnull=True
        )
    child_query = Department.objects.filter(
        is_delete=False,
        company__id=company_id,
        parent__isnull=False,
    )
    
    data_query = data_query.order_by("created_at").all()
    child_query = child_query.order_by("created_at").values(
        "id", "name", "code", "parent__id", "company__id"
    ).all()
    df_children = pd.DataFrame(child_query, columns=[
        "id", "name", "code", "parent__id", "company__id"
    ])
    df_children.rename(columns={
        "parent__id": "parent_id",
        "company__id": "company_id"
    }, inplace=True)
    df_children.fillna("", inplace=True)

    result_data = []
    for dept in data_query:
        data_i = {
            "id": dept.id,
            "name": dept.name,
            "code": dept.code,
            "parent_id": None,
            "company_id": dept.company.id if dept.company else None,
        }
        data_i["children"] = get_all_children(df_children, dept.id)
        result_data.append(data_i)
    return AjaxMsg(data=result_data)