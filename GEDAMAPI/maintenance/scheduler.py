import atexit
import logging
from datetime import datetime
from maintenance.models import *
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from myutils.about_maintenance_tools import generate_all_maintenance_task

logger = logging.getLogger(__name__)


# # 定时任务调度器
# class MaintenanceScheduler:
#     def __init__(self, start_time=None):
#         self.scheduler = BackgroundScheduler()
#         if not start_time:
#             now = datetime.now()
#             start_time = datetime(year=now.year, month=now.month, day=now.day, hour=0, minute=0, second=0)
#         self.start_time = start_time

#     def auto_generate_maintenance_task(self):
#         """
#         根据维保计划生成新维保工单
#         """
#         asyncio.run(generate_all_maintenance_task())

#     def __call__(self):
#         self.scheduler.add_job(
#             self.auto_generate_maintenance_task,
#             IntervalTrigger(days=1, start_date=self.start_time)
#         )
        
#         self.scheduler.start()
#         # 确保在 Django 进程终止时关闭调度器
#         atexit.register(lambda: self.scheduler.shutdown())

def auto_generate_maintenance_task():
    """
    根据维保计划生成新维保工单
    """
    try:
        logger.info(f"开始执行自动生成维保任务，时间：{datetime.now()}")
        generate_all_maintenance_task()
        logger.info(f"自动生成维保任务执行完成，时间：{datetime.now()}")
    except Exception as e:
        logger.error(f"自动生成维保任务执行失败：{e}")
        raise

# 使用 CronTrigger 确保每天早上6点固定执行
scheduler = BackgroundScheduler()
scheduler.add_job(
    auto_generate_maintenance_task,
    CronTrigger(hour=6, minute=0),
    misfire_grace_time=3600,  # 允许错过1小时内仍执行
    coalesce=True,  # 如果多次执行错过，只执行一次
    max_instances=1,  # 防止重复执行
    id='auto_generate_maintenance_task',
    name='自动生成维保任务'
)
scheduler.start()
logger.info(f"定时任务调度器已启动，将在每天早上6点执行自动生成维保任务")

# 确保在 Django 进程终止时关闭调度器
atexit.register(lambda: scheduler.shutdown())