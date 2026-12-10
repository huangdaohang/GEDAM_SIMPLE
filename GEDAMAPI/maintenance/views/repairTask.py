import logging

from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from baseinfo.models import AssetStatus
from assetManage.models import Asset, AssetUtilizationCompany, AssetUtilizationDepartment, AssetUtilizationWorkteam, AssetUtilizationPeople, AssetManager
from maintenance.models import *
from maintenance.signals import maintenance_task_started, maintenance_task_done
from machineManage.models import SparePartOutputDetail
from organization.models import Company, Department, Workteam, User2Workteam
from customAuth.models import User
from baseinfo.models import ValueDict, ValueDictItem
from myutils.response import AjaxMsg

logger = logging.getLogger(__name__)
from myutils.tool import check_user_is_admin


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def repair_task_list(request):
    """
    维修工单列表接口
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

    data_query = RepairTask.objects.filter(
        company=request.user.company,
        is_delete=False
    )

    is_machine = request.json.get("asset_is_machine")
    if type(is_machine) == bool:
        data_query = data_query.filter(
            asset_is_machine=is_machine
        )
    else:
        data_query = data_query.filter(
            asset_is_machine=True
        )

    # 数据可见范围控制
    has_dispatch_perm = request.user.has_perm("repairApplication.dispatch")
    has_accept_perm = request.user.has_perm("assetRepairOrder.accept") or request.user.has_perm("repairOrder.accept")

    # 管理员可见全部
    if check_user_is_admin(request.user):
        pass
    # 拥有派单或验收权限者可见全部
    elif any([has_dispatch_perm, has_accept_perm]):
        pass
    else:
        # 普通用户
        data_query = data_query.filter(
            # 指定自己执行的
            Q(excutor=request.user)
            # 指定班组执行而未指定具体执行人的，全班组所有人可见
            | Q(
                Q(excutor__isnull=True)
                & Q(
                    workteam__id__in=User2Workteam.objects.filter(
                        user=request.user
                    ).values_list("workteam__id", flat=True)
                )
            )
            # 班组管理员可见自己班组所有人的
            | Q(
                workteam__id__in=User2Workteam.objects.filter(
                    user=request.user,
                    is_admin=True
                ).values_list("workteam__id", flat=True)
            )
        )

    # 时间范围筛选
    start_time = request.json.get("startTime") or None
    end_time = request.json.get("endTime") or None
    if start_time:
        try:
            start_time = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            start_time = datetime.strptime(start_time, "%Y-%m-%d")
        data_query = data_query.filter(
            start_time__gte=start_time
        )
    if end_time:
        try:
            end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_time = datetime.strptime(end_time, "%Y-%m-%d")
            end_time += timedelta(days=1)
        data_query = data_query.filter(
            start_time__lte=end_time
        )

    # 状态筛选
    status = request.json.get("status")
    if status:
        data_query = data_query.filter(
            application_order__status=status
        )

    # 按班组筛选
    workteam_id = request.json.get("workteam_id")
    if workteam_id:
        data_query = data_query.filter(workteam_id=workteam_id)

    # 名称/编码搜索
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            name__icontains=name
        )
    code = request.json.get("code")
    if code:
        data_query = data_query.filter(
            code__icontains=code
        )

    data_query = data_query.order_by("-created_at").distinct()
    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_list = []
    order_ids = []
    task_ids = []
    for item in Paginator(data_query, limit).get_page(page):
        if item.application_order:
            order_ids.append(item.application_order.id)
        task_ids.append(item.id)
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "status": item.application_order.status if item.application_order else None,
            "application_order_id": item.application_order.id if item.application_order else None,
            "application_order_name": item.application_order.name if item.application_order else None,
            "application_order_code": item.application_order.code if item.application_order else None,
            "workteam_id": item.workteam.id if item.workteam else None,
            "workteam_name": item.workteam.name if item.workteam else None,
            "start_time": datetime.strftime(item.start_time, "%Y-%m-%d %H:%M:%S") if item.start_time else None,
            "end_time": datetime.strftime(item.end_time, "%Y-%m-%d %H:%M:%S") if item.end_time else None,
            "excutor_id": item.excutor.id if item.excutor else None,
            "excutor_name": item.excutor.nickname if item.excutor else None,
            "fault_reason": item.fault_reason,
            "solution": item.solution,
            "actual_fault_reason": item.actual_fault_reason,
            "actual_solution": item.actual_solution,
            "cost": item.cost,
            "description": item.description,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
        }
        data_list.append(data_i)

    # 待维修资产（设备）数据
    asset_query = RepairApplicationOrderDetail.objects.filter(
        application_order__id__in=order_ids,
    ).all()
    asset_dict = {}
    for item in asset_query:
        if item.application_order.id not in asset_dict:
            asset_dict[item.application_order.id] = []
        this_asset = item.asset
        if this_asset is None:
            continue
        asset_dict[item.application_order.id].append({
            "id": this_asset.id,
            "name": this_asset.name,
            "code": this_asset.code,
            "model": this_asset.model,
        })

    # 维修图片数据
    image_query = RepairTaskImage.objects.filter(
        repair_task__id__in=task_ids,
    ).all()
    image_dict = {}
    for item in image_query:
        if item.repair_task.id not in image_dict:
            image_dict[item.repair_task.id] = []
        image_dict[item.repair_task.id].append({
            "name": item.name,
            "url": item.url,
        })

    # 备件
    material_query = RepairTaskMaterial.objects.filter(
        repair_task__id__in=task_ids,
    ).all()
    material_dict = {}
    for item in material_query:
        if item.repair_task.id not in material_dict:
            material_dict[item.repair_task.id] = []
        if item.spare_part is None:
            material_i = {
                "spare_part_id": None,
                "spare_part_name": None,
                "spare_part_code": None,
                "spare_part_model": None,
                "spare_part_unit": None,
                "use_quantity": item.quantity,
                "description": item.description,
            }
        else:
            material_i = {
                "spare_part_id": item.spare_part.id,
                "spare_part_name": item.spare_part.name,
                "spare_part_code": item.spare_part.code,
                "spare_part_model": item.spare_part.model,
                "spare_part_unit": item.spare_part.unit,
                "use_quantity": item.quantity,
                "description": item.description,
            }
        
        if item.output_detail:
            material_i["id"] = item.output_detail.id
            material_i["output_time"] = datetime.strftime(item.output_detail.output_time, "%Y-%m-%d %H:%M:%S") \
                if item.output_detail.output_time else None
            material_i["quantity"] = item.output_detail.quantity
            material_i["ramain_quantity"] = item.output_detail.ramain_quantity

            if item.output_detail.order:
                material_i["order_name"] = item.output_detail.order.name
                material_i["order_code"] = item.output_detail.order.code
            else:
                material_i["order_name"] = None
                material_i["order_code"] = None

            # if item.output_detail.warehouse:  # warehouse.Warehouse 已移除
            #     material_i["warehouse_id"] = item.output_detail.warehouse.id
            #     material_i["warehouse_name"] = item.output_detail.warehouse.name
            # else:
            #     material_i["warehouse_id"] = None
            #     material_i["warehouse_name"] = None

            # if item.output_detail.storage_location:  # warehouse.StorageLocation 已移除
            #     material_i["storage_location_id"] = item.output_detail.storage_location.id
            #     material_i["storage_location_name"] = item.output_detail.storage_location.name
            # else:
            #     material_i["storage_location_id"] = None
            #     material_i["storage_location_name"] = None
        else:
            material_i["id"] = None
            material_i["output_time"] = None
            material_i["quantity"] = None
            material_i["ramain_quantity"] = None
            material_i["order_name"] = None
            material_i["order_code"] = None
            material_i["warehouse_id"] = None
            material_i["warehouse_name"] = None
            material_i["storage_location_id"] = None
            material_i["storage_location_name"] = None
            
        material_dict[item.repair_task.id].append(material_i)

    for data_i in data_list:
        data_i["machines"] = asset_dict.get(data_i["application_order_id"], [])
        data_i["images"] = image_dict.get(data_i["id"], [])
        data_i["materials"] = material_dict.get(data_i["id"], [])

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def repair_task_start(request):
    """
    开始维修工单接口
    用户只能开始excutor是自己的工单或工单的班组是自己班组但没有指定具体执行人的班组
    """
    # 获取参数
    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="工单ID不能为空")

    # 查询维修工单
    try:
        task = RepairTask.objects.get(
            id=task_id,
            company=request.user.company,
            is_delete=False
        )
    except RepairTask.DoesNotExist:
        return AjaxMsg(code=400, msg="工单不存在")

    # 权限验证：只能开始excutor是自己的工单或工单的班组是自己班组但没有指定具体执行人的班组
    # 管理员可以开始任意工单（与 execute/end 接口一致）
    if check_user_is_admin(request.user):
        pass
    elif task.excutor and task.excutor != request.user:
        return AjaxMsg(code=406, msg="该工单已指定其他执行人")
    elif not task.excutor and task.workteam:
        # 检查用户是否在该班组中
        user_in_workteam = User2Workteam.objects.filter(
            user=request.user,
            workteam=task.workteam
        ).exists()
        if not user_in_workteam:
            return AjaxMsg(code=406, msg="您不在此班组，无法开始工单")
    elif not task.workteam:
        pass

    # 检查工单是否已经开始
    if task.start_time:
        return AjaxMsg(code=406, msg="工单已经开始")

    # 查询维修日志类型字典
    try:
        log_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="maintenance_order_log_type"
        )
        log_type = ValueDictItem.objects.get(
            value_dict=log_dict,
            value="start"
        )
    except ValueDict.DoesNotExist:
        log_dict = ValueDict.objects.create(
            company=request.user.company,
            name="维保单日志类型",
            code="maintenance_order_log_type"
        )
        log_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="开始",
            value="start"
        )
    except ValueDictItem.DoesNotExist:
        log_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="maintenance_order_log_type"
        )
        log_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="开始",
            value="start"
        )

    try:
        asset_status = AssetStatus.objects.get(
            is_delete=False,
            code="repair"
        )
    except AssetStatus.DoesNotExist:
        asset_status = AssetStatus.objects.create(
            name="维修中",
            code="repair",
            status_type="system",
        )

    # 使用事务确保数据一致性
    with transaction.atomic():
        # 1. 更新维修工单的开始时间和执行人
        task.start_time = datetime.now()
        task.excutor = request.user
        task.save()

        # 2. 将工单所属的报修单状态改为"维修中"
        if task.application_order:
            task.application_order.status = "repairing"
            task.application_order.save()
        
        # 3. 将对应的资产或设备状态改为维修中
        if task.asset:
            task.asset.assetstatus = asset_status
            task.asset.save()

        # 4. 触发维保任务开始信号
        maintenance_task_started.send(
            sender=RepairTask,
            task_id=task.id,
            task_type="repair",
            executor=request.user
        )

        # 5. 添加工单日志
        RepairLog.objects.create(
            company=request.user.company,
            application_order=task.application_order,
            repair_task=task,
            operation_type=log_type,
            operate_content=f"开始维修工单：{task.name}",
            operator=request.user,
            operate_time=datetime.now()
        )

    return AjaxMsg(msg="工单开始成功")

@require_http_methods(['POST'])
@csrf_exempt
def repair_task_execute(request):
    """
    工单执行接口：更新工单执行中的数据
    可更新字段：故障原因、费用、备注、图片、物料
    """
    # 获取参数
    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="工单ID不能为空")

    # 查询维修工单
    try:
        task = RepairTask.objects.get(
            id=task_id,
            company=request.user.company,
            is_delete=False
        )
    except RepairTask.DoesNotExist:
        return AjaxMsg(code=400, msg="工单不存在")

    # 权限验证
    # 1. 管理员可以修改任意工单数据
    if check_user_is_admin(request.user):
        pass
    # 2. 当前用户是工单的执行人可以修改当前工单数据
    elif task.excutor and task.excutor == request.user:
        pass
    # 3. 当前用户是班组长，可以修改工单班组是该用户所管理的班组的所有工单
    elif task.workteam:
        user_is_workteam_leader = User2Workteam.objects.filter(
            user=request.user,
            workteam=task.workteam,
            is_admin=True
        ).exists()
        if user_is_workteam_leader:
            pass
        else:
            return AjaxMsg(code=406, msg="您没有权限修改此工单")
    else:
        return AjaxMsg(code=406, msg="您没有权限修改此工单")

    # 获取更新参数
    cost = request.json.get("cost")
    description = request.json.get("description")
    actual_fault_reason = request.json.get("actual_fault_reason")
    actual_solution = request.json.get("actual_solution")
    images = request.json.get("images", [])  # 图片路径数组
    spare_parts = request.json.get("materials", [])  # 物料数组，格式：[{"id":出库单明细ID, "spare_part_id": 物料ID, "use_quantity": 数量, "description": "描述"}]

    # 使用事务确保数据一致性
    with transaction.atomic():
        # 更新工单基本信息（实际故障原因/解决方案由维修工执行时填写）
        if cost is not None:
            task.cost = cost
        if description is not None:
            task.description = description
        if actual_fault_reason is not None:
            task.actual_fault_reason = actual_fault_reason
        if actual_solution is not None:
            task.actual_solution = actual_solution
        task.save()

        # 处理图片：先删除旧图片，再添加新图片
        RepairTaskImage.objects.filter(repair_task=task).delete()
        if images:
            for img_data in images:
                if isinstance(img_data, dict):
                    file_name = img_data.get("name")
                    file_url = img_data.get("url")
                else:
                    # 兼容旧格式，从字符串中提取文件名
                    file_name = img_data.split("/")[-1] if img_data else None
                    file_url = img_data
                RepairTaskImage.objects.create(
                    company=request.user.company,
                    repair_task=task,
                    name=file_name,
                    url=file_url
                )

        # 处理物料：对比已有物料和传入物料，智能更新
        existing_materials = RepairTaskMaterial.objects.filter(repair_task=task)
        existing_materials_dict = {}
        for material in existing_materials:
            # 以出库单明细ID为key，如果没有则使用备件ID作为备选key
            key = None
            if material.output_detail:
                key = f"output_detail_{material.output_detail.id}"
            elif material.spare_part_id:
                key = f"spare_part_{material.spare_part_id}"
            
            if key:
                existing_materials_dict[key] = material
        
        # 传入的物料数据转换为字典
        incoming_materials_dict = {}
        for part_data in spare_parts:
            key = None
            if part_data.get("id"):
                key = f"output_detail_{part_data.get('id')}"
            elif part_data.get("spare_part_id"):
                key = f"spare_part_{part_data.get('spare_part_id')}"
            
            if key:
                incoming_materials_dict[key] = part_data
        
        # 需要更新的出库单明细和数量变化
        output_detail_updates = {}
        
        # 1. 处理已有的物料
        for key, existing_material in existing_materials_dict.items():
            if key in incoming_materials_dict:
                # 物料仍然存在，检查数量是否变化
                incoming_part = incoming_materials_dict[key]
                new_quantity = incoming_part.get("use_quantity", 0)
                old_quantity = existing_material.quantity
                
                if new_quantity != old_quantity:
                    # 数量发生变化，更新物料记录
                    existing_material.quantity = new_quantity
                    existing_material.description = incoming_part.get("description")
                    existing_material.save()
                    
                    # 记录出库单明细的数量变化
                    if existing_material.output_detail:
                        if existing_material.output_detail.id not in output_detail_updates:
                            output_detail_updates[existing_material.output_detail.id] = 0
                        # 差值：新数量 - 旧数量
                        output_detail_updates[existing_material.output_detail.id] += (new_quantity - old_quantity)
                else:
                    # 数量没有变化，只更新描述
                    existing_material.description = incoming_part.get("description")
                    existing_material.save()
            else:
                # 物料不再存在，删除物料记录并加回剩余数量
                old_quantity = existing_material.quantity
                existing_material.delete()
                
                # 记录出库单明细的数量变化（加回）
                if existing_material.output_detail:
                    if existing_material.output_detail.id not in output_detail_updates:
                        output_detail_updates[existing_material.output_detail.id] = 0
                    # 差值：0 - 旧数量
                    output_detail_updates[existing_material.output_detail.id] -= old_quantity
        
        # 2. 处理新的物料
        for key, incoming_part in incoming_materials_dict.items():
            if key not in existing_materials_dict:
                # 这是新物料，创建记录
                new_material = RepairTaskMaterial.objects.create(
                    company=request.user.company,
                    repair_task=task,
                    asset=task.asset,
                    asset_is_machine=task.asset_is_machine,
                    spare_part_id=incoming_part.get("spare_part_id"),
                    output_detail_id=incoming_part.get("id"),
                    quantity=incoming_part.get("use_quantity", 0),
                    description=incoming_part.get("description")
                )
                
                # 记录出库单明细的数量变化
                if incoming_part.get("id"):
                    if incoming_part.get("id") not in output_detail_updates:
                        output_detail_updates[incoming_part.get("id")] = 0
                    # 差值：新数量 - 0
                    output_detail_updates[incoming_part.get("id")] += incoming_part.get("use_quantity", 0)
        
        # 3. 更新出库单剩余数量
        if output_detail_updates:
            for detail_id, quantity_diff in output_detail_updates.items():
                if quantity_diff != 0:
                    try:
                        detail = SparePartOutputDetail.objects.get(id=detail_id)
                        detail.ramain_quantity -= quantity_diff
                        detail.save()
                    except SparePartOutputDetail.DoesNotExist:
                        continue
            
    return AjaxMsg(msg="工单执行数据更新成功")

@require_http_methods(['POST'])
@csrf_exempt
def repair_task_end(request):
    """
    结束维修工单接口
    将工单结束并更新报修单状态为待验收
    """
    # 获取参数
    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="工单ID不能为空")

    # 查询维修工单
    try:
        task = RepairTask.objects.get(
            id=task_id,
            company=request.user.company,
            is_delete=False
        )
    except RepairTask.DoesNotExist:
        return AjaxMsg(code=400, msg="工单不存在")

    # 权限验证（与工单执行接口相同的逻辑）
    # 1. 管理员可以修改任意工单数据
    if check_user_is_admin(request.user):
        pass
    # 2. 当前用户是工单的执行人可以修改当前工单数据
    elif task.excutor and task.excutor == request.user:
        pass
    # 3. 当前用户是班组长，可以修改工单班组是该用户所管理的班组的所有工单
    elif task.workteam:
        user_is_workteam_leader = User2Workteam.objects.filter(
            user=request.user,
            workteam=task.workteam,
            is_admin=True
        ).exists()
        if user_is_workteam_leader:
            pass
        else:
            return AjaxMsg(code=406, msg="您没有权限结束此工单")
    else:
        return AjaxMsg(code=406, msg="您没有权限结束此工单")

    # 检查工单是否已经开始
    if not task.start_time:
        return AjaxMsg(code=406, msg="工单尚未开始，无法结束")

    # 检查工单是否已经结束
    if task.end_time:
        return AjaxMsg()

    # 查询维修日志类型字典
    try:
        log_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="maintenance_order_log_type"
        )
        log_type = ValueDictItem.objects.get(
            value_dict=log_dict,
            value="end"
        )
    except ValueDict.DoesNotExist:
        log_dict = ValueDict.objects.create(
            company=request.user.company,
            name="维保单日志类型",
            code="maintenance_order_log_type"
        )
        log_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="结束",
            value="end"
        )
    except ValueDictItem.DoesNotExist:
        log_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="maintenance_order_log_type"
        )
        log_type = ValueDictItem.objects.create(
            value_dict=log_dict,
            label="结束",
            value="end"
        )

    # 使用事务确保数据一致性
    with transaction.atomic():
        # 1. 更新维修工单的结束时间
        task.end_time = datetime.now()
        task.save()

        # 2. 将工单所属的报修单状态更新为"待验收"
        if task.application_order:
            task.application_order.status = "wait_accept"
            task.application_order.save()

        # 3. 触发维保任务结束信号
        maintenance_task_done.send(
            sender=RepairTask,
            task_id=task.id
        )

        # 4. 添加工单日志
        RepairLog.objects.create(
            company=request.user.company,
            application_order=task.application_order,
            repair_task=task,
            operation_type=log_type,
            operate_content=f"完成维修工单：{task.name}",
            operator=request.user,
            operate_time=datetime.now()
        )

    return AjaxMsg(msg="工单结束成功")

@require_http_methods(['POST'])
@csrf_exempt
def repair_task_accept(request):
    """
    维修工单验收接口
    创建维修验收单，根据验收结果更新报修单状态
    """
    # 获取参数
    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="工单ID不能为空")

    is_pass = request.json.get("is_pass")
    if is_pass is None:
        is_pass = True

    # 查询维修工单
    try:
        task = RepairTask.objects.get(
            id=task_id,
            company=request.user.company,
            is_delete=False
        )
    except RepairTask.DoesNotExist:
        return AjaxMsg(code=400, msg="工单不存在")

    # 检查工单是否已经结束
    if not task.end_time:
        return AjaxMsg(code=406, msg="工单尚未结束，无法验收")

    # 检查是否已经验收过
    existing_acceptance = RepairAcceptanceOrder.objects.filter(
        repair_task=task,
        is_delete=False
    ).exists()
    if existing_acceptance:
        return AjaxMsg(code=406, msg="该工单已经验收过")

    # 获取其他参数
    repair_result_id = request.json.get("repair_result_id")
    actual_fault_reason = request.json.get("actual_fault_reason")
    actual_solution = request.json.get("actual_solution")
    acceptance_person_id = request.json.get("acceptance_person_id") or request.user.id
    actual_cost = request.json.get("actual_cost", 0)
    description = request.json.get("description")
    images = request.json.get("images", [])  # 验收图片路径数组

    # 验证维修结果
    repair_result = None
    if repair_result_id:
        try:
            repair_result = ValueDictItem.objects.get(
                id=repair_result_id,
            )
        except ValueDictItem.DoesNotExist:
            return AjaxMsg(code=406, msg="维修结果不存在")

    # 查询维修日志类型字典
    try:
        log_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="maintenance_order_log_type"
        )
        if is_pass:
            log_type = ValueDictItem.objects.get(
                value_dict=log_dict,
                value="done"
            )
        else:
            log_type = ValueDictItem.objects.get(
                value_dict=log_dict,
                value="accept_not_pass"
            )
    except ValueDict.DoesNotExist:
        log_dict = ValueDict.objects.create(
            company=request.user.company,
            name="维保单日志类型",
            code="maintenance_order_log_type"
        )
        if is_pass:
            log_type = ValueDictItem.objects.create(
                value_dict=log_dict,
                label="完成",
                value="done"
            )
        else:
            log_type = ValueDictItem.objects.create(
                value_dict=log_dict,
                label="验收未通过",
                value="accept_not_pass"
            )
    except ValueDictItem.DoesNotExist:
        log_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="maintenance_order_log_type"
        )
        if is_pass:
            log_type = ValueDictItem.objects.create(
                value_dict=log_dict,
                label="完成",
                value="done"
            )
        else:
            log_type = ValueDictItem.objects.create(
                value_dict=log_dict,
                label="验收未通过",
                value="accept_not_pass"
            )

    this_asset = task.asset
    if is_pass:
        # 维修完成后恢复资产状态
        if this_asset:
            # 如果资产有人使用，资产状态取使用中，否则取空闲
            if any([this_asset.utilizer_is_company, this_asset.utilizer_is_dep, this_asset.utilizer_is_workteam, this_asset.utilizer_is_people]):
                try:
                    asset_status = AssetStatus.objects.get(
                        is_delete=False,
                        code="using"
                    )
                except AssetStatus.DoesNotExist:
                    asset_status = AssetStatus.objects.create(
                        name="使用中",
                        code="using",
                        status_type="system",
                    )
            else:
                try:
                    asset_status = AssetStatus.objects.get(
                        is_delete=False,
                        code="idle"
                    )
                except AssetStatus.DoesNotExist:
                    asset_status = AssetStatus.objects.create(
                        name="空闲",
                        code="idle",
                        status_type="system",
                    )
        else:
            asset_status = None
    else:
        asset_status = None

    # 使用事务确保数据一致性
    with transaction.atomic():
        # 1. 创建维修验收单
        acceptance_order = RepairAcceptanceOrder.objects.create(
            company=request.user.company,
            application_order=task.application_order,
            repair_task=task,
            is_pass=is_pass,
            repair_result=repair_result,
            acceptance_time=datetime.now(),
            acceptance_person_id=acceptance_person_id,
            actual_fault_reason=actual_fault_reason,
            actual_solution=actual_solution,
            actual_cost=actual_cost,
            description=description
        )

        # 2. 创建验收单图片
        if images:
            for img_data in images:
                if isinstance(img_data, dict):
                    file_name = img_data.get("name")
                    file_url = img_data.get("url")
                else:
                    # 兼容旧格式，从字符串中提取文件名
                    file_name = img_data.split("/")[-1] if img_data else None
                    file_url = img_data
                RepairAcceptanceOrderImage.objects.create(
                    company=request.user.company,
                    application_order=task.application_order,
                    acceptance_order=acceptance_order,
                    name=file_name,
                    url=file_url
                )

        # 3. 根据验收结果更新报修单状态
        if task.application_order:
            if is_pass:
                task.application_order.status = "done"
                task.application_order.actual_done_time = task.end_time
                task.application_order.save()

                # 验收通过：将该报修单对应的 AI 诊断记录知识状态改为"已验证"
                updated = RepairAIDiagnosis.objects.filter(
                    is_adopted=True,
                    application_order=task.application_order
                ).update(knowledge_status="verified")
                if updated:
                    logger.info(
                        f"工单验收通过：报修单 {task.application_order.code} "
                        f"的 AI 诊断记录知识状态已更新为已验证"
                    )
                    # 新验证的诊断数据 → 异步同步向量到 Chroma
                    try:
                        from maintenance.tasks import sync_chroma_embeddings
                        transaction.on_commit(
                            lambda: sync_chroma_embeddings.delay()
                        )
                    except Exception as e:
                        logger.error(f"触发 Chroma 同步任务失败：{e}")
            else:
                task.application_order.status = "accept_not_pass"
                task.application_order.save()
        
        # 4. 更新资产状态
        if is_pass:
            this_asset.assetstatus = asset_status
            this_asset.save()

        # 5. 添加工单日志
        log_content = f"验收维修工单：{task.name}"
        if is_pass:
            log_content += "（通过）"
        else:
            log_content += "（未通过）"
        RepairLog.objects.create(
            company=request.user.company,
            application_order=task.application_order,
            repair_task=task,
            operation_type=log_type,
            operate_content=log_content,
            operator=request.user,
            operate_time=datetime.now()
        )

    return AjaxMsg()

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def repair_task_logs(request):
    """
    根据维修工单ID获取维修日志接口
    """
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="工单ID不能为空")

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    # 查询维修工单
    try:
        task = RepairTask.objects.get(
            id=task_id,
            company=request.user.company,
            is_delete=False
        )
    except RepairTask.DoesNotExist:
        return AjaxMsg(code=400, msg="工单不存在")

    # 查询该工单的日志
    log_query = RepairLog.objects.filter(
        Q(company=request.user.company)
        & Q(application_order=task.application_order)
        & Q(
            Q(repair_task=task)
            | Q(repair_task__isnull=True)
        )
    ).order_by("-operate_time")
    data_count = log_query.count()

    # 组装返回数据
    data_list = []
    for log in Paginator(log_query, limit).get_page(page):
        log_data = {
            "id": log.id,
            "operation_type_id": log.operation_type.id if log.operation_type else None,
            "operation_type_label": log.operation_type.label if log.operation_type else None,
            "operation_type_value": log.operation_type.value if log.operation_type else None,
            "operate_content": log.operate_content,
            "operator_id": log.operator.id if log.operator else None,
            "operator_name": log.operator.nickname if log.operator else None,
            "operate_time": datetime.strftime(log.operate_time, "%Y-%m-%d %H:%M:%S") if log.operate_time else None,
            "description": log.description,
        }
        data_list.append(log_data)

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def repair_task_get_logs_by_asset(request):
    """
    根据资产ID获取维修日志接口
    """
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    asset_id = request.json.get("id")
    if not asset_id:
        return AjaxMsg(code=400, msg="资产ID不能为空")

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    # 通过资产ID查询相关的报修单明细
    from assetManage.models import Asset
    
    # 验证资产是否存在
    try:
        asset = Asset.objects.get(
            id=asset_id,
            company=request.user.company,
            is_delete=False
        )
    except Asset.DoesNotExist:
        return AjaxMsg(code=406, msg="资产不存在")

    # 查询该资产的报修单明细
    application_order_details = RepairApplicationOrderDetail.objects.filter(
        company=request.user.company,
        asset=asset
    )

    if not application_order_details.exists():
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    # 获取报修单ID列表
    application_order_ids = application_order_details.values_list(
        "application_order__id", flat=True
    )

    # 查询这些报修单的日志
    log_query = RepairLog.objects.filter(
        company=request.user.company,
        application_order__id__in=application_order_ids
    ).order_by("-operate_time")

    data_count = log_query.count()
    # 组装返回数据
    data_list = []
    for log in Paginator(log_query, limit).get_page(page):
        log_data = {
            "id": log.id,
            "application_order_id": log.application_order.id if log.application_order else None,
            "application_order_name": log.application_order.name if log.application_order else None,
            "application_order_code": log.application_order.code if log.application_order else None,
            "repair_task_id": log.repair_task.id if log.repair_task else None,
            "repair_task_name": log.repair_task.name if log.repair_task else None,
            "operation_type_id": log.operation_type.id if log.operation_type else None,
            "operation_type_label": log.operation_type.label if log.operation_type else None,
            "operation_type_value": log.operation_type.value if log.operation_type else None,
            "operate_content": log.operate_content,
            "operator_id": log.operator.id if log.operator else None,
            "operator_name": log.operator.nickname if log.operator else None,
            "operate_time": datetime.strftime(log.operate_time, "%Y-%m-%d %H:%M:%S") if log.operate_time else None,
            "description": log.description,
        }
        data_list.append(log_data)

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def repair_task_detail_info(request):
    """
    维修工单详细信息接口
    根据工单ID返回完整信息，包括报修单数据、维修资产数据、工单信息、物料数据、验收单信息
    """
    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="工单ID不能为空")

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="未登录")

    # 查询维修工单
    try:
        task = RepairTask.objects.get(
            id=task_id,
            company=request.user.company,
            is_delete=False
        )
    except RepairTask.DoesNotExist:
        return AjaxMsg(code=400, msg="工单不存在")
    
    result = {
        # 维修工单基本信息
        "task": {
            "id": task.id,
            "name": task.name,
            "code": task.code,
            "workteam_id": task.workteam.id if task.workteam else None,
            "workteam_name": task.workteam.name if task.workteam else None,
            "start_time": datetime.strftime(task.start_time, "%Y-%m-%d %H:%M:%S") if task.start_time else None,
            "end_time": datetime.strftime(task.end_time, "%Y-%m-%d %H:%M:%S") if task.end_time else None,
            "excutor_id": task.excutor.id if task.excutor else None,
            "excutor_name": task.excutor.nickname if task.excutor else None,
            "fault_reason": task.fault_reason,
            "solution": task.solution,
            "actual_fault_reason": task.actual_fault_reason,
            "actual_solution": task.actual_solution,
            "cost": task.cost,
            "description": task.description,
            "created_at": datetime.strftime(task.created_at, "%Y-%m-%d %H:%M:%S") if task.created_at else None,
        },
    }

    # 报修单信息
    if task.application_order:
        result["application_order"] = {
            "id": task.application_order.id,
            # "approval_title": task.application_order.approval.title if task.application_order.approval else None,  # flow.ApprovalRecord 已移除
            "emergency_degree_id": task.application_order.emergency_degree.id if task.application_order.emergency_degree else None,
            "emergency_degree_name": task.application_order.emergency_degree.name if task.application_order.emergency_degree else None,
            "fault_category_id": task.application_order.fault_category.id if task.application_order.fault_category else None,
            "fault_category_name": task.application_order.fault_category.name if task.application_order.fault_category else None,
            "repair_method_id": task.application_order.repair_method.id if task.application_order.repair_method else None,
            "repair_method_label": task.application_order.repair_method.label if task.application_order.repair_method else None,
            "flow_initiator_id": task.application_order.flow_initiator.id if task.application_order.flow_initiator else None,
            "flow_initiator_name": task.application_order.flow_initiator.nickname if task.application_order.flow_initiator else None,
            "application_organ_id": task.application_order.application_organ_id,
            "plan_done_time": datetime.strftime(task.application_order.plan_done_time, "%Y-%m-%d %H:%M:%S") if task.application_order.plan_done_time else None,
            "description": task.application_order.description,
        }
        if task.application_order.application_organ_type == "company":
            try:
                org_query = Company.objects.get(id=task.application_order.application_organ_id)
                result["application_order"]["application_organ_name"] = org_query.name
            except Company.DoesNotExist:
                result["application_order"]["application_organ_name"] = "未知"
        elif task.application_order.application_organ_type == "department":
            try:
                org_query = Department.objects.get(id=task.application_order.application_organ_id)
                result["application_order"]["application_organ_name"] = org_query.name
            except Department.DoesNotExist:
                result["application_order"]["application_organ_name"] = "未知"
        elif task.application_order.application_organ_type == "workteam":
            try:
                org_query = Workteam.objects.filter(id=task.application_order.application_organ_id).first()
                result["application_order"]["application_organ_name"] = org_query.name if org_query else "未知"
            except Workteam.DoesNotExist:
                result["application_order"]["application_organ_name"] = "未知"
        else:
            result["application_order"]["application_organ_name"] = "未知"
    else:
        result["application_order"] = {}

    # 资产信息查询
    asset_ids = RepairApplicationOrderDetail.objects.filter(
        application_order=task.application_order
    ).values_list("asset_id", flat=True).distinct()

    asset_query = Asset.objects.filter(
        id__in=asset_ids,
        company=request.user.company,
    ).all()
    utilization_comp_query = AssetUtilizationCompany.objects.filter(
        asset__id__in=asset_ids,
        is_ing=True
    ).all()
    utilization_comp_dict = {}
    for item in utilization_comp_query:
        if item.company is None:
            continue
        if item.asset_id not in utilization_comp_dict:
            utilization_comp_dict[item.asset_id] = []
        utilization_comp_dict[item.asset_id].append({
            "id": item.company.id,
            "name": item.company.name,
            "type": "company"
        })
    utilization_dep_query = AssetUtilizationDepartment.objects.filter(
        asset__id__in=asset_ids,
        is_ing=True
    ).all()
    utilization_dep_dict = {}
    for item in utilization_dep_query:
        if item.department is None:
            continue
        if item.asset_id not in utilization_dep_dict:
            utilization_dep_dict[item.asset_id] = []
        utilization_dep_dict[item.asset_id].append({
            "id": item.department.id,
            "name": item.department.name,
            "type": "department"
        })
    utilization_wkt_query = AssetUtilizationWorkteam.objects.filter(
        asset__id__in=asset_ids,
        is_ing=True
    ).all()
    utilization_wkt_dict = {}
    for item in utilization_wkt_query:
        if item.workteam is None:
            continue
        if item.asset_id not in utilization_wkt_dict:
            utilization_wkt_dict[item.asset_id] = []
        utilization_wkt_dict[item.asset_id].append({
            "id": item.workteam.id,
            "name": item.workteam.name,
            "type": "workteam"
        })
    utilization_user_query = AssetUtilizationPeople.objects.filter(
        asset__id__in=asset_ids,
        is_ing=True
    ).all()
    utilization_user_dict = {}
    for item in utilization_user_query:
        if item.user is None:
            continue
        if item.asset_id not in utilization_user_dict:
            utilization_user_dict[item.asset_id] = []
        utilization_user_dict[item.asset_id].append({
            "id": item.user.id,
            "name": item.user.nickname
        })

    manager_query = AssetManager.objects.filter(
        asset__id__in=asset_ids,
    ).all()
    manager_dict = {}
    for item in manager_query:
        if item.manager is None:
            continue
        if item.asset_id not in manager_dict:
            manager_dict[item.asset_id] = []
        manager_dict[item.asset_id].append({
            "id": item.manager.id,
            "name": item.manager.nickname
        })

    # 组装资产数据
    asset_list = []
    for asset in asset_query:
        utilization_organ = []
        if asset.utilizer_is_company:
            utilization_organ.extend(utilization_comp_dict.get(asset.id, []))
        if asset.utilizer_is_dep:
            utilization_organ.extend(utilization_dep_dict.get(asset.id, []))
        if asset.utilizer_is_workteam:
            utilization_organ.extend(utilization_wkt_dict.get(asset.id, []))
        
        asset_i = {
            "id": asset.id,
            "name": asset.name,
            "code": asset.code,
            "model": asset.model,
            "sequence_number": asset.sequence_number,
            "assetstatus_id": asset.assetstatus.id if asset.assetstatus else None,
            "assetstatus_name": asset.assetstatus.name if asset.assetstatus else None,
            "assetcategory_id": asset.assetcategory.id if asset.assetcategory else None,
            "assetcategory_name": asset.assetcategory.name if asset.assetcategory else None,
            "asset_value_level": asset.asset_value_level,
            "utilization_organ":utilization_organ,
            "managers": manager_dict.get(asset.id, []),
            "utilization_people": utilization_user_dict.get(asset.id, []),
            # "address_id": asset.address.id if asset.address else None,  # warehouse 模块已移除
            # "address_name": asset.address.name if asset.address else None,  # warehouse 模块已移除
            "detail_address": asset.detail_address,
        }
        asset_list.append(asset_i)
    result["assets"] = asset_list

    # 查询工单使用的物料
    materials = RepairTaskMaterial.objects.filter(
        company=request.user.company,
        repair_task=task
    )

    # 组装物料数据
    material_list = []
    for material in materials:
        material_list.append({
            "id": material.id,
            "spare_part_id": material.spare_part.id if material.spare_part else None,
            "spare_part_name": material.spare_part.name if material.spare_part else None,
            "spare_part_code": material.spare_part.code if material.spare_part else None,
            "spare_part_model": material.spare_part.model if material.spare_part else None,
            "spare_part_unit": material.spare_part.unit if material.spare_part else None,
            "quantity": material.quantity,
            "description": material.description,
        })
    result["spare_parts"] = material_list

    # 查询验收单信息
    acceptance_order = RepairAcceptanceOrder.objects.filter(
        company=request.user.company,
        repair_task=task,
        is_delete=False
    ).first()

    # 组装验收单数据
    if acceptance_order:
        result["acceptance_order"] = {
            "id": acceptance_order.id,
            "is_pass": acceptance_order.is_pass,
            "repair_result_id": acceptance_order.repair_result.id if acceptance_order.repair_result else None,
            "repair_result_label": acceptance_order.repair_result.label if acceptance_order.repair_result else None,
            "acceptance_time": datetime.strftime(acceptance_order.acceptance_time, "%Y-%m-%d %H:%M:%S") if acceptance_order.acceptance_time else None,
            "acceptance_person_id": acceptance_order.acceptance_person.id if acceptance_order.acceptance_person else None,
            "acceptance_person_name": acceptance_order.acceptance_person.nickname if acceptance_order.acceptance_person else None,
            "actual_fault_reason": acceptance_order.actual_fault_reason,
            "actual_solution": acceptance_order.actual_solution,
            "actual_cost": acceptance_order.actual_cost,
            "description": acceptance_order.description
        }
    else:
        result["acceptance_order"] = {}

    return AjaxMsg(data=result)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def repair_task_get_acceptance_order(request):
    """
    根据工单ID获取最后一次验收单数据接口
    一个工单可能对应多个验收单，只返回最后一次验收单数据
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    task_id = request.json.get("id")
    if not task_id:
        return AjaxMsg(code=400, msg="工单ID不能为空")

    # 查询维修工单
    try:
        task = RepairTask.objects.get(
            id=task_id,
            company=request.user.company,
            is_delete=False
        )
    except RepairTask.DoesNotExist:
        return AjaxMsg(code=406, msg="工单不存在")

    # 查询最后一次验收单（按验收时间倒序排列）
    acceptance_order = RepairAcceptanceOrder.objects.filter(
        company=request.user.company,
        repair_task=task,
        is_delete=False
    ).order_by("-acceptance_time").first()

    if not acceptance_order:
        return AjaxMsg(data={})

    # 查询验收单图片
    acceptance_images = RepairAcceptanceOrderImage.objects.filter(
        company=request.user.company,
        acceptance_order=acceptance_order
    ).all()

    # 组装验收单数据
    result = {
        "id": acceptance_order.id,
        "is_pass": acceptance_order.is_pass,
        "repair_result_id": acceptance_order.repair_result.id if acceptance_order.repair_result else None,
        "repair_result_label": acceptance_order.repair_result.label if acceptance_order.repair_result else None,
        "task_end_time": datetime.strftime(acceptance_order.repair_task.end_time, "%Y-%m-%d %H:%M:%S") if acceptance_order.repair_task.end_time else None,
        "acceptance_time": datetime.strftime(acceptance_order.acceptance_time, "%Y-%m-%d %H:%M:%S") if acceptance_order.acceptance_time else None,
        "acceptance_person_id": acceptance_order.acceptance_person.id if acceptance_order.acceptance_person else None,
        "acceptance_person_name": acceptance_order.acceptance_person.nickname if acceptance_order.acceptance_person else None,
        "actual_fault_reason": acceptance_order.actual_fault_reason,
        "actual_solution": acceptance_order.actual_solution,
        "actual_cost": acceptance_order.actual_cost,
        "description": acceptance_order.description,
        "images": [{"name": img.name, "url": img.url} for img in acceptance_images]
    }

    return AjaxMsg(data=result)