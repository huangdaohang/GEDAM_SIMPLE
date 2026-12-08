from django.apps import AppConfig


class MachinemanageConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "machineManage"
    verbose_name = "设备管理"

    def ready(self):
        # 信号处理器已随 flow/warehouse 模块一并移除
        pass