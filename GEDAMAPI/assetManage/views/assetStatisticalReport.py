import pandas as pd
from django.db.models import Q, Count
from django.views.decorators.cache import cache_page
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from baseinfo.models import AssetCategory
from assetManage.models import *
from myutils.response import AjaxMsg


@require_http_methods(['GET', 'POST'])
@csrf_exempt
@cache_page(3600)
def asset_statistical_report_category(request):
    """
    资产统计报表-按类别统计
    :param request:
    :return:
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])

    data_query = Asset.objects.filter(
        company=request.user.company,
        is_delete=False,
        is_machine=False,
        is_draft=False
    ).values(
        "assetcategory"
    ).annotate(
        count=Count("id")
    ).values(
        "assetcategory__id",
        "assetcategory__name",
        "count"
    )
    data_list = [
        {
            "assetcategory_id": item["assetcategory__id"],
            "name": item["assetcategory__name"],
            "value": item["count"]
        }
        for item in data_query
    ]

    # 是否展示资产分类的全层级名称
    full_name = request.json.get("full_name")
    if type(full_name) == bool:
        if full_name:
            all_cate_ids = []
            for item in data_query:
                if item["assetcategory__id"] not in all_cate_ids:
                    all_cate_ids.append(item["assetcategory__id"])
            cate_query = AssetCategory.objects.filter(
                id__in=all_cate_ids
            ).all()
            name_dict = {
                item.id: item.full_name
                for item in cate_query
            }

            for data_i in data_list:
                data_i["name"] = name_dict[data_i["assetcategory_id"]]
    
    return AjaxMsg(data=data_list)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
@cache_page(3600)
def asset_statistical_report_department(request):
    """
    资产统计报表-按部门统计
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    # 查询直接由公司使用的数据
    company_query = AssetUtilizationCompany.objects.filter(
        asset__is_machine=False,
        asset__is_draft=False,
        asset__is_delete=False,
        asset__company=request.user.company,
        is_ing=True
    ).values(
        "asset__id",
        "company__id",
        "company__name"
    )
    df_comp = pd.DataFrame(company_query, columns=[
        "asset__id",
        "company__id",
        "company__name"
    ])
    df_comp.rename(columns={
        "asset__id": "asset_id",
        "company__id": "organ_id",
        "company__name": "organ_name"
    }, inplace=True)
    df_comp.fillna({
        "organ_name": "未知"
    }, inplace=True)
    
    # 查询直接由部门使用的数据
    department_query = AssetUtilizationDepartment.objects.filter(
        asset__is_machine=False,
        asset__is_draft=False,
        asset__is_delete=False,
        asset__company=request.user.company,
        is_ing=True
    ).values(
        "asset__id",
        "department__id",
        "department__name"
    )
    df_dept = pd.DataFrame(department_query, columns=[
        "asset__id",
        "department__id",
        "department__name"
    ])
    df_dept.rename(columns={
        "asset__id": "asset_id",
        "department__id": "organ_id",
        "department__name": "organ_name"
    }, inplace=True)
    df_dept.fillna({
        "organ_name": "未知"
    }, inplace=True)

    # 查询由班组使用的数据
    workteam_query = AssetUtilizationWorkteam.objects.filter(
        asset__is_machine=False,
        asset__is_draft=False,
        asset__is_delete=False,
        asset__company=request.user.company,
        is_ing=True
    ).values(
        "asset__id",
        "workteam__id",
        "workteam__name",
        "workteam__department__id",
        "workteam__department__name"
    )
    df_workteam = pd.DataFrame(workteam_query, columns=[
        "asset__id",
        "workteam__id",
        "workteam__name",
        "workteam__department__id",
        "workteam__department__name"
    ])
    if not df_workteam.empty:
        df_workteam.rename(columns={
            "asset__id": "asset_id",
            "workteam__id": "organ_id",
            # "workteam__name": "organ_name",
            "workteam__department__id": "department_id",
            "workteam__department__name": "department_name"
        }, inplace=True)
        df_workteam.fillna({
            "workteam__name": "未知",
            "department_name": "未知"
        }, inplace=True)

        # 班组组织名称 = 部门名称/班组名称
        have_dept = df_workteam[~df_workteam["department_id"].isnull()]
        not_dept = df_workteam[df_workteam["department_id"].isnull()]
        if not have_dept.empty:
            have_dept["organ_name"] = have_dept[["department_name", "workteam__name"]].apply(
                lambda df: f"{df['department_name']}/{df['workteam__name']}",
                axis=1
            )
            have_dept = have_dept[["asset_id", "organ_id", "organ_name"]]
            not_dept.rename(columns={
                "workteam__name": "organ_name"
            }, inplace=True)
            not_dept = not_dept[["asset_id", "organ_id", "organ_name"]]
            df_workteam = pd.concat([have_dept, not_dept], ignore_index=True)
        else:
            not_dept.rename(columns={
                "workteam__name": "organ_name"
            }, inplace=True)
            df_workteam = not_dept[["asset_id", "organ_id", "organ_name"]]
    else:
        df_workteam = pd.DataFrame(columns=["asset_id", "organ_id", "organ_name"])

    not_organ = Asset.objects.filter(
        is_machine=False,
        is_draft=False,
        is_delete=False,
        company=request.user.company,
        utilizer_is_company=False,
        utilizer_is_dep=False,
        utilizer_is_workteam=False
    ).values("id")
    
    df_not_organ = pd.DataFrame(data=[
        {
            "asset_id": asset["id"],
            "organ_id": "",
            "organ_name": "无组织使用"
        }
        for asset in not_organ
    ])

    # 合并部门、班组数据
    df_data = pd.concat([df_comp, df_dept, df_workteam, df_not_organ], ignore_index=True)

    df_data.sort_values(by=["asset_id", "organ_name"], inplace=True)
    df_data.drop_duplicates(subset=["asset_id"], inplace=True)
    df_result = df_data.groupby([
        "organ_id", "organ_name"
    ])["asset_id"].count().reset_index()
    df_result.rename(columns={
        "asset_id": "count"
    }, inplace=True)

    data_list = df_result.to_dict(orient="records")
    return AjaxMsg(data=data_list)
