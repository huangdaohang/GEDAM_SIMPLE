import pandas as pd
from django.db.models import Q
from django.views.decorators.cache import cache_page
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from assetManage.models import *
from django.contrib.auth import get_user_model
from baseinfo.models import ValueDict, ValueDictItem
# from warehouse.models import Address  # warehouse 模块已移除
from maintenance.models import RepairApplicationOrder
from organization.models import User2Department, User2Workteam
from assetManage.serializers import asset_result
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin
from myutils.about_data_tools import get_panel_add_trend_by_month
# from myutils.about_asset_tools import add_asset_record, update_asset_record  # 源文件已随完整项目移除


# 资产数据增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def asset_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = Asset.objects.filter(
        # company=request.user.company,
        is_delete=False,
        is_machine=False
    )
    # 管理员或有资产调拨权限者 可查看当前公司及上下级公司的数据，否则只能查看当前公司数据
    if check_user_is_admin(request.user) or request.user.has_perm("assetTransfer.list"):
        if request.user.company.parent is not None:
            data_query = data_query.filter(
                Q(company=request.user.company)
                | Q(company__parent=request.user.company)
                | Q(company=request.user.company.parent)
            )
        else:
            data_query = data_query.filter(
                Q(company=request.user.company)
                | Q(company__parent=request.user.company)
            )
    else:
        data_query = data_query.filter(
            company=request.user.company
        )
    
    is_self = request.json.get("is_self")
    if type(is_self) == bool:
        if is_self:
            data_query = data_query.filter(
                # 资产使用人就是自己本人的
                id__in=AssetUtilizationPeople.objects.filter(
                    user=request.user,
                    is_ing=True
                ).values_list("asset__id", flat=True)
            )

    # 使用组织筛选
    utilization_organ_id = request.json.get("utilization_organ_id")
    if utilization_organ_id:
        data_query = data_query.filter(
            Q(id__in=AssetUtilizationCompany.objects.filter(
                company__id=utilization_organ_id,
                is_ing=True
            ).values_list("asset__id", flat=True))
            | Q(id__in=AssetUtilizationDepartment.objects.filter(
                department__id=utilization_organ_id,
                is_ing=True
            ).values_list("asset__id", flat=True))
            | Q(id__in=AssetUtilizationWorkteam.objects.filter(
                workteam__id=utilization_organ_id,
                is_ing=True
            ).values_list("asset__id", flat=True))
        )

    # 存放位置筛选（warehouse.Address 已移除）
    # address_id = request.json.get("address_id")
    # if address_id:
    #     data_query = data_query.filter(
    #         address__id=address_id
    #     )

    return asset_result(data_query, request, page, limit)

@require_http_methods(['POST'])
@csrf_exempt
def asset_register(request):
    """资产登记"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    try:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.get(
            value_dict=operation_dict_obj,
            value="register"
        )
    except ValueDict.DoesNotExist:
        operation_dict_obj = ValueDict.objects.create(
            company=request.user.company,
            name="资产日志操作类型",
            code="asset_log_opreation_type",
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="登记",
            value="register"
        )
    except ValueDictItem.DoesNotExist:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="登记",
            value="register"
        )
    
    try:
        # this_obj, log_str = add_asset_record(request.json, request.user)  # myutils.about_asset_tools 已移除
        # AssetLog.objects.create(
        #     asset=this_obj,
        #     operation_type=operation_type,
        #     operate_content=log_str,
        #     operator=request.user,
        #     operate_time=datetime.now()
        # )
        # return AjaxMsg(data={"id": this_obj.id})
        return AjaxMsg(code=406, msg="资产登记功能暂不可用：myutils.about_asset_tools 模块已移除")
    except Exception as e:
        return AjaxMsg(code=406, msg=str(e))

@require_http_methods(['POST'])
@csrf_exempt
def asset_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    try:
        this_obj = Asset.objects.get(
            id=request.json.get("id"),
            is_machine=False,
            # is_delete=False
        )
    except Asset.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")
    
    try:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.get(
            value_dict=operation_dict_obj,
            value="edit"
        )
    except ValueDict.DoesNotExist:
        operation_dict_obj = ValueDict.objects.create(
            company=request.user.company,
            name="资产日志操作类型",
            code="asset_log_opreation_type",
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="编辑",
            value="edit"
        )
    except ValueDictItem.DoesNotExist:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="编辑",
            value="edit"
        )
    
    try:
        # log_str = update_asset_record(this_obj, request.json, request.user)  # myutils.about_asset_tools 已移除
        # AssetLog.objects.create(
        #     asset=this_obj,
        #     operation_type=operation_type,
        #     operate_content=log_str,
        #     operator=request.user,
        #     operate_time=datetime.now()
        #     )
        return AjaxMsg(code=406, msg="资产编辑功能暂不可用：myutils.about_asset_tools 模块已移除")
    except Exception as e:
        return AjaxMsg(code=406, msg=str(e))

    return AjaxMsg(data={"id": this_obj.id})

@require_http_methods(['POST'])
@csrf_exempt
def asset_confirm(request):
    id = request.json.get("id")
    if not id:
        return AjaxMsg(code=400, msg="参数错误")
    if type(id) != list:
        id = [id]

    if request.user.is_superuser:
        objs = Asset.objects.filter(
            id__in=id,
            is_delete=False,
            is_machine=False
        )
    else:
        objs = Asset.objects.filter(
            id__in=id,
            company=request.user.company,
            is_delete=False,
            is_machine=False
        )
    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能确认所属公司的数据")
    
    try:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.get(
            value_dict=operation_dict_obj,
            value="confirm_input"
        )
    except ValueDict.DoesNotExist:
        operation_dict_obj = ValueDict.objects.create(
            company=request.user.company,
            name="资产日志操作类型",
            code="asset_log_opreation_type",
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="确认入库",
            value="confirm_input"
        )
    except ValueDictItem.DoesNotExist:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="确认入库",
            value="confirm_input"
	    )
    
    try:
        with transaction.atomic():
            for obj in objs:
                obj.is_draft = False
                obj.save()
                AssetLog.objects.create(
                    asset=obj,
                    operation_type=operation_type,
                    operator=request.user,
                    operate_time=datetime.now(),
                )
    except Exception as e:
        return AjaxMsg(code=500, msg=f"操作失败: {e}")
    return AjaxMsg()

@require_http_methods(['POST'])
@csrf_exempt
def asset_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    if request.user.is_superuser:
        objs = Asset.objects.filter(
            id__in=id,
            is_machine=False
        )
    else:
        objs = Asset.objects.filter(
            id__in=id,
            company=request.user.company,
            is_machine=False
        )

    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的数据")
    
    objs = objs.filter(
        utilizer_is_dep=False,
        utilizer_is_workteam=False,
        utilizer_is_people=False
    )
    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="某些资产已经在使用，无法删除")
    
    try:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.get(
            value_dict=operation_dict_obj,
            value="delete"
        )
    except ValueDict.DoesNotExist:
        operation_dict_obj = ValueDict.objects.create(
            company=request.user.company,
            name="资产日志操作类型",
            code="asset_log_opreation_type",
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="删除",
            value="delete"
        )
    except ValueDictItem.DoesNotExist:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="删除",
            value="delete"
	    )
    
    try:
        with transaction.atomic():
            objs.update(is_delete=True)
            for i in id:
                AssetLog.objects.create(
                    asset_id=i,
                    operation_type=operation_type,
                    operator=request.user,
                    operate_time=datetime.now(),
                )
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def asset_detail(request):
    """
    资产详情接口
    接收资产id或code参数，返回资产详细信息
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    asset_id = request.json.get("id")

    if not asset_id:
        return AjaxMsg(code=406, msg="参数错误：请提供id或code")

    # 查询资产
    try:
       asset = Asset.objects.get(
           id=asset_id,
           company=request.user.company,
           is_delete=False,
       )
    except Asset.DoesNotExist:
        try:
            asset = Asset.objects.get(
                code=asset_id,
                company=request.user.company,
                is_delete=False,
            )
        except Asset.DoesNotExist:
            return AjaxMsg(data={})

    # # 权限检查
    # if check_user_is_admin(request.user) or request.user.has_perm("assetTransfer.list"):
    #     if request.user.company.parent is not None:
    #         if not (asset.company == request.user.company or
    #             asset.company.parent == request.user.company or
    #             asset.company == request.user.company.parent):
    #             return AjaxMsg(code=403, msg="无权查看此资产")
    #     else:
    #         if not (asset.company == request.user.company or
    #             asset.company.parent == request.user.company):
    #             return AjaxMsg(code=403, msg="无权查看此资产")
    # else:
    #     if asset.company != request.user.company:
    #         return AjaxMsg(code=403, msg="无权查看此资产")

    # 构建基础数据
    data = {
        "id": asset.id,
        "name": asset.name,
        "code": asset.code,
        "sequence_number": asset.sequence_number,
        "assetstatus_id": asset.assetstatus.id if asset.assetstatus else None,
        "assetstatus_name": asset.assetstatus.name if asset.assetstatus else None,
        "rfid": asset.rfid,
        "description": asset.description,
        "asset_from_id": asset.asset_from.id if asset.asset_from else None,
        "asset_from_label": asset.asset_from.label if asset.asset_from else None,
        "model": asset.model,
        "unit": asset.unit,
        "process_status": "draft" if asset.is_draft else "done",
        "asset_value_level": asset.asset_value_level,
        "detail_address": asset.detail_address,
        "created_at": datetime.strftime(asset.created_at, "%Y-%m-%d %H:%M:%S"),
        "company_id": asset.company.id,
        "company_name": asset.company.name,
    }

    # 外键字段
    # if asset.iteminformation:  # warehouse.ItemInformation 已移除
    #     data["iteminformation_id"] = asset.iteminformation.id
    #     data["iteminformation_name"] = asset.iteminformation.name
    # else:
    #     data["iteminformation_id"] = None
    #     data["iteminformation_name"] = None

    if asset.assetcategory:
        data["assetcategory_id"] = asset.assetcategory.id
        data["assetcategory_name"] = asset.assetcategory.name
    else:
        data["assetcategory_id"] = None
        data["assetcategory_name"] = None

    if asset.assetvendor:
        data["assetvendor_id"] = asset.assetvendor.id
        data["assetvendor_name"] = asset.assetvendor.name
    else:
        data["assetvendor_id"] = None
        data["assetvendor_name"] = None

    if asset.assetbrand:
        data["assetbrand_id"] = asset.assetbrand.id
        data["assetbrand_name"] = asset.assetbrand.name
    else:
        data["assetbrand_id"] = None
        data["assetbrand_name"] = None

    # if asset.address:  # warehouse.Address 已移除
    #     data["address_id"] = asset.address.id
    #     data["address_name"] = asset.address.name
    # else:
    #     data["address_id"] = None
    #     data["address_name"] = None

    # if asset.storagelocation:  # warehouse.StorageLocation 已移除
    #     data["storagelocation_id"] = asset.storagelocation.id
    #     data["storagelocation_code"] = f"{asset.storagelocation.warehouse.name}({asset.storagelocation.code})"
    # else:
    #     data["storagelocation_id"] = None
    #     data["storagelocation_code"] = None

    # 文件
    files = AssetFile.objects.filter(
        company=request.user.company,
        asset=asset
    ).all()
    data["files"] = [{
        "name": file.name,
        "url": file.url
    } for file in files]

    # 图片
    images = AssetImage.objects.filter(
        company=request.user.company,
        asset=asset
    ).all()
    data["images"] = [{
        "name": img.name,
        "url": img.url
    } for img in images]

    # 使用组织
    utilization_organ = []
    use_comp_query = AssetUtilizationCompany.objects.filter(
        asset=asset,
        is_ing=True
    ).all()
    for use_comp in use_comp_query:
        utilization_organ.append({
            "id": use_comp.company.id,
            "name": use_comp.company.name,
            "type": "company"
        })

    use_dept_query = AssetUtilizationDepartment.objects.filter(
        asset=asset,
        is_ing=True
    ).all()
    for use_dept in use_dept_query:
        utilization_organ.append({
            "id": use_dept.department.id,
            "name": use_dept.department.name,
            "type": "department"
        })

    use_wt_query = AssetUtilizationWorkteam.objects.filter(
        asset=asset,
        is_ing=True
    ).all()
    for use_wt in use_wt_query:
        utilization_organ.append({
            "id": use_wt.workteam.id,
            "name": use_wt.workteam.name,
            "type": "workteam"
        })
    data["utilization_organ"] = utilization_organ

    # 使用人员
    use_people_query = AssetUtilizationPeople.objects.filter(
        asset=asset,
        is_ing=True
    ).all()
    utilization_people = [{
        "id": use_people.user.id,
        "name": use_people.user.nickname
    } for use_people in use_people_query]
    data["utilization_people"] = utilization_people
    data["utilization_people_ids"] = [people["id"] for people in utilization_people]

    # 管理员
    manager_query = AssetManager.objects.filter(
        asset=asset
    ).all()
    managers = [{
        "id": manager.manager.id,
        "name": manager.manager.nickname
    } for manager in manager_query]
    data["managers"] = managers
    data["manager_ids"] = [manager["id"] for manager in managers]

    # 维保信息
    try:
        mainten = AssetMaintenanceInfo.objects.get(asset=asset)
        if mainten.maintenance_status:
            data["maintenance_status_id"] = mainten.maintenance_status.id
            data["maintenance_status_label"] = mainten.maintenance_status.label
        else:
            data["maintenance_status_id"] = None
            data["maintenance_status_label"] = None

        if mainten.maintenance_method:
            data["maintenance_method_id"] = mainten.maintenance_method.id
            data["maintenance_method_label"] = mainten.maintenance_method.label
        else:
            data["maintenance_method_id"] = None
            data["maintenance_method_label"] = None

        if mainten.suggest_method:
            data["suggest_method_id"] = mainten.suggest_method.id
            data["suggest_method_label"] = mainten.suggest_method.label
        else:
            data["suggest_method_id"] = None
            data["suggest_method_label"] = None

        if mainten.maintenance_provider:
            data["maintenance_provider_id"] = mainten.maintenance_provider.id
            data["maintenance_provider_name"] = mainten.maintenance_provider.name
        else:
            data["maintenance_provider_id"] = None
            data["maintenance_provider_name"] = None

        data["maintenance_manager"] = mainten.maintenance_manager
        data["maintenance_start_time"] = datetime.strftime(mainten.maintenance_start_time, "%Y-%m-%d %H:%M:%S")\
            if mainten.maintenance_start_time else None
        data["maintenance_end_time"] = datetime.strftime(mainten.maintenance_end_time, "%Y-%m-%d %H:%M:%S")\
            if mainten.maintenance_end_time else None
        data["maintenance_contact_person"] = mainten.maintenance_contact_person
        data["maintenance_contact_phone"] = mainten.maintenance_contact_phone
        data["maintenance_description"] = mainten.maintenance_description
    except AssetMaintenanceInfo.DoesNotExist:
        data["maintenance_status_id"] = None
        data["maintenance_status_label"] = None
        data["maintenance_method_id"] = None
        data["maintenance_method_label"] = None
        data["suggest_method_id"] = None
        data["suggest_method_label"] = None
        data["maintenance_provider_id"] = None
        data["maintenance_provider_name"] = None
        data["maintenance_manager"] = None
        data["maintenance_start_time"] = None
        data["maintenance_end_time"] = None
        data["maintenance_contact_person"] = None
        data["maintenance_contact_phone"] = None
        data["maintenance_description"] = None

    # 财务信息
    try:
        finance = AssetFinancialInfo.objects.get(asset=asset)
        if finance.financial_category:
            data["financial_category_id"] = finance.financial_category.id
            data["financial_category_label"] = finance.financial_category.label
        else:
            data["financial_category_id"] = None
            data["financial_category_label"] = None

        if finance.financial_option:
            data["financial_option_id"] = finance.financial_option.id
            data["financial_option_label"] = finance.financial_option.label
        else:
            data["financial_option_id"] = None
            data["financial_option_label"] = None

        if finance.expense_item:
            data["expense_item_id"] = finance.expense_item.id
            data["expense_item_label"] = finance.expense_item.label
        else:
            data["expense_item_id"] = None
            data["expense_item_label"] = None

        data["depreciation_code"] = finance.depreciation_code
        data["present_value"] = finance.present_value
        data["post_date"] = datetime.strftime(finance.post_date, "%Y-%m-%d")\
            if finance.post_date else None
        data["tax_exclusive_cost"] = finance.tax_exclusive_cost
        data["financial_description"] = finance.financial_description
    except AssetFinancialInfo.DoesNotExist:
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

    return AjaxMsg(data=data)
    
@require_http_methods(['POST'])
@csrf_exempt
def asset_selects(request):
    """资产下拉框"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    data_query = Asset.objects.filter(
        # company=request.user.company,
        is_delete=False,
        is_draft=False,
        is_machine=False
    )
    # 管理员或有资产调拨权限者 可查看当前公司及上下级公司的数据，否则只能查看当前公司数据
    if check_user_is_admin(request.user) or request.user.has_perm("assetTransfer.list"):
        if request.json.get("company_id"):
            data_query = data_query.filter(
                company_id=request.json.get("company_id")
            )
        elif request.user.company.parent is not None:
            data_query = data_query.filter(
                Q(company=request.user.company)
                | Q(company__parent=request.user.company)
                | Q(company=request.user.company.parent)
            )
        else:
            data_query = data_query.filter(
                Q(company=request.user.company)
                | Q(company__parent=request.user.company)
            )
    else:
        data_query = data_query.filter(
            company=request.user.company
        )

    id = request.json.get("id")
    if id:
        id = [id]
        data_query = data_query.filter(id__in=id)

    # 非管理员只能看到自己相关的资产
    # if not check_user_is_admin(request.user):
    #     data_query = data_query.filter(
    #         Q(
    #             id__in=AssetUtilizationDepartment.objects.filter(
    #                 department__in=User2Department.objects.filter(
    #                     user=request.user
    #                 ).values_list("department__id", flat=True),
    #                 is_ing=True
    #             ).values_list("asset__id", flat=True)
    #         )
    #         | Q(
    #             id__in=AssetUtilizationWorkteam.objects.filter(
    #                 workteam__in=User2Workteam.objects.filter(
    #                     user=request.user
    #                 ).values_list("workteam__id", flat=True),
    #                 is_ing=True
    #             ).values_list("asset__id", flat=True)
    #         )
    #         | Q(
    #             id__in=AssetUtilizationPeople.objects.filter(
    #                 user=request.user,
    #                 is_ing=True
    #             ).values_list("asset__id", flat=True)
    #         )
    #         | Q(
    #             id__in=AssetManager.objects.filter(
    #                 manager=request.user
    #             ).values_list("asset__id", flat=True)
    #         )
    #     )
    
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
            | Q(model__icontains=name)
        )

    data_query = data_query.distinct()
    data_list = [
        {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "model": item.model,
            "rfid": item.rfid,
        }
        for item in data_query
    ]
    return AjaxMsg(data=data_list)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def asset_get_logs(request):
    """资产日志"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    try:
        this_obj = Asset.objects.get(
            id=request.json.get("id"),
            is_delete=False,
            is_machine=False
        )
    except Asset.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")
    
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)
    
    data_query = AssetLog.objects.filter(
        asset=this_obj
    )

    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = data_query.order_by('-operate_time')
    data_list = [
        {
            "id": item.id,
            "operation_type_id": item.operation_type.id,
            "operation_type_label": item.operation_type.label,
            "operator": item.operator.username,
            "operate_time": item.operate_time.strftime("%Y-%m-%d %H:%M:%S"),
            "operate_content": item.operate_content,
            "description": item.description,
        }
        for item in Paginator(data_query, limit).get_page(page)
    ]
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def asset_mylist(request):
    """
    工作台：我的资产
    我的资产数据查询范围：
    1. 资产使用人就是自己本人的
    2. 资产使用部门就是自己所管理部门的
    3. 资产使用班组是自己所管理班组的
    数据返回结构同 list接口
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
    
    data_query = Asset.objects.filter(
        Q(company=request.user.company)
        & Q(is_delete=False)
        & Q(is_machine=False)
        & Q(
            # 资产使用人就是自己本人的
            Q(id__in=AssetUtilizationPeople.objects.filter(
                user=request.user,
                is_ing=True
            ).values_list("asset__id", flat=True))
            # 资产使用部门就是自己所管理部门的
            | Q(
                id__in=AssetUtilizationDepartment.objects.filter(
                    department__in=User2Department.objects.filter(
                        user=request.user
                    ).values_list("department__id", flat=True),
                    is_ing=True
                ).values_list("asset__id", flat=True)
            )
            # 资产使用班组是自己所管理班组的
            | Q(
                id__in=AssetUtilizationWorkteam.objects.filter(
                    workteam__in=User2Workteam.objects.filter(
                        user=request.user
                    ).values_list("workteam__id", flat=True),
                    is_ing=True
                ).values_list("asset__id", flat=True)
            )
            # 资产管理人就是自己本人的
            | Q(
                id__in=AssetManager.objects.filter(
                    manager=request.user
                ).values_list("asset__id", flat=True)
            )
        )
    )

    return asset_result(data_query, request, page, limit)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def asset_ledger_public(request):
    """
    资产台账：公共台账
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
    
    data_query = Asset.objects.filter(
        company=request.user.company,
        is_delete=False,
        is_machine=False,
        utilizer_is_company=False,
        utilizer_is_dep=False,
        utilizer_is_workteam=False,
        utilizer_is_people=False
    )

    return asset_result(data_query, request, page, limit)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def asset_ledger_employee(request):
    """
    资产台账：根据员工查询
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
    
    user_id = request.json.get("user_id")
    if user_id is None:
        return AjaxMsg(code=400, msg="请选择用户")
    try:
        User = get_user_model()
        this_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return AjaxMsg(code=406, msg="用户不存在")

    data_query = Asset.objects.filter(
        Q(company=request.user.company)
        & Q(is_delete=False)
        & Q(is_machine=False)
        & Q(
            # 资产使用人就是自己本人的
            Q(id__in=AssetUtilizationPeople.objects.filter(
                user=this_user,
                is_ing=True
            ).values_list("asset__id", flat=True))
            # 资产使用部门就是自己所管理部门的
            | Q(
                id__in=AssetUtilizationDepartment.objects.filter(
                    department__in=User2Department.objects.filter(
                        user=this_user
                    ).values_list("department__id", flat=True),
                    is_ing=True
                ).values_list("asset__id", flat=True)
            )
            # 资产使用班组是自己所管理班组的
            | Q(
                id__in=AssetUtilizationWorkteam.objects.filter(
                    workteam__in=User2Workteam.objects.filter(
                        user=this_user
                    ).values_list("workteam__id", flat=True),
                    is_ing=True
                ).values_list("asset__id", flat=True)
            )
            # 资产管理人就是自己本人的
            | Q(
                id__in=AssetManager.objects.filter(
                    manager=request.user
                ).values_list("asset__id", flat=True)
            )
        )
    )

    return asset_result(data_query, request, page, limit)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def asset_ledger_manage(request):
    """
    资产台账：当前员工所管理的资产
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
    
    data_query = Asset.objects.filter(
        Q(company=request.user.company)
        & Q(is_delete=False)
        & Q(is_machine=False)
        # 资产管理人就是自己本人的
        & Q(id__in=AssetManager.objects.filter(
            manager=request.user
            ).values_list("asset__id", flat=True)
        )
    )
    return asset_result(data_query, request, page, limit)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
@cache_page(3600)
def asset_panel_statistic(request):
    """
    固资面板统计数据
    使用django内置缓存中间件，缓存时间为1小时
    """
    # 查询所有符合条件的资产数据
    asset_data_qeury = Asset.objects.filter(
        is_delete=False,
        is_draft=False,
        is_machine=False
    )
    asset_data_qeury = asset_data_qeury.filter(
        Q(company=request.user.company)
        | Q(company__parent=request.user.company)
        | Q(company=request.user.company.parent)
    ).values(
        "id",
        "assetstatus__id",
        "assetstatus__name",
        "assetcategory__id",
        "assetcategory__name",
        "company__id",
        "company__name",
        "maintenance_info__maintenance_end_time",
        "financial_info__present_value",
        "created_at"
    ).all()

    df_asset = pd.DataFrame(asset_data_qeury, columns=[
        "id",
        "assetstatus__id",
        "assetstatus__name",
        "assetcategory__id",
        "assetcategory__name",
        "company__id",
        "company__name",
        "maintenance_info__maintenance_end_time",
        "financial_info__present_value",
        "created_at"
    ])
    df_asset.rename(columns={
        "assetstatus__id": "assetstatus_id",
        "assetstatus__name": "assetstatus_name",
        "assetcategory__id": "assetcategory_id",
        "assetcategory__name": "assetcategory_name",
        "company__id": "company_id",
        "company__name": "company_name",
        "maintenance_info__maintenance_end_time": "maintenance_end_time",
        "financial_info__present_value": "present_value",
    }, inplace=True)
    now = datetime.now()
    next_year = now + timedelta(days=365)
    df_asset.fillna({
        "assetstatus_id": "",
        "assetstatus_name": "未知",
        "assetcategory_id": "",
        "assetcategory_name": "未知",
        "company_id": "",
        "company_name": "未知",
        "maintenance_end_time": next_year,
        "present_value": 0
    }, inplace=True)
    df_asset.drop_duplicates(subset=["id"], inplace=True)

    result = {
        "asset_count": 0,
        "asset_total_value": 0,
        "maintenance_epire_count": 0,
        "wait_inventory_task_count": 0,
        "repair_applicant_count": 0,
        "asset_disposal_count": 0,
        "status_statistic": [],
        "company_statistic": [],
        "address_statistic": [],
        "add_trend": [],
    }

    # 待盘点任务数
    result["wait_inventory_task_count"] = AssetInventoryTask.objects.filter(
        company=request.user.company,
        task_status__value="not_start",
        is_delete=False
    ).count()

    # 报修数
    result["repair_applicant_count"] = RepairApplicationOrder.objects.filter(
        company=request.user.company,
        is_delete=False,
        asset_is_machine=False
    ).count()

    # 资产处置数
    result["asset_disposal_count"] = AssetDisposalOrder.objects.filter(
        company=request.user.company,
        is_delete=False,
        is_done=True
    ).count()

    if df_asset.empty:
        return AjaxMsg(data=result)

    # 资产总数
    result["asset_count"] = df_asset.shape[0]

    # 资产总值
    df_asset["present_value"] = df_asset["present_value"].astype(float)
    result["asset_total_value"] = df_asset["present_value"].sum()

    # 维保到期数（近30天到期数）
    df_asset["maintenance_epire_days"] = df_asset["maintenance_end_time"].map(
        lambda x: (x - now).days if x and x < next_year else 0
    )
    df_asset["maintenance_delay"] = df_asset["maintenance_epire_days"].map(
        lambda x: x <= 30
    )
    df_asset_delay = df_asset[df_asset["maintenance_delay"] == True]
    if not df_asset_delay.empty:
        result["maintenance_epire_count"] = df_asset_delay.shape[0]

    # 资产状态统计
    status_statistic = df_asset.groupby([
        "assetstatus_id", "assetstatus_name"
    ]).agg({
        "id": "count",
        "present_value": "sum"
    }).reset_index()
    status_statistic.drop(columns=["assetstatus_id"], inplace=True)
    status_statistic.rename(columns={
        "assetstatus_name": "name",
        "id": "value",
        "present_value": "Worth"
    }, inplace=True)
    status_statistic.sort_values(by="value", ascending=False, inplace=True)
    status_statistic["Worth"] = status_statistic["Worth"].map(lambda x: round(x, 2))
    result["status_statistic"] = status_statistic.to_dict(orient="records")

    # 资产所属公司统计
    company_statistic = df_asset.groupby([
        "company_id", "company_name"
    ])["id"].count().reset_index()
    company_statistic.drop(columns=["company_id"], inplace=True)
    company_statistic.rename(columns={
        "company_name": "name",
        "id": "value"
    }, inplace=True)
    company_statistic.sort_values(by="value", ascending=False, inplace=True)
    result["company_statistic"] = company_statistic.to_dict(orient="records")

    # 资产类别统计
    category_statistic = df_asset.groupby([
        "assetcategory_id", "assetcategory_name"
    ])["id"].count().reset_index()
    category_statistic.drop(columns=["assetcategory_id"], inplace=True)
    category_statistic.rename(columns={
        "id": "value",
        "assetcategory_name": "name"
    }, inplace=True)
    category_statistic.sort_values(by="value", ascending=False, inplace=True)
    result["category_statistic"] = category_statistic.to_dict(orient="records")

    # 分布位置统计（warehouse.Address 已移除）
    # address_ids = df_asset["address_id"].unique().tolist()
    # address_query = Address.objects.filter(id__in=address_ids).all()
    # address_dict = {
    #     address.id: address.full_name for address in address_query
    # }
    # df_asset["address_name"] = df_asset["address_id"].map(
    #     lambda x: address_dict.get(x, "未知")
    # )
    # address_statistic = df_asset.groupby([
    #     "address_id", "address_name"
    # ])["id"].count().reset_index()
    # address_statistic.drop(columns=["address_id"], inplace=True)
    # address_statistic.rename(columns={
    #     "address_name": "name",
    #     "id": "value"
    # }, inplace=True)
    # address_statistic.sort_values(by="value", ascending=False, inplace=True)
    # result["address_statistic"] = address_statistic.to_dict(orient="records")

    # 新增趋势
    add_trend = get_panel_add_trend_by_month(df_asset, "created_at")
    result["add_trend"] = add_trend.to_dict(orient="records")

    return AjaxMsg(data=result)
