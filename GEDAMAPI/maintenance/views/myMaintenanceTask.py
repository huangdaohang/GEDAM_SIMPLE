from datetime import datetime
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from maintenance.models import *
from myutils.response import AjaxMsg


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def my_maintenance_task_list(request):
    """
    获取我的维保任务列表
    """
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_query = MyMaintenanceTask.objects.filter(
        company=request.user.company,
        user=request.user,
    )

    status = request.json.get("status")
    if status:
        data_query = data_query.filter(status=status)
    
    is_done = request.json.get("is_done")
    if type(is_done) == bool:
        if is_done:
            data_query = data_query.filter(
                status="done"
            )
        else:
            data_query = data_query.filter(
                status__in=["wait", "ing"]
            )

    task_name = request.json.get("task_name")
    if task_name:
        data_query = data_query.filter(
            task_name__icontains=task_name
        )

    data_query = data_query.order_by("-start_time").distinct()
    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })
    
    data_list = []
    for item in Paginator(data_query, limit).get_page(page):
        data_list.append({
            "task_id": item.task_id,
            "task_name": item.task_name,
            "task_type": item.task_type,
            "start_time": datetime.strftime(item.start_time, "%Y-%m-%d %H:%M:%S") \
                if item.start_time else None,
            "end_time": datetime.strftime(item.end_time, "%Y-%m-%d %H:%M:%S") \
                if item.end_time else None,
            "actual_start_time": datetime.strftime(item.actual_start_time, "%Y-%m-%d %H:%M:%S") \
                if item.actual_start_time else None,
            "actual_end_time": datetime.strftime(item.actual_end_time, "%Y-%m-%d %H:%M:%S") \
                if item.actual_end_time else None,
            "status": item.status,
            "description": item.description
        })

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })