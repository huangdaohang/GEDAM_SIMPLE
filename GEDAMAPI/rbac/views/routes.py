from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from rbac.models import *
from myutils.response import AjaxMsg
from myutils.about_data_tools import get_all_parent_menu_ids, convert_menu_to_dict


# Create your views here.
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def routes(request):
    """
    用户登录时获取路由信息
    包括全部可访问的菜单，这些菜单的父级菜单，以及这些菜单下的权限
    """
    if request.user.is_anonymous:
        permission_query = Permission.objects.filter(
            Q(is_default=True)
            & Q(menu__is_default=True)
        ).all()
    elif request.user.is_superuser:
        permission_query = Permission.objects.all()
    else:
        permission_query = Permission.objects.filter(
            Q(is_default=True)
            | Q(roles__in=request.user.roles.filter(is_delete=False, enabled=True).all())
            | Q(menu__roles__in=request.user.roles.filter(is_delete=False, enabled=True).all())
        ).distinct()
    
    menu_ids = []
    perm_dict = {}
    perm_codes = {}
    for permission in permission_query:
        if permission.menu.id not in menu_ids:
            menu_ids.append(permission.menu.id)
        if permission.menu.id not in perm_dict:
            perm_dict[permission.menu.id] = []
        perm_dict[permission.menu.id].append(permission.code)

        if permission.menu.code not in perm_codes:
            perm_codes[permission.menu.code] = []
        perm_codes[permission.menu.code].append(permission.code)
    request.perms = perm_codes

    if request.user.is_anonymous:
        menu_query = Menu.objects.filter(
            Q(is_default=True)
            | Q(id__in=menu_ids)
        ).all()
    elif request.user.is_superuser:
        menu_query = Menu.objects.order_by("meta__rank").all()
    else:
        menu_query = Menu.objects.filter(
            Q(is_default=True)
            | Q(id__in=menu_ids)
            | Q(roles__in=request.user.roles.filter(is_delete=False, enabled=True).all())
        ).order_by("meta__rank").distinct()

    # 获取所有用户可访问的菜单ID
    accessible_menu_ids = [menu.id for menu in menu_query]
    
    # 递归获取所有父级菜单ID（支持多级菜单）
    parent_menu_ids = get_all_parent_menu_ids(accessible_menu_ids)
    
    # 合并用户菜单ID和父级菜单ID
    all_menu_ids = list(set(accessible_menu_ids) | parent_menu_ids)
    
    # 批量查询所有需要的菜单数据
    all_menus_query = Menu.objects.filter(id__in=all_menu_ids).order_by("meta__rank")
    
    # 转换为字典格式
    menus = []
    for menu in all_menus_query:
        # 如果是用户可访问的菜单，使用权限字典；父级菜单权限为空
        this_perm_dict = perm_dict if menu.id in accessible_menu_ids else None
        menu_data = convert_menu_to_dict(menu, this_perm_dict)
        menus.append(menu_data)
    
    return AjaxMsg(data=menus)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def menu_list(request):
    """
    返回用户角色的直接菜单和权限，不包含菜单的父级
    主要用户角色权限编辑时获取权限数据使用
    """
    if request.user.is_superuser:
        menu_query = Menu.objects.order_by("meta__rank").distinct()
    else:
        menu_query = Menu.objects.filter(
            Q(is_default=True)
            | Q(roles__in=request.user.roles.filter(is_delete=False, enabled=True).all())
        ).order_by("meta__rank").distinct()
    
    menu_ids = []
    data_list = []
    for menu in menu_query:
        menu_ids.append(menu.id)
        data_list.append({
            "id": menu.id,
            "name": menu.name,
            "code": menu.code,
            "title": menu.meta.title,
            "parent": menu.parent.id if menu.parent else None,
            "is_default": menu.is_default,
            "menu_type": 1
        })

    perms = Permission.objects.filter(
        Q(menu__id__in=menu_ids)
        | Q(is_default=True)
        | Q(roles__in=request.user.roles.filter(is_delete=False, enabled=True).all())
    ).distinct()
    for perm in perms:
        data_list.append({
            "id": perm.id,
            "name": perm.name,
            "title":perm.name,
            "code": perm.code,
            "parent": perm.menu.id if perm.menu else None,
            "is_default": perm.is_default,
            "menu_type": 2
        })
    return AjaxMsg(data=data_list)

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def export(request):
    """
    开发环境用：
    项目发布前调用本接口，导出菜单和权限数据为json文件，用于初始化菜单权限数据
    
    admin页的菜单管理中已添加动作，
    点击 初始化菜单和权限数据 动作将根据本接口导出的json文件，生成菜单和权限数据
    """
    data_query = Menu.objects.order_by("path").all()
    data_list = []
    for menu in data_query:
        data_i = {
            "id": menu.id,
            "name": menu.name,
            "code": menu.code,
            "path": menu.path,
            "component": menu.component,
            "is_default": menu.is_default,
            "parent": menu.parent.id if menu.parent else None,
        }
        if menu.meta:
            data_i["meta"] = {
                "title": menu.meta.title,
                "icon": menu.meta.icon,
                "rank": menu.meta.rank,
                "extraIcon": menu.meta.r_svg_name,
                "showLink": menu.meta.is_show_menu,
                "showParent": menu.meta.is_show_parent,
                "keepAlive": menu.meta.is_keepalive,
                "frameSrc": menu.meta.frame_url,
                "frameLoading": menu.meta.frame_loading,
                "transition_enter": menu.meta.transition_enter,
                "transition_leave": menu.meta.transition_leave,
                "is_hidden_tag": menu.meta.is_hidden_tag,
                "fixed_tag": menu.meta.fixed_tag,
                "dynamic_level": menu.meta.dynamic_level,
            }
        else:
            data_i["meta"] = {}
        data_list.append(data_i)

    perm_query = Permission.objects.all()
    perm_dict = {}
    for perm in perm_query:
        if perm.menu.id not in perm_dict:
            perm_dict[perm.menu.id] = []
        perm_dict[perm.menu.id].append({
            "id": perm.id,
            "name": perm.name,
            "code": perm.code,
            "url": perm.url,
            "method": perm.method,
            "is_default": perm.is_default
        })

    for data_i in data_list:
        this_pers = perm_dict.get(data_i["id"], [])
        data_i["permissions"] = this_pers
    
    import json
    from myutils.tool import ext_temp_file_path
    file_name = "init_menu_permission.json"
    with open(ext_temp_file_path(file_name), "w", encoding="utf-8") as f:
        json.dump(data_list, f, ensure_ascii=False, indent=4)

    return AjaxMsg(data=file_name)