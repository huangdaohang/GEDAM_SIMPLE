from django.core.management.base import BaseCommand
from django.db import transaction
from rbac.models import Menu, Permission, Role


class Command(BaseCommand):
    help = 'Initialize collect app permissions for energy management'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('开始初始化 collect app 权限...'))

        # 查找或创建"权限检查"角色
        role, role_created = Role.objects.get_or_create(
            name='权限检查',
            defaults={
                'code': 'permission_checker',
                'is_admin': False,
                'enabled': True
            }
        )

        if role_created:
            self.stdout.write(self.style.SUCCESS(f'✓ 创建角色: {role.name}'))
        else:
            self.stdout.write(self.style.WARNING(f'✓ 角色已存在: {role.name}'))

        # 定义权限配置
        permissions_config = [
            # 1. 数据查询 API (10个接口)
            {
                'name': '实时数据查询',
                'code': 'realtime',
                'url': r'^/api/collect/collect/realtime/$',
                'method': 'GET,POST'
            },
            {
                'name': '历史数据查询',
                'code': 'history_data',
                'url': r'^/api/collect/collect/history-data/$',
                'method': 'GET,POST'
            },
            {
                'name': '日数据查询',
                'code': 'day_data',
                'url': r'^/api/collect/collect/day-data/$',
                'method': 'GET,POST'
            },
            {
                'name': '月统计数据查询',
                'code': 'month_data',
                'url': r'^/api/collect/collect/month-data/$',
                'method': 'GET,POST'
            },
            {
                'name': '月累计数据查询',
                'code': 'month_accumulate',
                'url': r'^/api/collect/collect/month-accumulate/$',
                'method': 'GET,POST'
            },
            {
                'name': '年度数据查询',
                'code': 'year_data',
                'url': r'^/api/collect/collect/year-data/$',
                'method': 'GET,POST'
            },
            {
                'name': '用电概览',
                'code': 'electricity_overview',
                'url': r'^/api/collect/collect/electricity-overview/$',
                'method': 'GET,POST'
            },
            {
                'name': '峰谷数据',
                'code': 'peak_valley',
                'url': r'^/api/collect/collect/peak-valley/$',
                'method': 'GET,POST'
            },
            {
                'name': '电能质量',
                'code': 'power_quality',
                'url': r'^/api/collect/collect/power-quality/$',
                'method': 'GET,POST'
            },
            {
                'name': '能源流向',
                'code': 'energy_flow',
                'url': r'^/api/collect/collect/energy-flow/$',
                'method': 'GET,POST'
            },

            # 2. 用水模块 API (2个接口)
            {
                'name': '用水概览',
                'code': 'water_overview',
                'url': r'^/api/collect/collect/water-overview/$',
                'method': 'GET,POST'
            },
            {
                'name': '用水监测',
                'code': 'water_monitor',
                'url': r'^/api/collect/collect/water-monitor/$',
                'method': 'GET,POST'
            },

            # 3. 计碳模块 API (2个接口)
            {
                'name': '计碳概览',
                'code': 'carbon_overview',
                'url': r'^/api/collect/collect/carbon-overview/$',
                'method': 'GET,POST'
            },
            {
                'name': '碳报表',
                'code': 'carbon_report',
                'url': r'^/api/collect/collect/carbon-report/$',
                'method': 'GET,POST'
            },

            # 4. 看板模块 API (4个接口)
            {
                'name': '用电看板',
                'code': 'electricity_dashboard',
                'url': r'^/api/collect/collect/electricity-dashboard/$',
                'method': 'GET,POST'
            },
            {
                'name': '用水看板',
                'code': 'water_dashboard',
                'url': r'^/api/collect/collect/water-dashboard/$',
                'method': 'GET,POST'
            },
            {
                'name': '计碳看板',
                'code': 'carbon_dashboard',
                'url': r'^/api/collect/collect/carbon-dashboard/$',
                'method': 'GET,POST'
            },
            {
                'name': '综合看板',
                'code': 'comprehensive_dashboard',
                'url': r'^/api/collect/collect/comprehensive-dashboard/$',
                'method': 'GET,POST'
            },

            # 5. 报表模块 API (6个接口)
            {
                'name': '用电报表',
                'code': 'electricity_report',
                'url': r'^/api/collect/collect/electricity-report/$',
                'method': 'GET,POST'
            },
            {
                'name': '用电报表导出',
                'code': 'electricity_report_export',
                'url': r'^/api/collect/collect/electricity-report/export/$',
                'method': 'GET,POST'
            },
            {
                'name': '峰谷报表',
                'code': 'peak_valley_report',
                'url': r'^/api/collect/collect/peak-valley-report/$',
                'method': 'GET,POST'
            },
            {
                'name': '峰谷报表导出',
                'code': 'peak_valley_report_export',
                'url': r'^/api/collect/collect/peak-valley-report/export/$',
                'method': 'GET,POST'
            },
            {
                'name': '用水报表',
                'code': 'water_report',
                'url': r'^/api/collect/collect/water-report/$',
                'method': 'GET,POST'
            },
            {
                'name': '用水报表导出',
                'code': 'water_report_export',
                'url': r'^/api/collect/collect/water-report/export/$',
                'method': 'GET,POST'
            },

            # 6. 报警类别 CRUD (5个接口)
            {
                'name': '报警类别列表查询',
                'code': 'alarm_category_list',
                'url': r'^/api/collect/alarm-trigger-category/list$',
                'method': 'GET,POST'
            },
            {
                'name': '添加报警类别',
                'code': 'alarm_category_add',
                'url': r'^/api/collect/alarm-trigger-category/add$',
                'method': 'POST'
            },
            {
                'name': '编辑报警类别',
                'code': 'alarm_category_edit',
                'url': r'^/api/collect/alarm-trigger-category/edit$',
                'method': 'POST'
            },
            {
                'name': '删除报警类别',
                'code': 'alarm_category_delete',
                'url': r'^/api/collect/alarm-trigger-category/delete$',
                'method': 'POST'
            },
            {
                'name': '报警类别下拉选项',
                'code': 'alarm_category_selects',
                'url': r'^/api/collect/alarm-trigger-category/selects$',
                'method': 'GET,POST'
            },

            # 7. 设备类型 CRUD (5个接口)
            {
                'name': '设备类型列表查询',
                'code': 'device_type_list',
                'url': r'^/api/collect/device-type/list$',
                'method': 'GET,POST'
            },
            {
                'name': '添加设备类型',
                'code': 'device_type_add',
                'url': r'^/api/collect/device-type/add$',
                'method': 'POST'
            },
            {
                'name': '编辑设备类型',
                'code': 'device_type_edit',
                'url': r'^/api/collect/device-type/edit$',
                'method': 'POST'
            },
            {
                'name': '删除设备类型',
                'code': 'device_type_delete',
                'url': r'^/api/collect/device-type/delete$',
                'method': 'POST'
            },
            {
                'name': '设备类型下拉选项',
                'code': 'device_type_selects',
                'url': r'^/api/collect/device-type/selects$',
                'method': 'GET,POST'
            },

            # 8. 设备分组 CRUD (5个接口)
            {
                'name': '设备分组列表查询',
                'code': 'device_group_list',
                'url': r'^/api/collect/device-group/list$',
                'method': 'GET,POST'
            },
            {
                'name': '添加设备分组',
                'code': 'device_group_add',
                'url': r'^/api/collect/device-group/add$',
                'method': 'POST'
            },
            {
                'name': '编辑设备分组',
                'code': 'device_group_edit',
                'url': r'^/api/collect/device-group/edit$',
                'method': 'POST'
            },
            {
                'name': '删除设备分组',
                'code': 'device_group_delete',
                'url': r'^/api/collect/device-group/delete$',
                'method': 'POST'
            },
            {
                'name': '设备分组下拉选项',
                'code': 'device_group_selects',
                'url': r'^/api/collect/device-group/selects$',
                'method': 'GET,POST'
            },

            # 9. 监控设备 CRUD (5个接口)
            {
                'name': '监控设备列表查询',
                'code': 'monitor_device_list',
                'url': r'^/api/collect/monitor-device/list$',
                'method': 'GET,POST'
            },
            {
                'name': '添加监控设备',
                'code': 'monitor_device_add',
                'url': r'^/api/collect/monitor-device/add$',
                'method': 'POST'
            },
            {
                'name': '编辑监控设备',
                'code': 'monitor_device_edit',
                'url': r'^/api/collect/monitor-device/edit$',
                'method': 'POST'
            },
            {
                'name': '删除监控设备',
                'code': 'monitor_device_delete',
                'url': r'^/api/collect/monitor-device/delete$',
                'method': 'POST'
            },
            {
                'name': '监控设备下拉选项',
                'code': 'monitor_device_selects',
                'url': r'^/api/collect/monitor-device/selects$',
                'method': 'GET,POST'
            },

            # 10. 监控设备变量 CRUD (6个接口)
            {
                'name': '监控设备变量列表查询',
                'code': 'monitor_device_var_list',
                'url': r'^/api/collect/monitor-device-var/list$',
                'method': 'GET,POST'
            },
            {
                'name': '添加监控设备变量',
                'code': 'monitor_device_var_add',
                'url': r'^/api/collect/monitor-device-var/add$',
                'method': 'POST'
            },
            {
                'name': '编辑监控设备变量',
                'code': 'monitor_device_var_edit',
                'url': r'^/api/collect/monitor-device-var/edit$',
                'method': 'POST'
            },
            {
                'name': '删除监控设备变量',
                'code': 'monitor_device_var_delete',
                'url': r'^/api/collect/monitor-device-var/delete$',
                'method': 'POST'
            },
            {
                'name': '监控设备变量下拉选项',
                'code': 'monitor_device_var_selects',
                'url': r'^/api/collect/monitor-device-var/selects$',
                'method': 'GET,POST'
            },
            {
                'name': '根据设备查询变量列表',
                'code': 'monitor_device_var_by_device',
                'url': r'^/api/collect/monitor-device-var/by-device$',
                'method': 'GET,POST'
            },

            # 11. 报警触发配置 CRUD (5个接口)
            {
                'name': '报警触发配置列表查询',
                'code': 'alarm_config_list',
                'url': r'^/api/collect/alarm-trigger-config/list$',
                'method': 'GET,POST'
            },
            {
                'name': '添加报警触发配置',
                'code': 'alarm_config_add',
                'url': r'^/api/collect/alarm-trigger-config/add$',
                'method': 'POST'
            },
            {
                'name': '编辑报警触发配置',
                'code': 'alarm_config_edit',
                'url': r'^/api/collect/alarm-trigger-config/edit$',
                'method': 'POST'
            },
            {
                'name': '删除报警触发配置',
                'code': 'alarm_config_delete',
                'url': r'^/api/collect/alarm-trigger-config/delete$',
                'method': 'POST'
            },
            {
                'name': '报警触发配置下拉选项',
                'code': 'alarm_config_selects',
                'url': r'^/api/collect/alarm-trigger-config/selects$',
                'method': 'GET,POST'
            },

            # 12. 报警记录 CRUD + 统计 (9个接口)
            {
                'name': '报警记录列表查询',
                'code': 'alarm_list',
                'url': r'^/api/collect/alarm-trigger/list$',
                'method': 'GET,POST'
            },
            {
                'name': '添加报警记录',
                'code': 'alarm_add',
                'url': r'^/api/collect/alarm-trigger/add$',
                'method': 'POST'
            },
            {
                'name': '编辑报警记录',
                'code': 'alarm_edit',
                'url': r'^/api/collect/alarm-trigger/edit$',
                'method': 'POST'
            },
            {
                'name': '删除报警记录',
                'code': 'alarm_delete',
                'url': r'^/api/collect/alarm-trigger/delete$',
                'method': 'POST'
            },
            {
                'name': '解决报警',
                'code': 'alarm_solve',
                'url': r'^/api/collect/alarm-trigger/solve$',
                'method': 'POST'
            },
            {
                'name': '报警统计查询',
                'code': 'alarm_statistics',
                'url': r'^/api/collect/alarm-trigger/statistics$',
                'method': 'GET,POST'
            },
            {
                'name': '按设备分组的报警统计',
                'code': 'alarm_statistics_by_device',
                'url': r'^/api/collect/alarm-trigger/statistics/by-device$',
                'method': 'GET,POST'
            },
            {
                'name': '报警级别统计图',
                'code': 'alarm_level_trend',
                'url': r'^/api/collect/alarm-trigger/statistics/level-trend$',
                'method': 'GET,POST'
            },
            {
                'name': '报警类型统计图',
                'code': 'alarm_category_statistics',
                'url': r'^/api/collect/alarm-trigger/statistics/category$',
                'method': 'GET,POST'
            },

            # 13. 电价方案 CRUD (5个接口)
            {
                'name': '电价方案列表查询',
                'code': 'electric_price_scheme_list',
                'url': r'^/api/collect/electric-price-scheme/list$',
                'method': 'GET,POST'
            },
            {
                'name': '添加电价方案',
                'code': 'electric_price_scheme_add',
                'url': r'^/api/collect/electric-price-scheme/add$',
                'method': 'POST'
            },
            {
                'name': '编辑电价方案',
                'code': 'electric_price_scheme_edit',
                'url': r'^/api/collect/electric-price-scheme/edit$',
                'method': 'POST'
            },
            {
                'name': '删除电价方案',
                'code': 'electric_price_scheme_delete',
                'url': r'^/api/collect/electric-price-scheme/delete$',
                'method': 'POST'
            },
            {
                'name': '电价方案下拉选项',
                'code': 'electric_price_scheme_selects',
                'url': r'^/api/collect/electric-price-scheme/selects$',
                'method': 'GET,POST'
            },

            # 14. 电价方案配置 (4个接口)
            {
                'name': '电价方案配置列表查询',
                'code': 'electric_price_config_list',
                'url': r'^/api/collect/electric-price-scheme-config/list$',
                'method': 'GET,POST'
            },
            {
                'name': '保存电价方案配置',
                'code': 'electric_price_config_save',
                'url': r'^/api/collect/electric-price-scheme-config/save$',
                'method': 'POST'
            },
            {
                'name': '删除电价方案配置',
                'code': 'electric_price_config_delete',
                'url': r'^/api/collect/electric-price-scheme-config/delete$',
                'method': 'POST'
            },
            {
                'name': '电价方案配置下拉选项',
                'code': 'electric_price_config_selects',
                'url': r'^/api/collect/electric-price-scheme-config/selects$',
                'method': 'GET,POST'
            },

            # 15. 峰谷电价配置 CRUD (5个接口)
            {
                'name': '峰谷电价配置列表查询',
                'code': 'seasonal_range_list',
                'url': r'^/api/collect/seasonal-range/list$',
                'method': 'GET,POST'
            },
            {
                'name': '添加峰谷电价配置',
                'code': 'seasonal_range_add',
                'url': r'^/api/collect/seasonal-range/add$',
                'method': 'POST'
            },
            {
                'name': '编辑峰谷电价配置',
                'code': 'seasonal_range_edit',
                'url': r'^/api/collect/seasonal-range/edit$',
                'method': 'POST'
            },
            {
                'name': '删除峰谷电价配置',
                'code': 'seasonal_range_delete',
                'url': r'^/api/collect/seasonal-range/delete$',
                'method': 'POST'
            },
            {
                'name': '峰谷电价配置下拉选项',
                'code': 'seasonal_range_selects',
                'url': r'^/api/collect/seasonal-range/selects$',
                'method': 'GET,POST'
            },
        ]

        # 尝试查找 energyManagement 菜单作为父菜单
        menu = None
        try:
            # 优先查找 energyManagement 菜单
            menu = Menu.objects.filter(code='energyManagement').first()
            if not menu:
                # 如果没找到，尝试查找其他可能的菜单
                menu = Menu.objects.filter(
                    code__icontains='energy'
                ).first()
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'查找菜单时出错: {e}'))

        if menu:
            self.stdout.write(self.style.SUCCESS(f'✓ 找到菜单: {menu.name} (code: {menu.code})'))
        else:
            self.stdout.write(self.style.WARNING('⚠ 未找到 energyManagement 菜单，将使用第一个菜单作为父菜单'))
            # 使用第一个菜单作为默认父菜单
            menu = Menu.objects.first()
            if menu:
                self.stdout.write(self.style.WARNING(f'⚠ 使用菜单: {menu.name} (code: {menu.code})'))

        # 统计变量
        created_count = 0
        skipped_count = 0
        assigned_count = 0

        with transaction.atomic():
            for perm_config in permissions_config:
                # 检查权限是否已存在
                existing_perm = Permission.objects.filter(
                    code=perm_config['code'],
                    url=perm_config['url']
                ).first()

                if existing_perm:
                    skipped_count += 1
                    self.stdout.write(
                        self.style.WARNING(f'⊘ 跳过已存在的权限: {perm_config["name"]} ({perm_config["code"]})')
                    )
                    continue

                # 创建新权限
                permission = Permission.objects.create(
                    menu=menu,
                    name=perm_config['name'],
                    code=perm_config['code'],
                    url=perm_config['url'],
                    method=perm_config['method'],
                    is_default=False
                )
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'✓ 创建权限: {permission.name} ({permission.code})')
                )

                # 将权限分配给角色
                role.permissions.add(permission)
                assigned_count += 1

        # 输出统计信息
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('=' * 50))
        self.stdout.write(self.style.SUCCESS('权限初始化完成！'))
        self.stdout.write(self.style.SUCCESS('=' * 50))
        self.stdout.write(f'角色: {role.name}')
        self.stdout.write(f'创建权限: {created_count}')
        self.stdout.write(f'跳过权限: {skipped_count}')
        self.stdout.write(f'分配权限: {assigned_count}')
        self.stdout.write(f'总权限数: {created_count + skipped_count}')
        self.stdout.write(self.style.SUCCESS('=' * 50))