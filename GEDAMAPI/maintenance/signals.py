import json
import logging
from datetime import datetime, timedelta, date
from django.dispatch import receiver, Signal
from django.db import transaction
from django.db.models.signals import post_save, pre_delete
from baseinfo.models import ValueDict, ValueDictItem, AssetStatus, CalenderHoliday
from baseinfo.signals import holiday_adjust_signal
from assetManage.models import Asset, AssetLog
from organization.models import Company, Department, Workteam, User2Workteam
from maintenance.models import *
from myutils.minio_helper import obj_helper
from myutils.tool import generate_id
from myutils.about_maintenance_tools import *


logger = logging.getLogger(__name__)


# ################ 信号定义 ################
# 定义巡检异常信号
inspection_fault_signal = Signal()

# 定义维保任务信号
maintenance_task_created = Signal()
maintenance_task_started = Signal()
maintenance_task_cancel = Signal()
maintenance_task_done = Signal()
maintenance_task_deleted = Signal()
maintenance_task_edited = Signal()



# ################ 巡检计划增删改查 ################
@receiver(post_save, sender=InspectionPlan)
def create_inspection_plan_task(sender, instance, created, **kwargs):
    """
    监听巡检计划创建信号
    如果计划的enabled为true，就根据first_start_time创建首个巡检工单
    """
    if not created:
        return
    
    if not instance.enabled:
        return
    
    if not instance.first_start_time:
        logger.warning(f"巡检计划 {instance.id} 启用但未设置首次开始时间，跳过创建巡检任务")
        return
    
    try:
        with transaction.atomic():
            # 根据巡检计划创建巡检任务点位
            plan_points = InspectionPlanPoint.objects.filter(
                plan=instance,
            ).order_by('sequence')

            # 创建巡检任务
            task = InspectionTask.objects.create(
                company=instance.company,
                plan=instance,
                name=f"{instance.name}-{instance.first_start_time.strftime('%Y-%m-%d')}",
                code=generate_id(),
                status="wait",
                start_time=instance.first_start_time,
                end_time=instance.first_start_time + timedelta(hours=instance.use_time),
                total_count=plan_points.count(),
                is_sequence=instance.is_sequence,
                have_missed=False,
                lead_time=instance.lead_time,
                outtime_handle=instance.outtime_handle,
                actual_use_time=0,
                created_by=instance.created_by,
                workteam=instance.workteam,
            )

            # 触发维保任务创建信号
            maintenance_task_created.send(
                sender=InspectionTask,
                task_type="inspection",
                task_id=task.id,
                task_name=task.name,
                company=task.company,
                workteam=task.workteam,
                execute_user=instance.excutor,
                start_time=task.start_time,
                end_time=task.end_time,
                description=task.description,
            )

            for plan_point in plan_points:
                task_point = InspectionTaskPoint.objects.create(
                    company=instance.company,
                    task=task,
                    point=plan_point.point,
                    machine=plan_point.point.machine,
                    sequence=plan_point.sequence,
                    status="wait",
                    is_done=False,
                    is_fault=False,
                )

                for item in plan_point.point.items.all():
                    InspectionTaskPointItem.objects.create(
                        company=instance.company,
                        task_point=task_point,
                        item=item,
                        execute_value=item.widget_default_value
                    )
            
            logger.info(f"成功创建巡检任务：{task.id}，对应计划：{instance.id}")
    except Exception as e:
        logger.error(f"创建巡检任务失败：{e}")
        raise Exception(f"创建巡检任务失败：{e}")

@receiver(post_save, sender=InspectionPlan)
def update_inspection_plan_task(sender, instance, **kwargs):
    """
    监听巡检计划编辑信号
    调用更新巡检任务的函数
    """
    # 只在编辑时触发，不重复触发创建时的逻辑
    if instance.created_at == instance.updated_at:
        return

    if not instance.enabled:
        return

    try:
        with transaction.atomic():
            update_inspection_task(instance)
    except Exception as e:
        logger.error(f"巡检计划编辑后更新任务失败：{e}")
        raise Exception(f"巡检计划编辑后更新任务失败：{e}")

@receiver(pre_delete, sender=InspectionPlan)
def delete_inspection_plan_tasks(sender, instance, **kwargs):
    """
    监听巡检计划删除信号
    同步删除这个计划下所有还没开始执行的巡检任务及相关数据
    """
    try:
        with transaction.atomic():
            # 查找该计划下所有还没开始执行的任务
            pending_tasks = InspectionTask.objects.filter(
                plan=instance,
                status="wait",
                is_delete=False
            )
            task_count = pending_tasks.count()

            # 触发取消信号和删除信号
            for task in pending_tasks:
                maintenance_task_cancel.send(
                    sender=InspectionTask,
                    task_id=task.id
                )
                # 触发删除信号，删除对应的MyMaintenanceTask记录
                maintenance_task_deleted.send(
                    sender=InspectionTask,
                    task_id=task.id
                )

            pending_tasks.update(is_delete=True)

            logger.info(f"成功删除巡检计划 {instance.id} 下的 {task_count} 个待执行任务")
    except Exception as e:
        logger.error(f"删除巡检计划任务失败：{e}")
        raise Exception(f"删除巡检计划任务失败：{e}")

@receiver(holiday_adjust_signal)
def handle_holiday_adjust(sender, company, rest_dates, work_dates, **kwargs):
    """
    监听调休信号
    查询所有还没有执行的任务，对比任务的开始时间所在日期有没有变成节假日的
    如果有，就将任务开始和结束时间顺延到节假日之后的第一个工作日
    """
    update_tasktime_after_adjust(company, rest_dates, work_dates)

# ################ 巡检异常记录 ################
@receiver(inspection_fault_signal)
def create_inspection_fault_record(sender, task_point, **kwargs):
    """
    监听巡检异常信号
    当巡检任务执行接口提交的巡检点状态为异常时，创建对应的巡检异常数据记录
    """
    try:
        with transaction.atomic():
            # 检查是否已经存在该任务点位的异常记录
            existing_record = InspectionFaultRecord.objects.filter(
                task=task_point.task,
                point=task_point.point,
                machine=task_point.machine,
                status="wait"
            ).first()
            
            if existing_record:
                # 如果已存在待处理的异常记录，更新描述信息
                existing_record.description = task_point.result
                existing_record.handle_method = task_point.handle_method
                existing_record.save()
                logger.info(f"更新巡检异常记录：{existing_record.id}")
            else:
                # 创建新的异常记录
                InspectionFaultRecord.objects.create(
                    company=task_point.company,
                    name=f"{task_point.task.name}-{task_point.point.name}异常",
                    code=generate_id(),
                    task=task_point.task,
                    point=task_point.point,
                    machine=task_point.machine,
                    status="wait",
                    fault_time=task_point.execute_time,
                    content=f"创建巡检异常记录：任务{task_point.task.id}，点位{task_point.point.id}",
                    handle_method=task_point.handle_method,
                    description=task_point.result
                )
                logger.info(f"创建巡检异常记录：任务{task_point.task.id}，点位{task_point.point.id}")
    except Exception as e:
        logger.error(f"创建巡检异常记录失败：{e}")
        raise Exception(f"创建巡检异常记录失败：{e}")

# ################ 保养计划增删改查 ################
@receiver(post_save, sender=MaintenancePlan)
def create_maintenance_plan_task(sender, instance, created, **kwargs):
    """
    监听保养计划创建信号
    如果计划的enabled为true，就根据first_start_time创建首个保养任务
    """
    if not created:
        return
    
    if not instance.enabled:
        return
    
    if not instance.first_start_time:
        logger.warning(f"保养计划 {instance.id} 启用但未设置首次开始时间，跳过创建保养任务")
        return
    
    try:
        with transaction.atomic():
            # 获取保养计划设备
            plan_machines = MaintenancePlanMachine.objects.filter(
                plan=instance,
                machine__isnull=False,
            )
            
            # 获取保养计划项
            plan_items = MaintenancePlanItem.objects.filter(
                plan=instance,
                item__isnull=False,
                item__enabled=True
            ).select_related('item')
            item_count = plan_items.count()

            # 创建保养任务
            task = MaintenanceTask.objects.create(
                company=instance.company,
                plan=instance,
                name=f"{instance.name}-{instance.first_start_time.strftime('%Y-%m-%d')}",
                code=generate_id(),
                start_time=instance.first_start_time,
                end_time=instance.first_start_time + timedelta(hours=instance.use_time),
                status="wait",
            )
            
            # 创建保养任务设备
            for plan_machine in plan_machines:
                task_machine = MaintenanceTaskMachine.objects.create(
                    company=instance.company,
                    task=task,
                    name=f"{task.name}-{plan_machine.machine.name}",
                    code=generate_id(),
                    machine=plan_machine.machine,
                    lead_time=instance.lead_time,
                    use_time=instance.use_time,
                    outtime_handle=instance.outtime_handle,
                    status="wait",
                    maintenance_type=instance.maintenance_type,
                    start_time=task.start_time,
                    end_time=task.end_time,
                    total_count=item_count,
                    wait_count=item_count,
                    workteam=instance.workteam,
                    description=instance.description,
                    created_by=instance.created_by,
                )

                # 触发维保任务创建信号
                maintenance_task_created.send(
                    sender=MaintenanceTaskMachine,
                    task_type="maintenance",
                    task_id=task_machine.id,
                    task_name=task_machine.name,
                    company=instance.company,
                    workteam=task_machine.workteam,
                    execute_user=None,
                    start_time=task_machine.start_time,
                    end_time=task_machine.end_time,
                    description=task_machine.description,
                )

                # 为每个设备创建保养项
                for plan_item in plan_items:
                    MaintenanceTaskMachineItem.objects.create(
                        company=instance.company,
                        task_machine=task_machine,
                        item=plan_item.item,
                        status="wait",
                    )
            
            logger.info(f"成功创建保养任务：{task.id}，对应计划：{instance.id}")
    except Exception as e:
        logger.error(f"创建保养任务失败：{e}")
        raise Exception(f"创建保养任务失败：{e}")

@receiver(post_save, sender=MaintenancePlan)
def update_maintenance_plan_task(sender, instance, **kwargs):
    """
    监听保养计划编辑信号
    调用更新保养任务的函数
    """
    # 只在编辑时触发，不重复触发创建时的逻辑
    if instance.created_at == instance.updated_at:
        return

    if not instance.enabled:
        return

    # try:
    with transaction.atomic():
        update_maintenance_task(instance)
    # except Exception as e:
    #     logger.error(f"保养计划编辑后更新任务失败：{e}")
    #     raise Exception(f"保养计划编辑后更新任务失败：{e}")

@receiver(pre_delete, sender=MaintenancePlan)
def delete_maintenance_plan_tasks(sender, instance, **kwargs):
    """
    监听保养计划删除信号
    同步删除这个计划下所有还没开始执行的保养任务及相关数据
    """
    try:
        with transaction.atomic():
            # 查找该计划下所有还没开始执行的任务
            pending_tasks = MaintenanceTask.objects.filter(
                plan=instance,
                status="wait",
                is_delete=False
            )
            pending_task_machines = MaintenanceTaskMachine.objects.filter(
                task__in=pending_tasks,
                status="wait",
            )
            task_count = pending_task_machines.count()

            # 触发取消信号和删除信号
            for task_machine in pending_task_machines:
                maintenance_task_cancel.send(
                    sender=MaintenanceTaskMachine,
                    task_id=task_machine.id
                )
                # 触发删除信号，删除对应的MyMaintenanceTask记录
                maintenance_task_deleted.send(
                    sender=MaintenanceTaskMachine,
                    task_id=task_machine.id
                )

            pending_task_machines.update(is_delete=True)
            pending_tasks.update(is_delete=True)

            logger.info(f"成功删除保养计划 {instance.id} 下的 {task_count} 个待执行任务")
    except Exception as e:
        logger.error(f"删除保养计划任务失败：{e}")
        raise Exception(f"删除保养计划任务失败：{e}")

# ################ 我的维保任务数据增删改查 ################
@receiver(maintenance_task_created)
def create_mymaintenancetask_record(sender, task_type, task_id, task_name, company, workteam, execute_user, start_time, end_time, description, **kwargs):
    """
    监听维保任务创建信号
    根据任务的执行人或班组下的所有人为他们创建MyMaintenanceTask记录
    """
    try:
        with transaction.atomic():
            # 为执行人创建MyMaintenanceTask记录
            if execute_user:
                MyMaintenanceTask.objects.create(
                    company=company,
                    user=execute_user,
                    task_id=str(task_id),
                    task_type=task_type,
                    task_name=task_name,
                    start_time=start_time,
                    end_time=end_time,
                    status="wait",
                    description=description
                )
                logger.info(f"为执行人{execute_user.id}创建维保任务记录：{task_id}")
            else:
                # 如果没有执行人，为班组下的所有人创建MyMaintenanceTask记录
                if workteam:
                    workteam_users = User2Workteam.objects.filter(workteam=workteam)
                    for user2workteam in workteam_users:
                        MyMaintenanceTask.objects.create(
                            company=company,
                            user=user2workteam.user,
                            task_id=str(task_id),
                            task_type=task_type,
                            task_name=task_name,
                            start_time=start_time,
                            end_time=end_time,
                            status="wait",
                            description=description
                        )
                    logger.info(f"为班组{workteam.id}下的{workteam_users.count()}个用户创建维保任务记录：{task_id}")
    except Exception as e:
        logger.error(f"创建维保任务记录失败：{e}")
        raise Exception(f"创建维保任务记录失败：{e}")
    
@receiver(maintenance_task_edited)
def update_mymaintenancetask_executor(sender, task_type, task_id, task_name, company, workteam, execute_user, start_time, end_time, description, **kwargs):
    """
    监听维保任务编辑信号
    更新MyMaintenanceTask记录的执行人
    """
    try:
        with transaction.atomic():
            MyMaintenanceTask.objects.filter(
                task_id=str(task_id)
            ).delete()
            if execute_user:
                MyMaintenanceTask.objects.create(
                    company=company,
                    user=execute_user,
                    task_id=str(task_id),
                    task_type=task_type,
                    task_name=task_name,
                    start_time=start_time,
                    end_time=end_time,
                    status="wait",
                    description=description
                )
                logger.info(f"为执行人{execute_user.id}创建维保任务记录：{task_id}")
            else:
                # 如果没有执行人，为班组下的所有人创建MyMaintenanceTask记录
                if workteam:
                    workteam_users = User2Workteam.objects.filter(workteam=workteam)
                    for user2workteam in workteam_users:
                        MyMaintenanceTask.objects.create(
                            company=company,
                            user=user2workteam.user,
                            task_id=str(task_id),
                            task_type=task_type,
                            task_name=task_name,
                            start_time=start_time,
                            end_time=end_time,
                            status="wait",
                            description=description
                        )
                    logger.info(f"为班组{workteam.id}下的{workteam_users.count()}个用户创建维保任务记录：{task_id}")
    except Exception as e:
        logger.error(f"维保记录更新执行人记录失败：{e}")
        raise Exception(f"维保记录更新执行人记录失败：{e}")

@receiver(maintenance_task_started)
def update_mymaintenancetask_status_ing(sender, task_id, task_type, executor, **kwargs):
    """
    监听维保任务开始信号
    更新MyMaintenanceTask记录的状态为"进行中"
    """
    try:
        with transaction.atomic():
            MyMaintenanceTask.objects.filter(task_id=str(task_id)).update(
                status="ing",
                actual_start_time=datetime.now()
            )
            if task_type == "repair":
                # 任务创建时仅指定班组没有指定具体执行人的，此处将同一任务同班组其他人的数据删掉，避免后续重复统计
                MyMaintenanceTask.objects.filter(task_id=str(task_id)).exclude(user=executor).delete()
            logger.info(f"更新维保任务{task_id}状态为进行中")
    except Exception as e:
        logger.error(f"更新维保任务状态失败：{e}")
        raise Exception(f"更新维保任务状态失败：{e}")

@receiver(maintenance_task_cancel)
def update_mymaintenancetask_status_cancel(sender, task_id, **kwargs):
    """
    监听维保任务取消信号
    更新MyMaintenanceTask记录的状态为"取消"
    """
    try:
        with transaction.atomic():
            MyMaintenanceTask.objects.filter(task_id=str(task_id)).update(status="cancel")
            logger.info(f"更新维保任务{task_id}状态为取消")
    except Exception as e:
        logger.error(f"更新维保任务状态失败：{e}")
        raise Exception(f"更新维保任务状态失败：{e}")

@receiver(maintenance_task_done)
def update_mymaintenancetask_status_done(sender, task_id, **kwargs):
    """
    监听维保任务结束信号
    更新MyMaintenanceTask记录的状态为"完成"
    """
    try:
        with transaction.atomic():
            MyMaintenanceTask.objects.filter(task_id=str(task_id)).update(
                status="done",
                actual_end_time=datetime.now()
            )
            logger.info(f"更新维保任务{task_id}状态为完成")
    except Exception as e:
        logger.error(f"更新维保任务状态失败：{e}")
        raise Exception(f"更新维保任务状态失败：{e}")

@receiver(maintenance_task_deleted)
def delete_mymaintenancetask_record(sender, task_id, **kwargs):
    """
    监听维保任务删除信号
    删除对应的MyMaintenanceTask记录
    """
    try:
        with transaction.atomic():
            deleted_count = MyMaintenanceTask.objects.filter(task_id=str(task_id)).delete()
            logger.info(f"删除维保任务{task_id}对应的{deleted_count[0]}条MyMaintenanceTask记录")
    except Exception as e:
        logger.error(f"删除维保任务记录失败：{e}")
        raise Exception(f"删除维保任务记录失败：{e}")

@receiver(post_save, sender=RepairApplicationOrder)
def trigger_ai_repair_draft_task(sender, instance, created, **kwargs):
    """
    监听报修单保存信号，以下两种情况进入诊断流程：
    1. 新的报修单首次创建（提交）时
    2. 已存在且尚未派单（no_distribution）的报修单被修改保存时（新诊断结果直接覆盖旧结果）

    诊断流程（未选择故障原因时）：
    - 先检索已有故障原因数据（Chroma fault_reason 集合）
    - 再检索已验证的 AI 诊断知识（Chroma verified_diagnosis 集合 + 型号粗筛）
    - 检索未命中时，才触发 get_ai_diagnosis_opinion 任务调用 AI 大模型推理

    例外：
    - 报修单故障原因外键已有值（故障清晰可知）：不诊断，并删除已有的 AI 诊断记录
    - 已派单的报修单修改不再进入诊断流程
    """
    if not created and instance.status != "no_distribution":
        # 已派单的报修单修改不再触发 AI 诊断
        return

    # 故障原因已有值：故障清晰可知，无需 AI 诊断，删除已有的 AI 诊断记录
    if instance.fault_reason is not None:
        deleted, _ = RepairAIDiagnosis.objects.filter(
            application_order=instance
        ).delete()
        if deleted:
            logger.info(
                f"报修单 {instance.code} 已选择故障原因，删除已有 AI 诊断记录 {deleted} 条，不触发诊断"
            )
        else:
            logger.info(f"报修单 {instance.code} 已选择故障原因，无需 AI 诊断")
        return

    def _do_retrieval():
        """
        事务提交后执行检索：
        此时报修单及其设备明细均已落库（新建报修单时明细在报修单之后创建），
        保证设备名称/型号参与检索（型号粗筛依赖明细数据）
        """
        try:
            from maintenance.tasks import get_ai_diagnosis_opinion
            from myutils.vector_retrieval import (
                get_fault_reason_by_retrieval,
                retrieve_verified_diagnosis_for_order,
            )

            # 组装设备名称与型号（多设备拼接去重）
            details = RepairApplicationOrderDetail.objects.filter(
                application_order=instance
            ).select_related("asset")
            names = list(dict.fromkeys(
                d.asset.name for d in details if d.asset and d.asset.name
            ))
            models = list(dict.fromkeys(
                d.asset.model for d in details if d.asset and d.asset.model
            ))
            machine_name = "、".join(names) if names else None
            machine_model = "、".join(models) if models else None

            query_text = instance.description or machine_name or ""
            source_type = None
            source_id = None
            fault_reason_text = None
            fault_category_text = None
            solution_text = None
            hit_score = 0.0

            # 1. 先检索已有故障原因数据
            fault_reason_obj, score = get_fault_reason_by_retrieval(query_text)
            if fault_reason_obj is not None:
                source_type = "fault_reason"
                source_id = str(fault_reason_obj.id)
                fault_reason_text = fault_reason_obj.content or fault_reason_obj.name
                fault_category_text = (
                    fault_reason_obj.fault_category.name
                    if fault_reason_obj.fault_category else None
                )
                solution_text = fault_reason_obj.solution
                hit_score = score
                logger.info(
                    f"报修单 {instance.code} 命中已有故障原因"
                    f"（{fault_reason_obj.code}，相似度 {score:.3f}），无需调用大模型"
                )
            else:
                # 2. 再检索已验证的 AI 诊断知识
                retrieved, diag_score = retrieve_verified_diagnosis_for_order(
                    instance, machine_name, machine_model
                )
                if retrieved is not None:
                    source_type = "verified_diagnosis"
                    source_id = str(retrieved.id)
                    fault_reason_text = retrieved.fault_reason
                    fault_category_text = retrieved.fault_category
                    solution_text = retrieved.solution
                    hit_score = diag_score
                    logger.info(
                        f"报修单 {instance.code} 命中已验证历史诊断（来源 {retrieved.id}），无需调用大模型"
                    )

            # 检索命中：写入检索命中记录（不创建/覆盖诊断记录）
            if fault_reason_text is not None:
                RepairRetrievalRecord.objects.create(
                    company=instance.company,
                    application_order=instance,
                    query_text=query_text[:500] if query_text else None,
                    machine_name=machine_name,
                    machine_model=machine_model,
                    source_type=source_type,
                    source_id=source_id,
                    fault_reason=fault_reason_text,
                    fault_category=fault_category_text,
                    solution=solution_text,
                    similarity=hit_score,
                )
                return

            # 检索未命中：触发 AI 大模型推理任务
            get_ai_diagnosis_opinion.delay(str(instance.id))
            logger.info(f"已触发AI诊断任务：报修单 {instance.code}（{'新建' if created else '修改'}）")
        except Exception as e:
            # 检索异常（broker 不可用、向量化失败等）不影响报修单保存流程
            logger.error(f"触发AI诊断任务失败（报修单 {instance.code}）：{e}")

    try:
        transaction.on_commit(_do_retrieval)
    except Exception as e:
        logger.error(f"注册检索回调失败（报修单 {instance.code}）：{e}")
