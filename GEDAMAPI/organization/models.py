from django.db import models
from django.contrib.auth import get_user_model
from GEDAMAPI.models import BaseColumnsModel

# Create your models here.
class Company(BaseColumnsModel):
    class Meta:
        verbose_name = "公司"
        verbose_name_plural = verbose_name

    name = models.CharField("公司名称", max_length=32, unique=True)
    code = models.CharField("公司代码", max_length=32, unique=True)
    logo = models.CharField("公司logo", max_length=255, null=True, blank=True)
    parent = models.ForeignKey("self", verbose_name="上级公司", null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return self.name
    

class Department(BaseColumnsModel):
    class Meta:
        verbose_name = "部门"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("部门名称", max_length=32)
    code = models.CharField("部门代码", max_length=32)
    parent = models.ForeignKey("self", verbose_name="上级部门", null=True, blank=True, on_delete=models.SET_NULL)
    description = models.CharField("描述", max_length=255, null=True, blank=True)

    def get_child_dept_ids(self):
        dept_ids = [self.pk]
        children = Department.objects.filter(parent=self)
        for child in children:
            dept_ids.extend(child.get_child_dept_ids())
        return dept_ids

    def __str__(self):
        return self.name
    

class Workteam(BaseColumnsModel):
    class Meta:
        verbose_name = "班组"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    department = models.ForeignKey("Department", verbose_name="所属部门", null=True, blank=True, on_delete=models.SET_NULL)
    workteam_type = models.CharField("班组类型", max_length=10, choices=(("product", "生产班组"), ("repair", "维修班组"), ("inspection", "巡检班组"), ("maintain", "保养班组")), default="product")
    name = models.CharField("班组名称", max_length=32)
    code = models.CharField("班组代码", max_length=32)
    enabled = models.BooleanField("是否启用", default=True)
    description = models.CharField("描述", max_length=255, null=True, blank=True)

    def __str__(self):
        return self.name

User = get_user_model()

class User2Department(models.Model):
    class Meta:
        db_table = "organization_user2department"
        verbose_name = "用户部门关系"
        verbose_name_plural = verbose_name
    
    user = models.ForeignKey(User, verbose_name="用户", on_delete=models.CASCADE)
    department = models.ForeignKey(Department, verbose_name="部门", on_delete=models.CASCADE)
    is_admin = models.BooleanField("是否为部门管理者", default=False)

    def __str__(self):
        if self.is_admin:
            return f"{self.user.username} - {self.department.name} (管理者)"
        else:
            return f"{self.user.username} - {self.department.name}"


class User2Workteam(models.Model):
    class Meta:
        db_table = "organization_user2workteam"
        verbose_name = "用户班组关系"
        verbose_name_plural = verbose_name
    
    user = models.ForeignKey(User, verbose_name="用户", on_delete=models.CASCADE)
    workteam = models.ForeignKey(Workteam, verbose_name="班组", on_delete=models.CASCADE)
    is_admin = models.BooleanField("是否为班组管理员", default=False)

    def __str__(self):
        if self.is_admin:
            return f"{self.user.username} - {self.workteam.name} (管理者)"
        else:
            return f"{self.user.username} - {self.workteam.name}"