from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from datetime import datetime
from baseinfo.models import CalenderHoliday
from baseinfo.signals import holiday_adjust_signal
from organization.models import Company
from myutils.response import AjaxMsg
from myutils.about_data_tools import generate_holidays


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def calenderholiday_init(request):
    """
    初始当年节假日数据
    """
    year = request.json.get("year") or datetime.now().year
    holidays = generate_holidays(year)

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的数据")
        else:
            default_company = request.user.company
    else:
        if "company_id" in request.json:
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                default_company = company
        else:
            default_company = request.user.company

    try:
        with transaction.atomic():
            CalenderHoliday.objects.filter(
                company=default_company,
                date__year=year
            ).delete()
            for day in holidays:
                CalenderHoliday.objects.create(
                    company=default_company,
                    date=day,
                )
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg="初始化节假日数据失败")
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def calenderholiday_list(request):
    """
    获取公司节假日列表
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    company_id = request.json.get("company_id") or request.user.company.id
    now = datetime.now()
    year = request.json.get("year") or now.year
    year = int(year)
    data_query = CalenderHoliday.objects.filter(
        company_id=company_id,
        date__year=year,
    )
    month = request.json.get("month")
    if month:
        try:
            month = int(month)
        except ValueError:
            pass
        else:
            data_query = data_query.filter(date__month=month)
    
    data_query = data_query.order_by("date").all()
    data_list = [
        datetime.strftime(holiday.date, "%Y-%m-%d")
        for holiday in data_query
    ]
    return AjaxMsg(data={"list": data_list})

@require_http_methods(['POST'])
@csrf_exempt
def calenderholiday_adjust(request):
    """
    调整工作日
    rest_days: 将指定日期改为休息日（添加到节假日表）
    work_days: 将指定日期改为工作日（从节假日表中删除）
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    
    today = datetime.now().date()

    # 获取参数
    rest_days = request.json.get("rest_days", [])
    work_days = request.json.get("work_days", [])

    if type(rest_days) != list:
        rest_days = [rest_days]
    if type(work_days) != list:
        work_days = [work_days]

    # 检查是否至少有一个参数
    if not rest_days and not work_days:
        return AjaxMsg(code=406, msg="参数rest_days和work_days不可同时为空")

    # 解析并验证日期
    rest_dates = []
    work_dates = []

    # 处理休息日参数
    for date_str in rest_days:
        try:
            rest_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            try:
                rest_date = datetime.strptime(date_str, "%Y/%m/%d").date()
            except ValueError:
                return AjaxMsg(code=406, msg=f"休息日参数格式错误: {date_str}，请使用YYYY-MM-DD或YYYY/MM/DD格式")
        if rest_date < today:
            return AjaxMsg(code=406, msg="不可以修改今天以前的时间")
        rest_dates.append(rest_date)

    # 处理工作日参数
    for date_str in work_days:
        try:
            work_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            try:
                work_date = datetime.strptime(date_str, "%Y/%m/%d").date()
            except ValueError:
                return AjaxMsg(code=406, msg=f"工作日参数格式错误: {date_str}，请使用YYYY-MM-DD或YYYY/MM/DD格式")
        if work_date < today:
            return AjaxMsg(code=406, msg="不可以修改今天以前的时间")
        work_dates.append(work_date)

    # 检查是否有重复的日期
    overlap = set(rest_dates) & set(work_dates)
    if overlap:
        overlap_str = ", ".join([d.strftime("%Y-%m-%d") for d in overlap])
        return AjaxMsg(code=406, msg=f"工作日与休息日重复: {overlap_str}")

    try:
        with transaction.atomic():
            # 删除原本休息日
            CalenderHoliday.objects.filter(
                company=request.user.company,
                date__in=work_dates
            ).delete()
            for rest_date in rest_dates:
                exist_date = CalenderHoliday.objects.filter(
                    company=request.user.company,
                    date=rest_date
                )
                if not exist_date.exists():
                    CalenderHoliday.objects.create(
                        company=request.user.company,
                        date=rest_date
                    )
                else:
                    continue

        # 触发调休信号
        holiday_adjust_signal.send(
            sender=calenderholiday_adjust,
            company=request.user.company,
            rest_dates=rest_dates,
            work_dates=work_dates
        )

        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"调休失败：{str(e)}")