import pandas as pd
from django.db.models import Q, Count
from django.views.decorators.cache import cache_page
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from assetManage.serializers import asset_result
from assetManage.models import *
from machineManage.models import Machine
from maintenance.models import *
from baseinfo.models import ValueDict, ValueDictItem
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin
from myutils.about_data_tools import get_panel_add_trend_by_month
# from myutils.about_asset_tools import *  # 源文件已随完整项目移除


def _get_or_create_operation_type(company, value, label):
    """获取或创建资产日志操作类型字典项（登记/编辑/删除等）"""
    try:
        operation_dict_obj = ValueDict.objects.get(
            company=company,
            code="asset_log_opreation_type"
        )
    except ValueDict.DoesNotExist:
        operation_dict_obj = ValueDict.objects.create(
            company=company,
            name="资产日志操作类型",
            code="asset_log_opreation_type",
        )
    operation_type, _ = ValueDictItem.objects.get_or_create(
        value_dict=operation_dict_obj,
        value=value,
        defaults={"label": label}
    )
    return operation_type


def _apply_machine_fields(obj, data):
    """将请求中的设备字段写入 Machine 对象（登记/编辑共用）"""
    obj.name = data.get("name")
    obj.code = data.get("code")
    obj.sequence_number = data.get("sequence_number")
    obj.rfid = data.get("rfid")
    obj.description = data.get("description")
    obj.model = data.get("model")
    obj.unit = data.get("unit")
    obj.utilization = data.get("utilization")
    obj.detail_address = data.get("detail_address")
    if data.get("assetstatus_id"):
        obj.assetstatus_id = data.get("assetstatus_id")
    if data.get("assetcategory_id"):
        obj.assetcategory_id = data.get("assetcategory_id")
    if data.get("assetvendor_id"):
        obj.assetvendor_id = data.get("assetvendor_id")
    if data.get("assetbrand_id"):
        obj.assetbrand_id = data.get("assetbrand_id")
    if data.get("asset_from_id"):
        obj.asset_from_id = data.get("asset_from_id")
    if data.get("level_id"):
        obj.level_id = data.get("level_id")
    if data.get("parent_id"):
        obj.parent_id = data.get("parent_id")
    if data.get("asset_value_level"):
        obj.asset_value_level = data.get("asset_value_level")
    # 草稿状态：process_status = "draft" | "done"
    if data.get("process_status") is not None:
        obj.is_draft = data.get("process_status") == "draft"


# 设备数据增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def machine_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = Machine.objects.filter(
        # company=request.user.company,
        is_delete=False,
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
    start_time = request.json.get("startTime") or None
    end_time = request.json.get("endTime") or None
    if start_time:
        try:
            start_time = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            start_time = datetime.strptime(start_time, "%Y-%m-%d")
        data_query = data_query.filter(create_time__gte=start_time)
    if end_time:
        try:
            end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_time = datetime.strptime(end_time, "%Y-%m-%d")
            end_time += timedelta(days=1)
        data_query = data_query.filter(create_time__lte=end_time)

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

    # 筛选字段
    # iteminformation_id = request.json.get("iteminformation_id")  # warehouse.ItemInformation 已移除
    # if iteminformation_id:
    #     data_query = data_query.filter(iteminformation__id=iteminformation_id)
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
            Q(code__icontains=code)
            | Q(model__icontains=code)
        )
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(name__icontains=name)
    model = request.json.get("model")
    if model:
        data_query = data_query.filter(model__icontains=model)

    # 按组织查台账
    utilization_organ_id = request.json.get("utilization_organ_id")
    if utilization_organ_id:
        data_query = data_query.filter(
            Q(
                id__in=AssetUtilizationCompany.objects.filter(
                    company__id=utilization_organ_id,
                    is_ing=True
                ).values_list("asset__id", flat=True)
            )
            | Q(
                id__in=AssetUtilizationDepartment.objects.filter(
                    department__id=utilization_organ_id,
                    is_ing=True
                ).values_list("asset__id", flat=True)
            )
            | Q(
                id__in=AssetUtilizationWorkteam.objects.filter(
                    workteam__id=utilization_organ_id,
                    is_ing=True
                ).values_list("asset__id", flat=True)
            )
        )

    # 按位置查台账
    address_id = request.json.get("address_id")
    if address_id:
        data_query = data_query.filter(
            address__id=address_id
        )

    # 按分类查台账
    assetcategory_id = request.json.get("assetcategory_id")
    if assetcategory_id:
        data_query = data_query.filter(assetcategory__id=assetcategory_id)

    return asset_result(data_query, request, page, limit)

@require_http_methods(['POST'])
@csrf_exempt
def machine_register(request):
    """设备登记"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    name = request.json.get("name")
    code = request.json.get("code")
    if not name or not code:
        return AjaxMsg(code=400, msg="名称和编码不能为空")

    # (company, code) 有数据库唯一约束（含软删除记录）：
    # 同编码未删除 → 报错；同编码已删除 → 复活该记录并应用新数据
    existing = Machine.objects.filter(
        company=request.user.company,
        code=code,
    ).first()
    if existing and not existing.is_delete:
        return AjaxMsg(code=406, msg=f"编码 {code} 已存在")

    try:
        with transaction.atomic():
            if existing:
                this_obj = existing
                this_obj.is_delete = False
                _apply_machine_fields(this_obj, request.json)
            else:
                this_obj = Machine(
                    company=request.user.company,
                    is_machine=True,
                )
                _apply_machine_fields(this_obj, request.json)
            this_obj.save()

            operation_type = _get_or_create_operation_type(
                request.user.company, "register", "登记"
            )
            AssetLog.objects.create(
                asset=this_obj,
                operation_type=operation_type,
                operator=request.user,
                operate_time=datetime.now()
            )
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=406, msg=f"设备登记失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def machine_edit(request):
    """设备编辑"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    machine_id = request.json.get("id")
    if not machine_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    try:
        if request.user.is_superuser:
            this_obj = Machine.objects.get(
                id=machine_id,
                is_delete=False,
            )
        else:
            this_obj = Machine.objects.get(
                id=machine_id,
                company=request.user.company,
                is_delete=False,
            )
    except Machine.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")

    name = request.json.get("name")
    code = request.json.get("code")
    if not name or not code:
        return AjaxMsg(code=400, msg="名称和编码不能为空")
    dup = Machine.objects.filter(
        company=this_obj.company,
        code=code,
    ).exclude(id=this_obj.id).first()
    if dup:
        if dup.is_delete:
            return AjaxMsg(code=406, msg=f"编码 {code} 已被已删除设备占用，请更换编码")
        return AjaxMsg(code=406, msg=f"编码 {code} 已存在")

    try:
        with transaction.atomic():
            _apply_machine_fields(this_obj, request.json)
            this_obj.save()

            operation_type = _get_or_create_operation_type(
                request.user.company, "edit", "编辑"
            )
            AssetLog.objects.create(
                asset=this_obj,
                operation_type=operation_type,
                operator=request.user,
                operate_time=datetime.now()
            )
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=406, msg=f"设备编辑失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def machine_confirm(request):
    id = request.json.get("id")
    if not id:
        return AjaxMsg(code=400, msg="参数错误")
    if type(id) != list:
        id = [id]

    if request.user.is_superuser:
        objs = Machine.objects.filter(
            id__in=id,
            is_delete=False,
        )
    else:
        objs = Machine.objects.filter(
            id__in=id,
            company=request.user.company,
            is_delete=False,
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
def machine_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    if request.user.is_superuser:
        objs = Machine.objects.filter(
            id__in=id,
        )
    else:
        objs = Machine.objects.filter(
            id__in=id,
            company=request.user.company,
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
def machine_detail(request):
    """
    资产详情接口
    接收资产id或code参数，返回资产详细信息
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    machine_id = request.json.get("id")

    if not machine_id:
        return AjaxMsg(code=406, msg="参数错误：请提供id或code")

    # 查询设备
    try:
       machine = Machine.objects.get(
           id=machine_id,
           company=request.user.company,
           is_delete=False,
       )
    except Machine.DoesNotExist:
        try:
            machine = Machine.objects.get(
                code=machine_id,
                company=request.user.company,
                is_delete=False,
            )
        except Machine.DoesNotExist:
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
        "id": machine.id,
        "name": machine.name,
        "code": machine.code,
        "sequence_number": machine.sequence_number,
        "assetstatus_id": machine.assetstatus.id if machine.assetstatus else None,
        "assetstatus_name": machine.assetstatus.name if machine.assetstatus else None,
        "rfid": machine.rfid,
        "description": machine.description,
        "asset_from_id": machine.asset_from.id if machine.asset_from else None,
        "asset_from_label": machine.asset_from.label if machine.asset_from else None,
        "model": machine.model,
        "unit": machine.unit,
        "process_status": "draft" if machine.is_draft else "done",
        "asset_value_level": machine.asset_value_level,
        "detail_address": machine.detail_address,
        "created_at": datetime.strftime(machine.created_at, "%Y-%m-%d %H:%M:%S"),
        "company_id": machine.company.id,
        "company_name": machine.company.name,
    }

    # 外键字段
    # if machine.iteminformation:  # warehouse.ItemInformation 已移除
    #     data["iteminformation_id"] = machine.iteminformation.id
    #     data["iteminformation_name"] = machine.iteminformation.name
    # else:
    #     data["iteminformation_id"] = None
    #     data["iteminformation_name"] = None

    if machine.assetcategory:
        data["assetcategory_id"] = machine.assetcategory.id
        data["assetcategory_name"] = machine.assetcategory.name
    else:
        data["assetcategory_id"] = None
        data["assetcategory_name"] = None

    if machine.assetvendor:
        data["assetvendor_id"] = machine.assetvendor.id
        data["assetvendor_name"] = machine.assetvendor.name
    else:
        data["assetvendor_id"] = None
        data["assetvendor_name"] = None

    if machine.assetbrand:
        data["assetbrand_id"] = machine.assetbrand.id
        data["assetbrand_name"] = machine.assetbrand.name
    else:
        data["assetbrand_id"] = None
        data["assetbrand_name"] = None

    # if machine.address:  # warehouse.Address 已移除
    #     data["address_id"] = machine.address.id
    #     data["address_name"] = machine.address.name
    # else:
    #     data["address_id"] = None
    #     data["address_name"] = None

    # if machine.storagelocation:  # warehouse.StorageLocation 已移除
    #     data["storagelocation_id"] = machine.storagelocation.id
    #     data["storagelocation_code"] = f"{machine.storagelocation.warehouse.name}({machine.storagelocation.code})"
    # else:
    #     data["storagelocation_id"] = None
    #     data["storagelocation_code"] = None

    # 文件
    files = AssetFile.objects.filter(
        company=request.user.company,
        asset=machine
    ).all()
    data["files"] = [{
        "name": file.name,
        "url": file.url
    } for file in files]

    # 图片
    images = AssetImage.objects.filter(
        company=request.user.company,
        asset=machine
    ).all()
    data["images"] = [{
        "name": img.name,
        "url": img.url
    } for img in images]

    # 使用组织
    utilization_organ = []
    use_comp_query = AssetUtilizationCompany.objects.filter(
        asset=machine,
        is_ing=True
    ).all()
    for use_comp in use_comp_query:
        utilization_organ.append({
            "id": use_comp.company.id,
            "name": use_comp.company.name,
            "type": "company"
        })

    use_dept_query = AssetUtilizationDepartment.objects.filter(
        asset=machine,
        is_ing=True
    ).all()
    for use_dept in use_dept_query:
        utilization_organ.append({
            "id": use_dept.department.id,
            "name": use_dept.department.name,
            "type": "department"
        })

    use_wt_query = AssetUtilizationWorkteam.objects.filter(
        asset=machine,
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
        asset=machine,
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
        asset=machine
    ).all()
    managers = [{
        "id": manager.manager.id,
        "name": manager.manager.nickname
    } for manager in manager_query]
    data["managers"] = managers
    data["manager_ids"] = [manager["id"] for manager in managers]

    # 维保信息
    try:
        mainten = AssetMaintenanceInfo.objects.get(asset=machine)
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
        data["maintenance_start_time"] = datetime.strftime(mainten.maintenance_start_time, "%Y-%m-%d %H:%M:%S") \
            if mainten.maintenance_start_time else None
        data["maintenance_end_time"] = datetime.strftime(mainten.maintenance_end_time, "%Y-%m-%d %H:%M:%S") \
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
        finance = AssetFinancialInfo.objects.get(asset=machine)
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
def machine_selects(request):
    """设备下拉框"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    data_query = Machine.objects.filter(
        # company=request.user.company,
        is_delete=False,
        is_draft=False,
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

    # 非管理员只能看到自己相关的设备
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
def machine_get_logs(request):
    """设备日志"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    try:
        this_obj = Machine.objects.get(
            id=request.json.get("id"),
            is_delete=False,
        )
    except Machine.DoesNotExist:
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
@cache_page(3600)
def machine_panel_status(request):
    """
    设备面板统计数据：设备状态
    使用django内置缓存中间件，缓存时间为1小时
    """
    # 查询所有符合条件的设备, 并按状态分组统计数量
    data_query = Machine.objects.filter(
        is_delete=False,
        is_draft=False,
        company=request.user.company
    ).values(
        "assetstatus"
    ).annotate(
        count=Count("id")
    ).order_by(
        "count"
    ).values(
        "assetstatus__name",
        "count"
    )

    result = [
        {
            "name": item["assetstatus__name"],
            "value": item["count"]
        }
        for item in data_query
    ]
    return AjaxMsg(data=result)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
@cache_page(3600)
def machine_panel_repair(request):
    """
    设备面板统计数据：报修数据
    使用django内置缓存中间件，缓存时间为1小时
    """
    now = datetime.now()
    last_year = now - timedelta(days=365)
    data_query = RepairApplicationOrder.objects.filter(
        company=request.user.company,
        is_delete=False,
        asset_is_machine=True,
        # approval__status="pass",  # flow.ApprovalRecord 已移除
        application_date__gte=last_year
    ).values(
        "id",
        "status",
        "application_date"
    )
    df_data = pd.DataFrame(data_query, columns=[
        "id",
        "status",
        "application_date"
    ])

    result = {
        "status_count": {
            "total_count": 0,
            "no_distribution": 0,
            "wait_repair": 0,
            "repairing": 0,
            "wait_accept": 0,
            "accept_not_pass": 0,
            "done": 0
        },
        "add_trend": []
    }
    if df_data.empty:
        return AjaxMsg(data=result)
    
    df_data.drop_duplicates(subset="id", inplace=True)

    # 不同工单状态数量统计
    total_count = df_data.shape[0]
    result["status_count"]["total_count"] = total_count
    df_status = df_data.groupby("status")["id"].count().reset_index()
    df_status.rename(columns={"id": "count"}, inplace=True)
    all_status = df_status["status"].unique().tolist()
    for status in all_status:
        this_status_count = df_status[df_status["status"] == status]["count"].values[0]
        result["status_count"][status] = int(this_status_count)

    # 工单每月新增趋势
    add_trend = get_panel_add_trend_by_month(df_data, "application_date")
    result["add_trend"] = add_trend.to_dict(orient="records")
    return AjaxMsg(data=result)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
@cache_page(3600)
def machine_panel_maintenance(request):
    """
    设备面板统计数据：保养数据
    使用django内置缓存中间件，缓存时间为1小时
    """
    now = datetime.now()
    last_year = now - timedelta(days=365)
    data_query = MaintenanceTaskMachine.objects.filter(
        company=request.user.company,
        is_delete=False,
        start_time__gte=last_year
    ).exclude(
        status="cancel"
    ).values(
        "id",
        "status",
        "start_time",
        "end_time",
    )
    df_data = pd.DataFrame(data_query, columns=[
        "id",
        "status",
        "start_time",
        "end_time",
    ])

    result = {
        "status_count": {
            "done_rate": 0,
            "wait": 0,
            "today_expire": 0,
            "expire": 0
        },
        "add_trend": []
    }
    df_data.drop_duplicates(subset="id", inplace=True)
    if df_data.empty:
        return AjaxMsg(data=result)
    
    today = datetime(year=now.year, month=now.month, day=now.day)
    tomorrow = today + timedelta(days=1)
    df_data["end_time"] = df_data["end_time"].astype("datetime64[ns]")

    # 不同工单状态数量统计
    total_count = df_data.shape[0]
    done_count = df_data[df_data["status"] == "done"].shape[0]
    done_rate = done_count / total_count if total_count > 0 else 0
    result["status_count"]["done_rate"] = round(done_rate, 2)
    wait_count = df_data[df_data["status"] == "wait"].shape[0]
    result["status_count"]["wait"] = wait_count
    # 今日过期数量
    today_expire = df_data[
        (df_data["status"] != "done")
        & (df_data["end_time"] >= today)
        & (df_data["end_time"] < tomorrow)
    ].shape[0]
    result["status_count"]["today_expire"] = today_expire
    # 今天前已经过期
    expire = df_data[
        (df_data["status"] != "done")
        & (df_data["end_time"] < today)
    ].shape[0]
    result["status_count"]["expire"] = expire

    # 保养每月新增趋势
    add_trend = get_panel_add_trend_by_month(df_data, "start_time")
    result["add_trend"] = add_trend.to_dict(orient="records")

    return AjaxMsg(data=result)
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
@cache_page(3600)
def machine_panel_inspection(request):
    """
    设备面板统计数据：巡检数据
    使用django内置缓存中间件，缓存时间为1小时
    """
    now = datetime.now()
    last_year = now - timedelta(days=365)
    data_query = InspectionTask.objects.filter(
        company=request.user.company,
        is_delete=False,
        start_time__gte=last_year
    ).exclude(
        status="cancel"
    ).values(
        "id",
        "status",
        "start_time",
        "end_time",
    )
    df_data = pd.DataFrame(data_query, columns=[
        "id",
        "status",
        "start_time",
        "end_time",
    ])

    result = {
        "status_count": {
            "done_rate": 0,
            "wait": 0,
            "today_expire": 0,
            "expire": 0
        },
        "add_trend": []
    }
    df_data.drop_duplicates(subset="id", inplace=True)
    if df_data.empty:
        return AjaxMsg(data=result)
    
    today = datetime(year=now.year, month=now.month, day=now.day)
    tomorrow = today + timedelta(days=1)
    df_data["end_time"] = df_data["end_time"].astype("datetime64[ns]")

    # 不同工单状态数量统计
    total_count = df_data.shape[0]
    done_count = df_data[df_data["status"] == "done"].shape[0]
    done_rate = done_count / total_count if total_count > 0 else 0
    result["status_count"]["done_rate"] = round(done_rate, 2)
    wait_count = df_data[df_data["status"] == "wait"].shape[0]
    result["status_count"]["wait"] = wait_count
    # 今日过期数量
    today_expire = df_data[
        (df_data["status"] != "done")
        & (df_data["end_time"] >= today)
        & (df_data["end_time"] < tomorrow)
    ].shape[0]
    result["status_count"]["today_expire"] = today_expire
    # 今天前已经过期
    expire = df_data[
        (df_data["status"] != "done")
        & (df_data["end_time"] < today)
    ].shape[0]
    result["status_count"]["expire"] = expire

    # 巡检每月新增趋势
    add_trend = get_panel_add_trend_by_month(df_data, "start_time")
    result["add_trend"] = add_trend.to_dict(orient="records")

    return AjaxMsg(data=result)