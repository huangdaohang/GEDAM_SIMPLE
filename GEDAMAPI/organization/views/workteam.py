from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from datetime import datetime
from organization.models import *
from myutils.response import AjaxMsg


# workteam表增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def workteam_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list":[],
            "total":0,
            "pageNum":page,
            "pageSize":limit
        })
    
    company_id = request.json.get("company_id") or request.user.company.id
    data_query = Workteam.objects.filter(
        is_delete=False,
        company__id=company_id,
    )
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
    
    # 班组类型筛选
    workteam_type = request.json.get("workteam_type")
    if workteam_type:
        data_query = data_query.filter(workteam_type=workteam_type)
    
    # 部门筛选
    department_id = request.json.get("department_id")
    if department_id:
        data_query = data_query.filter(department_id=department_id)

    enabled = request.json.get("enabled")
    if type(enabled) == bool:
        if enabled:
            data_query = data_query.filter(enabled=True)
        else:
            data_query = data_query.filter(enabled=False)
    
    data_query = data_query.order_by("-created_at")
    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_list = []
    wt_ids = []
    for item in Paginator(data_query, limit).get_page(page):
        wt_ids.append(item.id)
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "enabled": item.enabled,
            "workteam_type": item.workteam_type,
            "description": item.description,
            "company_id": item.company.id if item.company else None,
            "department_id": item.department.id if item.department else None,
            "company": {
                "id": item.company.id,
                "name": item.company.name,
            } if item.company else None,
            "department": {
                "id": item.department.id,
                "name": item.department.name,
            } if item.department else None,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
            "updated_at": datetime.strftime(item.updated_at, "%Y-%m-%d %H:%M:%S") \
                if item.updated_at else None
        }
        data_list.append(data_i)

    members_query = User2Workteam.objects.filter(
        workteam__id__in=wt_ids,
    )
    member_dict = {}
    leader_dict = {}
    for item in members_query:
        if item.workteam_id not in member_dict:
            member_dict[item.workteam_id] = []
        if item.workteam_id not in leader_dict:
            leader_dict[item.workteam_id] = []
        
        member_dict[item.workteam_id].append({
            "id": item.user.id,
            "name": item.user.nickname,
        })
        if item.is_admin:
            leader_dict[item.workteam_id].append({
                "id": item.user.id,
                "name": item.user.nickname,
            })

    for data_i in data_list:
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
def workteam_add(request):
    default_args = {
        "created_by": request.user.id
    }
    if not request.user.is_superuser and request.user.company is None:
        return AjaxMsg(code=406, msg="当前用户所属公司不明")
    elif not request.user.is_superuser and request.user.company is not None:
        if "company_id" in request.json and \
            request.json["company_id"] != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的班组")
        else:
            default_args["company"] = request.user.company
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=406, msg="公司不存在")
            else:
                default_args["company"] = company
                del request.json["company_id"]
        else:
            default_args["company"] = request.user.company

    if request.json.get("department_id"):
        try:
            department = Department.objects.get(
                id=request.json.get("department_id"),
                is_delete=False
            )
        except Department.DoesNotExist:
            return AjaxMsg(code=406, msg="部门不存在")
        else:
            default_args["department"] = department
            del request.json["department_id"]

    # 处理班组成员参数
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

    # 验证班组成员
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
            return AjaxMsg(code=406, msg="某些班组成员不存在")
        users = users.filter(company=default_args["company"])
        if users.count() != len(all_user_ids):
            return AjaxMsg(code=406, msg="某些班组成员不属于当前公司")
        all_users = users.distinct()

    try:
        args = default_args | request.json
        # 如果没有指定workteam_type，设置默认值为"product"
        if "workteam_type" not in args:
            args["workteam_type"] = "product"
        workteam = Workteam.objects.create(**args)

        if all_users:
            for user in all_users:
                if user.id in leaders:
                    User2Workteam.objects.create(
                        user=user,
                        is_admin=True,
                        workteam=workteam
                    )
                else:
                    User2Workteam.objects.create(
                        user=user,
                        is_admin=False,
                        workteam=workteam
                    )

        return AjaxMsg(data={"id": workteam.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def workteam_edit(request):
    try:
        workteam = Workteam.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except Workteam.DoesNotExist:
        return AjaxMsg(code=400, msg="班组不存在")
    if not request.user.is_superuser and request.user.company is None:
        return AjaxMsg(code=406, msg="当前用户所属公司不明")
    elif not request.user.is_superuser and request.user.company is not None:
        if workteam.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的班组")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的班组")
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=406, msg="公司不存在")
            else:
                workteam.company = company
                del request.json["company_id"]

    if request.json.get("department_id"):
        try:
            department = Department.objects.get(
                id=request.json.get("department_id"),
                is_delete=False
            )
        except Department.DoesNotExist:
            return AjaxMsg(code=406, msg="部门不存在")
        else:
            request.json["department"] = department
            del request.json["department_id"]

    # 处理班组成员参数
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

    # 验证班组成员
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
            return AjaxMsg(code=406, msg="某些班组成员不存在")
        # 验证用户是否属于同一公司
        users = users.filter(company=workteam.company)
        if users.count() != len(all_user_ids):
            return AjaxMsg(code=406, msg="某些班组成员不属于当前公司")
        all_users = users.distinct()

    try:
        workteam.name = request.json.get("name")
        workteam.code = request.json.get("code")
        workteam.description = request.json.get("description")
        if request.json.get("workteam_type"):
            workteam.workteam_type = request.json.get("workteam_type")
        if request.json.get("department"):
            workteam.department = request.json.get("department")
        enabled = request.json.get("enabled")
        if type(enabled) == bool:
            workteam.enabled = enabled
        workteam.save()

        # 更新班组成员关系
        if all_users:
            User2Workteam.objects.filter(workteam=workteam).delete()
            for user in all_users:
                if user.id in leaders:
                    User2Workteam.objects.create(
                        user=user,
                        is_admin=True,
                        workteam=workteam
                    )
                else:
                    User2Workteam.objects.create(
                        user=user,
                        is_admin=False,
                        workteam=workteam
                    )

        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def workteam_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    if request.user.is_superuser:
        workteams = Workteam.objects.filter(
            id__in=id
        )
    else:
        workteams = Workteam.objects.filter(
            id__in=id,
            company=request.user.company
        )
    if workteams.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的班组")
    try:
        workteams.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def workteam_selects(request):
    """
    班组下拉选项框
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    company_id = request.json.get("company_id") or request.user.company.id

    data_query = Workteam.objects.filter(
        is_delete=False,
        company__id=company_id
    )

    # 是否启用
    enabled = request.json.get("enabled")
    if type(enabled) == bool:
        data_query = data_query.filter(enabled=enabled)
    
    # 班组类型筛选
    workteam_type = request.json.get("workteam_type")
    if workteam_type:
        data_query = data_query.filter(workteam_type=workteam_type)
    
    # 部门筛选
    department_id = request.json.get("department_id")
    if department_id:
        data_query = data_query.filter(department_id=department_id)
    
    data_query = data_query.order_by("-created_at").all()
    
    data_list = []
    ids = []
    for wt in data_query:
        data_i = {
            "id": wt.id,
            "name": wt.name,
            "code": wt.code,
            "workteam_type": wt.workteam_type,
            "company": {
                "id": wt.company.id,
                "name": wt.company.name
            } if wt.company else None,
            "department": {
                "id": wt.department.id,
                "name": wt.department.name
            } if wt.department else None
        }
        data_list.append(data_i)
        ids.append(wt.id)

    member_query = User2Workteam.objects.filter(
        workteam__id__in=ids
    ).all()
    member_dict = {}
    for m in member_query:
        if m.workteam_id not in member_dict:
            member_dict[m.workteam_id] = []
        member_dict[m.workteam_id].append({
            "id": m.user.id,
            "name": m.user.nickname,
        })

    for data_i in data_list:
        data_i["members"] = member_dict.get(data_i["id"], [])
    
    return AjaxMsg(data=data_list)