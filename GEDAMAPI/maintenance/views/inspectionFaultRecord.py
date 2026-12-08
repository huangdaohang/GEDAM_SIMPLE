from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from maintenance.models import InspectionFaultRecord, InspectionTask, InspectionPoint
from organization.models import Company
from myutils.response import AjaxMsg


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_fault_record_list(request):
    """
    巡检异常记录列表接口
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

    data_query = InspectionFaultRecord.objects.filter(
        company=request.user.company
    )

    # 按状态过滤
    status = request.json.get("status")
    if status:
        data_query = data_query.filter(status=status)

    # 按处理方法过滤
    handle_method_id = request.json.get("handle_method_id")
    if handle_method_id:
        data_query = data_query.filter(handle_method__id=handle_method_id)

    # 按时间范围过滤
    start_time = request.json.get("start_time")
    if start_time:
        try:
            start_time = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                start_time = datetime.strptime(start_time, '%Y-%m-%d')
            except ValueError:
                return AjaxMsg(code=406, msg="start_time格式错误，请使用YYYY-MM-DD HH:MM:SS格式")
        data_query = data_query.filter(fault_time__gte=start_time)

    end_time = request.json.get("end_time")
    if end_time:
        try:
            end_time = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                end_time = datetime.strptime(end_time, '%Y-%m-%d')
            except ValueError:
                return AjaxMsg(code=406, msg="end_time格式错误，请使用YYYY-MM-DD HH:MM:SS格式")
        data_query = data_query.filter(fault_time__lte=end_time)

    data_query = data_query.order_by('-fault_time').distinct()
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
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "task_id": item.task.id if item.task else None,
            "task_code": item.task.code if item.task else None,
            "task_name": item.task.name if item.task else None,
            "point_id": item.point.id if item.point else None,
            "point_name": item.point.name if item.point else None,
            "point_code": item.point.code if item.point else None,
            "machine_id": item.machine.id if item.machine else None,
            "machine_name": item.machine.name if item.machine else None,
            "status": item.status,
            "fault_time": datetime.strftime(item.fault_time, '%Y-%m-%d %H:%M:%S') if item.fault_time else None,
            "content": item.content,
            "handle_method_id": item.handle_method.id if item.handle_method else None,
            "handle_method_name": item.handle_method.name if item.handle_method else None,
            "handle_time": datetime.strftime(item.handle_time, '%Y-%m-%d %H:%M:%S') if item.handle_time else None,
            "handle_user_id": item.handle_user.id if item.handle_user else None,
            "handle_user_name": item.handle_user.nickname if item.handle_user else None,
            "description": item.description,
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
            "task_created_at": datetime.strftime(item.task.created_at, '%Y-%m-%d %H:%M:%S') if item.task else None,
        }
        data_list.append(data_i)

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def inspection_fault_record_edit(request):
    """
    修改巡检异常记录接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = InspectionFaultRecord.objects.get(
            id=request.json.get("id")
        )
    except InspectionFaultRecord.DoesNotExist:
        return AjaxMsg(code=406, msg="巡检异常记录不存在")

    if not request.user.is_superuser and this_obj.company != request.user.company:
        return AjaxMsg(code=406, msg="只能修改当前用户所属公司的巡检异常记录")

    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["id", "company", "task", "point", "machine", "fault_time"]:
                    continue
                setattr(this_obj, key, value)
            if this_obj.status == "done":
                this_obj.handle_time = datetime.now()
                this_obj.handle_user = request.user
            this_obj.save()

        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")