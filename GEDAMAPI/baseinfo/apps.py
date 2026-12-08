from django.apps import AppConfig


class BaseinfoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "baseinfo"
    verbose_name = "基础信息"

    def ready(self):
        # 导入信号处理器
        import baseinfo.signals
