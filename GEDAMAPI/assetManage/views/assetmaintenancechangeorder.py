from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from baseinfo.models import ValueDict, ValueDictItem, MaintenanceProvider
from assetManage.models import *
from organization.models import Company
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin
from myutils.minio_helper import obj_helper


# 资产维保数据变更单增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetmaintenancechangeorder_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = AssetMaintenanceChangeOrder.objects.filter(
        company=request.user.company,
        is_delete=False
    )

    # 非管理员又没有确认权限者只能看到自己发起的
    if check_user_is_admin(request.user):
        pass
    elif request.user.has_perm("upkeepChange.confirm"):
        pass
    else:
        data_query = data_query.filter(
            flow_initiator=request.user
        )

    start_time = request.json.get("startTime") or None
    end_time = request.json.get("endTime") or None
    if start_time:
        try:
            start_time = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            start_time = datetime.strftime(start_time, "%Y-%m-%d")
        data_query = data_query.filter(
            change_date__gte=start_time
        )
    if end_time:
        try:
            end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_time = datetime.strftime(end_time, "%Y-%m-%d")
            end_time += timedelta(days=1)
        data_query = data_query.filter(
            change_date__lte=end_time
        )

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
            | Q(asset_name__icontains=name)
        )
    
    process_status = request.json.get("process_status") or ""
    if process_status.lower() == "done":
        data_query = data_query.filter(
            is_done=True
        )
    elif process_status.lower() == "draft":
        data_query = data_query.filter(
            is_done=False
        )
    else:
        pass

    data_query = data_query.order_by("-change_date")
    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_list = [
        {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "initiator_id": item.initiator.id,
            "initiator": item.initiator.nickname,
            "changeDate": datetime.strftime(item.change_date, "%Y-%m-%d"),
            "description": item.description,
            "maintenance_status_id": item.maintenance_status.id \
                if item.maintenance_status else None,
            "maintenance_status_label": item.maintenance_status.label \
                if item.maintenance_status else None,
            "maintenance_start_time": datetime.strftime(item.maintenance_start_time, "%Y-%m-%d %H:%M:%S") \
                if item.maintenance_start_time else None,
            "maintenance_end_time": datetime.strftime(item.maintenance_end_time, "%Y-%m-%d %H:%M:%S") \
                if item.maintenance_end_time else None,
            "maintenance_method_id": item.maintenance_method.id \
                if item.maintenance_method else None,
            "maintenance_method_label": item.maintenance_method.label \
                if item.maintenance_method else None,
            "maintenance_manager": item.maintenance_manager,
            "suggest_method_id": item.suggest_method.id \
                if item.suggest_method else None,
            "suggest_method_label": item.suggest_method.label \
                if item.suggest_method else None,
            "maintenance_provider_id": item.maintenance_provider.id \
                if item.maintenance_provider else None,
            "maintenance_provider_name": item.maintenance_provider.name \
                if item.maintenance_provider else None,
            "maintenance_contact_person": item.maintenance_contact_person,
            "maintenance_contact_phone": item.maintenance_contact_phone,
            "maintenance_description": item.maintenance_description,
            "process_status": "done" if item.is_done else "draft",
            "change_time": datetime.strftime(item.change_time, "%Y-%m-%d %H:%M:%S") \
                if item.change_time else None,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
        }
        for item in Paginator(data_query, limit).get_page(page)
    ]

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

maintenance_foreignkey_dict = {
    "maintenance_status_id": ValueDictItem,
    "maintenance_method_id": ValueDictItem,
    "suggest_method_id": ValueDictItem,
    "maintenance_provider_id": MaintenanceProvider,
}

@require_http_methods(['POST'])
@csrf_exempt
def assetmaintenancechangeorder_add(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    now = datetime.now()
    default_args = {
        "initiator": request.user,
        "created_by": request.user.id,
    }

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的数据")
        else:
            default_args["company"] = request.user.company
    else:
        if "company_id" in request.json:
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=406, msg="公司不存在")
            else:
                default_args["company"] = company
                del request.json["company_id"]
        else:
            default_args["company"] = request.user.company

    # 外键数据
    for key, model in maintenance_foreignkey_dict.items():
        if key in request.json:
            try:
                obj = model.objects.get(id=request.json.get(key))
            except model.DoesNotExist:
                return AjaxMsg(code=406, msg=f"{key}数据不存在")
            else:
                col = key[:-3]
                default_args[col] = obj
                del request.json[key]
        else:
            continue

    if "changeDate" in request.json:
        default_args["change_date"] = datetime.strptime(request.json.get("changeDate"), "%Y-%m-%d").date()
        del request.json["changeDate"]
    else:
        default_args["change_date"] = now.date()

    try:
        data_sheet = request.json.pop("data_sheet") or []
    except KeyError:
        data_sheet = []

    args = default_args | request.json

    try:
        with transaction.atomic():
            obj = AssetMaintenanceChangeOrder.objects.create(**args)

            if len(data_sheet) > 0:
                data_path = f"assetData/{datetime.strftime(now, '%Y-%m')}/{obj.id}"
                try:
                    obj_helper.put_object(data_path, data_sheet)
                    AssetMaintenanceChangeDataSheet.objects.create(
                        company=obj.company,
                        change_order=obj,
                        sheet_path=data_path
                    )
                except Exception as e:
                    raise Exception(f"保存data_sheet数据失败: {e}")

        return AjaxMsg(data={"id": obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"创建失败: {e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def assetmaintenancechangeorder_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = AssetMaintenanceChangeOrder.objects.get(id=request.json.get("id"))
    except AssetMaintenanceChangeOrder.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")
    
    if this_obj.is_done:
        return AjaxMsg(code=406, msg="资产数据已完成更新，不能再编辑")
    
    if this_obj.initiator != request.user:
        if check_user_is_admin(request.user):
            pass
        else:
            return AjaxMsg(code=406, msg="只能修改自己创建的数据")
        
    now = datetime.now()
    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的数据")
        
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的数据")
    else:
        try:
            company_id = request.json.get("company_id") or request.user.company.id
            company = Company.objects.get(
                id=company_id,
                is_delete=False
            )
        except Company.DoesNotExist:
            return AjaxMsg(code=406, msg="公司不存在")
        this_obj.company = company

    # 外键数据
    for key, model in maintenance_foreignkey_dict.items():
        if key in request.json:
            try:
                obj = model.objects.get(id=request.json.get(key))
            except model.DoesNotExist:
                return AjaxMsg(code=400, msg=f"{key}数据不存在")
            else:
                col = key[:-3]
                setattr(this_obj, col, obj)
                del request.json[key]
        else:
            continue
    
    try:
        data_sheet = request.json.pop("data_sheet") or []
    except KeyError:
        data_sheet = []

    for key, value in request.json.items():
        setattr(this_obj, key, value)

    this_obj.save()
    if len(data_sheet) > 0:
        try:
            try:
                datasheet_obj = AssetMaintenanceChangeDataSheet.objects.get(change_order=this_obj)
                obj_helper.put_object(datasheet_obj.sheet_path, data_sheet)
            except AssetMaintenanceChangeDataSheet.DoesNotExist:
                data_path = f"assetData/{datetime.strftime(now, '%Y-%m')}/{obj.id}"
                obj_helper.put_object(data_path, data_sheet)
                AssetMaintenanceChangeDataSheet.objects.create(
                    company=obj.company,
                    change_order=obj,
                    sheet_path=data_path
                )
        except Exception as e:
            return AjaxMsg(code=500, msg=f"保存data_sheet数据失败: {e}")
    
    return AjaxMsg(data={"id": this_obj.id})

@require_http_methods(["POST"])
@csrf_exempt
def assetmaintenancechangeorder_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]

    if request.user.is_superuser:
        objs = AssetMaintenanceChangeOrder.objects.filter(
            id__in=id
        )
    else:
        objs = AssetMaintenanceChangeOrder.objects.filter(
            id__in=id,
            company=request.user.company
        )

    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的数据")
    
    objs = objs.filter(is_done=False)
    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="资产数据已完成更新，不能再删除")
    
    if check_user_is_admin(request.user):
        pass
    else:
        objs = objs.filter(initiator=request.user)
        if objs.count() != len(id):
            return AjaxMsg(code=406, msg="只能删除自己创建的数据")
        
    try:
        with transaction.atomic():
            objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

# 确认变更单，并执行数据变更操作
@require_http_methods(["POST"])
@csrf_exempt
def assetmaintenancechangeorder_confirm(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    try:
        this_obj = AssetMaintenanceChangeOrder.objects.get(id=request.json.get("id"))
    except AssetMaintenanceChangeOrder.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")
    
    if this_obj.is_done:
        return AjaxMsg()
    
    if this_obj.company != request.user.company and this_obj.asset_company != request.user.company:
        return AjaxMsg(code=406, msg="当前用户无权限确认")
    
    now = datetime.now()
    args = {
        "maintenance_status": this_obj.maintenance_status,
        "maintenance_start_time": this_obj.maintenance_start_time,
        "maintenance_end_time": this_obj.maintenance_end_time,
        "maintenance_method": this_obj.maintenance_method,
        "maintenance_manager": this_obj.maintenance_manager,
        "suggest_method": this_obj.suggest_method,
        "maintenance_provider": this_obj.maintenance_provider,
        "maintenance_contact_person": this_obj.maintenance_contact_person,
        "maintenance_contact_phone": this_obj.maintenance_contact_phone,
        "maintenance_description": this_obj.maintenance_description,
    }
    args_cn = {
        "maintenance_status": "维保状态",
        "maintenance_start_time": "维保开始时间",
        "maintenance_end_time": "维保结束时间",
        "maintenance_method": "维保方式",
        "maintenance_manager": "维保负责人",
        "suggest_method": "建议维保方式",
        "maintenance_provider": "维保供应商",
        "maintenance_contact_person": "维保联系人",
        "maintenance_contact_phone": "维保联系电话",
        "maintenance_description": "维保备注",
    }

    try:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.get(
            value_dict=operation_dict_obj,
            value="maintenance_change"
        )
    except ValueDict.DoesNotExist:
        operation_dict_obj = ValueDict.objects.create(
            company=request.user.company,
            name="资产日志操作类型",
            code="asset_log_opreation_type",
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="维保数据变更",
            value="maintenance_change"
        )
    except ValueDictItem.DoesNotExist:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="维保数据变更",
            value="maintenance_change"
		)

    try:
        with transaction.atomic():
            this_obj.is_done = True
            this_obj.change_time = now
            this_obj.save()

            try:
                sheet_obj = AssetMaintenanceChangeDataSheet.objects.get(change_order=this_obj)
                data_sheet = obj_helper.get_object(sheet_obj.sheet_path)
            except AssetMaintenanceChangeDataSheet.DoesNotExist:
                data_sheet = []

            for data_i in data_sheet:
                try:
                    asset_obj = Asset.objects.get(id=data_i["id"], is_machine=False)
                    maint_obj = AssetMaintenanceInfo.objects.get(asset=asset_obj)
                except Asset.DoesNotExist:
                    raise Exception(f"资产数据不存在：{data_i['id']}")
                except AssetMaintenanceInfo.DoesNotExist:
                    asset_obj = Asset.objects.get(id=data_i["id"], is_machine=False)
                    maint_obj = AssetMaintenanceInfo(
                        company=asset_obj.company,
                        asset=asset_obj,
                    )
                
                log_str = ""
                for k,v in args.items():
                    if not v:
                        continue
                    old_v = getattr(maint_obj, k)
                    setattr(maint_obj, k, v)
                    log_str += f"{args_cn.get(k)}由{old_v}变更为{v}，"
                
                maint_obj.save()
                AssetLog.objects.create(
                    asset=asset_obj,
                    operation_type=operation_type,
                    operator=request.user,
                    operate_time=now,
                    operate_content=log_str
                )
                AssetMaintenanceChangeDetail.objects.create(
                    change_order=this_obj,
                    asset=asset_obj,
                )

        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"变更失败：{e}")