from django.db import models
from GEDAMAPI.models import BaseModel,BaseColumnsModel


# Create your models here.
class Menu(BaseModel):
    class Meta:
        verbose_name = "菜单"
        verbose_name_plural = verbose_name

    name = models.CharField("name", max_length=32, null=True, blank=True)
    code = models.CharField("菜单代码", max_length=32, null=True, blank=True)
    path = models.CharField("path", max_length=255, null=True, blank=True)
    component = models.CharField("component", max_length=255, null=True, blank=True)
    is_default = models.BooleanField("是否默认", default=False)
    parent = models.ForeignKey("self", verbose_name="上级菜单", null=True, blank=True, on_delete=models.CASCADE)
    # meta = models.OneToOneField(to="rbac.MenuMeta", on_delete=models.CASCADE, verbose_name="Menu meta", null=True, blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    def delete(self, using=None, keep_parents=False):
        if self.meta:
            self.meta.delete(using, keep_parents)
        super().delete(using, keep_parents)

    def __str__(self):
        return f"{self.name}({self.meta.title})" if self.name else ""


class MenuMeta(BaseModel):
    class Meta:
        verbose_name = "菜单元数据"
        verbose_name_plural = verbose_name

    menu = models.OneToOneField(to="rbac.Menu", on_delete=models.CASCADE, verbose_name="Menu", related_name="meta")
    title = models.CharField("title", max_length=255, null=True, blank=True)
    icon = models.CharField("icon", max_length=255, null=True, blank=True)
    rank = models.IntegerField("rank", default=9999)
    r_svg_name = models.CharField("extraIcon", max_length=255, null=True, blank=True)
    is_show_menu = models.BooleanField("showLink", default=True)
    is_show_parent = models.BooleanField("showParent", default=False)
    is_keepalive = models.BooleanField("keepAlive", default=False)
    frame_url = models.CharField("frameSrc", max_length=255, null=True, blank=True)
    frame_loading = models.BooleanField("frameLoading", default=False)
    transition_enter = models.CharField("transition_enter", max_length=255, null=True, blank=True)
    transition_leave = models.CharField("transition_leave", max_length=255, null=True, blank=True)
    is_hidden_tag = models.BooleanField("hiddenTag", default=False)
    fixed_tag = models.BooleanField("fixedTag", default=False)
    dynamic_level = models.IntegerField("dynamic_level", default=0)

    def __str__(self):
        return self.title if self.title else ""


class Permission(BaseModel):
    class Meta:
        verbose_name = "权限"
        verbose_name_plural = verbose_name

    menu = models.ForeignKey("Menu", verbose_name="所属菜单", on_delete=models.CASCADE)
    name = models.CharField("权限名称", max_length=32)
    code = models.CharField("权限代码", max_length=32)
    url = models.CharField("权限URL", max_length=400)
    method = models.CharField("请求方法", max_length=10)
    is_default = models.BooleanField("是否默认", default=False)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    def __str__(self):
        return f"{self.menu}({self.name})"


class Role(BaseColumnsModel):
    class Meta:
        verbose_name = "角色"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("角色名称", max_length=32)
    code = models.CharField("角色代码", max_length=32, null=True, blank=True)
    is_admin = models.BooleanField("是否管理员", default=False)
    enabled = models.BooleanField("是否启用", default=True)
    menus = models.ManyToManyField("Menu", verbose_name="菜单", related_name="roles")
    permissions = models.ManyToManyField("Permission", verbose_name="权限", related_name="roles")

    def __str__(self):
        return self.name if self.name else ""