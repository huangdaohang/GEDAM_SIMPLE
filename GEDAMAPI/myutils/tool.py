import os
from uuid import uuid4
from datetime import datetime
from django.conf import settings


# 生成id
def generate_id():
    return uuid4().hex

def check_user_is_admin(user):
    if user.is_superuser:
        return True
    count = user.roles.filter(
        is_delete=False,
        is_admin=True
    ).count()
    return count > 0

def ext_temp_file_path(fileName):
    """建立临时文件路径"""
    monthdir = datetime.strftime(datetime.now(), "%Y-%m")
    if not os.path.exists(settings.MEDIA_ROOT):
        os.path.makedirs(settings.MEDIA_ROOT)
    tmpdir = os.path.join(settings.MEDIA_ROOT, monthdir)
    if not os.path.exists(tmpdir):
        os.makedirs(tmpdir)
    file_path = os.path.join(tmpdir, fileName)
    return file_path