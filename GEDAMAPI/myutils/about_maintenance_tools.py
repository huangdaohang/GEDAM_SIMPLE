import logging
from datetime import datetime, timedelta
from calendar import monthrange
from concurrent.futures import ThreadPoolExecutor, as_completed
from django.db.models import Q, Max
from django.db import transaction
from maintenance.models import *
from baseinfo.models import CalenderHoliday
from organization.models import User2Workteam
from myutils.tool import generate_id
from myutils.about_data_tools import get_holidays_by_company


logger = logging.getLogger(__name__)

def compute_next_date(this_date ,cycle_type, cycle_value):
    """计算下一次任务的时间"""
    if cycle_type == 4:
        next_date = this_date + timedelta(years=cycle_value)
    elif cycle_type == 3:
        if this_date.month + cycle_value < 12:
            next_year = this_date.year
            next_month = this_date.month + cycle_value
        else:
            next_year = this_date.year + 1
            next_month = this_date.month + cycle_value - 12
        this_next_last = monthrange(this_date.year,this_date.month)[1]
        next_month_last = monthrange(next_year,next_month)[1]
        if this_date.day >= 28:
            offset = this_next_last - this_date.day
            next_day = next_month_last- offset
        else:
            next_day = this_date.day
        next_date = datetime(next_year, next_month, next_day, this_date.hour, this_date.minute, this_date.second)
    elif cycle_type == 2:
        next_date = this_date + timedelta(weeks=cycle_value)
    else:
        next_date = this_date + timedelta(days=cycle_value)
    return next_date

def update_inspection_task(plan):
    """
    更新巡检任务
    根据计划编辑后的数据更新这个计划下最近的一个还没开始执行的任务
    这个函数在遇到调休或其他能影响到任务执行的时候都有可能被调用
    """
    if not plan or not plan.id:
        return
    
    try:
        # 查找该计划下最近的一个还没开始执行的任务
        task = InspectionTask.objects.filter(
            plan=plan,
            status="wait",
            is_delete=False
        ).order_by('start_time').first()
        
        if not task:
            print(f"巡检计划 {plan.id} 下没有待执行的巡检任务")
            return
        
        plan_points = InspectionPlanPoint.objects.filter(
            plan=plan
        ).order_by('sequence')
        
        # 更新任务信息
        task.name = f"{plan.name}-{task.start_time.strftime('%Y-%m-%d')}"
        task.total_count = plan_points.count()
        task.is_sequence = plan.is_sequence
        task.workteam = plan.workteam
        task.lead_time = plan.lead_time
        task.outtime_handle = plan.outtime_handle

        # 如果计划下的任务一次都还没执行，有修改了first_start_time，则任务开始时间随之修改
        if not plan.last_execute_time and plan.first_start_time:
            task.start_time = plan.first_start_time

        # 更新任务结束时间
        if task.start_time:
            task.end_time = task.start_time + timedelta(hours=plan.use_time)

        task.save()
        
        # 更新任务点位
        InspectionTaskPoint.objects.filter(
            task=task,
        ).delete()
        # 重新创建待检点位
        for plan_point in plan_points:
            task_point = InspectionTaskPoint.objects.create(
                company=plan.company,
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
                    company=plan.company,
                    task_point=task_point,
                    item=item,
                    execute_value=item.default_value,
                )
        
        print(f"成功更新巡检任务：{task.id}，对应计划：{plan.id}")
    except Exception as e:
        print(f"更新巡检任务失败：{e}")
        raise Exception(f"更新巡检任务失败：{e}")
    
def update_inspection_task_time_func(this_wait_task, holidays):
    """更新具体某个巡检任务的时间"""
    this_plan = this_wait_task.plan
    # 如果这个任务一次都还没执行，就用首次执行的时间比对是否在新的节假日范围内
    if not this_plan.last_execute_time:
        next_time = this_plan.next_execute_time
    # 如果这个任务已经执行过，就用上次执行的时间计算出新的下一次执行时间再比对
    else:
        next_time = compute_next_date(this_plan.last_execute_time, this_plan.cycle_type, this_plan.cycle_value)
    # 如果下一次执行时间在节假日范围内，就向后顺延
    while next_time.date() in holidays:
        next_time += timedelta(days=1)
    try:
        with transaction.atomic():
            this_wait_task.start_time = next_time
            this_wait_task.end_time = next_time + timedelta(hours=this_plan.use_time)
            this_wait_task.save()

            this_plan.next_execute_time = next_time
            this_plan.save()
        return
    except Exception as e:
        print(f"巡检计划{this_plan.name}更新任务时间失败：{e}")
    
def update_inspection_task_time_schedule(wait_tasks, holidays):
    """使用多线程并发执行任务时间更新"""
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [
            executor.submit(update_inspection_task_time_func, wait_task, holidays)
            for wait_task in wait_tasks
        ]
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                logger.error(f"更新巡检任务时间失败：{e}")
    
def update_tasktime_after_adjust(company, rest_dates, work_dates):
    """根据调休情况更新巡检任务时间"""
    
    all_date = rest_dates + work_dates
    min_date = min(all_date)

    # 查询需要更新的计划
    inspect_plan_query = InspectionPlan.objects.filter(
        company=company,
        enabled=True,
        next_execute_time__gte=min_date,
    )
    if inspect_plan_query.count() <= 0:
        return
    
    wait_tasks = InspectionTask.objects.filter(
        plan__in=inspect_plan_query,
        is_done=False,
    ).all()
    holidays = CalenderHoliday.objects.filter(
        company=company,
        date__gte=min_date,
    ).values_list("date", flat=True)

    update_inspection_task_time_schedule(wait_tasks, holidays)

def update_maintenance_task(plan):
    """
    更新保养任务
    根据计划编辑后的数据更新这个计划下最近的一个还没开始执行的任务
    这个函数在遇到调休或其他能影响到任务执行的时候都有可能被调用
    """
    if not plan or not plan.id:
        return
    
    try:
        # 查找该计划下最近的一个还没开始执行的任务
        task = MaintenanceTask.objects.filter(
            plan=plan,
            status="wait",
            is_delete=False
        ).order_by('start_time').first()
        
        if not task:
            print(f"保养计划 {plan.id} 下没有待执行的保养任务")
            return
        
        plan_machines = MaintenancePlanMachine.objects.filter(
            plan=plan,
            machine__isnull=False
        )
        
        plan_items = MaintenancePlanItem.objects.filter(
            plan=plan
        ).select_related('item')
        item_count = plan_items.count()
        
        # 更新任务信息
        task.name = f"{plan.name}-{task.start_time.strftime('%Y-%m-%d')}" \
            if task.start_time else f"{plan.name}"

        # 如果计划下的任务一次都还没执行，有修改了first_start_time，则任务开始时间随之修改
        if not plan.last_execute_time and plan.first_start_time:
            task.start_time = plan.first_start_time

        # 更新任务结束时间
        if task.start_time:
            task.end_time = task.start_time + timedelta(hours=plan.use_time)

        task.save()
        
        # 更新任务设备
        MaintenanceTaskMachine.objects.filter(
            task=task,
        ).delete()
        
        # 重新创建任务设备
        for plan_machine in plan_machines:
            task_machine = MaintenanceTaskMachine.objects.create(
                company=plan.company,
                task=task,
                name=f"{task.name}-{plan_machine.machine.name}",
                code=generate_id(),
                machine=plan_machine.machine,
                lead_time=plan.lead_time,
                use_time=plan.use_time,
                outtime_handle=plan.outtime_handle,
                status="wait",
                maintenance_type=plan.maintenance_type,
                start_time=task.start_time,
                end_time=task.end_time,
                total_count=item_count,
                wait_count=item_count,
                workteam=plan.workteam
            )

            # 为每个设备创建保养项
            for plan_item in plan_items:
                MaintenanceTaskMachineItem.objects.create(
                    company=plan.company,
                    task_machine=task_machine,
                    item=plan_item.item,
                    status="wait",
                )
        
        print(f"成功更新保养任务：{task.id}，对应计划：{plan.id}")
    except Exception as e:
        print(f"更新保养任务失败：{e}")
        raise Exception(f"更新保养任务失败：{e}")
    
def generate_maintenance_task_by_plan(filter_time, holidays, weekends):
    """
    查找所有有效的保养计划，生成新的保养工单
    有效的判断标准：
    1、计划的有效期截止时间为空，或小于filter_time
    2、计划的启用状态为True
    """
    plan_query = MaintenancePlan.objects.filter(
        Q(is_delete=False)
        & Q(enabled=True)
        & Q(start_time__lte=filter_time)
        & Q(
            Q(end_time__isnull=True)
            | Q(end_time__gte=filter_time)
        )
        & Q(next_execute_time__isnull=False)
        & Q(next_execute_time__lte=filter_time)
    )
    plan_ids = [plan.id for plan in plan_query]
    # 取所有计划下最后一次任务的开始时间
    max_task_time = MaintenanceTask.objects.filter(
        plan_id__in=plan_ids,
        is_delete=False
    ).values("plan__id").annotate(
        max_time=Max("start_time")
    ).values(
        "plan__id", "max_time"
    ).all()
    last_task_dict = {
        task["plan__id"]: task["max_time"] for task in max_task_time
    }

    for plan in plan_query:
        # 查看计划最近一次执行时间，没有先跳过，等待手动创建或修改计划
        last_time = last_task_dict.get(plan.id) or plan.last_execute_time or plan.first_start_time
        if not last_time:
            continue
        if last_time.date() > filter_time.date():
            continue

        # 计算下一个执行时间，遇节假日顺延
        this_holidays = holidays.get(plan.company.id, []) if plan.company else  weekends
        next_time = compute_next_date(last_time, plan.cycle_type, plan.cycle_value)
        while True:
            if next_time.date() in this_holidays:
                next_time += timedelta(days=1)
            else:
                break

        # try:
        with transaction.atomic():
            plan_machines = MaintenancePlanMachine.objects.filter(
                plan=plan,
                machine__isnull=False
            )
            plan_items = MaintenancePlanItem.objects.filter(
                plan=plan,
                item__isnull=False
            )
            item_count = plan_items.count()

            # 创建任务
            task = MaintenanceTask.objects.create(
                company=plan.company,
                plan=plan,
                name=f"{plan.name}-{next_time.strftime('%Y-%m-%d')}",
                code=generate_id(),
                status="wait",
                start_time=next_time,
                end_time=next_time + timedelta(hours=plan.use_time),
            )
            for plan_machine in plan_machines:
                # 任务设备
                task_machine = MaintenanceTaskMachine.objects.create(
                    company=plan.company,
                    task=task,
                    name=f"{task.name}-{plan_machine.machine.name}",
                    code=generate_id(),
                    machine=plan_machine.machine,
                    lead_time=plan.lead_time,
                    use_time=plan.use_time,
                    outtime_handle=plan.outtime_handle,
                    status="wait",
                    maintenance_type=plan.maintenance_type,
                    start_time=task.start_time,
                    end_time=task.end_time,
                    total_count=item_count,
                    wait_count=item_count,
                    workteam=plan.workteam,
                    description=plan.description,
                    created_by=plan.created_by,
                )
                # 设备保养项
                for plan_item in plan_items:
                    MaintenanceTaskMachineItem.objects.create(
                        company=plan.company,
                        task_machine=task_machine,
                        item=plan_item.item,
                        status="wait",
                    )
                
                # 添加mytask数据
                workteam_users = User2Workteam.objects.filter(workteam=plan.workteam)
                for user2workteam in workteam_users:
                    MyMaintenanceTask.objects.create(
                        company=plan.company,
                        user=user2workteam.user,
                        task_id=task_machine.id,
                        task_type="maintenance",
                        task_name=task_machine.name,
                        start_time=task_machine.start_time,
                        end_time=task_machine.end_time,
                        status="wait",
                        description=task_machine.description
                    )
        # except Exception as e:
        #     logger.error(f"生成保养工单失败，计划id：{plan.id}，错误信息：{e}")
        #     continue

def generate_inspection_task_by_plan(filter_time, holidays, weekends):
    """
    查找所有有效巡检计划，生成新的巡检工单
    有效的判断标准：
    1、计划的有效期截止时间为空，或小于filter_time
    2、计划的启用状态为True
    """
    plan_query = InspectionPlan.objects.filter(
        Q(is_delete=False)
        & Q(enabled=True)
        & Q(start_time__lte=filter_time)
        & Q(
            Q(end_time__isnull=True)
            | Q(end_time__gte=filter_time)
        )
        & Q(next_execute_time__isnull=False)
        & Q(next_execute_time__lte=filter_time)
    ).all()
    plan_ids = [plan.id for plan in plan_query]
    # 取所有计划下最后一次任务的开始时间
    max_task_time = InspectionTask.objects.filter(
        plan_id__in=plan_ids,
        is_delete=False
    ).values("plan__id").annotate(
        max_time=Max("start_time")
    ).values(
        "plan__id", "max_time"
    ).all()
    last_task_dict = {
        task["plan__id"]: task["max_time"] for task in max_task_time
    }

    for plan in plan_query:
        # 查看计划最近一次执行时间，没有先跳过，等待手动创建或修改计划
        last_time = last_task_dict.get(plan.id) or plan.last_execute_time or plan.first_start_time
        if not last_time:
            continue
        if last_time.date() > filter_time.date():
            continue
        
        # 计算下一个执行时间，遇节假日顺延
        this_holidays = holidays.get(plan.company.id, []) if plan.company else weekends
        next_time = compute_next_date(last_time, plan.cycle_type, plan.cycle_value)
        while True:
            if next_time.date() in this_holidays:
                next_time += timedelta(days=1)
            else:
                break

        # try:
        with transaction.atomic():
            plan_points = InspectionPlanPoint.objects.filter(
                plan=plan,
            ).order_by('sequence')
            # 创建任务
            task = InspectionTask.objects.create(
                company=plan.company,
                plan=plan,
                name=f"{plan.name}-{next_time.strftime('%Y-%m-%d')}",
                code=generate_id(),
                status="wait",
                start_time=next_time,
                end_time=next_time + timedelta(hours=plan.use_time),
                total_count=plan_points.count(),
                is_sequence=plan.is_sequence,
                have_missed=False,
                lead_time=plan.lead_time,
                outtime_handle=plan.outtime_handle,
                actual_use_time=0,
                created_by=plan.created_by,
                workteam=plan.workteam,
            )

            # 创建巡检任务点位和巡检项
            for plan_point in plan_points:
                task_point = InspectionTaskPoint.objects.create(
                    company=plan.company,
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
                        company=plan.company,
                        task_point=task_point,
                        item=item,
                        execute_value=item.widget_default_value
                    )

            # 添加mytask数据
            workteam_users = User2Workteam.objects.filter(workteam=task.workteam)
            for user2workteam in workteam_users:
                MyMaintenanceTask.objects.create(
                    company=plan.company,
                    user=user2workteam.user,
                    task_id=task.id,
                    task_type="inspection",
                    task_name=task.name,
                    start_time=task.start_time,
                    end_time=task.end_time,
                    status="wait",
                    description=task.description
                )
        # except Exception as e:
        #     logger.error(f"生成巡检工单失败，计划id：{plan.id}，错误信息：{e}")
        #     continue
    
def generate_all_maintenance_task():
    """
    查看所有类型的计划，生成最新的工单
    """
    now = datetime.now()
    today = datetime(now.year, now.month, now.day)
    holidays, weekends = get_holidays_by_company(today.year)
   
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(generate_maintenance_task_by_plan, today, holidays, weekends),
            executor.submit(generate_inspection_task_by_plan, today, holidays, weekends),
        ]
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                logger.error(f"生成工单失败：{e}")
                raise