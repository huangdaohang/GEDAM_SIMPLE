from django.db import models
from assetManage.models import *
from GEDAMAPI.models import BaseColumnsModel, BaseModel


# Create your models here.
class Machine(Asset):
    class Meta:
        db_table = "machine"
        verbose_name = "设备"
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name
    

class MachineOtherInfo(BaseModel):
    class Meta:
        db_table = "machine_other_info"
        verbose_name = "设备补充信息"
        verbose_name_plural = verbose_name
    
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    machine = models.ForeignKey("Machine", verbose_name="设备", null=True, blank=True, on_delete=models.SET_NULL)
    other_col = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="补充信息字段名", null=True, blank=True, on_delete=models.SET_NULL)
    other_value = models.CharField("补充信息值", max_length=50, null=True, blank=True)


################################### 备件相关 ###################################
class SparePart(BaseColumnsModel):
    class Meta:
        db_table = "spare_part"
        verbose_name = "备件"
        verbose_name_plural = verbose_name
        unique_together = (("company", "code"),)

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    assetcategory = models.ForeignKey("baseinfo.AssetCategory", verbose_name="资产类别", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("备件名称", max_length=50, null=True, blank=True)
    code = models.CharField("备件编码", max_length=50)
    model = models.CharField("备件型号", max_length=50, null=True, blank=True)
    specification = models.CharField("规格", max_length=50, null=True, blank=True)
    unit = models.CharField("计量单位", max_length=10, null=True, blank=True)
    price = models.FloatField("单价", default=0, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)


class MachineSparePartConfig(BaseModel):
    class Meta:
        db_table = "machine_spare_part_config"
        verbose_name = "设备备件配置"
        verbose_name_plural = verbose_name
    
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    machine = models.ForeignKey("Machine", verbose_name="设备", null=True, blank=True, on_delete=models.SET_NULL)
    spare_part = models.ForeignKey("SparePart", verbose_name="备件", null=True, blank=True, on_delete=models.SET_NULL)


class SparePartInventory(BaseColumnsModel):
    class Meta:
        db_table = "spare_part_inventory"
        verbose_name = "备件库存"
        verbose_name_plural = verbose_name
    
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    spare_part = models.ForeignKey("SparePart", verbose_name="备件", null=True, blank=True, on_delete=models.SET_NULL)
    # address =  models.ForeignKey("warehouse.Address", verbose_name="存放位置", null=True, blank=True, on_delete=models.SET_NULL)  # warehouse 模块已移除
    # warehouse = models.ForeignKey("warehouse.Warehouse", verbose_name="所在仓库", null=True, blank=True, on_delete=models.SET_NULL)  # warehouse 模块已移除
    # storage_location = models.ForeignKey("warehouse.StorageLocation", verbose_name="所在库位", null=True, blank=True, on_delete=models.SET_NULL)  # warehouse 模块已移除
    quantity = models.IntegerField("剩余库存", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)


################################### 备件出入库相关逻辑 ###################################
class SparePartInputOrder(BaseColumnsModel):
    class Meta:
        db_table = "spare_part_input_order"
        verbose_name = "备件入库单"
        verbose_name_plural = verbose_name
    
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    input_type = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="入库类型", null=True, blank=True, on_delete=models.SET_NULL)
    supplier = models.ForeignKey("baseinfo.Supplier", verbose_name="供应商", null=True, blank=True, on_delete=models.SET_NULL)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_spare_part_input_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    input_time = models.DateTimeField("入库时间", null=True, blank=True)

    def __str__(self):
        return self.name


class SparePartInputDetail(BaseModel):
    class Meta:
        db_table = "spare_part_input_detail"
        verbose_name = "备件入库明细"
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=["input_time"]),
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    order = models.ForeignKey("SparePartInputOrder", verbose_name="备件入库单", null=True, blank=True, on_delete=models.CASCADE, related_name="details")
    supplier = models.ForeignKey("baseinfo.Supplier", verbose_name="供应商", null=True, blank=True, on_delete=models.SET_NULL)
    spare_part = models.ForeignKey("SparePart", verbose_name="备件", null=True, blank=True, on_delete=models.SET_NULL)
    # warehouse = models.ForeignKey("warehouse.Warehouse", verbose_name="目标仓库", null=True, blank=True, on_delete=models.SET_NULL)  # warehouse 模块已移除
    # storage_location = models.ForeignKey("warehouse.StorageLocation", verbose_name="目标库位", null=True, blank=True, on_delete=models.SET_NULL)  # warehouse 模块已移除
    input_quantity = models.IntegerField("入库数量", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    
    input_time = models.DateTimeField("入库时间", null=True, blank=True)
    quantity = models.IntegerField("剩余数量", default=0)


class SparePartOutputOrder(BaseColumnsModel):
    class Meta:
        db_table = "spare_part_output_order"
        verbose_name = "备件出库单"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    output_type = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="出库类型", null=True, blank=True, on_delete=models.SET_NULL)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_spare_part_output_order")
    utilization_organ_id = models.CharField("领用组织ID", max_length=32, null=True, blank=True)
    utilization_organ_type = models.CharField("领用组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)
    utilization_people = models.ForeignKey("customAuth.User", verbose_name="领用人员", null=True, blank=True, on_delete=models.SET_NULL, related_name="used_sparepart_output_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    output_time = models.DateTimeField("出库时间", null=True, blank=True)

    def __str__(self):
        return self.name


class SparePartOutputDetail(BaseModel):
    class Meta:
        db_table = "spare_part_output_detail"
        verbose_name = "备件出库明细"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    order = models.ForeignKey("SparePartOutputOrder", verbose_name="备件出库单", null=True, blank=True, on_delete=models.CASCADE, related_name="details")
    spare_part = models.ForeignKey("SparePart", verbose_name="备件", null=True, blank=True, on_delete=models.SET_NULL)
    # warehouse = models.ForeignKey("warehouse.Warehouse", verbose_name="来源仓库", null=True, blank=True, on_delete=models.SET_NULL)  # warehouse 模块已移除
    # storage_location = models.ForeignKey("warehouse.StorageLocation", verbose_name="来源库位", null=True, blank=True, on_delete=models.SET_NULL)  # warehouse 模块已移除
    quantity = models.IntegerField("数量", default=0)
    ramain_quantity = models.IntegerField("剩余数量", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    output_time = models.DateTimeField("出库时间", null=True, blank=True)


class SparePartAllotOrder(BaseColumnsModel):
    class Meta:
        db_table = "spare_part_allot_order"
        verbose_name = "备件调拨单"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_spare_part_allot_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    # source_warehouse = models.ForeignKey("warehouse.Warehouse", verbose_name="源仓库", null=True, blank=True, on_delete=models.SET_NULL, related_name="source_warehouse_of_spare_part_allot_order")  # warehouse 模块已移除
    # source_storage_location = models.ForeignKey("warehouse.StorageLocation", verbose_name="源库位", null=True, blank=True, on_delete=models.SET_NULL, related_name="source_storage_location_of_spare_part_allot_order")  # warehouse 模块已移除
    spare_part = models.ForeignKey("SparePart", verbose_name="备件", null=True, blank=True, on_delete=models.SET_NULL)
    quantity = models.IntegerField("调拨数量", default=0)
    # target_warehouse = models.ForeignKey("warehouse.Warehouse", verbose_name="目标仓库", null=True, blank=True, on_delete=models.SET_NULL, related_name="target_warehouse_of_spare_part_allot_order")  # warehouse 模块已移除
    # target_storage_location = models.ForeignKey("warehouse.StorageLocation", verbose_name="目标库位", null=True, blank=True, on_delete=models.SET_NULL, related_name="target_storage_location_of_spare_part_allot_order")  # warehouse 模块已移除
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    input_time = models.DateTimeField("入库时间", null=True, blank=True)