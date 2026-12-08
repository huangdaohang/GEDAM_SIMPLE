from datetime import datetime
from django.db import transaction
from django.db.models import Q
from django.core.cache import cache
from django.contrib.auth import get_user_model
from assetManage.models import *
from machineManage.models import Machine, MachineSparePartConfig
from baseinfo.models import ValueDict, ValueDictItem, AssetVendor, AssetBrand, AssetCategory, AssetStatus, MaintenanceProvider
# from warehouse.models import *  # warehouse 模块已移除
from organization.models import Company, Department, Workteam
from .tool import generate_id


foreigntable_dict = {
    # "iteminformation_id": ItemInformation,  # warehouse 模块已移除
    # "iteminformation_name": ItemInformation,  # warehouse 模块已移除
    "assetvendor_id": AssetVendor,
    "assetvendor_name": AssetVendor,
    "assetbrand_id": AssetBrand,
    "assetbrand_name": AssetBrand,
    "assetcategory_id": AssetCategory,
    "assetcategory_name": AssetCategory,
    # "address_id": Address,  # warehouse 模块已移除
    # "address_name": Address,  # warehouse 模块已移除
    # "storagelocation_id": StorageLocation,  # warehouse 模块已移除
    # "storagelocation_name": StorageLocation,  # warehouse 模块已移除
    "assetstatus_id": AssetStatus,
    "assetstatus_name": AssetStatus,
    "asset_from_id": ValueDictItem,
    "asset_from_label": ValueDictItem,
    "asset_from": ValueDictItem,
    "maintenance_status_id": ValueDictItem,
    "maintenance_status_label": ValueDictItem,
    "maintenance_method_id": ValueDictItem,
    "maintenance_method_label": ValueDictItem,
    "suggest_method_id": ValueDictItem,
    "suggest_method_label": ValueDictItem,
    "maintenance_provider_id": MaintenanceProvider,
    "financial_category_id": ValueDictItem,
    "financial_category_label": ValueDictItem,
    "financial_option_id": ValueDictItem,
    "financial_option_label": ValueDictItem,
    "expense_item_id": ValueDictItem,
    "expense_item_label": ValueDictItem,
    "maintenance_manager_id": get_user_model(),
    "maintenance_manager_name": get_user_model(),
    "level": ValueDictItem,
    "parent_id": Asset
}

# 去除所属公司字段之后的通用基础数据
no_company_foreign_key = [
    "assetvendor_id", "assetbrand_id", "maintenance_provider_id", 
    "assetcategory_id", "assetstatus_id", "supplier_id",
    "assetvendor_name", "assetbrand_name", "maintenance_provider_name", 
    "assetcategory_name", "assetstatus_name", "supplier_name",
]

# 多层级数据外键
many_level_foreigntable = [
    "assetcategory_name",
    # "address_name"  # warehouse 模块已移除
]

# 资产信息字段
asset_cols = [
    "name", 
    "code", 
    "sequence_number",
    "assetstatus",
    "rfid",
    "description",
    # "iteminformation",  # warehouse 模块已移除
    "assetcategory",
    "assetvendor",
    "assetbrand",
    "asset_from",
    "model",
    "unit",
    "asset_value_level",
    # "address",  # warehouse 模块已移除
    "detail_address",
    # "storagelocation",  # warehouse 模块已移除
    "level",
    "parent"
]

# 维保信息字段
maintenance_cols = [
    "maintenance_status", 
    "maintenance_start_time", 
    "maintenance_end_time",
    "maintenance_method", 
    "maintenance_manager", 
    "suggest_method",
    "maintenance_provider", 
    "maintenance_contact_person", 
    "maintenance_contact_phone",
    "maintenance_description"
]

# 财务信息字段
financial_cols = [
    "financial_category", 
    "financial_option", 
    "expense_item", 
    "depreciation_code",
    "present_value", 
    "post_date", 
    "tax_exclusive_cost", 
    "financial_description"
]

# 资产相关时间字段
asset_time_cols = [
    "maintenance_start_time", 
    "maintenance_end_time", 
    "post_date", 
]

def generate_asset_code(cate_code, level="F", post_date=None):
    """
    生成资产编码
    资产编码格式：类别编码-购置时间-流水号-资产管理等级及附属设备数量
    例：A101-202604-0001-A0
    """
    if post_date is None:
        now = datetime.now()
        post_date = now
        post_date_str = now.strftime("%Y%m")
    else:
        if type(post_date) == str:
            post_date = datetime.strptime(post_date, "%Y-%m-%d")
        post_date_str = post_date.strftime("%Y%m")

    k = f"{cate_code}-{post_date_str}"
    v = cache.get(k)
    if v is None:
        # post_query = AssetFinancialInfo.objects.filter(
        #     post_date__year=post_date.year,
        #     post_date__month=post_date.month,
        #     asset__assetcategory__code=cate_code
        # )
        # if post_query.exists():
        #     v = post_query.count()
        # else:
        v = Asset.objects.filter(
            created_at__year=post_date.year,
            created_at__month=post_date.month,
            assetcategory__code=cate_code
        ).count()
    else:
        v = int(v)
    v += 1
    cache.set(k, v, 60 * 60 * 24 * 30)
    return f"{cate_code}-{post_date_str}-{v:04d}-{level}0"

def update_asset_code(asset_obj):
    """
    更新资产编码
    主要使用场景：资产在新增或编辑时选择了parent资产，需要更新parent资产编码的最后一位（附属子资产数量）
    """
    if asset_obj is None:
        return
    child_count = Asset.objects.filter(
        parent=asset_obj,
        is_delete=False
    ).count()
    code_list = asset_obj.code.split("-")
    level_code = code_list[-1][0]
    code_list[-1] = level_code
    part_code = "-".join(code_list)
    asset_obj.code = f"{part_code}{child_count}"
    asset_obj.save()

# 时间解析支持的格式
time_formats = [
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d",
    "%Y-%m-%dT%H:%M:%S.%fZ",
]

def get_asset_time_value(v):
    """
    解析资产相关时间字段值
    """
    if v is None:
        return v
    for f in time_formats:
        try:
            return datetime.strptime(v, f)
        except ValueError:
            continue
    return None

# 提取资产数据外键字段值
def get_asset_foreigntable_value(k, v, default_args, add_asset=True):
    model = foreigntable_dict.get(k)

    # # 库位数据值格式：仓库父级名/仓库名-库位编码  # warehouse 模块已移除
    # if k == "storagelocation_name":
    #     col = k[:-5]
    #     if col in default_args:
    #         return col, default_args[col]
    #     if not v:
    #         return col, None
    #     name_list = v.split("-")
    #     this_name = name_list[-1]
    #     if len(name_list) < 2:
    #         obj_query = model.objects.filter(
    #             Q(company=default_args["company"])
    #             & Q(is_delete=False)
    #             & Q(warehouse__isnull=True)
    #             & Q(
    #                 Q(name__icontains=this_name)
    #                 | Q(code__icontains=this_name)
    #             )
    #         )
    #     else:
    #         warehouse_full_name = name_list[0]
    #         warehouse_name_list = warehouse_full_name.split("/")
    #         warehouse_name = warehouse_name_list[-1]
    #         if len(warehouse_name_list) < 2:
    #             obj_query = model.objects.filter(
    #                 Q(company=default_args["company"])
    #                 & Q(is_delete=False)
    #                 & Q(warehouse__name__icontains=warehouse_name)
    #                 & Q(warehouse__parent__isnull=True)
    #                 & Q(
    #                     Q(name__icontains=this_name)
    #                     | Q(code__icontains=this_name)
    #                 )
    #             )
    #         else:
    #             basic_parent_name = warehouse_name_list[0]
    #             obj_query = model.objects.filter(
    #                 Q(company=default_args["company"])
    #                 & Q(is_delete=False)
    #                 & Q(warehouse__name__icontains=warehouse_name)
    #                 & Q(warehouse__basic_parent__name__icontains=basic_parent_name)
    #                 & Q(
    #                     Q(name__icontains=this_name)
    #                     | Q(code__icontains=this_name)
    #                 )
    #             )
    #     obj_exists = obj_query.exists()
    #     if obj_exists:
    #         obj = obj_query.order_by("-created_at").first()
    #         return col, obj
    #     elif not obj_exists and add_asset:
    #         """
    #         如果是在添加资产时未找到库位，如通过excel文件导入，则自动创建库位
    #         """
    #         basic_obj = None
    #         parent_obj = None
    #         len_ware = len(name_list) - 1
    #         loca_code = name_list[-1]
    #         for i, name in enumerate(name_list[:-1]):
    #             try:
    #                 this_w = Warehouse.objects.get(
    #                     Q(company=default_args["company"])
    #                     & Q(is_delete=False)
    #                     & Q(name=name)
    #                 )
    #             except Warehouse.DoesNotExist:
    #                 this_w = Warehouse.objects.create(
    #                     company=default_args["company"],
    #                     name=name,
    #                     code=generate_id(),
    #                     parent=parent_obj,
    #                     basic_parent=basic_obj,
    #                     # created_by=default_args["created_by"],
    #                 )
    #             if i == 0:
    #                 basic_obj = this_w
    #             if i == len_ware - 1:
    #                 # 库位编码通常格式为“P_行_列”，检查仓库最大行列是否大于库位行列
    #                 la_lo = loca_code.split("_")
    #                 if len(la_lo) >= 2:
    #                     row = int(la_lo[-2])
    #                     col = int(la_lo[-1])
    #                     max_row = max(row, this_w.max_row)
    #                     max_col = max(col, this_w.max_col)
    #                     this_w.max_row = max_row
    #                     this_w.max_col = max_col
    #                     this_w.save()
    #                 else:
    #                     pass
    #             parent_obj = this_w
    #         this_obj = StorageLocation.objects.create(
    #             company=default_args["company"],
    #             name="库位",
    #             code=loca_code,
    #             warehouse=parent_obj,
    #             # created_by=default_args["created_by"]
    #         )
    #         return col, this_obj
    #     else:
    #         raise Exception(f"{k}数据不存在")

    if k == "level":
        col = k
        try:
            value = ValueDictItem.objects.get(
                id=v,
            )
            return col, value
        except ValueDictItem.DoesNotExist:
            return col, None
    
    # 用户数据外键
    elif k == "maintenance_manager_name":
        col = k[:-5]
        if col in default_args:
            return col, default_args[col]
        if not v:
            return k[:-5], None
        user_query = model.objects.filter(
            Q(company=default_args["company"])
            & Q(is_delete=False)
            & Q(
                Q(username__icontains=v)
                | Q(nickname__icontains=v)
            )
        )
        if user_query.exists():
            obj = user_query.order_by("-created_at").first()
            return col, obj
        else:
            raise Exception(f"{k}数据不存在")

    # 分类、位置数据值格式：父级名/子级名
    elif k in many_level_foreigntable:
        col = k[:-5]
        if col in default_args:
            return col, default_args[col]
        if not v:
            return k[:-5], None
        name_list = v.split("/")
        this_name = name_list[-1]
        if len(name_list) < 2:
            obj_query = model.objects.filter(
                Q(is_delete=False)
                & Q(name__icontains=this_name)
                & Q(parent__isnull=True)
            )
        else:
            basic_parent_name = name_list[0]
            obj_query = model.objects.filter(
                Q(is_delete=False)
                & Q(name__icontains=this_name)
                & Q(basic_parent__name__icontains=basic_parent_name)
            )
        obj_exists = obj_query.exists()
        if obj_exists:
            obj = obj_query.order_by("-created_at").first()
            if k not in no_company_foreign_key and obj.company != default_args["company"]:
                raise Exception(f"{k}数据不属于当前用户所属公司")
            else:
                return col, obj
        elif not obj_exists:
            basic_obj = None
            parent_obj = None
            for i, name in enumerate(name_list):
                if k in no_company_foreign_key:
                    try:
                        this_obj = model.objects.get(
                            name=name,
                            code=generate_id(),
                            parent=parent_obj,
                            basic_parent=basic_obj,
                            # created_by=default_args["created_by"],
                        )
                    except model.DoesNotExist:
                        this_obj = model.objects.create(
                            name=name,
                            code=generate_id(),
                            parent=parent_obj,
                            basic_parent=basic_obj,
                            # created_by=default_args["created_by"],
                        )
                else:
                    try:
                        this_obj = model.objects.get(
                            company=default_args["company"],
                            name=name,
                            code=generate_id(),
                            parent=parent_obj,
                            basic_parent=basic_obj,
                            # created_by=default_args["created_by"],
                        )
                    except model.DoesNotExist:
                        this_obj = model.objects.create(
                            company=default_args["company"],
                            name=name,
                            code=generate_id(),
                            parent=parent_obj,
                            basic_parent=basic_obj,
                            # created_by=default_args["created_by"],
                        )
                if i == 0:
                    basic_obj = this_obj
                parent_obj = this_obj
            return col, this_obj  
        else:
            raise Exception(f"{k}数据{v}不存在")
    
    # 其他以_id结尾的外键
    elif "_id" in k:
        col = k[:-3]
        if col in default_args:
            return col, default_args[col]
        if not v:
            return k[:-3], None
        try:
            obj = model.objects.get(id=v)
        except model.DoesNotExist:
            raise Exception(f"{k}数据不存在, V= {v}")
        if model != ValueDictItem:
            if k not in no_company_foreign_key and obj.company != default_args["company"]:
                raise Exception(f"{k}数据不属于当前用户所属公司")
            else:
                return col, obj
        else:
            return col, obj
    # 以_label结尾的外键
    elif "_label" in k:
        col = k[:-6]
        if col in default_args:
            return col, default_args[col]
        if not v:
            return k[:-6], None
        
        obj = ValueDictItem.objects.filter(
            value_dict__company=default_args["company"],
            value_dict__is_delete=False,
            label=v
        )
        obj_exists = obj.exists()
        if obj_exists:
            obj = obj.first()
            if obj.value_dict.company != default_args["company"]:
                raise Exception(f"{k}数据不属于当前用户所属公司")
            else:
                return col, obj
        else:
            col, None
    # 其他数据值格式：名称或编码
    else:
        if k in default_args:
            return k, default_args[k]
        if not v:
            return k, None
        if model == ValueDictItem:
            obj_query = model.objects.filter(
                Q(value_dict__company=default_args["company"])
                & Q(value_dict__is_delete=False)
                & Q(
                    Q(label__icontains=v)
                    | Q(value__icontains=v)
                )
            )
        elif k not in no_company_foreign_key:
            obj_query = model.objects.filter(
                Q(company=default_args["company"])
                & Q(is_delete=False)
                & Q(
                    Q(name__icontains=v)
                    | Q(code__icontains=v),
                )
            )
        else:
            obj_query = model.objects.filter(
                Q(is_delete=False)
                & Q(
                    Q(name__icontains=v)
                    | Q(code__icontains=v),
                )
            )
        obj_exists = obj_query.exists()
        if obj_exists:
            obj = obj_query.order_by("-created_at").first()
            # if k not in no_company_foreign_key and obj.company != default_args["company"]:
            #     raise Exception(f"{k}数据不属于当前用户所属公司")
            col = k
            return col, obj
        elif not obj_exists and add_asset:
            if model == ValueDictItem:
                col = k
                return col, None
            if k in no_company_foreign_key:
                this_obj = model.objects.create(
                    name=v,
                    code=v,
                )
            else:
                this_obj = model.objects.create(
                    company=default_args["company"],
                    name=v,
                    code=v,
                )
            col = k
            return col, this_obj
        else:
            # raise Exception(f"{k}数据不存在")
            col = k
            return col, None

def update_asset_relation_people(asset_obj, asset_dict):
    """更新资产相关人员"""
    if "manager_ids" in asset_dict:
        managers = asset_dict["manager_ids"]
        if type(managers) != list:
            managers = [managers]
        try:
            managers = [m["id"] for m in managers]
        except TypeError:
            pass
    else:
        managers = []
    UserModel = get_user_model()
    if "manager_name" in asset_dict:
        user_query = UserModel.objects.filter(
            Q(company=asset_obj.company)
            & Q(is_delete=False)
            & Q(
                Q(username__icontains=asset_dict["manager_name"])
                | Q(nickname__icontains=asset_dict["manager_name"])
            )
        )
        if user_query.exists():
            managers = [user_query.order_by("-created_at").first().id]
        else:
            raise Exception("管理员数据不存在")
    
    if "utilization_organ" in asset_dict:
        use_organ = asset_dict["utilization_organ"]
        comp_ids = []
        dept_ids =[]
        wt_ids = []
        if use_organ and type(use_organ) != list:
            comp_query = Company.objects.filter(
                is_delete=False,
                id=use_organ
            )

            dept_query = Department.objects.filter(
                company=asset_obj.company,
                is_delete=False,
                id=use_organ
            )
            wt_query = Workteam.objects.filter(
                company=asset_obj.company,
                is_delete=False,
                id=use_organ
            )
            if comp_query.exists():
                this_comp = comp_query.order_by("-created_at").first()
                asset_obj.utilizer_is_company = True
                comp_ids.append(this_comp.id)
                use_organ = [{"type": "company", "id": this_comp.id}]
            elif dept_query.exists():
                this_dept = dept_query.order_by("-created_at").first()
                asset_obj.utilizer_is_dep = True
                dept_ids.append(this_dept.id)
                use_organ = [{"type": "department", "id": this_dept.id}]
            elif wt_query.exists():
                this_wt = wt_query.order_by("-created_at").first()
                asset_obj.utilizer_is_workteam = True
                wt_ids.append(this_wt.id)
                use_organ = [{"type": "workteam", "id": this_wt.id}]
            else:
                raise Exception("使用组织数据不存在")
        elif use_organ and type(use_organ) == list:
            for o in use_organ:
                if o.get("type") == "company":
                    asset_obj.utilizer_is_company = True
                    comp_ids.append(o.get("id"))
                if o.get("type") == "department":
                    asset_obj.utilizer_is_dep = True
                    dept_ids.append(o.get("id"))
                if o.get("type") == "workteam":
                    asset_obj.utilizer_is_workteam = True
                    wt_ids.append(o.get("id"))
            if len(comp_ids) > 0:
                comp_query = Company.objects.filter(
                    Q(id__in=comp_ids)
                    & Q(is_delete=False)
                    & Q(
                        Q(id=asset_obj.company.id)
                        | Q(parent__id=asset_obj.company.id)
                    )
                )
                if comp_query.count() != len(comp_ids):
                    raise Exception("某些公司数据不存在或不属于当前公司的子级公司")
            if len(dept_ids) > 0:
                dapt_query = Department.objects.filter(
                    id__in=dept_ids,
                    company=asset_obj.company,
                    is_delete=False
                )
                if dapt_query.count() != len(dept_ids):
                    raise Exception("某些部门数据不存在或不属于当前公司")
            if len(wt_ids) > 0:
                wt_query = Workteam.objects.filter(
                    id__in=wt_ids,
                    company=asset_obj.company,
                    is_delete=False
                )
                if wt_query.count() != len(wt_ids):
                    raise Exception("某些班组数据不存在或不属于当前公司")
        else:
            pass
    else:
        use_organ = []
        comp_ids = []
        dept_ids = []
        wt_ids = []
    
    if "utilization_people_ids" in asset_dict:
        use_people = asset_dict["utilization_people_ids"]
        if use_people and type(use_people) != list:
            user_query = UserModel.objects.filter(
                # Q(company=asset_obj.company)
                # & Q(is_delete=False)
                # & Q(
                #     Q(username__icontains=use_people)
                #     | Q(nickname__icontains=use_people)
                # )
                company=asset_obj.company,
                is_delete=False,
                id=use_people
            )
            if user_query.exists():
                this_user = user_query.order_by("-created_at").first()
                use_people = [this_user.id]
            else:
                raise Exception("未找到该用户")
    else:
        use_people = []

    exist_manager = AssetManager.objects.filter(
        asset__id=asset_obj.id,
    ).all()
    exist_comp = AssetUtilizationCompany.objects.filter(
        asset__id=asset_obj.id,
        is_ing=True
    ).all()
    exist_dept = AssetUtilizationDepartment.objects.filter(
        asset__id=asset_obj.id,
        is_ing=True
    ).all()
    exist_wt = AssetUtilizationWorkteam.objects.filter(
        asset__id=asset_obj.id,
        is_ing=True
    ).all()
    exist_people = AssetUtilizationPeople.objects.filter(
        asset__id=asset_obj.id,
        is_ing=True
    ).all()

    exist_manager_dict = {d.manager_id:d for d in exist_manager}
    exist_comp_dict = {d.company_id:d for d in exist_comp}
    exist_dept_dict = {d.department_id:d for d in exist_dept}
    exist_wt_dict = {d.workteam_id:d for d in exist_wt}
    exist_people_dict = {d.user_id:d for d in exist_people}

    log_str = ""
    if len(managers) > 0:
        log_str += f"管理员："
        manager_name = []
        exit_manager_ids = exist_manager_dict.keys()
        same_manager_ids = set(managers) & set(exit_manager_ids)
        del_manager_ids = list(set(exit_manager_ids) - same_manager_ids)
        add_manager_ids = list(set(managers) - same_manager_ids)
        same_manager_ids = list(same_manager_ids)
        for m in managers:
            if m in same_manager_ids:
                this_m = exist_manager_dict[m]
                manager_name.append(this_m.manager.nickname)
            elif m in add_manager_ids:
                this_m = AssetManager.objects.create(
                    asset=asset_obj,
                    manager_id=m
                )
                manager_name.append(this_m.manager.nickname)
        for m in del_manager_ids:
            exist_manager_dict[m].delete()
        log_str += ",".join(manager_name)
        log_str += "\n"
    else:
        for m in exist_manager:
            m.delete()
    
    organ_name = []
    if len(comp_ids) > 0:
        exist_comp_ids = exist_comp_dict.keys()
        same_comp_ids = set(comp_ids) & set(exist_comp_ids)
        del_comp_ids = list(set(exist_comp_ids) - same_comp_ids)
        add_comp_ids = list(set(comp_ids) - same_comp_ids)
        same_comp_ids = list(same_comp_ids)
        for c in comp_ids:
            if c in same_comp_ids:
                this_c = exist_comp_dict[c]
                organ_name.append(this_c.company.name)
            elif c in add_comp_ids:
                this_c = AssetUtilizationCompany.objects.create(
                    asset=asset_obj,
                    company_id=c,
                    is_ing=True,
                    start_time=datetime.now()
                )
                organ_name.append(this_c.company.name)
        for c in del_comp_ids:
            exist_comp_dict[c].is_ing = False
            exist_comp_dict[c].end_time = datetime.now()
            exist_comp_dict[c].save()
    else:
        for c in exist_comp:
            c.is_ing = False
            c.end_time = datetime.now()
            c.save()

    if len(dept_ids) > 0:
        exist_dept_ids = exist_dept_dict.keys()
        same_dept_ids = set(dept_ids) & set(exist_dept_ids)
        del_dept_ids = list(set(exist_dept_ids) - same_dept_ids)
        add_dept_ids = list(set(dept_ids) - same_dept_ids)
        same_dept_ids = list(same_dept_ids)
        for d in dept_ids:
            if d in same_dept_ids:
                this_d = exist_dept_dict[d]
                organ_name.append(this_d.department.name)
            elif d in add_dept_ids:
                this_d = AssetUtilizationDepartment.objects.create(
                    asset=asset_obj,
                    department_id=d,
                    is_ing=True,
                    start_time=datetime.now()
                )
                organ_name.append(this_d.department.name)
        for d in del_dept_ids:
            exist_dept_dict[d].is_ing = False
            exist_dept_dict[d].end_time = datetime.now()
            exist_dept_dict[d].save()
    else:
        for d in exist_dept:
            d.is_ing = False
            d.end_time = datetime.now()
            d.save()

    if len(wt_ids) > 0:
        exist_wt_ids = exist_wt_dict.keys()
        same_wt_ids = set(wt_ids) & set(exist_wt_ids)
        del_wt_ids = list(set(exist_wt_ids) - same_wt_ids)
        add_wt_ids = list(set(wt_ids) - same_wt_ids)
        same_wt_ids = list(same_wt_ids)
        for w in wt_ids:
            if w in same_wt_ids:
                this_w = exist_wt_dict[w]
                organ_name.append(this_w.workteam.name)
            elif w in add_wt_ids:
                this_w = AssetUtilizationWorkteam.objects.create(
                    asset=asset_obj,
                    workteam_id=w,
                    is_ing=True,
                    start_time=datetime.now()
                )
                organ_name.append(this_w.workteam.name)
        for w in del_wt_ids:
            exist_wt_dict[w].is_ing = False
            exist_wt_dict[w].end_time = datetime.now()
            exist_wt_dict[w].save()
    else:
        for w in exist_wt:
            w.is_ing = False
            w.end_time = datetime.now()
            w.save()

    if len(organ_name) > 0:
        log_str += f"使用组织："
        log_str += ",".join(organ_name)
        log_str += "\n"

    if len(use_people) > 0:
        if type(use_people[0]) == dict:
            use_people = [p.get("id") for p in use_people]
        user_name = []
        log_str += f"使用人："
        exit_people_ids = exist_people_dict.keys()
        same_people_ids = set(use_people) & set(exit_people_ids)
        del_people_ids = list(set(exit_people_ids) - same_people_ids)
        add_people_ids = list(set(use_people) - same_people_ids)
        same_people_ids = list(same_people_ids)
        for p in use_people:
            if p in same_people_ids:
                this_p = exist_people_dict[p]
                user_name.append(this_p.user.nickname)
            elif p in add_people_ids:
                this_p = AssetUtilizationPeople.objects.create(
                    asset=asset_obj,
                    user_id=p,
                    is_ing=True,
                    start_time=datetime.now()
                )
                user_name.append(this_p.user.nickname)
        for p in del_people_ids:
            exist_people_dict[p].is_ing = False
            exist_people_dict[p].end_time = datetime.now()
            exist_people_dict[p].save()
        log_str += ",".join(user_name)
    else:
        for p in exist_people:
            p.is_ing = False
            p.end_time = datetime.now()
            p.save()

    return log_str

@transaction.atomic
def add_asset_record(asset_dict, user):
    """添加资产数据"""
    default_args = {
        "created_by": user.id,
        "is_machine": asset_dict.get("is_machine", False),
    }
    maintenance_args = {}
    financial_args = {}

    if not user.is_superuser:
        if "company_id" in asset_dict and \
            asset_dict.get("company_id") != user.company.id:
            raise Exception("只能添加当前用户所属公司的数据")
        else:
            default_args["company"] = user.company
    else:
        if "company_id" in asset_dict:
            try:
                company = Company.objects.get(id=asset_dict.get("company_id"))
            except Company.DoesNotExist:
                raise Exception("公司不存在")
            else:
                default_args["company"] = company
                del asset_dict["company_id"]
        else:
            default_args["company"] = user.company

    for k, v in asset_dict.items():
        if type(v) == list or type(v) == dict:
            continue
        if k in foreigntable_dict:
            col, arg_v = get_asset_foreigntable_value(k, v, default_args, add_asset=True)
        elif k in asset_time_cols:
            col = k
            arg_v = get_asset_time_value(v)
        else:
            col = k
            arg_v = v
        
        if col in asset_cols:
            default_args[col] = arg_v
        elif col in maintenance_cols:
            maintenance_args[col] = arg_v
        elif col in financial_cols:
            financial_args[col] = arg_v
        else:
            continue
        
    # # 从物品档案中取默认信息  # warehouse 模块已移除
    # if inform := default_args.get("iteminformation"):
    #     if not default_args.get("assetcategory"):
    #         default_args["assetcategory"] = inform.assetcategory
    #     if not default_args.get("assetvendor"):
    #         default_args["assetvendor"] = inform.assetvendor
    #     if not default_args.get("assetbrand"):
    #         default_args["assetbrand"] = inform.assetbrand
    #     if not default_args.get("address"):
    #         default_args["address"] = inform.address
    #
    #     default_args["asset_value_level"] = inform.asset_value_level
    #     default_args["unit"] = inform.unit
    #     default_args["model"] = inform.model

    # 自动生成资产编号
    if not default_args.get("code"):
        default_args["code"] =  generate_asset_code(
            default_args["assetcategory"].code,
            default_args["level"].value,
            asset_dict.get("post_date")
        )
    
    # 取附表数据
    if "utilization_organ" in asset_dict:
        use_organ = asset_dict.pop("utilization_organ") or []
        if use_organ and type(use_organ) != list:
            comp_query = Company.objects.filter(
                Q(is_delete=False)
                & Q(
                    Q(id=use_organ)
                    | Q(name__icontains=use_organ)
                )
            )
            dept_query = Department.objects.filter(
                Q(company=default_args["company"])
                & Q(is_delete=False)
                & Q(
                    Q(id=use_organ)
                    | Q(name__icontains=use_organ)
                )
            )
            wt_query = Workteam.objects.filter(
                Q(company=default_args["company"])
                & Q(is_delete=False)
                & Q(
                    Q(id=use_organ)
                    | Q(name__icontains=use_organ)
                )
            )
            if comp_query.exists():
                this_comp = comp_query.order_by("-created_at").first()
                default_args["utilizer_is_company"] = True
                use_organ = [{"type": "company", "id": this_comp.id}]
            elif dept_query.exists():
                this_dept = dept_query.order_by("-created_at").first()
                default_args["utilizer_is_dep"] = True
                use_organ = [{"type": "department", "id": this_dept.id}]
            elif wt_query.exists():
                this_wt = wt_query.order_by("-created_at").first()
                default_args["utilizer_is_workteam"] = True
                use_organ = [{"type": "workteam", "id": this_wt.id}]
            else:
                # raise Exception("使用组织数据不存在")
                use_organ = []
        elif use_organ and type(use_organ) == list:
            comp_ids = []
            dept_ids =[]
            wt_ids = []
            for o in use_organ:
                if o.get("type") == "company":
                    default_args["utilizer_is_company"] = True
                    comp_ids.append(o.get("id"))
                if o.get("type") == "department":
                    default_args["utilizer_is_dep"] = True
                    dept_ids.append(o.get("id"))
                if o.get("type") == "workteam":
                    default_args["utilizer_is_workteam"] = True
                    wt_ids.append(o.get("id"))
            if len(comp_ids) > 0:
                comp_query = Company.objects.filter(
                    Q(id__in=comp_ids)
                    & Q(is_delete=False)
                    & Q(
                        Q(id=default_args["company"].id)
                        | Q(parent__id=default_args["company"].id)
                    )
                )
                if comp_query.count() != len(comp_ids):
                    raise Exception("某些公司数据不存在或不属于当前公司的子级公司")
            if len(dept_ids) > 0:
                dapt_query = Department.objects.filter(
                    id__in=dept_ids,
                    company=default_args["company"],
                    is_delete=False
                )
                if dapt_query.count() != len(dept_ids):
                    raise Exception("某些部门数据不存在或不属于当前公司")
            if len(wt_ids) > 0:
                wt_query = Workteam.objects.filter(
                    id__in=wt_ids,
                    company=default_args["company"],
                    is_delete=False
                )
                if wt_query.count() != len(wt_ids):
                    raise Exception("某些班组数据不存在或不属于当前公司")
        else:
            use_organ = []
    else:
        use_organ = []
    UserModel = get_user_model()
    if "utilization_people_ids" in asset_dict:
        use_people = asset_dict.pop("utilization_people_ids") or []
        if use_people and type(use_people) != list:
            # use_people = [use_people]
            user_query = UserModel.objects.filter(
                # Q(company=default_args["company"])
                # & Q(is_delete=False)
                # & Q(
                #     Q(username__icontains=use_people)
                #     | Q(nickname__icontains=use_people)
                # )
                company=default_args["company"],
                is_delete=False,
                id=use_people
            )
            if user_query.exists():
                this_user = user_query.order_by("-created_at").first()
                use_people = [this_user.id]
            else:
                raise Exception("未找到该用户")
        
        if len(use_people) > 0:
            default_args["utilizer_is_people"] = True
    elif "utilization_people" in asset_dict:
        use_people = asset_dict.pop("utilization_people") or []
        if use_people and type(use_people) != list:
            user_query = UserModel.objects.filter(
                Q(company=default_args["company"])
                & Q(is_delete=False)
                & Q(
                    Q(id=use_people)
                    | Q(username__icontains=use_people)
                    | Q(nickname__icontains=use_people)
                )
            )
            if user_query.exists():
                this_user = user_query.order_by("-created_at").first()
                use_people = [this_user.id]
            else:
                raise Exception("未找到该用户")
        elif use_people and type(use_people) == list:
            if type(use_people[0]) == dict:
                use_people = [p.get("id") for p in use_people]
            else:
                user_query = UserModel.objects.filter(
                    Q(company=default_args["company"])
                    & Q(is_delete=False)
                    & Q(
                        Q(id__in=use_people)
                        | Q(username__in=use_people)
                        | Q(nickname__in=use_people)
                    )
                )
                if user_query.exists():
                    use_people = [user_i.id for user_i in user_query.distinct()]
                else:
                    raise Exception("未找到使用人员用户信息")
        
        if len(use_people) > 0:
            default_args["utilizer_is_people"] = True
    else:
        use_people = []
    if "manager_ids" in asset_dict:
        managers = asset_dict.pop("manager_ids") or []
        if type(managers) != list:
            managers = [managers]
    else:
        managers = []
    if "manager_name" in asset_dict:
        user_query = UserModel.objects.filter(
            Q(company=default_args["company"])
            & Q(is_delete=False)
            & Q(
                Q(username__icontains=asset_dict["manager_name"])
                | Q(nickname__icontains=asset_dict["manager_name"])
            )
        )
        if user_query.exists():
            managers = [user_query.order_by("-created_at").first().id]
            del asset_dict["manager_name"]
        else:
            raise Exception("未找到该管理员")
    if "files" in asset_dict:
        files = asset_dict.pop("files") or []
        if type(files) != list:
            files = [files]
    else:
        files = []
    if "images" in asset_dict:
        imgs = asset_dict.pop("images") or []
        if type(imgs) != list:
            imgs = [imgs]
    else:
        imgs = []

    with transaction.atomic():
        # 创建数据
        if default_args["is_machine"]:
            this_obj = Machine.objects.create(**default_args)
        else:
            this_obj = Asset.objects.create(**default_args)
        for f in files:
            if isinstance(f, dict):
                file_name = f.get("name")
                file_url = f.get("url")
            else:
                # 兼容旧格式，从字符串中提取文件名
                file_name = f.split("/")[-1] if f else None
                file_url = f
            AssetFile.objects.create(
                company=this_obj.company,
                asset=this_obj,
                name=file_name,
                url=file_url
            )

        for img in imgs:
            if isinstance(img, dict):
                img_name = img.get("name")
                img_url = img.get("url")
            else:
                # 兼容旧格式，从字符串中提取文件名
                img_name = img.split("/")[-1] if img else None
                img_url = img
            AssetImage.objects.create(
                company=this_obj.company,
                asset=this_obj,
                name=img_name,
                url=img_url
            )
        maintenance_args["asset"] = this_obj
        maintenance_args["company"] = this_obj.company
        AssetMaintenanceInfo.objects.create(**maintenance_args)
        financial_args["asset"] = this_obj
        financial_args["company"] = this_obj.company
        AssetFinancialInfo.objects.create(**financial_args)
        # 如果设备选择了父级设备，则更新父级设备的附属子设备数量
        if this_obj.parent is not None:
            update_asset_code(this_obj.parent)

        log_str = ""
        if managers:
            log_str += f"管理员："
            manager_name = []
            for m in managers:
                m_obj = AssetManager.objects.create(asset=this_obj, manager_id=m)
                manager_name.append(m_obj.manager.nickname)
            log_str += ",".join(manager_name)
            log_str += "\n"

        if use_organ:
            log_str += f"使用组织："
            organ_name = []
            for o in use_organ:
                if o.get("type") == "company":
                    o_obj = AssetUtilizationCompany.objects.create(
                        asset=this_obj, 
                        company_id=o.get("id")
                    )
                    organ_name.append(o_obj.company.name)
                elif o.get("type") == "department":
                    o_obj = AssetUtilizationDepartment.objects.create(
                        asset=this_obj, 
                        department_id=o.get("id")
                    )
                    organ_name.append(o_obj.department.name)
                elif o.get("type") == "workteam":
                    o_obj = AssetUtilizationWorkteam.objects.create(
                        asset=this_obj,
                        workteam_id=o.get("id")
                    )
                    organ_name.append(o_obj.workteam.name)
            log_str += ",".join(organ_name)
            log_str += "\n"

        if use_people:
            log_str += f"使用人："
            user_name = []
            for u in use_people:
                u_obj = AssetUtilizationPeople.objects.create(asset=this_obj, user_id=u)
                user_name.append(u_obj.user.nickname)
            log_str += ",".join(user_name)

        return this_obj, log_str

@transaction.atomic
def update_asset_record(asset_obj, asset_dict, user):
    """更新资产数据"""
    default_args = {
        "updated_by": user.id,
    }
    maintenance_args = {}
    financial_args = {}
    if not user.is_superuser:
        if asset_obj.company != user.company:
            raise Exception("只能修改当前用户所属公司的数据")
        if "company_id" in asset_dict and \
            asset_dict.get("company_id") != user.company.id:
            raise Exception("只能修改当前用户所属公司的数据")
    else:
        if asset_dict.get("company_id"):
            try:
                company = Company.objects.get(id=asset_dict.get("company_id"))
            except Company.DoesNotExist:
                raise Exception("公司不存在")
            default_args["company"] = company
            del asset_dict["company_id"]
        else:
            default_args["company"] = asset_obj.company

    if asset_dict.get("level"):
        if asset_obj.level and asset_obj.level.id != asset_dict.get("level"):
            raise Exception("资产管理等级不能修改")

    for k, v in asset_dict.items():
        if type(v) == list or type(v) == dict:
            continue
        if k in foreigntable_dict:
            col, arg_v = get_asset_foreigntable_value(k, v, default_args, add_asset=False)
        elif k in asset_time_cols:
            col = k
            arg_v = get_asset_time_value(v)
        else:
            col = k
            arg_v = v
        
        if col in asset_cols:
            default_args[col] = arg_v
        elif col in maintenance_cols:
            maintenance_args[col] = arg_v
        elif col in financial_cols:
            financial_args[col] = arg_v
        else:
            continue

    # 取附表数据
    if "files" in asset_dict:
        files = asset_dict.pop("files") or []
        if type(files) != list:
            files = [files]
    else:
        files = []
    if "images" in asset_dict:
        imgs = asset_dict.pop("images") or []
        if type(imgs) != list:
            imgs = [imgs]
    else:
        imgs = []

    old_parent = asset_obj.parent
    with transaction.atomic():
        # 更新数据
        for k, v in default_args.items():
            setattr(asset_obj, k, v)
        log_str = update_asset_relation_people(asset_obj, asset_dict)
        asset_obj.save()
        # 更新父级资产编码的附属资产数量
        if old_parent != asset_obj.parent:
            update_asset_code(old_parent)
            update_asset_code(asset_obj.parent)
        if files:
            AssetFile.objects.filter(asset=asset_obj).delete()
            for f in files:
                if isinstance(f, dict):
                    file_name = f.get("name")
                    file_url = f.get("url")
                else:
                    # 兼容旧格式，从字符串中提取文件名
                    file_name = f.split("/")[-1] if f else None
                    file_url = f
                AssetFile.objects.create(
                    company=asset_obj.company,
                    asset=asset_obj,
                    name=file_name,
                    url=file_url
                )
        if imgs:
            AssetImage.objects.filter(asset=asset_obj).delete()
            for img in imgs:
                if isinstance(img, dict):
                    img_name = img.get("name")
                    img_url = img.get("url")
                else:
                    # 兼容旧格式，从字符串中提取文件名
                    img_name = img.split("/")[-1] if img else None
                    img_url = img
                AssetImage.objects.create(
                    company=asset_obj.company,
                    asset=asset_obj,
                    name=img_name,
                    url=img_url
                )
        if maintenance_args:
            maintenance_args["company"] = asset_obj.company
            try:
                maintenance_obj = AssetMaintenanceInfo.objects.get(asset=asset_obj)
                for k, v in maintenance_args.items():
                    setattr(maintenance_obj, k, v)
                maintenance_obj.save()
            except AssetMaintenanceInfo.DoesNotExist:
                maintenance_obj = AssetMaintenanceInfo.objects.create(asset=asset_obj)
        else:
            AssetMaintenanceInfo.objects.filter(
                asset=asset_obj
            ).delete()
        if financial_args:
            financial_args["company"] = asset_obj.company
            try:
                financial_obj = AssetFinancialInfo.objects.get(asset=asset_obj)
                for k, v in financial_args.items():
                    setattr(financial_obj, k, v)
                financial_obj.save()
            except AssetFinancialInfo.DoesNotExist:
                financial_obj = AssetFinancialInfo.objects.create(asset=asset_obj)
        else:
            AssetFinancialInfo.objects.filter(
                asset=asset_obj
            ).delete()

        # 如果设备选择了父级设备，则更新父级设备的附属子设备数量
        if asset_obj.parent is not None:
            child_count = Asset.objects.filter(parent=asset_obj.parent).count()
            part_code = asset_obj.parent.code[:-1]
            asset_obj.parent.code = f"{part_code}{child_count}"
            asset_obj.parent.save()
        
        return log_str
    
def create_asset_from_data_sheet(data_sheet, input_order):
    """根据流程附属的datasheet明细数据创建资产"""
    defualt_args = {
        "company": input_order.company,
        "created_by": input_order.flow_initiator.id,
        "is_draft": False,
    }

    try:
        operation_dict_obj = ValueDict.objects.get(
            company=input_order.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.get(
            value_dict=operation_dict_obj,
            value="input"
        )
    except ValueDict.DoesNotExist:
        operation_dict_obj = ValueDict.objects.create(
            company=input_order.company,
            name="资产日志操作类型",
            code="asset_log_opreation_type",
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="资产入库",
            value="distribution"
        )
    except ValueDictItem.DoesNotExist:
        operation_dict_obj = ValueDict.objects.get(
            company=input_order.company,
            code="asset_log_opreation_type"
        )
        operation_type = ValueDictItem.objects.create(
            value_dict=operation_dict_obj,
            label="资产入库",
            value="input"
	    )

    for data in data_sheet:
        try:
            del data["$id"]
        except KeyError:
            pass
        try:
            del data["company_id"]
        except KeyError:
            pass
        data_dict = defualt_args | data
        if "code" in data_dict:
            try:
                asset_obj = Asset.objects.get(
                    company=defualt_args["company"],
                    code=data_dict["code"],
                )
            except Asset.DoesNotExist:
                pass
            else:
                if asset_obj.is_delete:
                    asset_obj.delete()
                else:
                    raise Exception("资产编码已存在, 请修改或删除编码")
                    # continue
            
        asset_obj, log_str = add_asset_record(data_dict, input_order.flow_initiator)
        AssetLog.objects.create(
            asset=asset_obj,
            operation_type=operation_type,
            operator=input_order.flow_initiator,
            operate_time=datetime.now(),
            operate_content=log_str
        )

# 辅助函数：根据盘点范围生成盘点明细
def generate_inventory_details(task, data):
    """
    根据盘点范围数据生成资产盘点明细
    注意对资产数据去重
    """
    # 删除旧的盘点范围数据（编辑时使用）
    AssetInventoryTaskManager.objects.filter(inventory_task=task).delete()
    AssetInventoryPersonnel.objects.filter(inventory_task=task).delete()
    AssetInventoryPurchaseDateRange.objects.filter(inventory_task=task).delete()
    AssetInventoryStatusRange.objects.filter(inventory_task=task).delete()
    AssetInventoryCompanyRange.objects.filter(inventory_task=task).delete()
    AssetInventoryOrganRange.objects.filter(inventory_task=task).delete()
    AssetInventoryHolderRange.objects.filter(inventory_task=task).delete()
    AssetInventoryCategoryRange.objects.filter(inventory_task=task).delete()
    # AssetInventoryAddressRange.objects.filter(inventory_task=task).delete()  # warehouse 模块已移除
    # AssetInventoryWarehouseRange.objects.filter(inventory_task=task).delete()  # warehouse 模块已移除
    
    # 获取基础查询：属于该公司且未删除的资产
    asset_query = Asset.objects.filter(
        company=task.company,
        is_delete=False,
        is_machine=False
    )
    
    # 根据购置日期范围筛选
    purchase_start_date = data.get("purchase_start_date")
    purchase_end_date = data.get("purchase_end_date")
    if purchase_start_date or purchase_end_date:
        if purchase_start_date:
            try:
                purchase_start_date = datetime.strptime(purchase_start_date, '%Y-%m-%dT%H:%M:%S.%fZ')
            except ValueError:
                purchase_start_date = datetime.strptime(purchase_start_date, '%Y-%m-%d')
            asset_query = asset_query.filter(created_at__gte=purchase_start_date)
            purchase_start_date = purchase_start_date.date()
        else:
            purchase_start_date = None
        if purchase_end_date:
            try:
                purchase_end_date = datetime.strptime(purchase_end_date, '%Y-%m-%dT%H:%M:%S.%fZ')
            except ValueError:
                purchase_end_date = datetime.strptime(purchase_end_date, '%Y-%m-%d')
            asset_query = asset_query.filter(created_at__lte=purchase_end_date)
            purchase_end_date = purchase_end_date.date()
        else:
            purchase_end_date = None
        # 保存购置日期范围
        AssetInventoryPurchaseDateRange.objects.create(
            inventory_task=task,
            start_date=purchase_start_date,
            end_date=purchase_end_date
        )
    
    # 根据资产状态筛选
    status_ids = data.get("assetstatus_ids", [])
    if status_ids:
        asset_query = asset_query.filter(assetstatus_id__in=status_ids)
        for status_id in status_ids:
            AssetInventoryStatusRange.objects.create(
                inventory_task=task,
                assetstatus_id=status_id
            )
    
    # 根据资产所属公司筛选
    company_ids = data.get("asset_company_ids", [])
    if company_ids:
        asset_query = asset_query.filter(company_id__in=company_ids)
        for company_id in company_ids:
            AssetInventoryCompanyRange.objects.create(
                inventory_task=task,
                company_id=company_id
            )
    
    # 根据资产使用组织筛选
    organ_ranges = data.get("utilization_organ_ids", [])
    if organ_ranges:
        comp_query = Company.objects.filter(id__in=organ_ranges).values_list("id", flat=True)
        dep_query = Department.objects.filter(id__in=organ_ranges).values_list("id", flat=True)
        workteam_query = Workteam.objects.filter(id__in=organ_ranges).values_list("id", flat=True)
        asset_query = asset_query.filter(
            Q(
                id__in=AssetUtilizationCompany.objects.filter(
                    company__id__in=organ_ranges,
                    is_ing=True
                ).values_list("asset_id", flat=True)
            )
            | Q(
                id__in=AssetUtilizationDepartment.objects.filter(
                    department__id__in=organ_ranges,
                    is_ing=True
                ).values_list("asset_id", flat=True)
            ) |
            Q(
                id__in=AssetUtilizationWorkteam.objects.filter(
                    workteam__id__in=organ_ranges,
                    is_ing=True
                ).values_list("asset_id", flat=True)
            )
        )
        for organ_id in organ_ranges:
            if organ_id in comp_query:
                AssetInventoryOrganRange.objects.create(
                    inventory_task=task,
                    utilization_organ_id=organ_id,
                    utilization_organ_type="company"
                )
            elif organ_id in dep_query:
                AssetInventoryOrganRange.objects.create(
                    inventory_task=task,
                    utilization_organ_id=organ_id,
                    utilization_organ_type="department"
                )
            elif organ_id in workteam_query:
                AssetInventoryOrganRange.objects.create(
                    inventory_task=task,
                    utilization_organ_id=organ_id,
                    utilization_organ_type="workteam"
                )
            else:
                pass
    
    # 根据资产保管人筛选
    asset_manager_ids = data.get("asset_manager_ids", [])
    if asset_manager_ids:
        asset_query = asset_query.filter(
            id__in=AssetManager.objects.filter(
                manager_id__in=asset_manager_ids,
            ).values_list("asset_id", flat=True)
        )
        for asset_manager_id in asset_manager_ids:
            AssetInventoryHolderRange.objects.create(
                inventory_task=task,
                holder_id=asset_manager_id
            )
    
    # 根据资产分类筛选
    category_ids = data.get("assetcategory_ids", [])
    if category_ids:
        asset_query = asset_query.filter(assetcategory_id__in=category_ids)
        for category_id in category_ids:
            AssetInventoryCategoryRange.objects.create(
                inventory_task=task,
                category_id=category_id
            )
    
    # # 根据资产存放位置筛选  # warehouse 模块已移除
    # address_ids = data.get("address_ids", [])
    # if address_ids:
    #     asset_query = asset_query.filter(address_id__in=address_ids)
    #     for address_id in address_ids:
    #         AssetInventoryAddressRange.objects.create(
    #             inventory_task=task,
    #             address_id=address_id
    #         )

    # # 根据仓库筛选  # warehouse 模块已移除
    # warehouse_ids = data.get("warehouse_ids", [])
    # if warehouse_ids:
    #     asset_query = asset_query.filter(
    #         storagelocation__warehouse_id__in=warehouse_ids
    #     )
    #     for warehouse_id in warehouse_ids:
    #         AssetInventoryWarehouseRange.objects.create(
    #             inventory_task=task,
    #             warehouse_id=warehouse_id
    #         )

    # 取默认盘点状态
    try:
        inven_status_dict = ValueDict.objects.get(
            company=task.company,
            code="inventory_status"
        )
        default_status = ValueDictItem.objects.get(
            value_dict=inven_status_dict,
            value="wait"
        )
    except ValueDict.DoesNotExist:
        inven_status_dict = ValueDict.objects.create(
            company=task.company,
            name="盘点状态",
            code="inventory_status"
        )
        default_status = ValueDictItem.objects.create(
            value_dict=inven_status_dict,
            label="待盘点",
            value="wait"
        )
    except ValueDictItem.DoesNotExist:
        inven_status_dict = ValueDict.objects.get(
            company=task.company,
            code="inventory_status"
        )
        default_status = ValueDictItem.objects.create(
            value_dict=inven_status_dict,
            label="待盘点",
            value="wait"
        )
    
    # 去重并生成盘点明细
    asset_query = asset_query.distinct()
    for asset in asset_query:
        AssetInventoryDetail.objects.create(
            inventory_task=task,
            asset=asset,
            inventory_status=default_status
        )
    
    # 处理盘点负责人
    manager_ids = data.get("manager_ids", [])
    if manager_ids:
        for manager_id in manager_ids:
            AssetInventoryTaskManager.objects.create(
                inventory_task=task,
                manager_id=manager_id
            )
    
    # 处理盘点人员
    personnel_ids = data.get("personnel_ids", [])
    if task.all_personnel or not personnel_ids:
        return asset_query.count()
    else:
        for personnel_id in personnel_ids:
            AssetInventoryPersonnel.objects.create(
                inventory_task=task,
                personnel_id=personnel_id
            )
        return asset_query.count()

def update_machine_spare_parts(machine_obj, spare_part_ids=[]):
    """更新设备备件配置数据"""
    if not spare_part_ids:
        return
    with transaction.atomic():
        MachineSparePartConfig.objects.filter(machine=machine_obj).delete()
        for spare_part_id in spare_part_ids:
            MachineSparePartConfig.objects.create(
                company=machine_obj.company,
                machine=machine_obj,
                spare_part_id=spare_part_id
            )