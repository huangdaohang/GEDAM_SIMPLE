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
def repair_statistic_report_task(request):
    """
    数据统计分析-维修统计：工单状态、新增趋势
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    now = datetime.now()
    last_year = now - timedelta(days=365)
    data_query = RepairApplicationOrder.objects.filter(
        company=request.user.company,
        is_delete=False,
        asset_is_machine=True,
        # approval__status="pass",  # flow.ApprovalRecord 已移除
        plan_done_time__gte=last_year
    ).exclude(
        status="no_distribution"
    ).values(
        "id",
        "status",
        "plan_done_time"
    )
    df_data = pd.DataFrame(data_query, columns=[
        "id",
        "status",
        "plan_done_time"
    ])

    result = {
        "status_count": {
            "total_count": 0,
            "wait_repair": 0,
            "repairing": 0,
            "wait_accept": 0,
            "accept_not_pass": 0,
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
    add_trend = get_panel_add_trend_by_month(df_data, "plan_done_time")
    result["add_trend"] = add_trend.to_dict(orient="records")

    return AjaxMsg(data=result)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
@cache_page(3600)
def repair_statistic_report_last_logs(request):
    """
    数据统计分析-维修统计：最近维修记录
    """
    limit = request.json.get("limit") or 30
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    data_query = RepairTask.objects.filter(
        company=request.user.company,
        is_delete=False,
        asset_is_machine=True,
        end_time__isnull=False
    ).order_by("-start_time")

    data_list = []
    for item in Paginator(data_query, limit).get_page(1):
        data_i = {
            "id": item.id,
            "name": item.name,
            "machine_id": item.asset.id if item.asset else None,
            "machine_name": item.asset.name if item.asset else None,
            "start_time": datetime.strftime(item.start_time, "%Y-%m-%d %H:%M:%S") \
                if item.start_time else None,
            "end_time": datetime.strftime(item.end_time, "%Y-%m-%d %H:%M:%S") \
                if item.end_time else None,
            "excutor_id": item.excutor.id if item.excutor else None,
            "excutor_name": item.excutor.nickname if item.excutor else None,
        }
        if item.application_order:
            data_i["status"] = item.application_order.status
            # 紧急程度
            if item.application_order.emergency_degree:
                data_i["emergency_degree_id"] = item.application_order.emergency_degree.id
                data_i["emergency_degree_name"] = item.application_order.emergency_degree.name
            else:
                data_i["emergency_degree_id"] = None
                data_i["emergency_degree_name"] = None
            # 故障类型
            if item.application_order.fault_category:
                data_i["fault_category_id"] = item.application_order.fault_category.id
                data_i["fault_category_name"] = item.application_order.fault_category.name
            else:
                data_i["fault_category_id"] = None
                data_i["fault_category_name"] = None
            # 维修方式
            if item.application_order.repair_method:
                data_i["repair_method_id"] = item.application_order.repair_method.id
                data_i["repair_method_label"] = item.application_order.repair_method.label
            else:
                data_i["repair_method_id"] = None
                data_i["repair_method_label"] = None
        else:
            data_i["status"] = "done"
            data_i["emergency_degree_id"] = None
            data_i["emergency_degree_name"] = None
            data_i["fault_category_id"] = None
            data_i["fault_category_name"] = None
            data_i["repair_method_id"] = None
            data_i["repair_method_label"] = None
        data_list.append(data_i)
    
    return AjaxMsg(data=data_list)