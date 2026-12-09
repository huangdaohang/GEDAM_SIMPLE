import os

from celery import Celery

# 设置 Django 配置模块（必须在加载 celery 前设置）
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'GEDAMAPI.settings')

app = Celery('GEDAMAPI')

# 从 Django settings 中读取 CELERY_ 前缀的配置
app.config_from_object('django.conf:settings', namespace='CELERY')

# 自动发现各应用下的 tasks.py
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
