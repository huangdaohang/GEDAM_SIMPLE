from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from baseinfo.models import ValueDict, ValueDictItem, AssetVendor, AssetBrand, AssetCategory, AssetStatus
# from warehouse.models import Address, StorageLocation  # warehouse 模块已移除
from assetManage.models import *
from organization.models import Company, Department, Workteam
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin
from myutils.minio_helper import obj_helper


# 资产基础数据变更单增删改查
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def assetbasechangeorder_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = AssetBaseChangeOrder.objects.filter(
        company=request.user.company,
        is_delete=False
    )

    # 非管理员又没有确认权限者只能看到自己发起的
    if check_user_is_admin(request.user):
        pass
    elif request.user.has_perm("basicChange.confirm"):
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
    
    data_list = []
    comp_ids = []
    dept_ids = []
    wt_ids = []
    for item in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "initiator_id": item.initiator.id,
            "initiator": item.initiator.nickname,
            "changeDate": datetime.strftime(item.change_date, "%Y-%m-%d"),
            "description": item.description,
            "asset_company_id": item.asset_company.id if item.asset_company else None,
            "asset_company_name": item.asset_company.name if item.asset_company else None,
            "utilization_organ_id": item.utilization_organ_id,
            "utilization_organ_type": item.utilization_organ_type,
            "utilization_people_id": item.utilization_people.id if item.utilization_people else None,
            "utilization_people_name": item.utilization_people.nickname if item.utilization_people else None,
            "asset_manager_id": item.asset_manager.id if item.asset_manager else None,
            "asset_manager_name": item.asset_manager.nickname if item.asset_manager else None,
            "asset_name": item.asset_name,
            "sequence_number": item.sequence_number,
            "assetstatus_id": item.assetstatus.id if item.assetstatus else None,
            "assetstatus_name": item.assetstatus.name if item.assetstatus else None,
            "assetcategory_id": item.assetcategory.id if item.assetcategory else None,
            "assetcategory_name": item.assetcategory.name if item.assetcategory else None,
            "assetvendor_id": item.assetvendor.id if item.assetvendor else None,
            "assetvendor_name": item.assetvendor.name if item.assetvendor else None,
            "assetbrand_id": item.assetbrand.id if item.assetbrand else None,
            "assetbrand_name": item.assetbrand.name if item.assetbrand else None,
            "asset_from_id": item.asset_from.id if item.asset_from else None,
            "asset_from_label": item.asset_from.label if item.asset_from else None,
            "model": item.model,
            "unit": item.unit,
            "asset_value_level": item.asset_value_level,
            "asset_utilization": item.asset_utilization,
            # "address_id": item.address.id if item.address else None,  # warehouse.Address 已移除
            # "address_name": item.address.name if item.address else None,
            "detail_address": item.detail_address,
            # "storagelocation_id": item.storagelocation.id if item.storagelocation else None,  # warehouse.StorageLocation 已移除
            # "storagelocation_name": item.storagelocation.name if item.storagelocation else None,
            "asset_description": item.asset_description,
            # "is_done": item.is_done,
            "process_status": "done" if item.is_done else "draft",
            "change_time": datetime.strftime(item.change_time, "%Y-%m-%d %H:%M:%S") if item.change_time else None,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
        }
        data_list.append(data_i)
        if item.utilization_organ_type == "company":
            comp_ids.append(item.utilization_organ_id)
        elif item.utilization_organ_type == "department":
            dept_ids.append(item.utilization_organ_id)
        elif item.utilization_organ_type == "workteam":
            wt_ids.append(item.utilization_organ_id)

    comp_query = Company.objects.filter(id__in=comp_ids).all()
    comp_dict = {item.id: item.name for item in comp_query}
    dept_query = Department.objects.filter(id__in=dept_ids).all()
    dept_dict = {item.id: item.name for item in dept_query}
    wt_query = Workteam.objects.filter(id__in=wt_ids).all()
    wt_dict = {item.id: item.name for item in wt_query}

    for item in data_list:
        if item["utilization_organ_id"] is None:
            item["utilization_organ_name"] = None
            continue
        if item["utilization_organ_type"] == "company":
            item["utilization_organ_name"] = comp_dict.get(item["utilization_organ_id"], "未知")
        elif item["utilization_organ_type"] == "department":
            item["utilization_organ_name"] = dept_dict.get(item["utilization_organ_id"], "未知")
        elif item["utilization_organ_type"] == "workteam":
            item["utilization_organ_name"] = wt_dict.get(item["utilization_organ_id"], "未知")
        else:
            item["utilization_organ_name"] = "未知"
    
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

asset_foreignkey_dict = {
    "assetstatus_id": AssetStatus,
    "assetcategory_id": AssetCategory,
    "assetvendor_id": AssetVendor,
    "assetbrand_id": AssetBrand,
    "asset_from_id": ValueDictItem,
    # "address_id": Address,  # warehouse.Address 已移除
    # "storagelocation_id": StorageLocation,  # warehouse.StorageLocation 已移除
}

@require_http_methods(['POST'])
@csrf_exempt
def assetbasechangeorder_add(request):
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

    if "asset_company_id" in request.json:
        try:
            asset_company = Company.objects.get(id=request.json.get("asset_company_id"))
        except Company.DoesNotExist:
            return AjaxMsg(code=406, msg="公司不存在")
        else:
            default_args["asset_company"] = asset_company
            del request.json["asset_company_id"]

    if "utilization_organ_id" in request.json:
        company_query = Company.objects.filter(id=request.json.get("utilization_organ_id"))
        department_query = Department.objects.filter(id=request.json.get("utilization_organ_id"))
        workteam_query = Workteam.objects.filter(id=request.json.get("utilization_organ_id"))
        if company_query.exists():
            default_args["utilization_organ_type"] = "company"
            default_args["utilization_organ_id"] = company_query.first().id
        elif department_query.exists():
            default_args["utilization_organ_type"] = "department"
            default_args["utilization_organ_id"] = department_query.first().id
        elif workteam_query.exists():
            default_args["utilization_organ_type"] = "workteam"
            default_args["utilization_organ_id"] = workteam_query.first().id
        else:
            return AjaxMsg(code=406, msg="组织不存在")
        del request.json["utilization_organ_id"]

    if "utilization_people_id" in request.json or "asset_manager_id" in request.json:
        User = get_user_model()
        user_query = User.objects.filter(
            id__in=[request.json.get("utilization_people_id"), request.json.get("asset_manager_id")]
        ).distinct()
        user_dict = {}
        for user in user_query:
            if user.id == request.json.get("utilization_people_id") and user.company != default_args.get("asset_company", default_args.get("company")):
                return AjaxMsg(code=406, msg="使用人与资产所属公司不符")
            if user.id not in user_dict:
                user_dict[user.id] = user
            
        if request.json.get("utilization_people_id"):
            default_args["utilization_people"] = user_dict.get(request.json.get("utilization_people_id"))
            del request.json["utilization_people_id"]
        if request.json.get("asset_manager_id"):
            default_args["asset_manager"] = user_dict.get(request.json.get("asset_manager_id"))
            del request.json["asset_manager_id"]
    
    # 外键数据
    for key, model in asset_foreignkey_dict.items():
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
            obj = AssetBaseChangeOrder.objects.create(**args)

            if len(data_sheet) > 0:
                data_path = f"assetData/{datetime.strftime(now, '%Y-%m')}/{obj.id}"
                try:
                    obj_helper.put_object(data_path, data_sheet)
                    AssetBaseChangeDataSheet.objects.create(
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
def assetbasechangeorder_edit(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = AssetBaseChangeOrder.objects.get(id=request.json.get("id"))
    except AssetBaseChangeOrder.DoesNotExist:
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
        
    if "asset_company_id" in request.json:
        try:
            asset_company = Company.objects.get(id=request.json.get("asset_company_id"))
        except Company.DoesNotExist:
            return AjaxMsg(code=400, msg="公司不存在")
        else:
            this_obj.asset_company = asset_company
            del request.json["asset_company_id"]

    if "utilization_organ_id" in request.json:
        company_query = Company.objects.filter(id=request.json.get("utilization_organ_id"))
        department_query = Department.objects.filter(id=request.json.get("utilization_organ_id"))
        workteam_query = Workteam.objects.filter(id=request.json.get("utilization_organ_id"))
        if company_query.exists():
            this_obj.utilization_organ_type = "company"
            this_obj.utilization_organ_id = company_query.first().id
        elif department_query.exists():
            this_obj.utilization_organ_typ = "department"
            this_obj.utilization_organ_id = department_query.first().id
        elif workteam_query.exists():
            this_obj.utilization_organ_type = "workteam"
            this_obj.utilization_organ_id = workteam_query.first().id
        else:
            return AjaxMsg(code=406, msg="组织不存在")
        del request.json["utilization_organ_id"]

    if "utilization_people_id" in request.json or "asset_manager_id" in request.json:
        User = get_user_model()
        user_query = User.objects.filter(
            id__in=[request.json.get("utilization_people_id"), request.json.get("asset_manager_id")]
        ).distinct()
        user_dict = {}
        for user in user_query:
            if user.id == request.json.get("utilization_people_id") and (user.company != this_obj.asset_company or user.company != this_obj.company):
                return AjaxMsg(code=406, msg="使用人与资产所属公司不符")
            if user.id not in user_dict:
                user_dict[user.id] = user
            
        if request.json.get("utilization_people_id"):
            this_obj.utilization_people = user_dict.get(request.json.get("utilization_people_id"))
            del request.json["utilization_people_id"]
        if request.json.get("asset_manager_id"):
            this_obj.asset_manager = user_dict.get(request.json.get("asset_manager_id"))
            del request.json["asset_manager_id"]

    # 外键数据
    for key, model in asset_foreignkey_dict.items():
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
                datasheet_obj = AssetBaseChangeDataSheet.objects.get(change_order=this_obj)
                obj_helper.put_object(datasheet_obj.sheet_path, data_sheet)
            except AssetBaseChangeDataSheet.DoesNotExist:
                data_path = f"assetData/{datetime.strftime(now, '%Y-%m')}/{obj.id}"
                obj_helper.put_object(data_path, data_sheet)
                AssetBaseChangeDataSheet.objects.create(
                    company=obj.company,
                    change_order=obj,
                    sheet_path=data_path
                )
        except Exception as e:
            return AjaxMsg(code=500, msg=f"保存data_sheet数据失败: {e}")

    return AjaxMsg(data={"id": this_obj.id})

@require_http_methods(["POST"])
@csrf_exempt
def assetbasechangeorder_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]

    if request.user.is_superuser:
        objs = AssetBaseChangeOrder.objects.filter(
            id__in=id
        )
    else:
        objs = AssetBaseChangeOrder.objects.filter(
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
def assetbasechangeorder_confirm(request):
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = AssetBaseChangeOrder.objects.get(id=request.json.get("id"))
    except AssetBaseChangeOrder.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")
    
    if this_obj.is_done:
        return AjaxMsg()
    
    if this_obj.company != request.user.company and this_obj.asset_company != request.user.company:
        return AjaxMsg(code=406, msg="当前用户无权限确认")
    
    now = datetime.now()
    args = {
        "company": this_obj.asset_company,
        "name": this_obj.asset_name,
        "sequence_number": this_obj.sequence_number,
        "assetstatus": this_obj.assetstatus,
        "assetcategory": this_obj.assetcategory,
        "assetvendor": this_obj.assetvendor,
        "assetbrand": this_obj.assetbrand,
        "asset_from": this_obj.asset_from,
        "model": this_obj.model,
        "unit": this_obj.unit,
        "asset_value_level": this_obj.asset_value_level,
        "utilization": this_obj.asset_utilization,
        # "address": this_obj.address,  # warehouse.Address 已移除
        "detail_address": this_obj.detail_address,
        # "storagelocation": this_obj.storagelocation,  # warehouse.StorageLocation 已移除
        "description": this_obj.asset_description,
    }
    args_cn = {
        "company": "公司",
        "name": "资产名称",
        "sequence_number": "资产序列",
        "assetstatus": "资产状态",
        "assetcategory": "资产类别",
        "assetvendor": "供应商",
        "assetbrand": "品牌",
        "asset_from": "来源",
        "model": "型号",
        "unit": "单位",
        "asset_value_level": "价值等级",
        "utilization": "使用情况",
        # "address": "所在地区",  # warehouse.Address 已移除
        "detail_address": "详细地址",
        # "storagelocation": "存放位置",  # warehouse.StorageLocation 已移除
        "description": "资产描述",
    }
    people_args = {
    }
    if this_obj.utilization_organ_id != None:
        organ_args = {
            "id": this_obj.utilization_organ_id,
            "type": this_obj.utilization_organ_type,
        }
        if this_obj.utilization_organ_type == "company":
            organ_obj = Company.objects.get(id=this_obj.utilization_organ_id)
        elif this_obj.utilization_organ_type == "department":
            organ_obj = Department.objects.get(id=this_obj.utilization_organ_id)
        elif this_obj.utilization_organ_type == "workteam":
            organ_obj = Workteam.objects.get(id=this_obj.utilization_organ_id)
        else:
            organ_obj = None
        if organ_obj:
            organ_args["obj"] = organ_obj
            organ_args["name"] = organ_obj.name
        else:
            organ_args["obj"] = None
            organ_args["name"] = "未知"
        people_args["utilization_organ"] = organ_args
    if this_obj.utilization_people != None:
        people_args["utilization_people"] = this_obj.utilization_people
    
    if this_obj.asset_manager != None:
        people_args["manager"] = this_obj.asset_manager

    try:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.get(
            value_dict=operation_dict_obj,
            value="baseinfo_change"
        )
    except ValueDict.DoesNotExist:
        operation_dict_obj = ValueDict.objects.create(
            company=request.user.company,
            name="资产日志操作类型",
            code="asset_log_opreation_type",
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="基础数据变更",
            value="baseinfo_change"
        )
    except ValueDictItem.DoesNotExist:
        operation_dict_obj = ValueDict.objects.get(
            company=request.user.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="基础数据变更",
            value="baseinfo_change"
		)

    try:
        with transaction.atomic():
            this_obj.is_done = True
            this_obj.change_time = now
            this_obj.save()

            try:
                sheet_obj = AssetBaseChangeDataSheet.objects.get(change_order=this_obj)
                data_sheet = obj_helper.get_object(sheet_obj.sheet_path)
            except AssetBaseChangeDataSheet.DoesNotExist:
                data_sheet = []

            for data_i in data_sheet:
                try:
                    asset_obj = Asset.objects.get(id=data_i["id"], is_machine=False)
                except Asset.DoesNotExist:
                    raise Exception(f"资产数据不存在：{data_i['id']}")
                
                log_str = ""
                for k,v in args.items():
                    if not v:
                        continue
                    old_v = getattr(asset_obj, k)
                    setattr(asset_obj, k, v)
                    log_str += f"{args_cn.get(k)}由{old_v}变更为{v}，"
                    
                if "utilization_organ" in people_args:
                    old_organ_name = []
                    if asset_obj.utilizer_is_company:
                        for organ in asset_obj.assetutilizationcompany_set.all():
                            old_organ_name.append(organ.company.name)
                    if asset_obj.utilizer_is_dep:
                        for organ in asset_obj.assetutilizationdepartment_set.all():
                            old_organ_name.append(organ.department.name)
                    if asset_obj.utilizer_is_workteam:
                        for organ in asset_obj.assetutilizationworkteam_set.all():
                            old_organ_name.append(organ.workteam.name)
                    old_organ_name = ",".join(old_organ_name)

                    asset_obj.utilizer_is_company = False
                    asset_obj.assetutilizationcompany_set.update(
                        end_time=now,
                        is_ing=False,
                    )
                    asset_obj.utilizer_is_dep = False
                    asset_obj.assetutilizationdepartment_set.update(
                        end_time=now,
                        is_ing=False,
                    )
                    asset_obj.utilizer_is_workteam = False
                    asset_obj.assetutilizationworkteam_set.update(
                        end_time=now,
                        is_ing=False,
                    )

                    if people_args["utilization_organ"]["obj"] is None:
                        continue
                    else:
                        if people_args["utilization_organ"]["type"] == "company":
                            asset_obj.utilizer_is_company = True
                            AssetUtilizationCompany.objects.create(
                                asset=asset_obj,
                                company=people_args["utilization_organ"]["obj"],
                                is_ing=True,
                                start_time=now
                            )
                        elif people_args["utilization_organ"]["type"] == "department":
                            asset_obj.utilizer_is_dep = True
                            AssetUtilizationDepartment.objects.create(
                                asset=asset_obj,
                                department=people_args["utilization_organ"]["obj"],
                                is_ing=True,
                                start_time=now
                            )
                        elif people_args["utilization_organ"]["type"] == "workteam":
                            asset_obj.utilizer_is_workteam = True
                            AssetUtilizationWorkteam.objects.create(
                                asset=asset_obj,
                                workteam=people_args["utilization_organ"]["obj"],
                                is_ing=True,
                                start_time=now
                            )
                    log_str += f"使用组织由{old_organ_name}变更为{people_args['utilization_organ']['name']}，"

                if "utilization_people" in people_args:
                    old_people_name = []
                    if asset_obj.utilizer_is_people:
                        for people in asset_obj.assetutilizationpeople_set.all():
                            old_people_name.append(people.people.name)
                        old_people_name = ",".join(old_people_name)
                    else:
                        old_people_name = "无"

                    asset_obj.utilizer_is_people = False
                    asset_obj.assetutilizationpeople_set.update(
                        end_time=now,
                        is_ing=False,
                    )

                    asset_obj.utilizer_is_people = True
                    AssetUtilizationPeople.objects.create(
                        asset=asset_obj,
                        user=people_args["utilization_people"],
                        is_ing=True,
                        start_time=now
                    )
                    log_str += f"使用人员由{old_people_name}变更为{people_args['utilization_people'].nickname}，"

                if "manager" in people_args:
                    old_manager_name = []
                    for manager in asset_obj.assetmanager_set.all():
                        old_manager_name.append(manager.manager.nickname)
                    if not old_manager_name:
                        old_manager_name = "无"
                    else:
                        old_manager_name = ",".join(old_manager_name)
                    
                    AssetManager.objects.filter(asset=asset_obj).delete()
                    AssetManager.objects.create(
                        asset=asset_obj,
                        manager=people_args["manager"],
                    )
                    log_str += f"资产管理人由{old_manager_name}变更为{people_args['manager'].nickname}"
                
                asset_obj.save()
                AssetLog.objects.create(
                    asset=asset_obj,
                    operation_type=operation_type,
                    operator=request.user,
                    operate_time=now,
                    operate_content=log_str
                )
                AssetBaseChangeDetail.objects.create(
                    change_order=this_obj,
                    asset=asset_obj,
                )
                
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"变更失败：{e}")