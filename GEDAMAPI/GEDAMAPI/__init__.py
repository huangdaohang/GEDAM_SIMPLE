# MySQL 驱动补丁：使用 PyMySQL 替代 mysqlclient
import pymysql

pymysql.install_as_MySQLdb()

# Celery 应用（确保 Django 启动时 celery app 始终被加载）
from .celery import app as celery_app

__all__ = ('celery_app',)
