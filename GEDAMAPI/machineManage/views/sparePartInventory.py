from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from organization.models import Company
from machineManage.models import *
# from warehouse.models import Address, Warehouse, StorageLocation  # warehouse 模块已移除
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def spare_part_inventory_list(request):
    """备件库存列表查询"""
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = SparePartInventory.objects.filter(
        company=request.user.company,
        is_delete=False
    )

    start_time = request.json.get("startTime") or None
    end_time = request.json.get("endTime") or None
    if start_time:
        try:
            start_time = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            start_time = datetime.strptime(start_time, "%Y-%m-%d")
        data_query = data_query.filter(created_at__gte=start_time)
    if end_time:
        try:
            end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_time = datetime.strptime(end_time, "%Y-%m-%d")
            end_time += timedelta(days=1)
        data_query = data_query.filter(created_at__lte=end_time)

    # 筛选字段
    spare_part_id = request.json.get("spare_part_id")
    if spare_part_id:
        data_query = data_query.filter(spare_part__id=spare_part_id)

    assetcategory_id = request.json.get("assetcategory_id")
    if assetcategory_id:
        data_query = data_query.filter(spare_part__assetcategory__id=assetcategory_id)
    
    # warehouse_id = request.json.get("warehouse_id")  # warehouse.Warehouse 已移除
    # if warehouse_id:
    #     data_query = data_query.filter(warehouse__id=warehouse_id)
    #
    # storage_location_id = request.json.get("storage_location_id")  # warehouse.StorageLocation 已移除
    # if storage_location_id:
    #     data_query = data_query.filter(storage_location__id=storage_location_id)

    code = request.json.get("code")
    if code:
        data_query = data_query.filter(
            Q(spare_part__code__icontains=code)
            | Q(spare_part__name__icontains=code)
            | Q(spare_part__model__icontains=code)
        )

    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = data_query.order_by('-created_at')
    data_list = []
    for item in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": item.id,
            "quantity": item.quantity,
            "description": item.description,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
            "updated_at": datetime.strftime(item.updated_at, "%Y-%m-%d %H:%M:%S"),
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
        }

        # 外键字段
        if item.spare_part:
            data_i["spare_part_id"] = item.spare_part.id
            data_i["spare_part_code"] = item.spare_part.code
            data_i["spare_part_name"] = item.spare_part.name
            data_i["spare_part_model"] = item.spare_part.model
            data_i["spare_part_unit"] = item.spare_part.unit
            data_i["spare_part_price"] = item.spare_part.price
            if item.spare_part.assetcategory:
                data_i["assetcategory_id"] = item.spare_part.assetcategory.id
                data_i["assetcategory_name"] = item.spare_part.assetcategory.name
            else:
                data_i["assetcategory_id"] = None
                data_i["assetcategory_name"] = None
        else:
            data_i["spare_part_id"] = None
            data_i["spare_part_code"] = None
            data_i["spare_part_name"] = None
            data_i["spare_part_model"] = None
            data_i["spare_part_unit"] = None
            data_i["spare_part_price"] = None
            data_i["assetcategory_id"] = None
            data_i["assetcategory_name"] = None

        # if item.address:  # warehouse.Address 已移除
        #     data_i["address_id"] = item.address.id
        #     data_i["address_name"] = item.address.name
        # else:
        #     data_i["address_id"] = None
        #     data_i["address_name"] = None

        # if item.warehouse:  # warehouse.Warehouse 已移除
        #     data_i["warehouse_id"] = item.warehouse.id
        #     data_i["warehouse_name"] = item.warehouse.full_name
        #     data_i["warehouse_code"] = item.warehouse.code
        # else:
        #     data_i["warehouse_id"] = None
        #     data_i["warehouse_name"] = None
        #     data_i["warehouse_code"] = None

        # if item.storage_location:  # warehouse.StorageLocation 已移除
        #     data_i["storage_location_id"] = item.storage_location.id
        #     data_i["storage_location_name"] = item.storage_location.name
        #     data_i["storage_location_code"] = item.storage_location.code
        #     data_i["storage_location_max_capacity"] = item.storage_location.max_capacity
        #     data_i["storage_location_use_capacity"] = item.storage_location.use_capacity
        #     data_i["storage_location_remain_capacity"] = item.storage_location.ramain_capacity
        # else:
        #     data_i["storage_location_id"] = None
        #     data_i["storage_location_name"] = None
        #     data_i["storage_location_code"] = None
        #     data_i["storage_location_max_capacity"] = None
        #     data_i["storage_location_use_capacity"] = None
        #     data_i["storage_location_remain_capacity"] = None

        data_list.append(data_i)

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def spare_part_inventory_add(request):
    """手动添加备件库存"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    default_args = {
       "created_by": request.user.id
    }

    # 处理公司
    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的数据")
        else:
            default_args["company"] = request.user.company
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                default_args["company"] = company
                del request.json["company_id"]
        else:
            default_args["company"] = request.user.company

    # 处理备件
    if request.json.get("spare_part_id"):
        try:
            spare_part = SparePart.objects.get(
                id=request.json.get("spare_part_id"),
                is_delete=False
            )
        except SparePart.DoesNotExist:
            return AjaxMsg(code=406, msg="备件不存在")
        default_args["spare_part"] = spare_part
        del request.json["spare_part_id"]
    else:
        return AjaxMsg(code=406, msg="缺少参数spare_part_id")
    
    # 手动添加备件库存功能暂不可用：warehouse 模块已移除
    return AjaxMsg(code=406, msg="手动添加备件库存功能暂不可用：warehouse 模块已移除")

#     # 处理地址
#     if request.json.get("address_id"):
#         try:
#             address = Address.objects.get(
#                 id=request.json.get("address_id"),
#                 is_delete=False
#             )
#         except Address.DoesNotExist:
#             return AjaxMsg(code=406, msg="地址不存在")
#         default_args["address"] = address
#         del request.json["address_id"]
#     else:
#         default_args["address"] = None
#
#     # 处理仓库
#     if request.json.get("warehouse_id"):
#         try:
#             warehouse = Warehouse.objects.get(
#                 id=request.json.get("warehouse_id"),
#                 is_delete=False
#             )
#         except Warehouse.DoesNotExist:
#             return AjaxMsg(code=406, msg="仓库不存在")
#         if default_args["address"] is None:
#             default_args["address"] = warehouse.address
#
#         default_args["warehouse"] = warehouse
#         del request.json["warehouse_id"]
#     else:
#         default_args["warehouse"] = None
#
#     # 处理库位
#     if request.json.get("storage_location_id"):
#         try:
#             storage_location = StorageLocation.objects.get(
#                 id=request.json.get("storage_location_id"),
#                 is_delete=False
#             )
#         except StorageLocation.DoesNotExist:
#             return AjaxMsg(code=406, msg="库位不存在")
#         if default_args["warehouse"] is not None and storage_location.warehouse != default_args["warehouse"]:
#             return AjaxMsg(code=406, msg="库位不属于该仓库")
#         elif default_args["warehouse"] is None:
#             default_args["warehouse"] = storage_location.warehouse
#
#         default_args["storage_location"] = storage_location
#         del request.json["storage_location_id"]
#     else:
#         return AjaxMsg(code=406, msg="缺少参数storage_location_id")
#
#     # 检查是否已存在相同备件、相同库位的库存记录
#     try:
#         exist_obj = SparePartInventory.objects.filter(
#             spare_part=default_args["spare_part"],
#             storage_location=default_args["storage_location"],
#             is_delete=False
#         )
#         if exist_obj.exists():
#             return AjaxMsg(code=406, msg="该备件在该库位已存在库存记录")
#     except SparePartInventory.DoesNotExist:
#         pass
#
#     # 检查数量参数
#     quantity = request.json.get("quantity", 0)
#     if quantity is None or int(quantity) < 0:
#         return AjaxMsg(code=406, msg="数量必须大于等于0")
#     quantity = int(quantity)
#
#     # 检查库位容量是否足够
#     if storage_location.ramain_capacity < quantity:
#         return AjaxMsg(code=406, msg=f"库位剩余容量不足，剩余容量：{storage_location.ramain_capacity}，需要容量：{quantity}")
#
#     args = default_args | request.json
#     try:
#         with transaction.atomic():
#             # 创建备件库存记录
#             this_obj = SparePartInventory.objects.create(**args)
#             # 更新库位已用容量
#             storage_location.use_capacity += quantity
#             storage_location.save()
#
#             # 手动补充一条入库明细，保证数据一致
#             SparePartInputDetail.objects.create(
#                 company=default_args["company"],
#                 order=None,
#                 spare_part=default_args["spare_part"],
#                 warehouse=default_args["warehouse"],
#                 storage_location=default_args["storage_location"],
#                 input_quantity=quantity,
#                 input_time=datetime.now(),
#                 quantity=quantity,
#                 description="手动新增库存数据时，系统自动补充入库明细"
#             )
#         return AjaxMsg(data={"id": this_obj.id})
#     except Exception as e:
#         return AjaxMsg(code=500, msg=f"创建失败：{e}")
#
#
@require_http_methods(['POST'])
@csrf_exempt
def spare_part_inventory_edit(request):
    """备件库存编辑"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    id = request.json.get("id")
    if not id:
        return AjaxMsg(code=400, msg="缺少参数id")
    
    try:
        this_obj = SparePartInventory.objects.get(
            id=id,
            is_delete=False
        )
    except SparePartInventory.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")
    
    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的数据")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的数据")
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=406, msg="公司不存在")
            else:
                request.json["company"] = company
                del request.json["company_id"]
        else:
            request.json["company"] = this_obj.company
    
    # 处理备件
    if request.json.get("spare_part_id"):
        try:
            spare_part = SparePart.objects.get(
                id=request.json.get("spare_part_id"),
                is_delete=False
            )
        except SparePart.DoesNotExist:
            return AjaxMsg(code=406, msg="备件不存在")
        request.json["spare_part"] = spare_part
        del request.json["spare_part_id"]
    else:
        return AjaxMsg(code=406, msg="缺少参数spare_part_id")
    
    # 备件库存编辑功能暂不可用：warehouse 模块已移除
    return AjaxMsg(code=406, msg="备件库存编辑功能暂不可用：warehouse 模块已移除")

#     # 处理地址
#     if request.json.get("address_id"):
#         try:
#             address = Address.objects.get(
#                 id=request.json.get("address_id"),
#                 is_delete=False
#             )
#         except Address.DoesNotExist:
#             return AjaxMsg(code=406, msg="地址不存在")
#         request.json["address"] = address
#         del request.json["address_id"]
#     else:
#         request.json["address"] = None
#
#     # 处理仓库
#     if request.json.get("warehouse_id"):
#         try:
#             warehouse = Warehouse.objects.get(
#                 id=request.json.get("warehouse_id"),
#                 is_delete=False
#             )
#         except Warehouse.DoesNotExist:
#             return AjaxMsg(code=406, msg="仓库不存在")
#         if request.json["address"] is None:
#             request.json["address"] = warehouse.address
#         request.json["warehouse"] = warehouse
#         del request.json["warehouse_id"]
#     else:
#         request.json["warehouse"] = None
#
#     # 处理库位
#     new_storage_location = None
#     if request.json.get("storage_location_id"):
#         try:
#             new_storage_location = StorageLocation.objects.get(
#                 id=request.json.get("storage_location_id"),
#                 is_delete=False
#             )
#         except StorageLocation.DoesNotExist:
#             return AjaxMsg(code=406, msg="库位不存在")
#         if request.json["warehouse"] is not None and new_storage_location.warehouse != request.json["warehouse"]:
#             return AjaxMsg(code=406, msg="库位不属于该仓库")
#         elif request.json["warehouse"] is None:
#             request.json["warehouse"] = new_storage_location.warehouse
#         request.json["storage_location"] = new_storage_location
#         del request.json["storage_location_id"]
#
#     # 记录原始库位和数量
#     original_storage_location = this_obj.storage_location
#     original_quantity = this_obj.quantity
#
#     # 检查数量参数
#     new_quantity = request.json.get("quantity")
#     if new_quantity is not None:
#         if int(new_quantity) < 0:
#             return AjaxMsg(code=406, msg="数量必须大于等于0")
#     new_quantity = int(new_quantity)
#
#     try:
#         with transaction.atomic():
#             # 如果库位发生变化
#             if new_storage_location is not None and new_storage_location != original_storage_location:
#                 # 检查是否已存在相同备件、相同库位的库存记录
#                 try:
#                     exist_obj = SparePartInventory.objects.get(
#                         spare_part=request.json.get("spare_part", this_obj.spare_part),
#                         storage_location=new_storage_location,
#                         is_delete=False
#                     )
#                     if exist_obj.id != this_obj.id:
#                         return AjaxMsg(code=406, msg="该备件在该库位已存在库存记录")
#                 except SparePartInventory.DoesNotExist:
#                     pass
#
#                 # 检查新库位容量是否足够
#                 quantity_to_check = new_quantity if new_quantity is not None else original_quantity
#                 if new_storage_location.ramain_capacity < quantity_to_check:
#                     return AjaxMsg(code=406, msg=f"库位剩余容量不足，剩余容量：{new_storage_location.ramain_capacity}，需要容量：{quantity_to_check}")
#
#                 # 更新原始库位已用容量
#                 original_storage_location.use_capacity -= original_quantity
#                 original_storage_location.save()
#
#                 # 更新新库位已用容量
#                 quantity_to_add = new_quantity if new_quantity is not None else original_quantity
#                 new_storage_location.use_capacity += quantity_to_add
#                 new_storage_location.save()
#             # 如果库位不变，但数量变化
#             elif new_quantity is not None and new_quantity != original_quantity:
#                 quantity_diff = new_quantity - original_quantity
#                 if quantity_diff > 0:
#                     # 库存增加
#                     if original_storage_location.ramain_capacity < quantity_diff:
#                         return AjaxMsg(code=406, msg=f"库位剩余容量不足，剩余容量：{original_storage_location.ramain_capacity}，需要容量：{quantity_diff}")
#                     original_storage_location.use_capacity += quantity_diff
#                 else:
#                     # 库存减少
#                     original_storage_location.use_capacity += quantity_diff  # quantity_diff是负数
#                 original_storage_location.save()
#
#             # 获取最终使用的库位和备件
#             final_storage_location = new_storage_location if new_storage_location else this_obj.storage_location
#             final_spare_part = request.json.get("spare_part", this_obj.spare_part)
#             final_warehouse = new_storage_location.warehouse if new_storage_location else this_obj.warehouse
#
#             # 处理数量变化，添加出入库明细
#             if new_quantity is not None and new_quantity != original_quantity:
#                 if new_quantity > original_quantity:
#                     # 库存增加：新增入库明细
#                     input_quantity = new_quantity - original_quantity
#                     SparePartInputDetail.objects.create(
#                         company=this_obj.company,
#                         order=None,
#                         spare_part=final_spare_part,
#                         warehouse=final_warehouse,
#                         storage_location=final_storage_location,
#                         input_quantity=input_quantity,
#                         input_time=datetime.now(),
#                         quantity=input_quantity,
#                         description="编辑库存数据时，系统自动补充入库明细"
#                     )
#                 else:
#                     # 库存减少：新增出库明细，并从最早的入库明细中扣减
#                     output_quantity = original_quantity - new_quantity
#
#                     # 查询该备件在该库位的所有入库明细，按入库时间升序排序（最早入库的在前）
#                     input_details = SparePartInputDetail.objects.filter(
#                         spare_part=final_spare_part,
#                         storage_location=final_storage_location,
#                         quantity__gt=0  # 剩余数量大于0
#                     ).order_by('input_time')
#
#                     remaining_output = output_quantity
#                     first_input_time = None
#
#                     # 从最早的入库明细开始扣减
#                     for input_detail in input_details:
#                         if first_input_time is None:
#                             first_input_time = input_detail.input_time
#                         if remaining_output <= 0:
#                             break
#
#                         # 当前入库明细可以扣减的数量
#                         can_deduct = min(input_detail.quantity, remaining_output)
#
#                         # 更新入库明细的剩余数量
#                         input_detail.quantity -= can_deduct
#                         input_detail.save()
#
#                         # 新增出库明细
#                         SparePartOutputDetail.objects.create(
#                             company=this_obj.company,
#                             order=None,
#                             spare_part=final_spare_part,
#                             warehouse=final_warehouse,
#                             storage_location=final_storage_location,
#                             quantity=can_deduct,
#                             description="编辑库存数据时，系统自动补充出库明细",
#                             output_time=datetime.now()
#                         )
#                         remaining_output -= can_deduct
#
#                     # 扣减到最后还是入库明细数量还是不够时，再手动创建出入库明细
#                     if remaining_output > 0:
#                         input_time = first_input_time if first_input_time is not None else datetime.now()
#                         SparePartInputDetail.objects.create(
#                             company=this_obj.company,
#                             order=None,
#                             spare_part=final_spare_part,
#                             warehouse=final_warehouse,
#                             storage_location=final_storage_location,
#                             input_quantity=remaining_output,
#                             input_time=input_time,
#                             quantity=0,
#                             description="编辑库存数据时，系统自动补充入库明细"
#                         )
#                         SparePartOutputDetail.objects.create(
#                             company=this_obj.company,
#                             order=None,
#                             spare_part=final_spare_part,
#                             warehouse=final_warehouse,
#                             storage_location=final_storage_location,
#                             quantity=remaining_output,
#                             description="编辑库存数据时，系统自动补充出库明细",
#                         )
#
#             # 更新备件库存记录
#             for key, value in request.json.items():
#                 if key in ["created_at", "updated_at", "id", "created_by", "is_delete"]:
#                     continue
#                 setattr(this_obj, key, value)
#             this_obj.save()
#
#         return AjaxMsg(data={"id": this_obj.id})
#     except Exception as e:
#         return AjaxMsg(code=500, msg=f"更新失败：{e}")
#
#
@require_http_methods(['POST'])
@csrf_exempt
def spare_part_inventory_delete(request):
    """备件库存删除"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    if request.user.is_superuser:
        objs = SparePartInventory.objects.filter(
            id__in=id,
        )
    else:
        objs = SparePartInventory.objects.filter(
            id__in=id,
            company=request.user.company,
        )

    if objs.count() != len(id):
        return AjaxMsg(code=406, msg="当前用户只能删除所属公司的数据")
    
    try:
        with transaction.atomic():
            for obj in objs:
                if obj.is_delete:
                    continue
                # 减少库位已用容量（warehouse.StorageLocation 已移除）
                # if obj.storage_location:
                #     obj.storage_location.use_capacity -= obj.quantity
                #     obj.storage_location.save()
            # 软删除
            objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def spare_part_input_detail_list(request):
    """根据库存数据查询入库明细"""
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    inventory_id = request.json.get("inventory_id")
    if inventory_id is None:
        return AjaxMsg(code=400, msg="缺少参数inventory_id")
    
    try:
        inventory_obj = SparePartInventory.objects.get(
            id=inventory_id,
            is_delete=False
        )
    except SparePartInventory.DoesNotExist:
        return AjaxMsg(code=406, msg="库存数据不存在")
    if inventory_obj.company != request.user.company:
        return AjaxMsg(code=406, msg="当前用户只能查询所属公司的数据")
    
    data_query = SparePartInputDetail.objects.filter(
        spare_part=inventory_obj.spare_part,
        # storage_location=inventory_obj.storage_location,  # warehouse.StorageLocation 已移除
    )

    # 时间筛选
    start_time = request.json.get("startTime")
    end_time = request.json.get("endTime")
    if start_time:
        try:
            start_time = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            start_time = datetime.strptime(start_time, "%Y-%m-%d")
        data_query = data_query.filter(input_time__gte=start_time)
    if end_time:
        try:
            end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_time = datetime.strptime(end_time, "%Y-%m-%d")
            end_time += timedelta(days=1)
        data_query = data_query.filter(input_time__lte=end_time)

    # 剩余数量筛选
    have_remain = request.json.get("have_remain")
    if type(have_remain) == bool:
        if have_remain:
            data_query = data_query.filter(quantity__gt=0)
        else:
            data_query = data_query.filter(quantity__lte=0)

    # 供应商
    supplier_id = request.json.get("supplier_id")
    if supplier_id:
        data_query = data_query.filter(supplier__id=supplier_id)

    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = data_query.order_by('-input_time')
    data_list = []
    for item in Paginator(data_query, limit).get_page(page):
        data_i = {
            "id": item.id,
            "input_quantity": item.input_quantity,
            "quantity": item.quantity,
            "description": item.description,
            "input_time": datetime.strftime(item.input_time, "%Y-%m-%d %H:%M:%S") if item.input_time else None,
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
        }

        # 外键字段
        if item.supplier:
            data_i["supplier_id"] = item.supplier.id
            data_i["supplier_name"] = item.supplier.name
        else:
            data_i["supplier_id"] = None
            data_i["supplier_name"] = None

        if item.order:
            data_i["order_id"] = item.order.id
            data_i["order_name"] = item.order.name
            data_i["order_code"] = item.order.code
        else:
            data_i["order_id"] = None
            data_i["order_name"] = None
            data_i["order_code"] = None

        data_list.append(data_i)

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })
