from datetime import datetime, timedelta
from django.db.models import Q, Count
from django.views.decorators.cache import cache_page
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from assetManage.models import *
from myutils.response import AjaxMsg


# 资产维保预警
@require_http_methods(['GET', 'POST'])
@csrf_exempt
# @cache_page(60 * 60 *24)
def early_warning_asset_maintenance_list(request):
    """
    预警中心：资产维保到期预警
    """
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)
    
    data_query = AssetMaintenanceInfo.objects.filter(
        company=request.user.company,
        maintenance_end_time__isnull=False,
        asset__is_delete=False,
        asset__is_draft=False,
        asset__is_machine=False
    )
    assetstatus_id = request.GET.get('assetstatus_id')
    if assetstatus_id:
        data_query = data_query.filter(asset__assetstatus__id=assetstatus_id)

    now = datetime.now()
    today = datetime(now.year, now.month, now.day)
    start_time = request.json.get('startTime')
    end_time = request.json.get('endTime')
    if start_time:
        try:
            start_time = datetime.strptime(start_time, '%Y-%m-%d')
        except ValueError:
            start_time = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
        data_query = data_query.filter(
            maintenance_end_time__gte=start_time
        )
    
    if end_time:
        try:
            end_time = datetime.strptime(end_time, '%Y-%m-%d')
            end_time = end_time + timedelta(days=1)
        except ValueError:
            end_time = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S')
    else:
        end_time = today + timedelta(days=30)
    data_query = data_query.filter(
        maintenance_end_time__lte=end_time
    )

    data_query = data_query.order_by('maintenance_end_time')
    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_list = []
    asset_ids = []
    for item in Paginator(data_query, limit).get_page(page):
        data_i = {
            "maintenance_end_time": datetime.strftime(item.maintenance_end_time, '%Y-%m-%d %H:%M:%S'),
        }
        if item.asset:
            asset_ids.append(item.asset.id)
            data_i["asset_id"] = item.asset.id
            data_i["asset_name"] = item.asset.name
            data_i["asset_code"] = item.asset.code
            data_i["asset_model"] = item.asset.model
            # 资产状态
            if item.asset.assetstatus:
                data_i["assetstatus_id"] = item.asset.assetstatus.id
                data_i["assetstatus_name"] = item.asset.assetstatus.name
            else:
                data_i["assetstatus_id"] = None
                data_i["assetstatus_name"] = None
            # 资产分类
            if item.asset.assetcategory:
                data_i["assetcategory_id"] = item.asset.assetcategory.id
                data_i["assetcategory_name"] = item.asset.assetcategory.name
            else:
                data_i["assetcategory_id"] = None
                data_i["assetcategory_name"] = None
            # 资产品牌
            if item.asset.assetbrand:
                data_i["assetbrand_id"] = item.asset.assetbrand.id
                data_i["assetbrand_name"] = item.asset.assetbrand.name
            else:
                data_i["assetbrand_id"] = None
                data_i["assetbrand_name"] = None
            # 所在库位（warehouse.StorageLocation 已移除）
            # if item.asset.storagelocation:
            #     data_i["storagelocation_id"] = item.asset.storagelocation.id
            #     data_i["storagelocation_code"] = item.asset.storagelocation.code
            #     if item.asset.storagelocation.warehouse:
            #         warehouse_name = item.asset.storagelocation.warehouse.full_name
            #         data_i["storagelocation_name"] = f"{warehouse_name}-{item.asset.storagelocation.code}"
            #     else:
            #         data_i["storagelocation_name"] = item.asset.storagelocation.name
            # else:
            #     data_i["storagelocation_id"] = None
            #     data_i["storagelocation_name"] = None
            #     data_i["storagelocation_code"] = None
            # 物品档案（warehouse.ItemInformation 已移除）
            # if item.asset.iteminformation:
            #     data_i["iteminformation_id"] = item.asset.iteminformation.id
            #     data_i["iteminformation_name"] = item.asset.iteminformation.name
            # else:
            #     data_i["iteminformation_id"] = None
            #     data_i["iteminformation_name"] = None
        else:
            data_i["asset_id"] = None
            data_i["asset_name"] = None
            data_i["asset_code"] = None
            data_i["asset_model"] = None
            data_i["assetstatus_id"] = None
            data_i["assetstatus_name"] = None
            data_i["assetcategory_id"] = None
            data_i["assetcategory_name"] = None
            data_i["assetbrand_id"] = None
            data_i["assetbrand_name"] = None
            data_i["storagelocation_id"] = None
            data_i["storagelocation_code"] = None
            data_i["storagelocation_name"] = None
            data_i["iteminformation_id"] = None
            data_i["iteminformation_name"] = None
        data_list.append(data_i)

    use_organ_dict = {}
    use_comp_query = AssetUtilizationCompany.objects.filter(
        asset_id__in=asset_ids,
        is_ing=True
    ).all()
    for use_comp in use_comp_query:
        if use_comp.asset_id not in use_organ_dict:
            use_organ_dict[use_comp.asset_id] = []
        use_organ_dict[use_comp.asset_id].append({
            "id": use_comp.company.id,
            "name": use_comp.company.name,
            "type": "company"
        })
    
    use_dept_query = AssetUtilizationDepartment.objects.filter(
        asset_id__in=asset_ids,
        is_ing=True
    ).all()
    for use_dept in use_dept_query:
        if use_dept.asset_id not in use_organ_dict:
            use_organ_dict[use_dept.asset_id] = []
        use_organ_dict[use_dept.asset_id].append({
            "id": use_dept.department.id,
            "name": use_dept.department.name,
            "type": "department"
        })
    
    use_wt_query = AssetUtilizationWorkteam.objects.filter(
        asset_id__in=asset_ids,
        is_ing=True
    ).all()
    for use_wt in use_wt_query:
        if use_wt.asset_id not in use_organ_dict:
            use_organ_dict[use_wt.asset_id] = []
        use_organ_dict[use_wt.asset_id].append({
            "id": use_wt.workteam.id,
            "name": use_wt.workteam.name,
            "type": "workteam"
        })
    
    use_people_query = AssetUtilizationPeople.objects.filter(
        asset_id__in=asset_ids,
        is_ing=True
    ).all()
    use_people_dict = {}
    for use_people in use_people_query:
        if use_people.asset_id not in use_people_dict:
            use_people_dict[use_people.asset_id] = []
        use_people_dict[use_people.asset_id].append({
            "id": use_people.user.id,
            "name": use_people.user.nickname
        })

    manager_query = AssetManager.objects.filter(
        asset_id__in=asset_ids
    ).all()
    manager_dict = {}
    for manager in manager_query:
        if manager.asset_id not in manager_dict:
            manager_dict[manager.asset_id] = []
        manager_dict[manager.asset_id].append({
            "id": manager.manager.id,
            "name": manager.manager.nickname
        })

    for data_i in data_list:
        data_i["utilization_organ"] = use_organ_dict.get(data_i["asset_id"], [])
        data_i["utilization_people"] = use_people_dict.get(data_i["asset_id"], [])
        data_i["managers"] = manager_dict.get(data_i["asset_id"], [])

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['GET', 'POST'])
@csrf_exempt
@cache_page(60 * 60 *24)
def early_warning_asset_maintenance_count(request):
    """
    预警中心外部数量提示：资产维保到期数据
    """
    data_query = AssetMaintenanceInfo.objects.filter(
        company=request.user.company,
        maintenance_end_time__isnull=False,
        asset__is_delete=False,
        asset__is_draft=False,
        asset__is_machine=False
    )
    now = datetime.now()
    today = datetime(now.year, now.month, now.day)
    end_date = today + timedelta(days=30)
    data_query = data_query.filter(
        maintenance_end_time__lte=end_date
    )

    return AjaxMsg(data={
        "count": data_query.count()
    })