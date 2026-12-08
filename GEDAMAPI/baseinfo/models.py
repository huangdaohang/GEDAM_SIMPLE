from django.db import models
from GEDAMAPI.models import BaseModel, BaseColumnsModel


# Create your models here.
class ValueDict(BaseColumnsModel):
    class Meta:
        db_table = "baseinfo_value_dict"
        verbose_name = "数据字典"
        verbose_name_plural = verbose_name
        unique_together = (("company", "code"),)

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    order = models.IntegerField("排序", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    enabled = models.BooleanField("是否启用", default=True)

    def __str__(self):
        return self.name
    

class ValueDictItem(BaseModel):
    class Meta:
        db_table = "baseinfo_value_dict_item"
        verbose_name = "数据字典项"
        verbose_name_plural = verbose_name
        unique_together = (("value_dict", "label"),)

    value_dict = models.ForeignKey("baseinfo.ValueDict", verbose_name="数据字典", on_delete=models.CASCADE)
    label = models.CharField("字典项名", max_length=50)
    value = models.CharField("字典项值", max_length=50, null=True, blank=True)

    def __str__(self):
        return self.label


class AssetVendor(BaseColumnsModel):
    class Meta:
        db_table = "baseinfo_asset_vendor"
        verbose_name = "资产厂商"
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=["code"]),
        ]

    # company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50, unique=True)
    order = models.IntegerField("排序", default=0)
    address = models.CharField("地址", max_length=200, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    def __str__(self):
        return self.name


class AssetBrand(BaseColumnsModel):
    class Meta:
        db_table = "baseinfo_asset_brand"
        verbose_name = "资产品牌"
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=["code"]),
        ]

    # company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50, unique=True)
    order = models.IntegerField("排序", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    enabled = models.BooleanField("是否启用", default=True)

    def __str__(self):
        return self.name


class MaintenanceProvider(BaseColumnsModel):
    class Meta:
        db_table = "baseinfo_maintenance_provider"
        verbose_name = "维保厂商"
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=["code"]),
        ]

    # company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50, unique=True)
    order = models.IntegerField("排序", default=0)
    address = models.CharField("地址", max_length=200, null=True, blank=True)
    social_credit_code = models.CharField("社会信用代码", max_length=20, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    bussness_contact_person = models.CharField("商务联系人", max_length=50, null=True, blank=True)
    bussness_contact_phone = models.CharField("商务联系电话", max_length=20, null=True, blank=True)
    aftersale_contact_person = models.CharField("售后联系人", max_length=50, null=True, blank=True)
    aftersale_contact_phone = models.CharField("售后联系电话", max_length=20, null=True, blank=True)

    def __str__(self):
        return self.name


class Supplier(BaseColumnsModel):
    class Meta:
        db_table = "baseinfo_supplier"
        verbose_name = "供应厂商"
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=["code"]),
        ]

    # company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50, unique=True)
    order = models.IntegerField("排序", default=0)
    address = models.CharField("地址", max_length=200, null=True, blank=True)
    rating = models.CharField("评级", max_length=10, choices=(("一级","一级"), ("二级","二级")), null=True, blank=True)
    social_credit_code = models.CharField("社会信用代码", max_length=20, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    bussness_contact_person = models.CharField("商务联系人", max_length=50, null=True, blank=True)
    bussness_contact_phone = models.CharField("商务联系电话", max_length=20, null=True, blank=True)
    aftersale_contact_person = models.CharField("售后联系人", max_length=50, null=True, blank=True)
    aftersale_contact_phone = models.CharField("售后联系电话", max_length=20, null=True, blank=True)

    def __str__(self):
        return self.name


class AssetCategory(BaseColumnsModel):
    class Meta:
        db_table = "baseinfo_asset_category"
        verbose_name = "资产分类"
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=["code"]),
        ]

    # company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50, unique=True)
    asset_value_level = models.CharField("资产价值级别", max_length=10, choices=(("consumable", "易耗品"), ("high", "高价值"), ("low", "低价值"), ("norm", "标准物品")), default="norm")
    use_cycle = models.IntegerField("使用周期(月)", null=True, blank=True)
    residual_value_rate = models.FloatField("残值率", default=0)
    unit = models.CharField("计量单位", max_length=50, null=True, blank=True)
    tag = models.CharField("标签", max_length=50, null=True, blank=True)
    utilization = models.CharField("用途", max_length=50, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    parent = models.ForeignKey("self", verbose_name="父级分类", null=True, blank=True, on_delete=models.SET_NULL, related_name="direct_children")
    basic_parent = models.ForeignKey("self", verbose_name="顶级父类", null=True, blank=True, on_delete=models.SET_NULL, related_name="all_children")

    def __str__(self):
        return self.name
    
    def get_full_name(self):
        if self.parent is None:
            return self.name
        else:
            return self.parent.get_full_name() + "/" + self.name
        
    @property
    def full_name(self):
        return self.get_full_name()
    
    get_full_name.short_description = "分类全称"


class AssetStatus(BaseColumnsModel):
    class Meta:
        db_table = "baseinfo_asset_status"
        verbose_name = "资产状态"
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=["code"]),
        ]

    # company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50, unique=True)
    order = models.IntegerField("排序", default=0)
    status_type = models.CharField("类型", max_length=10, choices=(("system", "系统级"), ("user", "用户级")), default="system")
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    def __str__(self):
        return self.name


class AssetDisposalWay(BaseColumnsModel):
    class Meta:
        db_table = "baseinfo_asset_disposal_way"
        verbose_name = "资产处置方式"
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=["code"]),
        ]

    # company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50, unique=True)
    status = models.ForeignKey("baseinfo.AssetStatus", verbose_name="资产状态", null=True, blank=True, on_delete=models.SET_NULL)
    enabled = models.BooleanField("是否启用", default=True)
    is_clear = models.BooleanField("是否结清", default=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    def __str__(self):
        return self.name


class CalenderHoliday(BaseModel):
    class Meta:
        db_table = "baseinfo_calender_holiday"
        verbose_name = "节假日"
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=["date"]),
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    date = models.DateField("日期")