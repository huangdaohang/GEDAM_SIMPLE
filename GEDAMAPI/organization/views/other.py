from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from organization.models import Company, Department, Workteam, User2Department, User2Workteam
from customAuth.models import User
from myutils.response import AjaxMsg
from myutils.about_data_tools import get_all_child_organ
import pandas as pd


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def organization_tree(request):
    """
    组织结构数据，每次返回一个层级
    """
    result = []
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=result)
    
    org_type = request.json.get("type")
    org_id = request.json.get("id")
    name = request.json.get("userName")
    if name:
        comp_ids = Company.objects.filter(
            Q(is_delete=False)
            & Q(
                Q(id=request.user.company.id)
                | Q(parent__id=request.user.company.id)
            )
        ).values_list("id", flat=True)

        comp_query = Company.objects.filter(
            Q(is_delete=False)
            & Q(id__in=comp_ids)
            & Q(
                Q(name__icontains=name)
                | Q(code__icontains=name)
            )
        ).order_by("-created_at").all()
        comp_list = [
            {
                "id": item.id,
                "name": item.name,
                "type": "company"
            }
            for item in comp_query
        ]
        result.extend(comp_list)
        dept_query = Department.objects.filter(
            Q(is_delete=False)
            & Q(company__id__in=comp_ids)
            & Q(
                Q(name__icontains=name)
                | Q(code__icontains=name)
            )
        ).order_by("-created_at").all()
        dept_list = [
            {
                "id": item.id,
                "name": item.name,
                "type": "department"
            }
            for item in dept_query
        ]
        result.extend(dept_list)
        wt_query = Workteam.objects.filter(
            Q(is_delete=False)
            & Q(company__id__in=comp_ids)
            & Q(
                Q(name__icontains=name)
                | Q(code__icontains=name)
            )
        ).order_by("-created_at").all()
        wt_list = [
            {
                "id": item.id,
                "name": item.name,
                "type": "workteam"
            }
            for item in wt_query
        ]
        result.extend(wt_list)
        usr_query = User.objects.filter(
            Q(is_delete=False)
            & Q(company__id__in=comp_ids)
            & Q(
                Q(nickname__icontains=name)
                | Q(username__icontains=name)
            )
        ).order_by("-created_at").all()
        usr_list = [
            {
                "id": item.id,
                "name": item.nickname,
                "type": "user"
            }
            for item in usr_query
        ]
        result.extend(usr_list)
        return AjaxMsg(data=result)

    if org_type is None or org_type == "company":
        if org_id is None and request.user.is_superuser:
            comp_query = Company.objects.filter(
                is_delete=False,
                parent__isnull=True
            ).order_by("-created_at").all()
        elif org_id is None and not request.user.is_superuser:
            comp_query = [request.user.company] if request.user.company else []
        else:
            comp_query = Company.objects.filter(
                is_delete=False,
                parent__id=org_id
            ).order_by("-created_at").all()
        comp_list = [
            {
                "id": item.id,
                "name": item.name,
                "type": "company"
            }
            for item in comp_query
        ]
        result.extend(comp_list)
        if org_id is not None:
            dept_query = Department.objects.filter(
                is_delete=False,
                company__id=org_id,
                parent__isnull=True
            ).order_by("-created_at").values(
                "id", "name"
            ).all()
            dept_list = [
                {
                    "id": item["id"],
                    "name": item["name"],
                    "type": "department"
                }
                for item in dept_query
            ]
            result.extend(dept_list)
    
    elif org_type == "department":
        if org_id is None:
            return AjaxMsg(code=406, msg="缺少参数id")
        dept_query = Department.objects.filter(
            is_delete=False,
            parent__id=org_id
        ).order_by("-created_at").values(
            "id", "name"
        ).all()
        dept_list = [
            {
                "id": item["id"],
                "name": item["name"],
                "type": "department"
            }
            for item in dept_query
        ]
        result.extend(dept_list)
        wt_query = Workteam.objects.filter(
            is_delete=False,
            department__id=org_id
        ).order_by("-created_at").values(
            "id", "name"
        ).all()
        wt_list = [
            {
                "id": item["id"],
                "name": item["name"],
                "type": "workteam"
            }
            for item in wt_query
        ]
        result.extend(wt_list)
        usr_query = User.objects.filter(
            is_delete=False,
            id__in=User2Department.objects.filter(
                department__id=org_id).values_list("user_id", flat=True
            )
        ).order_by("-created_at").values(
            "id", "nickname"
        ).all()
        usr_list = [
            {
                "id": item["id"],
                "name": item["nickname"],
                "type": "user"
            }
            for item in usr_query
        ]
        result.extend(usr_list)
    
    elif org_type == "workteam":
        if org_id is None:
            return AjaxMsg(code=406, msg="缺少参数id")
        usr_query = User.objects.filter(
            is_delete=False,
            id__in=User2Workteam.objects.filter(
                workteam__id=org_id).values_list("user_id", flat=True
            )
        ).order_by("-created_at").values(
            "id", "nickname"
        ).all()
        usr_list = [
            {
                "id": item["id"],
                "name": item["nickname"],
                "type": "user"
            }
            for item in usr_query
        ]
        result.extend(usr_list)
    else:
        pass
    
    return AjaxMsg(data=result)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def organization_flat_selects(request):
    """
    组织架构选择
    """
    result = []
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(AjaxMsg(data=result))

    name = request.json.get("name")
    company_query = Company.objects.filter(
        Q(is_delete=False)
        & Q(
            Q(id=request.user.company.id)
            | Q(parent__id=request.user.company.id)
        )
    )
    dep_query = Department.objects.filter(
        company=request.user.company,
        is_delete=False
    )
    wt_query = Workteam.objects.filter(
        company=request.user.company,
        is_delete=False
    )

    if name:
        company_query = company_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
        dep_query = dep_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
        wt_query = wt_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )

    company_query = company_query.order_by("-created_at").distinct()
    dep_query = dep_query.order_by("-created_at").distinct()
    wt_query = wt_query.order_by("-created_at").distinct()
    for item in company_query:
        result.append({
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "type": "company"
        })
    for item in dep_query:
        result.append({
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "type": "department"
        })
    for item in wt_query:
        result.append({
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "type": "workteam"
        })
    
    return AjaxMsg(data=result)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def all_organization(request):
    """
    获取指定公司下的全部组织
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(AjaxMsg(data=[]))
    
    company_id = request.json.get("company_id") or request.user.company.id
    name = request.json.get("name")

    # wt_query = Workteam.objects.filter(
    #     company__id=company_id,
    #     is_delete=False
    # )
    # if name:
    #     wt_query = wt_query.filter(
    #         Q(name__icontains=name)
    #         | Q(code__icontains=name)
    #     )

    # wt_query = wt_query.order_by("-created_at").values(
    #     "id", 
    #     "name",
    #     "code",
    #     "department__id"
    # ).all()
    # df_wt = pd.DataFrame(wt_query, columns=[
    #     "id", 
    #     "name",
    #     "code",
    #     "department__id"
    # ])
    # df_wt.rename(columns={
    #     "department__id": "department_id"
    # }, inplace=True)
    # df_wt["type"] = "workteam"
    # df_wt.fillna("", inplace=True)
    # dept_ids = df_wt[~df_wt["department_id"].isnull()]["department_id"].unique()

    if name:
        top_dept_query = Department.objects.filter(
            Q(company__id=company_id)
            & Q(is_delete=False)
            & Q(
                Q(name__icontains=name)
                | Q(code__icontains=name)
                # | Q(id__in=dept_ids)
            )
        )
    else:
        top_dept_query = Department.objects.filter(
            company__id=company_id,
            is_delete=False,
            parent__isnull=True
        )

    child_dept_query = Department.objects.filter(
        company__id=company_id,
        is_delete=False,
        parent__isnull=False
    )

    top_dept_query = top_dept_query.order_by("-created_at").values(
        "id", 
        "name",
        "code",
        "parent__id"
    ).all()
    df_dept = pd.DataFrame(top_dept_query,columns=[
        "id",
        "name",
        "code",
        "parent__id"
    ])
    df_dept.rename(columns={
        "parent__id": "parent_id"
    }, inplace=True)
    df_dept["type"] = "department"
    df_dept.fillna("", inplace=True)

    child_dept_query = child_dept_query.order_by("-created_at").values(
        "id", 
        "name",
        "code",
        "parent__id"
    ).all()
    df_child_dept = pd.DataFrame(child_dept_query,columns=[
        "id",
        "name",
        "code",
        "parent__id"
    ])
    df_child_dept.rename(columns={
        "parent__id": "parent_id"
    }, inplace=True)
    df_child_dept["type"] = "department"
    df_child_dept.fillna("", inplace=True)

    # top_wt = df_wt[df_wt["department_id"] == ""]
    # child_wt = df_wt[df_wt["department_id"] != ""]

    result_data = df_dept.to_dict(orient="records")
    for dept in result_data:
        dept["children"] = get_all_child_organ(df_child_dept, dept["id"])
    # result_data.extend(top_wt.to_dict(orient="records"))
    
    return AjaxMsg(data=result_data)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def super_sub_company(request):
    """
    获取指定公司的上级公司和下级公司
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(AjaxMsg(data=[]))
    
    company_id = request.json.get("company_id") or request.user.company.id
    try:
        this_company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        return AjaxMsg(code=406, msg="数据不存在")
    
    parent_company = this_company.parent
    
    child_query = Company.objects.filter(
        parent__id=this_company.id,
        is_delete=False
    )

    name = request.json.get("name")
    this_flag = True
    if parent_company is not None:
        parent_flag = True
    else:
        parent_flag = False

    if name:
        child_query = child_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )

        if name not in this_company.name and name not in this_company.code:
            this_flag = False

        if parent_company and name not in parent_company.name and name not in parent_company.code:
            parent_flag = False

    child_data = [
        {
            "id": comp.id,
            "name": comp.name,
            "code": comp.code,
            "children": []
        }
        for comp in child_query
    ]
    if parent_flag:
        result_data = [
            {
                "id": parent_company.id,
                "name": parent_company.name,
                "code": parent_company.code,
                "children": [
                    {
                        "id": this_company.id,
                        "name": this_company.name,
                        "code": this_company.code,
                        "children": child_data
                    }
                ]
            }
        ]
    elif this_flag:
        result_data = [
            {
                "id": this_company.id,
                "name": this_company.name,
                "code": this_company.code,
                "children": child_data
            }
        ]
    else:
        result_data = child_data

    return AjaxMsg(data=result_data)