"""
baseinfo模块信号定义
"""
from django.dispatch import Signal

# 调休信号：当节假日调休接口成功执行后触发
holiday_adjust_signal = Signal()