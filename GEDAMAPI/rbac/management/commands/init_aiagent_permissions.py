from django.core.management.base import BaseCommand
from django.db import transaction
from rbac.models import Menu, Permission, Role


class Command(BaseCommand):
    help = 'Initialize aiAgent app permissions for AI repair dispatch assistant'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('开始初始化 aiAgent app 权限...'))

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
            {
                'name': 'AI派单建议',
                'code': 'repair_suggest_dispatch',
                'url': r'^/api/aiAgent/repairsuggest/dispatch$',
                'method': 'POST'
            },
            {
                'name': 'AI派单建议历史',
                'code': 'repair_suggest_history',
                'url': r'^/api/aiAgent/repairsuggest/history$',
                'method': 'POST'
            },
            {
                'name': 'AI派单建议反馈',
                'code': 'repair_suggest_feedback',
                'url': r'^/api/aiAgent/repairsuggest/feedback$',
                'method': 'POST'
            },
        ]

        # 尝试查找维修相关菜单作为父菜单
        menu = None
        try:
            # 优先查找维修相关菜单
            menu = Menu.objects.filter(code__icontains='repair').first()
            if not menu:
                # 尝试查找维保相关菜单
                menu = Menu.objects.filter(code__icontains='maintenance').first()
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'查找菜单时出错: {e}'))

        if menu:
            self.stdout.write(self.style.SUCCESS(f'✓ 找到菜单: {menu.name} (code: {menu.code})'))
        else:
            self.stdout.write(self.style.WARNING('⚠ 未找到维修相关菜单，将使用第一个菜单作为父菜单'))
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
        self.stdout.write(self.style.WARNING('提示：正式使用角色需在 Django admin 页面为角色授予以上权限'))
