from django.apps import AppConfig


class AssetmanageConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "assetManage"
    verbose_name = "资产管理"

    def ready(self):
        # 信号处理器已随 flow/warehouse 模块一并移除
        pass
