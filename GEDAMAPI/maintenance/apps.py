from django.apps import AppConfig


class MaintenanceConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "maintenance"
    verbose_name = "维保计划"

    def ready(self):
        # 导入信号处理器
        import maintenance.signals
        # 导入定时任务
        import maintenance.scheduler
