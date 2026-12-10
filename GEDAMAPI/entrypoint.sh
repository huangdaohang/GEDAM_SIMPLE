#!/bin/sh
# 容器启动入口：确保迁移可用后执行传入命令
# （仓库不提交迁移文件，首次启动从模型生成；已存在时幂等跳过）
set -e

echo ">>> 生成迁移文件（如不存在）..."
python manage.py makemigrations --noinput

echo ">>> 应用数据库迁移..."
python manage.py migrate --noinput

exec "$@"
