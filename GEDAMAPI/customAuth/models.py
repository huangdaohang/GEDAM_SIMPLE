import re
from django.db import models
from django.db.models import Q
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from rbac.models import Menu, Permission

from myutils.tool import generate_id


# Create your models here.
class CustomUserManager(BaseUserManager):
    """
    自定义用户管理器，用于创建用户和超级用户
    """

    def create_user(self, email, username, password=None, **extra_fields):
        if email:
            email = self.normalize_email(email)
        if not username:
            raise ValueError(f"必须提供用户名, username={username}, email={email}")
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("超级用户必须设置 is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("超级用户必须设置 is_superuser=True.")

        return self.create_user(email, username, password, **extra_fields)
    

class User(AbstractBaseUser, PermissionsMixin):
    """
    自定义用户表, 实现auth鉴权与权限管理, 实现自定义字段(会自动补上password与last_login字段)
    """
    class Meta:
        db_table = "customauth_user"
        verbose_name = "用户"
        verbose_name_plural = verbose_name

    id = models.CharField("ID", max_length=32, primary_key=True, default=generate_id)
    username = models.CharField("账户名", max_length=100, unique=True)
    nickname = models.CharField("昵称", max_length=100, null=True, blank=True)
    email = models.EmailField("邮箱", null=True, blank=True)
    mobile = models.CharField("手机号", max_length=11, null=True, blank=True)
    gender = models.IntegerField("性别", choices=((0, "保密"), (1, "男"), (2, "女")), default=0)
    enabled = models.BooleanField("是否启用", default=True)
    is_staff = models.BooleanField("是否为工作人员", default=False, help_text="工作人员可以访问admin管理后台")
    is_superuser = models.BooleanField("是否为超级用户", default=False, help_text="所有权限验证均对超级用户放行")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    company = models.ForeignKey("organization.Company", on_delete=models.SET_NULL, null=True, blank=True, verbose_name="所属公司")
    roles = models.ManyToManyField("rbac.Role", verbose_name="角色", blank=True)
    is_delete = models.BooleanField("是否删除", default=False)

    objects = CustomUserManager()

    USERNAME_FIELD = "username"  # 用于登录的字段
    REQUIRED_FIELDS = ["email"]
    
    def __str__(self):
        return self.username

    def is_active(self):
        return self.enabled

    def has_perm(self, perm_code=None, url=None):
        """
        通过权限码或权限对应的url判断是否有权限
        """
        if self.is_superuser:
            return True
        if not any([perm_code, url]):
            return False
        roles = self.roles.filter(is_delete=False, enabled=True).all()
        valid_perms = Permission.objects.filter(
            Q(is_default=True)
            # | Q(menu__is_default=True)
            | Q(menu__roles__in=roles)
            | Q(roles__in=roles)
        ).distinct().values("menu__code", "code", "url")
        if perm_code:
            code_list = perm_code.split(".")
            if len(code_list) >= 2:
                menu_code, perm_code = code_list[-2], code_list[-1]
            else:
                # raise ValueError(f"权限码格式错误, 必须包含菜单代码和权限代码, perm_code={perm_code}")
                return False
            for perm in valid_perms:
                if perm["menu__code"] == menu_code and perm["code"] == perm_code:
                    return True
        
        if url:
            for perm in valid_perms:
                url_list = perm["url"].split(";")
                for u in url_list:
                    if re.match(u, url):
                        return True
        
        return False
    
    # 定义一个获取当前用户所有权限的方法
    def get_all_permissions(self):
        if self.is_superuser:
            return Permission.objects.all().values_list("code", flat=True)
        else:
            roles = self.roles.filter(is_delete=False, enabled=True).all()
            return Permission.objects.filter(
                Q(is_default=True)
                # | Q(menu__is_default=True)
                | Q(roles__in=roles)
                | Q(menu__roles__in=roles)
            ).distinct().values_list("code", flat=True)