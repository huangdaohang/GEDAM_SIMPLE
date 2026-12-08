from django.db.models import Q
from datetime import datetime, timedelta
from assetManage.models import *
from django.core.paginator import Paginator
from customAuth.models import User
from myutils.response import AjaxMsg


def asset_result(data_query, request, page=1, limit=30):
    """
    所有资产列表数据通用，
    返回Asset数据的分页结果
    """
    # 筛选字段
    # iteminformation_id = request.json.get("iteminformation_id")  # warehouse.ItemInformation 已移除
    # if iteminformation_id:
    #     data_query = data_query.filter(iteminformation__id=iteminformation_id)
    assetcategory_id = request.json.get("assetcategory_id")
    if assetcategory_id:
        data_query = data_query.filter(assetcategory__id=assetcategory_id)
    assetvendor_id = request.json.get("assetvendor_id")
    if assetvendor_id:
        data_query = data_query.filter(assetvendor__id=assetvendor_id)
    assetbrand_id = request.json.get("assetbrand_id")
    if assetbrand_id:
        data_query = data_query.filter(assetbrand__id=assetbrand_id)
    assetstatus_id = request.json.get("assetstatus_id")
    if assetstatus_id:
        data_query = data_query.filter(assetstatus__id=assetstatus_id)
    assetstatus_codes = request.json.get("assetstatus_code")
    if assetstatus_codes:
        if type(assetstatus_codes) != list:
            assetstatus_codes = [assetstatus_codes]
        data_query = data_query.filter(assetstatus__code__in=assetstatus_codes)
    process_status = request.json.get("process_status")
    if process_status == "draft":
        data_query = data_query.filter(is_draft=True)
    elif process_status == "done":
        data_query = data_query.filter(is_draft=False)
    code = request.json.get("code")
    if code:
        data_query = data_query.filter(
            code__icontains=code
        )
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            name__icontains=name
        )
    model = request.json.get("model")
    if model:
        data_query = data_query.filter(
            model__icontains=model
        )
    
    start_time = request.json.get("startTime")
    end_time = request.json.get("endTime")
    if start_time:
        try:
            start_time = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            start_time = datetime.strptime(start_time, "%Y-%m-%d")
        data_query = data_query.filter(
            created_at__gte=start_time
        )
    if end_time:
        try:
            end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_time = datetime.strptime(end_time, "%Y-%m-%d") + timedelta(days=1)
        data_query = data_query.filter(
            created_at__lte=end_time
        )

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            name__icontains=name
        )

    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = data_query.order_by('-created_at').distinct()
    data_list = []
    ids = []
    for item in Paginator(data_query, limit).get_page(page):
        ids.append(item.id)
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "sequence_number": item.sequence_number,
            "assetstatus_id": item.assetstatus.id if item.assetstatus else None,
            "assetstatus_name": item.assetstatus.name if item.assetstatus else None,
            "rfid": item.rfid,
            "description": item.description,
            "asset_from_id": item.asset_from.id if item.asset_from else None,
            "asset_from_label" : item.asset_from.label if item.asset_from else None,
            "model": item.model,
            "unit": item.unit,
            "process_status": "draft" if item.is_draft else "done",
            "asset_value_level": item.asset_value_level,
            "detail_address": item.detail_address,
            "level": item.level.id if item.level else None,
            "level_lebel": item.level.label if item.level else None,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
            "company_id": item.company.id,
            "company_name": item.company.name,
        }

        # 外键字段
        if item.parent:
            data_i["parent_id"] = item.parent.id
            data_i["parent_name"] = item.parent.name
        else:
            data_i["parent_id"] = None
            data_i["parent_name"] = None
        # if item.iteminformation:  # warehouse.ItemInformation 已移除
        #     data_i["iteminformation_id"] = item.iteminformation.id
        #     data_i["iteminformation_name"] = item.iteminformation.name
        # else:
        #     data_i["iteminformation_id"] = None
        #     data_i["iteminformation_name"] = None
        if item.assetcategory:
            data_i["assetcategory_id"] = item.assetcategory.id
            data_i["assetcategory_name"] = item.assetcategory.name
        else:
            data_i["assetcategory_id"] = None
            data_i["assetcategory_name"] = None
        if item.assetvendor:
            data_i["assetvendor_id"] = item.assetvendor.id
            data_i["assetvendor_name"] = item.assetvendor.name
        else:
            data_i["assetvendor_id"] = None
            data_i["assetvendor_name"] = None
        if item.assetbrand:
            data_i["assetbrand_id"] = item.assetbrand.id
            data_i["assetbrand_name"] = item.assetbrand.name
        else:
            data_i["assetbrand_id"] = None
            data_i["assetbrand_name"] = None
        # if item.address:  # warehouse.Address 已移除
        #     data_i["address_id"] = item.address.id
        #     data_i["address_name"] = item.address.name
        # else:
        #     data_i["address_id"] = None
        #     data_i["address_name"] = None
        # if item.storagelocation:  # warehouse.StorageLocation 已移除
        #     data_i["storagelocation_id"] = item.storagelocation.id
        #     data_i["storagelocation_code"] = f"{item.storagelocation.warehouse.name}({item.storagelocation.code})"
        # else:
        #     data_i["storagelocation_id"] = None
        #     data_i["storagelocation_code"] = None

        data_list.append(data_i)

    file_qeury = AssetFile.objects.filter(
        company=request.user.company,
        asset_id__in=ids
    ).all()
    file_dict = {}
    for file in file_qeury:
        if file.asset_id not in file_dict:
            file_dict[file.asset_id] = []
        file_dict[file.asset_id].append({
            "name": file.name,
            "url": file.url
        })

    img_query = AssetImage.objects.filter(
        company=request.user.company,
        asset_id__in=ids
    ).all()
    img_dict = {}
    for img in img_query:
        if img.asset_id not in img_dict:
            img_dict[img.asset_id] = []
        img_dict[img.asset_id].append({
            "name": img.name,
            "url": img.url
        })

    mainten_query = AssetMaintenanceInfo.objects.filter(
        asset_id__in=ids
    ).all()
    mainten_dict = {
        mainten.asset_id: mainten for mainten in mainten_query
    }

    finance_query = AssetFinancialInfo.objects.filter(
        asset_id__in=ids
    ).all()
    finance_dict = {
        finance.asset_id: finance for finance in finance_query
    }
    
    use_organ_dict = {}
    use_comp_query = AssetUtilizationCompany.objects.filter(
        asset_id__in=ids,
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
        asset_id__in=ids,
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
        asset_id__in=ids,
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
        asset_id__in=ids,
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
        asset_id__in=ids
    ).all()
    manager_dict = {}
    for manager in manager_query:
        if manager.asset_id not in manager_dict:
            manager_dict[manager.asset_id] = []
        manager_dict[manager.asset_id].append({
            "id": manager.manager.id,
            "name": manager.manager.nickname
        })

    for data in data_list:
        data["files"] = file_dict.get(data["id"], [])
        data["images"] = img_dict.get(data["id"], [])
        data["utilization_organ"] = use_organ_dict.get(data["id"], [])
        # data["utilization_people"] = use_people_dict.get(data["id"], [])
        utilization_people = use_people_dict.get(data["id"], [])
        data["utilization_people"] = utilization_people
        data["utilization_people_ids"] = [people["id"] for people in utilization_people]
        # data["managers"] = manager_dict.get(data["id"], [])
        managers = manager_dict.get(data["id"], [])
        data["managers"] = managers
        data["manager_ids"] = [manager["id"] for manager in managers]
        this_manten = mainten_dict.get(data["id"], None)
        if this_manten:
            if this_manten.maintenance_status:
                data["maintenance_status_id"] = this_manten.maintenance_status.id
                data["maintenance_status_label"] = this_manten.maintenance_status.label
            else:
                data["maintenance_status_id"] = None
                data["maintenance_status_label"] = None
            
            if this_manten.maintenance_method:
                data["maintenance_method_id"] = this_manten.maintenance_method.id
                data["maintenance_method_label"] = this_manten.maintenance_method.label
            else:
                data["maintenance_method_id"] = None
                data["maintenance_method_label"] = None

            if this_manten.suggest_method:
                data["suggest_method_id"] = this_manten.suggest_method.id
                data["suggest_method_label"] = this_manten.suggest_method.label
            else:
                data["suggest_method_id"] = None
                data["suggest_method_label"] = None            
            
            if this_manten.maintenance_provider:
                data["maintenance_provider_id"] = this_manten.maintenance_provider.id
                data["maintenance_provider_name"] = this_manten.maintenance_provider.name
            else:
                data["maintenance_provider_id"] = None
                data["maintenance_provider_name"] = None

            data["maintenance_manager"] = this_manten.maintenance_manager
            data["maintenance_start_time"] = datetime.strftime(this_manten.maintenance_start_time, "%Y-%m-%d %H:%M:%S") \
                if this_manten.maintenance_start_time else None
            data["maintenance_end_time"] = datetime.strftime(this_manten.maintenance_end_time, "%Y-%m-%d %H:%M:%S") \
                if this_manten.maintenance_end_time else None
            data["maintenance_contact_person"] = this_manten.maintenance_contact_person
            data["maintenance_contact_phone"] = this_manten.maintenance_contact_phone
            data["maintenance_description"] = this_manten.maintenance_description
        else:
            data["maintenance_status_id"] = None
            data["maintenance_status_label"] = None
            data["maintenance_method_id"] = None
            data["maintenance_method_label"] = None
            data["suggest_method_id"] = None
            data["suggest_method_label"] = None
            data["maintenance_manager_id"] = None
            data["maintenance_manager_name"] = None
            data["maintenance_provider_id"] = None
            data["maintenance_manager_name"] = None
            data["maintenance_start_time"] = None
            data["maintenance_end_time"] = None
            data["maintenance_contact_person"] = None
            data["maintenance_contact_phone"] = None
            data["maintenance_description"] = None

        this_finance = finance_dict.get(data["id"], None)
        if this_finance:
            if this_finance.financial_category:
                data["financial_category_id"] = this_finance.financial_category.id
                data["financial_category_label"] = this_finance.financial_category.label
            else:
                data["financial_category_id"] = None
                data["financial_category_label"] = None

            if this_finance.financial_option:
                data["financial_option_id"] = this_finance.financial_option.id
                data["financial_option_label"] = this_finance.financial_option.label
            else:
                data["financial_option_id"] = None
                data["financial_option_label"] = None

            if this_finance.expense_item:
                data["expense_item_id"] = this_finance.expense_item.id
                data["expense_item_label"] = this_finance.expense_item.label
            else:
                data["expense_item_id"] = None
                data["expense_item_label"] = None
            data["depreciation_code"] = this_finance.depreciation_code
            data["present_value"] = this_finance.present_value
            data["post_date"] = datetime.strftime(this_finance.post_date, "%Y-%m-%d") \
                if this_finance.post_date else None
            data["tax_exclusive_cost"] = this_finance.tax_exclusive_cost
            data["financial_description"] = this_finance.financial_description
        else:
            data["financial_category_id"] = None
            data["financial_category_label"] = None
            data["financial_option_id"] = None
            data["financial_option_label"] = None
            data["expense_item_id"] = None
            data["expense_item_label"] = None
            data["depreciation_code"] = None
            data["present_value"] = None
            data["post_date"] = None
            data["tax_exclusive_cost"] = None
            data["financial_description"] = None
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })