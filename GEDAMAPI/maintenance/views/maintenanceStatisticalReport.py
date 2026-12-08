import pandas as pd
from datetime import datetime, timedelta
from django.views.decorators.cache import cache_page
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from maintenance.models import *
from myutils.response import AjaxMsg
from myutils.about_data_tools import get_panel_add_trend_by_month


@require_http_methods(['GET', 'POST'])
@csrf_exempt
@cache_page(3600)
def maintenance_statistic_report_task(request):
    """
    数据统计分析-保养统计：工单状态、新增趋势
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    now = datetime.now()
    last_year = now - timedelta(days=365)
    data_query = MaintenanceTaskMachine.objects.filter(
        company=request.user.company,
        is_delete=False,
        start_time__gte=last_year
    ).values(
        "id",
        "status",
        "start_time",
    )
    df_data = pd.DataFrame(data_query, columns=[
        "id",
        "status",
        "start_time",
    ])

    result = {
        "status_count": {
            "total_count": 0,
            "wait": 0,
            "ing": 0,
            "done": 0,
        },
        "add_trend": []
    }
    df_data.drop_duplicates(subset="id", inplace=True)
    if df_data.empty:
        return AjaxMsg(data=result)
    
    # 不同工单状态数量统计
    total_count = df_data.shape[0]
    result["status_count"]["total_count"] = total_count
    df_status = df_data.groupby("status")["id"].count().reset_index()
    for row in df_status.itertuples():
        result["status_count"][row.status] = row.id
    
    # 工单新增趋势
    add_trend = get_panel_add_trend_by_month(df_data, "start_time")
    result["add_trend"] = add_trend.to_dict(orient="records")

    return AjaxMsg(data=result)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
@cache_page(3600)
def maintenance_statistic_report_last_machines(request):
    """
    数据统计分析-保养统计：最近保养设备
    """
    limit = request.json.get("limit") or 30
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    data_query = MaintenanceTaskMachine.objects.filter(
        company=request.user.company,
        is_delete=False,
        status="done",
    ).order_by("-actual_start_time")

    data_list = [
        {
            "name": item.name,
            "machine_id": item.machine_id,
            "machine_name": item.machine.name,
            "actual_start_time": datetime.strftime(item.actual_start_time, "%Y-%m-%d %H:%M:%S") \
                if item.actual_start_time else None,
            "actual_end_time": datetime.strftime(item.actual_end_time, "%Y-%m-%d %H:%M:%S") \
                if item.actual_end_time else None,
            "cost": float(item.cost) if item.cost else None,
            "total_count": item.total_count,
            "wait_count": item.wait_count,
            "execute_user_id": item.execute_user.id if item.execute_user else None,
            "execute_user_name": item.execute_user.nickname if item.execute_user else None,
        }
        for item in Paginator(data_query, limit).get_page(1)
    ]

    return AjaxMsg(data=data_list)