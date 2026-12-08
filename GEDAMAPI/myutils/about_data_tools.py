import re
import asyncio
import pandas as pd
from datetime import datetime, timedelta, date
from django.db.models import Q
from baseinfo.models import CalenderHoliday
from rbac.models import *
from customAuth.models import User

def get_all_parent_menu_ids(menu_ids):
    """
    递归获取所有菜单的父级菜单ID
    :param menu_ids: 菜单ID列表
    :return: 包含所有父级菜单ID的集合
    """
    if not menu_ids:
        return set()
    
    all_parent_ids = set()
    current_level_ids = set(menu_ids)
    
    while current_level_ids:
        # 查询当前层级的所有父级ID
        parent_menus = Menu.objects.filter(
            id__in=current_level_ids,
            parent__isnull=False
        ).values_list('parent_id', flat=True)
        
        if not parent_menus:
            break
        
        # 将新发现的父级ID添加到结果集中
        new_parent_ids = set(parent_menus) - all_parent_ids
        all_parent_ids.update(new_parent_ids)
        
        # 继续向上查找
        current_level_ids = new_parent_ids
    
    return all_parent_ids

def convert_menu_to_dict(menu, perm_dict=None):
    """
    将菜单对象转换为字典格式
    :param menu: 菜单对象
    :param perm_dict: 权限字典，用于获取菜单的权限
    :return: 菜单字典
    """
    menu_data = {
        "id": menu.id,
        "name": menu.name,
        "code": menu.code,
        "path": menu.path,
        "component": menu.component,
        "is_default": menu.is_default,
        "parent": None,
    }
    
    if menu.parent:
        menu_data["parent"] = menu.parent.id
    
    try:
        menu_data["meta"] = {
            "title": menu.meta.title,
            "icon": menu.meta.icon,
            "rank": menu.meta.rank,
            "extraIcon": menu.meta.r_svg_name,
            "showLink": menu.meta.is_show_menu,
            "showParent": menu.meta.is_show_parent,
            "keepAlive": menu.meta.is_keepalive,
            "frameSrc": menu.meta.frame_url,
            "frameLoading": menu.meta.frame_loading,
            "transition": {
                "enterTransition": menu.meta.transition_enter,
                "leaveTransition": menu.meta.transition_leave,
            },
            "hiddenTag": menu.meta.is_hidden_tag,
            "fixedTag": menu.meta.fixed_tag,
            "dynamic_level": menu.meta.dynamic_level,
        }
    except Menu.meta.RelatedObjectDoesNotExist:
        menu_data["meta"] = {}
    
    if perm_dict:
        menu_data["meta"]["auths"] = perm_dict.get(menu.id, [])
    else:
        menu_data["meta"]["auths"] = []
    
    return menu_data
    
def get_all_children(df_children, parent_id, default_cols={}):
    """
    递归获取所有的子节点
    """
    this_children = df_children[df_children['parent_id'] == parent_id]
    if this_children.empty:
        return []
    result = this_children.to_dict('records')
    for obj in result:
        if default_cols:
            obj = default_cols | obj
        obj['children'] = get_all_children(df_children, obj['id'], default_cols)
    return result

def get_all_child_organ(df_dept, parent_id, df_wt=None):
    """
    递归获取所有的下级组织（部门、班组）
    """
    this_children = df_dept[df_dept['parent_id'] == parent_id]
    if df_wt is not None:
        child_wt = df_wt[df_wt['department_id'] == parent_id]
        if this_children.empty:
            return child_wt.to_dict('records')
        result = this_children.to_dict('records')
        for obj in result:
            obj['children'] = get_all_child_organ(df_dept, obj['id'], df_wt)
        result.extend(child_wt.to_dict('records'))
        return result
    else:
        if this_children.empty:
            return []
        result = this_children.to_dict('records')
        for obj in result:
            obj['children'] = get_all_child_organ(df_dept, obj['id'])
        return result

def get_admin_users(company):
    """
    获取所有管理员用户
    """
    return User.objects.filter(
        company=company,
        roles__in=Role.objects.filter(is_admin=True, company=company)
    ).distinct()

# 生成一年中所有周末
async def generate_weekends(year):
    """生成一年中所有周末"""
    start_date = date(year, 1, 1)
    end_date = date(year, 12, 31)
    weekend_dates = []

    async def check_weekend(current_date):
        """检查日期是否为周末"""
        if current_date.weekday() >= 5:
            weekend_dates.append(current_date)
    
    tasks = [
        check_weekend(start_date + timedelta(days=i))
        for i in range((end_date - start_date).days + 1)
    ]
    await asyncio.gather(*tasks)
    return weekend_dates
    
def generate_holidays(year, country='CN'):
    """
    生成指定年份的假期列表
    """
    # 所有的周末
    weekends = asyncio.run(generate_weekends(year))
    # 节假日数据
    try:
        import holidays
        country_holidays = holidays.CountryHoliday(country, None, [year])
    except Exception as e:
        print(f"获取节假日数据失败：{e}")
        return weekends
    
    this_holiday = []
    workdays = []
    try:
        if country == "CN":
            pattern = re.compile(r"[\d]{4}-[\d]{2}-[\d]{2}")
            for k,v in country_holidays.items():
                this_holiday.append(k)
                # 取调休日期
                if "取代" in v:
                    date_str = pattern.search(v).group()
                    work_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                    workdays.append(work_date)
        else:
            for k in country_holidays.keys():
                this_holiday.append(k)
    except:
        pass
    # 剔除需要上班的周末
    holiday_weekends = list(set(weekends) - set(workdays))
    this_holiday.extend(holiday_weekends)
    this_holiday = list(set(this_holiday))
    return this_holiday

def get_holidays_by_company(year):
    """获取指定公司下的所有节假日"""
    data_query = CalenderHoliday.objects.filter(
        date__year=year
    )
    weekends = asyncio.run(generate_weekends(datetime.now().year))
    result = {}
    for data in data_query:
        if data.company_id not in result:
            result[data.company_id] = []
        result[data.company_id].append(data.date)
    
    # 所有查询不到节假日的公司，节假日以当年所有的周末填充
    for k in result.keys():
        if len(result[k]) == 0:
            result[k] = weekends
    return result, weekends

def get_last_1_year_month():
    """
    从当前月向前获取最近12个月的月份
    """
    today = datetime.now()
    this_year = today.year
    this_month = today.month
    result = []
    last_year = this_year - 1
    for i in range(this_month + 1, 13):
        if i < 10:
            result.append(f"{last_year}-0{i}")
        else:
            result.append(f"{last_year}-{i}")
    for i in range(1, this_month + 1):
        if i < 10:
            result.append(f"{this_year}-0{i}")
        else:
            result.append(f"{this_year}-{i}")
    return result

def get_panel_add_trend_by_month(df_data, time_col):
    """
    资产或设备面板中，统计某个数据每月的增长趋势
    df_data: DataFrame数据
    time_col: 数据所属时间的列名
    """
    df_data[time_col] = df_data[time_col].astype("datetime64[ns]")
    df_data["add_year"] = df_data[time_col].dt.year
    df_data["add_year"] = df_data["add_year"].astype(str)
    df_data["add_month"] = df_data[time_col].dt.month
    df_data["add_month"] = df_data["add_month"].astype(str)
    df_data["add_month"] = df_data["add_month"].map(
        lambda x: f"0{x}" if len(x) == 1 else x
    )
    df_data["add_date"] = df_data[["add_year", "add_month"]].apply(
        lambda df: f"{df['add_year']}-{df['add_month']}", axis=1
    )
    add_trend = df_data.groupby(["add_date"])["id"].count().reset_index()
    add_trend.rename(columns={
        "id": "value"
    }, inplace=True)
    if add_trend.shape[0] >= 12:
        add_trend.sort_values(by="add_date", ascending=False, inplace=True)
        add_trend = add_trend.tail(12)
    else:
        all_month = get_last_1_year_month()
        exist_month = add_trend["add_date"].unique().tolist()
        loss_month = list(set(all_month) - set(exist_month))
        df_loss = pd.DataFrame(data=[
            {
                "add_date": m, "value": 0
            }
            for m in loss_month
        ])
        add_trend = pd.concat([add_trend, df_loss], ignore_index=True)
        add_trend.sort_values(by="add_date", ascending=False, inplace=True)
    add_trend.rename(columns={"add_date": "name"}, inplace=True)

    return add_trend