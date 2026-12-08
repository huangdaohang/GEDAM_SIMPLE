from django.contrib import admin
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
import json
import os
from .models import *
from .forms import *

# Register your models here.
class MenuMetaInline(admin.StackedInline):
    model = MenuMeta
    extra = 1


class PermissionInline(admin.TabularInline):
    model = Permission
    extra = 0


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = [
        "name", "meta__title", "code", "is_default", "path", "component", "parent", "meta__rank"
    ]
    search_fields = ["name", "code"]
    list_filter = ["is_default"]
    list_editable = ["path", "component"]
    form = CustomMenuForm
    inlines = [MenuMetaInline, PermissionInline]
    actions = ['init_data']

    def get_queryset(self, *args, **kwargs):
        return super().get_queryset(*args, **kwargs).order_by("path", "meta__rank")

    @admin.action(description=_('初始化菜单和权限数据'))
    def init_data(self, request, queryset):
        """从 JSON 文件初始化菜单和权限数据"""
        try:
            # 获取 JSON 文件路径
            json_file_path = os.path.join(os.path.dirname(__file__), 'data', 'init_menu_permission.json')
            
            if not os.path.exists(json_file_path):
                self.message_user(request, _('JSON 文件不存在: {}').format(json_file_path), level=messages.ERROR)
                return

            # 读取 JSON 文件
            with open(json_file_path, 'r', encoding='utf-8') as f:
                menu_data_list = json.load(f)

            # 创建菜单 ID 到菜单对象的映射
            menu_map = {}

            # 第一步：创建所有菜单（先处理没有父菜单的）
            for menu_data in menu_data_list:
                parent_id = menu_data.get('parent')
                if parent_id is None:
                    menu_obj = self._create_or_update_menu(menu_data, None)
                    menu_map[menu_data['id']] = menu_obj

            # 第二步：创建有父菜单的菜单
            for menu_data in menu_data_list:
                parent_id = menu_data.get('parent')
                if parent_id is not None and parent_id in menu_map:
                    menu_obj = self._create_or_update_menu(menu_data, menu_map[parent_id])
                    menu_map[menu_data['id']] = menu_obj

            # 第三步：创建所有权限
            for menu_data in menu_data_list:
                if menu_data['id'] in menu_map:
                    menu_obj = menu_map[menu_data['id']]
                    permissions = menu_data.get('permissions', [])
                    for perm_data in permissions:
                        self._create_or_update_permission(perm_data, menu_obj)

            self.message_user(
                request,
                _('成功初始化 {} 个菜单和权限数据').format(len(menu_data_list)),
                level=messages.SUCCESS
            )
        except Exception as e:
            self.message_user(request, _('初始化失败: {}').format(str(e)), level=messages.ERROR)

    def _create_or_update_menu(self, menu_data, parent_obj):
        """创建或更新菜单"""
        menu_code = menu_data.get('code')
        
        # 尝试通过 code 查找现有菜单
        try:
            menu_obj = Menu.objects.get(code=menu_code)
        except Menu.DoesNotExist:
            menu_obj = Menu(code=menu_code)

        # 更新菜单字段
        menu_obj.name = menu_data.get('name')
        menu_obj.path = menu_data.get('path')
        menu_obj.component = menu_data.get('component')
        menu_obj.is_default = menu_data.get('is_default', False)
        menu_obj.parent = parent_obj
        menu_obj.save()

        # 创建或更新 MenuMeta
        meta_data = menu_data.get('meta', {})
        try:
            meta_obj = menu_obj.meta
        except MenuMeta.DoesNotExist:
            meta_obj = MenuMeta(menu=menu_obj)

        meta_obj.title = meta_data.get('title')
        meta_obj.icon = meta_data.get('icon')
        meta_obj.rank = meta_data.get('rank', 9999)
        meta_obj.r_svg_name = meta_data.get('extraIcon')
        meta_obj.is_show_menu = meta_data.get('showLink', True)
        meta_obj.is_show_parent = meta_data.get('showParent', False)
        meta_obj.is_keepalive = meta_data.get('keepAlive', False)
        meta_obj.frame_url = meta_data.get('frameSrc')
        meta_obj.frame_loading = meta_data.get('frameLoading', False)
        meta_obj.transition_enter = meta_data.get('transition_enter')
        meta_obj.transition_leave = meta_data.get('transition_leave')
        meta_obj.is_hidden_tag = meta_data.get('hiddenTag', False)
        meta_obj.fixed_tag = meta_data.get('fixedTag', False)
        meta_obj.dynamic_level = meta_data.get('dynamic_level', 0)
        meta_obj.save()

        return menu_obj

    def _create_or_update_permission(self, perm_data, menu_obj):
        """创建或更新权限"""
        perm_code = perm_data.get('code')
        
        # 尝试通过 code 和 menu 查找现有权限
        try:
            perm_obj = Permission.objects.get(code=perm_code, menu=menu_obj)
        except Permission.DoesNotExist:
            perm_obj = Permission(code=perm_code, menu=menu_obj)

        # 更新权限字段
        perm_obj.name = perm_data.get('name')
        perm_obj.url = perm_data.get('url')
        perm_obj.method = perm_data.get('method')
        perm_obj.is_default = perm_data.get('is_default', False)
        perm_obj.save()

        return perm_obj


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = [
        "name", "menu", "code", "url", "method"
    ]
    search_fields = ["menu__name", "menu__code", "name", "code", "url"]
    list_filter = ["menu"]
    list_editable = ["code", "url"]

    def get_querset(self, *args, **kwargs):
        return super().get_queryset(*args, **kwargs).order_by("menu")


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = [
        "name", "company", "code", "is_admin", "enabled"
    ]
    search_fields = ["name"]
    list_filter = ["company", "is_admin", "enabled"]
    list_editable = ["is_admin", "enabled"]
    form = CustomRoleForm

admin.site.site_header = "GEDAM ADMIN"
admin.site.site_title = "GEDAM后台管理"