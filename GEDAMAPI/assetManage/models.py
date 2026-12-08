from django.db import models
from GEDAMAPI.models import BaseModel, BaseColumnsModel


# Create your models here.
# ######################### 资产基本信息 #########################
class Asset(BaseColumnsModel):
    class Meta:
        db_table = "asset"
        verbose_name = "资产"
        verbose_name_plural = verbose_name
        unique_together = (("company", "code"),)

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    sequence_number = models.CharField("序列号", max_length=50, null=True, blank=True)
    assetstatus = models.ForeignKey("baseinfo.AssetStatus", verbose_name="资产状态", null=True, blank=True, on_delete=models.SET_NULL)
    rfid = models.CharField("RFID", max_length=50, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    # 资产属性
    # iteminformation = models.ForeignKey("warehouse.ItemInformation", verbose_name="物品档案", null=True, blank=True, on_delete=models.SET_NULL)
    assetcategory = models.ForeignKey("baseinfo.AssetCategory", verbose_name="资产类别", null=True, blank=True, on_delete=models.SET_NULL)
    assetvendor = models.ForeignKey("baseinfo.AssetVendor", verbose_name="资产厂商", null=True, blank=True, on_delete=models.SET_NULL)
    assetbrand = models.ForeignKey("baseinfo.AssetBrand", verbose_name="资产品牌", null=True, blank=True, on_delete=models.SET_NULL)
    asset_from = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="来源", null=True, blank=True, on_delete=models.SET_NULL)
    model = models.CharField("规格型号", max_length=50, null=True, blank=True)
    unit = models.CharField("计量单位", max_length=50, null=True, blank=True)
    asset_value_level = models.CharField("资产价值级别", max_length=10, choices=(("consumable", "易耗品"), ("high", "高价值"), ("low", "低价值"), ("norm", "标准物品")), default="norm")
    utilization = models.CharField("用途", max_length=50, null=True, blank=True)
    # address =  models.ForeignKey("warehouse.Address", verbose_name="存放位置", null=True, blank=True, on_delete=models.SET_NULL)
    detail_address = models.CharField("详细位置", max_length=200, null=True, blank=True)
    # storagelocation = models.ForeignKey("warehouse.StorageLocation", verbose_name="所在库位", null=True, blank=True, on_delete=models.SET_NULL)
    level = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="资产管理等级", null=True, blank=True, on_delete=models.SET_NULL, related_name="asset_level")
    parent = models.ForeignKey("self", verbose_name="父级资产", null=True, blank=True, on_delete=models.SET_NULL)

    # 相关人员速查
    utilizer_is_company = models.BooleanField("由公司使用", default=False)
    utilizer_is_dep = models.BooleanField("由部门使用", default=False)
    utilizer_is_workteam = models.BooleanField("由班组使用", default=False)
    utilizer_is_people = models.BooleanField("由人员使用", default=False)

    is_draft = models.BooleanField("是否草稿", default=True)
    is_machine = models.BooleanField("是否为设备", default=False)

    def __str__(self):
        return self.name
    

class AssetFile(BaseModel):
    class Meta:
        db_table = "asset_file"
        verbose_name = "资产附件"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    asset = models.ForeignKey("Asset", verbose_name="资产", on_delete=models.CASCADE)
    # file_path = models.CharField("文件路径", max_length=200)
    name = models.CharField("文件名", max_length=200, null=True, blank=True)
    url = models.CharField("文件URL", max_length=400, null=True, blank=True)


class AssetImage(BaseModel):
    class Meta:
        db_table = "asset_image"
        verbose_name = "资产图片"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    asset = models.ForeignKey("Asset", verbose_name="资产", on_delete=models.CASCADE)
    # img_path = models.CharField("文件路径", max_length=200)
    name = models.CharField("文件名", max_length=200, null=True, blank=True)
    url = models.CharField("文件URL", max_length=400, null=True, blank=True)


class AssetUtilizationCompany(BaseModel):
    class Meta:
        db_table = "asset_utilization_company"
        verbose_name = "资产使用公司"
        verbose_name_plural = verbose_name

    asset = models.ForeignKey("Asset", verbose_name="资产", on_delete=models.CASCADE)
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    is_ing = models.BooleanField("是否在用", default=True)
    start_time = models.DateTimeField("开始时间", auto_now_add=True)
    end_time = models.DateTimeField("结束时间", null=True, blank=True)


class AssetUtilizationDepartment(BaseModel):
    class Meta:
        db_table = "asset_utilization_department"
        verbose_name = "资产使用部门"
        verbose_name_plural = verbose_name

    asset = models.ForeignKey("Asset", verbose_name="资产", on_delete=models.CASCADE)
    department = models.ForeignKey("organization.Department", verbose_name="所属部门", null=True, blank=True, on_delete=models.SET_NULL)
    is_ing = models.BooleanField("是否在用", default=True)
    start_time = models.DateTimeField("开始时间", auto_now_add=True)
    end_time = models.DateTimeField("结束时间", null=True, blank=True)


class AssetUtilizationWorkteam(BaseModel):
    class Meta:
        db_table = "asset_utilization_workteam"
        verbose_name = "资产使用班组"
        verbose_name_plural = verbose_name

    asset = models.ForeignKey("Asset", verbose_name="资产", on_delete=models.CASCADE)
    workteam = models.ForeignKey("organization.Workteam", verbose_name="所属班组", null=True, blank=True, on_delete=models.SET_NULL)
    is_ing = models.BooleanField("是否在用", default=True)
    start_time = models.DateTimeField("开始时间", auto_now_add=True)
    end_time = models.DateTimeField("结束时间", null=True, blank=True)


class AssetUtilizationPeople(BaseModel):
    class Meta:
        db_table = "asset_utilization_people"
        verbose_name = "资产使用人员"
        verbose_name_plural = verbose_name

    asset = models.ForeignKey("Asset", verbose_name="资产", on_delete=models.CASCADE)
    user = models.ForeignKey("customAuth.User", verbose_name="使用人员", null=True, blank=True, on_delete=models.SET_NULL)
    is_ing = models.BooleanField("是否在用", default=True)
    start_time = models.DateTimeField("开始时间", auto_now_add=True)
    end_time = models.DateTimeField("结束时间", null=True, blank=True)


class AssetManager(BaseModel):
    class Meta:
        db_table = "asset_manager"
        verbose_name = "资产管理人员"
        verbose_name_plural = verbose_name

    asset = models.ForeignKey("Asset", verbose_name="资产", on_delete=models.CASCADE)
    manager = models.ForeignKey("customAuth.User", verbose_name="管理人员", on_delete=models.CASCADE)


class AssetMaintenanceInfo(BaseModel):
    class Meta:
        db_table = "asset_maintenance_info"
        verbose_name = "资产维保信息"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    asset = models.OneToOneField("Asset", verbose_name="资产", on_delete=models.CASCADE, related_name="maintenance_info")
    maintenance_status = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="维保状态", null=True, blank=True, on_delete=models.SET_NULL, related_name="maintenance_status")
    maintenance_start_time = models.DateTimeField("维保开始时间", null=True, blank=True)
    maintenance_end_time = models.DateTimeField("维保结束时间", null=True, blank=True)
    maintenance_method = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="维保方式", null=True, blank=True, on_delete=models.SET_NULL, related_name="maintenance_method")
    maintenance_manager = models.CharField("维保负责人", max_length=50, null=True, blank=True)
    suggest_method = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="建议维保方式", null=True, blank=True, on_delete=models.SET_NULL, related_name="suggest_method")
    maintenance_provider = models.ForeignKey("baseinfo.MaintenanceProvider", verbose_name="维保厂商", null=True, blank=True, on_delete=models.SET_NULL)
    maintenance_contact_person = models.CharField("维保联系人", max_length=50, null=True, blank=True)
    maintenance_contact_phone = models.CharField("维保联系电话", max_length=20, null=True, blank=True)
    maintenance_description = models.CharField("备注", max_length=200, null=True, blank=True)


class AssetFinancialInfo(BaseModel):
    class Meta:
        db_table = "asset_financial_info"
        verbose_name = "资产财务信息"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    asset = models.OneToOneField("Asset", verbose_name="资产", on_delete=models.CASCADE, related_name="financial_info")
    financial_category = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="财务分类", null=True, blank=True, on_delete=models.SET_NULL, related_name="financial_category")
    financial_option = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="财务选项", null=True, blank=True, on_delete=models.SET_NULL, related_name="financial_option")
    expense_item = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="费用项目", null=True, blank=True, on_delete=models.SET_NULL, related_name="expense_item")
    depreciation_code = models.CharField("折旧编号", max_length=50, null=True, blank=True)
    present_value = models.FloatField("资产现值", null=True, blank=True)
    post_date = models.DateField("入账日期", null=True, blank=True)
    tax_exclusive_cost = models.FloatField("未税成本", null=True, blank=True)
    financial_description = models.CharField("备注", max_length=200, null=True, blank=True)


class AssetLog(BaseModel):
    class Meta:
        db_table = "asset_log"
        verbose_name = "资产日志"
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=["operate_time"])
        ]

    asset = models.ForeignKey("Asset", verbose_name="资产", on_delete=models.CASCADE)
    operation_type = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="操作类型", null=True, blank=True, on_delete=models.SET_NULL)
    operate_content = models.CharField("操作内容", max_length=500, null=True, blank=True)
    operator = models.ForeignKey("customAuth.User", verbose_name="操作人", null=True, blank=True, on_delete=models.SET_NULL)
    operate_time = models.DateTimeField("操作时间", auto_now_add=True)
    description = models.CharField("备注", max_length=200, null=True, blank=True)


# ######################### 资产信息变更逻辑数据 #########################
class AssetBaseChangeOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_base_change_order"
        verbose_name = "资产基础变更单"
        verbose_name_plural = "资产变更单-基础数据变更"
        indexes = [
            models.Index(fields=["initiator"]),
            models.Index(fields=["change_date"])
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL, related_name="asset_base_change_order")
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_base_change_order")
    change_date = models.DateField("申请日期", auto_now_add=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    asset_company = models.ForeignKey("organization.Company", verbose_name="资产公司", null=True, blank=True, on_delete=models.SET_NULL, related_name="asset_base_change_asset")
    utilization_organ_id = models.CharField("领用组织ID", max_length=32, null=True, blank=True)
    utilization_organ_type = models.CharField("领用组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)
    utilization_people = models.ForeignKey("customAuth.User", verbose_name="使用人员", null=True, blank=True, on_delete=models.SET_NULL, related_name="used_asset_change_order")
    asset_manager = models.ForeignKey("customAuth.User", verbose_name="资产管理人员", null=True, blank=True, on_delete=models.SET_NULL, related_name="managed_asset_change_order")
    asset_name =  models.CharField("资产名称", max_length=50)
    sequence_number = models.CharField("资产序列号", max_length=50, null=True, blank=True)
    assetstatus = models.ForeignKey("baseinfo.AssetStatus", verbose_name="资产状态", null=True, blank=True, on_delete=models.SET_NULL)
    assetcategory = models.ForeignKey("baseinfo.AssetCategory", verbose_name="资产类别", null=True, blank=True, on_delete=models.SET_NULL)
    assetvendor = models.ForeignKey("baseinfo.AssetVendor", verbose_name="资产厂商", null=True, blank=True, on_delete=models.SET_NULL)
    assetbrand = models.ForeignKey("baseinfo.AssetBrand", verbose_name="资产品牌", null=True, blank=True, on_delete=models.SET_NULL)
    asset_from = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="来源", null=True, blank=True, on_delete=models.SET_NULL)
    model = models.CharField("规格型号", max_length=50, null=True, blank=True)
    unit = models.CharField("计量单位", max_length=50, null=True, blank=True)
    asset_value_level = models.CharField("资产价值级别", max_length=10, choices=(("consumable", "易耗品"), ("high", "高价值"), ("low", "低价值"), ("norm", "标准物品")), default="norm")
    asset_utilization = models.CharField("资产用途", max_length=200, null=True, blank=True)
    # address =  models.ForeignKey("warehouse.Address", verbose_name="存放位置", null=True, blank=True, on_delete=models.SET_NULL)
    detail_address = models.CharField("详细位置", max_length=200, null=True, blank=True)
    # storagelocation = models.ForeignKey("warehouse.StorageLocation", verbose_name="所在库位", null=True, blank=True, on_delete=models.SET_NULL)
    asset_description = models.CharField("资产描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    change_time = models.DateTimeField("变更时间", null=True, blank=True)


class AssetBaseChangeDataSheet(BaseModel):
    class Meta:
        db_table = "asset_base_change_data_sheet"
        verbose_name = "资产基础变更附属dataSheet"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    change_order = models.ForeignKey("AssetBaseChangeOrder", verbose_name="变更单", on_delete=models.CASCADE, related_name="dataSheet")
    sheet_path = models.CharField("数据对象路径", max_length=200, null=False, blank=False)


class AssetBaseChangeDetail(BaseModel):
    class Meta:
        db_table = "asset_base_change_detail"
        verbose_name = "资产基础变更单明细"
        verbose_name_plural = verbose_name

    change_order = models.ForeignKey("AssetBaseChangeOrder", verbose_name="变更单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetMaintenanceChangeOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_maintenance_change_order"
        verbose_name = "资产维保变更单"
        verbose_name_plural = "资产变更单-维保数据变更"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_maintenance_change_order")
    change_date = models.DateField("申请日期", auto_now_add=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    maintenance_status = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="维保状态", null=True, blank=True, on_delete=models.SET_NULL, related_name="asset_maintenance_change_maintenance_status")
    maintenance_start_time = models.DateTimeField("维保开始时间", null=True, blank=True)
    maintenance_end_time = models.DateTimeField("维保结束时间", null=True, blank=True)
    maintenance_method = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="维保方式", null=True, blank=True, on_delete=models.SET_NULL, related_name="asset_maintenance_change_maintenance_method")
    # maintenance_manager = models.ForeignKey("customAuth.User", verbose_name="维保负责人", null=True, blank=True, on_delete=models.SET_NULL)
    maintenance_manager = models.CharField("维保负责人", max_length=50, null=True, blank=True)
    suggest_method = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="建议维保方式", null=True, blank=True, on_delete=models.SET_NULL, related_name="asset_maintenance_change_suggest_method")
    maintenance_provider = models.ForeignKey("baseinfo.MaintenanceProvider", verbose_name="维保厂商", null=True, blank=True, on_delete=models.SET_NULL)
    maintenance_contact_person = models.CharField("维保联系人", max_length=50, null=True, blank=True)
    maintenance_contact_phone = models.CharField("维保联系电话", max_length=20, null=True, blank=True)
    maintenance_description = models.CharField("维保备注", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    change_time = models.DateTimeField("变更时间", null=True, blank=True)


class AssetMaintenanceChangeDataSheet(BaseModel):
    class Meta:
        db_table = "asset_maintenance_change_data_sheet"
        verbose_name = "资产维保变更附属dataSheet"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    change_order = models.ForeignKey("AssetMaintenanceChangeOrder", verbose_name="变更单", on_delete=models.CASCADE, related_name="dataSheet")
    sheet_path = models.CharField("数据对象路径", max_length=200, null=False, blank=False)


class AssetMaintenanceChangeDetail(BaseModel):
    class Meta:
        db_table = "asset_maintenance_change_detail"
        verbose_name = "资产维保变更单明细"
        verbose_name_plural = verbose_name

    change_order = models.ForeignKey("AssetMaintenanceChangeOrder", verbose_name="变更单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetFinancialChangeOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_financial_change_order"
        verbose_name = "资产财务变更单"
        verbose_name_plural = "资产变更单-财务数据变更"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_financial_change_order")
    change_date = models.DateField("申请日期", auto_now_add=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    financial_category = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="财务分类", null=True, blank=True, on_delete=models.SET_NULL, related_name="asset_financial_change_financial_category")
    financial_option = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="财务选项", null=True, blank=True, on_delete=models.SET_NULL, related_name="asset_financial_change_financial_option")
    expense_item = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="费用项目", null=True, blank=True, on_delete=models.SET_NULL, related_name="asset_financial_change_expense_item")
    depreciation_code = models.CharField("折旧编号", max_length=50, null=True, blank=True)
    present_value = models.FloatField("资产现值", null=True, blank=True)
    post_date = models.DateField("入账日期", null=True, blank=True)
    tax_exclusive_cost = models.FloatField("未税成本", null=True, blank=True)
    financial_description = models.CharField("财务备注", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    change_time = models.DateTimeField("变更时间", null=True, blank=True)


class AssetFinancialChangeDataSheet(BaseModel):
    class Meta:
        db_table = "asset_financial_change_data_sheet"
        verbose_name = "资产财务变更附属dataSheet"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    change_order = models.ForeignKey("AssetFinancialChangeOrder", verbose_name="变更单", on_delete=models.CASCADE, related_name="dataSheet")
    sheet_path = models.CharField("数据对象路径", max_length=200, null=False, blank=False)


class AssetFinancialChangeDetail(BaseModel):
    class Meta:
        db_table = "asset_financial_change_detail"
        verbose_name = "资产财务变更单明细"
        verbose_name_plural = verbose_name

    change_order = models.ForeignKey("AssetFinancialChangeOrder", verbose_name="变更单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


# ######################### 资产流转相关逻辑数据 #########################
class AssetInputOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_input_order"
        verbose_name = "资产入库单"
        verbose_name_plural = "资产流转单-入库单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    supplier = models.ForeignKey("baseinfo.Supplier", verbose_name="供应商", null=True, blank=True, on_delete=models.SET_NULL)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_input_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    manager = models.ForeignKey("customAuth.User", verbose_name="资产管理人", null=True, blank=True, on_delete=models.SET_NULL, related_name="managed_asset_input_order")
    
    is_done = models.BooleanField("是否完成", default=False)
    input_time = models.DateTimeField("入库时间", null=True, blank=True)

    def __str__(self):
        return self.name
    

class AssetInputDetail(BaseModel):
    class Meta:
        db_table = "asset_input_detail"
        verbose_name = "资产入库单明细"
        verbose_name_plural = verbose_name

    input_order = models.ForeignKey("AssetInputOrder", verbose_name="入库单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetDistributionOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_distribution_order"
        verbose_name = "资产派发单"
        verbose_name_plural = "资产流转单-派发单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_distribution_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    application_organ_id = models.CharField("领用组织ID", max_length=32, null=True, blank=True)
    application_organ_type = models.CharField("领用组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)
    utilization_people = models.ForeignKey("customAuth.User", verbose_name="使用人员", null=True, blank=True, on_delete=models.SET_NULL, related_name="used_asset_distribution_order")
    # address = models.ForeignKey("warehouse.Address", verbose_name="存放位置", null=True, blank=True, on_delete=models.SET_NULL)
    detail_address = models.CharField("详细位置", max_length=200, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    distribution_time = models.DateTimeField("派发时间", null=True, blank=True)


class AssetDistributionDetail(BaseModel):
    class Meta:
        db_table = "asset_distribution_detail"
        verbose_name = "资产派发单明细"
        verbose_name_plural = verbose_name

    distribution_order = models.ForeignKey("AssetDistributionOrder", verbose_name="派发单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetReturnWarehouseOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_return_warehouse_order"
        verbose_name = "资产退库单"
        verbose_name_plural = "资产流转单-退库单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_returnwarehouse_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    application_organ_id = models.CharField("退库组织ID", max_length=32, null=True, blank=True)
    application_organ_type = models.CharField("退库组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)
    # address = models.ForeignKey("warehouse.Address", verbose_name="存放位置", null=True, blank=True, on_delete=models.SET_NULL)
    detail_address = models.CharField("详细位置", max_length=200, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    return_time = models.DateTimeField("退库时间", null=True, blank=True)


class AssetReturnWarehouseDetail(BaseModel):
    class Meta:
        db_table = "asset_return_warehouse_detail"
        verbose_name = "资产退库单明细"
        verbose_name_plural = verbose_name

    return_warehouse_order = models.ForeignKey("AssetReturnWarehouseOrder", verbose_name="退库单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetBorrowOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_borrow_order"
        verbose_name = "资产借用单"
        verbose_name_plural = "资产流转单-借用单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_borrow_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    borrow_pepole = models.ForeignKey("customAuth.User", verbose_name="借用人", null=True, blank=True, on_delete=models.SET_NULL, related_name="borrowed_asset_borrow_order")
    borrow_status = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="借用状态", null=True, blank=True, on_delete=models.SET_NULL)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    
    is_done = models.BooleanField("是否完成", default=False)
    borrow_time = models.DateTimeField("借出时间", null=True, blank=True)
    scheduled_return_time = models.DateTimeField("预计归还时间", null=True, blank=True)
    actual_return_time = models.DateTimeField("实际归还时间", null=True, blank=True)


class AssetBorrowDetail(BaseModel):
    class Meta:
        db_table = "asset_borrow_detail"
        verbose_name = "资产借用单明细"
        verbose_name_plural = verbose_name

    borrow_order = models.ForeignKey("AssetBorrowOrder", verbose_name="借用单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetBorrowPeople(BaseModel):
    class Meta:
        db_table = "asset_borrow_people"
        verbose_name = "资产借用人员"
        verbose_name_plural = verbose_name

    borrow_order = models.ForeignKey("AssetBorrowOrder", verbose_name="借用单", on_delete=models.CASCADE)
    return_order = models.ForeignKey("AsssetReturnOrder", verbose_name="归还单", null=True, blank=True, on_delete=models.SET_NULL)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)
    people = models.ForeignKey("customAuth.User", verbose_name="人员", null=True, blank=True, on_delete=models.SET_NULL)
    is_ing = models.BooleanField("是否在用", default=True)
    start_time = models.DateTimeField("开始时间", auto_now_add=True)
    end_time = models.DateTimeField("结束时间", null=True, blank=True)


class AsssetReturnOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_return_order"
        verbose_name = "资产归还单"
        verbose_name_plural = "资产流转单-归还单"
        indexes = [
            models.Index(fields=["return_time"])
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_return_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    application_organ_id = models.CharField("归还组织ID", max_length=32, null=True, blank=True)
    application_organ_type = models.CharField("归还组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)
    # utilization_people = models.ForeignKey("customAuth.User", verbose_name="使用人员", null=True, blank=True, on_delete=models.SET_NULL, related_name="used_asset_return_order")
    # address = models.ForeignKey("warehouse.Address", verbose_name="存放位置", null=True, blank=True, on_delete=models.SET_NULL)  # warehouse 模块已移除
    detail_address = models.CharField("详细位置", max_length=200, null=True, blank=True)
    manager = models.ForeignKey("customAuth.User", verbose_name="资产管理人", null=True, blank=True, on_delete=models.SET_NULL, related_name="managed_asset_return_order")
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    return_time = models.DateTimeField("退还时间", null=True, blank=True)


class AssetReturnDetail(BaseModel):
    class Meta:
        db_table = "asset_return_detail"
        verbose_name = "资产归还单明细"
        verbose_name_plural = verbose_name

    return_order = models.ForeignKey("AsssetReturnOrder", verbose_name="归还单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetAllotOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_allot_order"
        verbose_name = "资产调拨单"
        verbose_name_plural = "资产流转单-调拨单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_allot_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    to_company = models.ForeignKey("organization.Company", verbose_name="调入公司", null=True, blank=True, on_delete=models.SET_NULL, related_name="alloted_asset_allot_order")
    manager = models.ForeignKey("customAuth.User", verbose_name="资产管理人", null=True, blank=True, on_delete=models.SET_NULL, related_name="managed_asset_allot_order")
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    allot_time = models.DateTimeField("调拨时间", null=True, blank=True)


class AssetAllotDetail(BaseModel):
    class Meta:
        db_table = "asset_allot_detail"
        verbose_name = "资产调拨单明细"
        verbose_name_plural = verbose_name

    allot_order = models.ForeignKey("AssetAllotOrder", verbose_name="调拨单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetRelocationOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_relocation_order"
        verbose_name = "资产转移单"
        verbose_name_plural = "资产流转单-转移单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_relocation_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    application_organ_id = models.CharField("调入组织ID", max_length=32, null=True, blank=True)
    application_organ_type = models.CharField("调入组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)
    utilization_people = models.ForeignKey("customAuth.User", verbose_name="使用人员", null=True, blank=True, on_delete=models.SET_NULL, related_name="used_asset_relocation_order")
    manager = models.ForeignKey("customAuth.User", verbose_name="资产管理人", null=True, blank=True, on_delete=models.SET_NULL, related_name="managed_asset_relocation_order")
    # address = models.ForeignKey("warehouse.Address", verbose_name="存放位置", null=True, blank=True, on_delete=models.SET_NULL)
    detail_address = models.CharField("详细位置", max_length=200, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    relocation_time = models.DateTimeField("转移时间", null=True, blank=True)


class AssetRelocationDetail(BaseModel):
    class Meta:
        db_table = "asset_relocation_detail"
        verbose_name = "资产转移单明细"
        verbose_name_plural = verbose_name

    relocation_order = models.ForeignKey("AssetRelocationOrder", verbose_name="转移单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetDisposalOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_disposal_order"
        verbose_name = "资产处置单"
        verbose_name_plural = "资产流转单-处置单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_disposal_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    disposal_type = models.CharField("处置类型", max_length=10, choices=(("scrap", "废弃"), ("give", "外赠")), default="scrap")
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    disposal_time = models.DateTimeField("处置时间", null=True, blank=True)


class AssetDisposalDetail(BaseModel):
    class Meta:
        db_table = "asset_disposal_detail"
        verbose_name = "资产处置单明细"
        verbose_name_plural = verbose_name
    
    disposal_order = models.ForeignKey("AssetDisposalOrder", verbose_name="处置单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetScrapOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_scrap_order"
        verbose_name = "资产报废单"
        verbose_name_plural = "资产流转单-报废单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_scrap_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    scrap_method = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="报废方式", null=True, blank=True, on_delete=models.SET_NULL)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    scrap_time = models.DateTimeField("处置时间", null=True, blank=True)


class AssetScrapDetail(BaseModel):
    class Meta:
        db_table = "asset_scrap_detail"
        verbose_name = "资产报废单明细"
        verbose_name_plural = verbose_name
    
    scrap_order = models.ForeignKey("AssetScrapOrder", verbose_name="报废单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetClaimOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_claim_order"
        verbose_name = "资产领用单"
        verbose_name_plural = "资产流转单-领用单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_claim_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    application_organ_id = models.CharField("申请组织ID", max_length=32, null=True, blank=True)
    application_organ_type = models.CharField("申请组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)
    utilization_people = models.ForeignKey("customAuth.User", verbose_name="申请人员", null=True, blank=True, on_delete=models.SET_NULL, related_name="used_asset_claim_order")
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    apply_time = models.DateTimeField("领用时间", null=True, blank=True)


class AssetApplyDetail(BaseModel):
    class Meta:
        db_table = "asset_claim_detail"
        verbose_name = "资产领用单明细"
        verbose_name_plural = verbose_name

    apply_order = models.ForeignKey("AssetClaimOrder", verbose_name="领用单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetHandoverOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_handover_order"
        verbose_name = "资产交接单"
        verbose_name_plural = "资产流转单-交接单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_handover_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    application_organ_id = models.CharField("申请组织ID", max_length=32, null=True, blank=True)
    application_organ_type = models.CharField("申请组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)
    utilization_people = models.ForeignKey("customAuth.User", verbose_name="申请人员", null=True, blank=True, on_delete=models.SET_NULL, related_name="used_asset_handover_order")
    receive_organ_id = models.CharField("接收组织ID", max_length=32, null=True, blank=True)
    receive_organ_type = models.CharField("接收组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)
    receive_people = models.ForeignKey("customAuth.User", verbose_name="交接人", null=True, blank=True, on_delete=models.SET_NULL, related_name="received_asset_handover_order")
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    handover_time = models.DateTimeField("交接时间", null=True, blank=True)


class AssetHandoverDetail(BaseModel):
    class Meta:
        db_table = "asset_handover_detail"
        verbose_name = "资产交接单明细"
        verbose_name_plural = verbose_name

    handover_order = models.ForeignKey("AssetHandoverOrder", verbose_name="交接单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class AssetLossOrder(BaseColumnsModel):
    class Meta:
        db_table = "asset_loss_order"
        verbose_name = "资产报失单"
        verbose_name_plural = "资产流转单-报失单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=50)
    code = models.CharField("编码", max_length=50)
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_asset_loss_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    application_organ_id = models.CharField("申请组织ID", max_length=32, null=True, blank=True)
    application_organ_type = models.CharField("申请组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)
    application_people = models.ForeignKey("customAuth.User", verbose_name="申请人员", null=True, blank=True, on_delete=models.SET_NULL, related_name="applicated_asset_loss_order")
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    is_done = models.BooleanField("是否完成", default=False)
    loss_time = models.DateTimeField("报失时间", null=True, blank=True)


class AssetLossDetail(BaseModel):
    class Meta:
        db_table = "asset_loss_detail"
        verbose_name = "资产报失单明细"
        verbose_name_plural = verbose_name

    loss_order = models.ForeignKey("AssetLossOrder", verbose_name="报失单", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


# ######################### 资产盘点相关逻辑数据 #########################
class AssetInventoryPlan(BaseColumnsModel):
    class Meta:
        db_table = "asset_inventory_plan"
        verbose_name = "资产盘点计划"
        verbose_name_plural = "资产盘点计划"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=50)
    plan_type = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="计划类型", null=True, blank=True, on_delete=models.SET_NULL,related_name="plan_type")
    enabled = models.BooleanField("是否启用", default=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)


class AssetInventoryTask(BaseColumnsModel):
    class Meta:
        db_table = "asset_inventory_task"
        verbose_name = "资产盘点任务"
        verbose_name_plural = "资产盘点任务"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL, related_name="inventory_task_company")
    plan = models.ForeignKey("AssetInventoryPlan", verbose_name="盘点计划", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128)
    code = models.CharField("编码", max_length=128)
    task_status = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="任务状态", null=True, blank=True, on_delete=models.SET_NULL)
    all_personnel = models.BooleanField("是否全员盘点", default=False)
    start_time = models.DateTimeField("开始时间", null=True, blank=True)
    end_time = models.DateTimeField("结束时间", null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    is_template = models.BooleanField("是否为模板", default=False)


class AssetInventoryTaskManager(BaseModel):
    class Meta:
        db_table = "asset_inventory_task_manager"
        verbose_name = "资产盘点任务负责人"
        verbose_name_plural = verbose_name

    inventory_task = models.ForeignKey("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE)
    manager = models.ForeignKey("customAuth.User", verbose_name="负责人", null=True, blank=True, on_delete=models.SET_NULL)


class AssetInventoryPersonnel(BaseModel):
    class Meta:
        db_table = "asset_inventory_personnel"
        verbose_name = "资产盘点人员"
        verbose_name_plural = verbose_name

    inventory_task = models.ForeignKey("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE)
    personnel = models.ForeignKey("customAuth.User", verbose_name="人员", null=True, blank=True, on_delete=models.SET_NULL)


class AssetInventoryPurchaseDateRange(BaseModel):
    class Meta:
        db_table = "asset_inventory_purchase_date_range"
        verbose_name = "资产盘点购置日期范围"
        verbose_name_plural = verbose_name

    inventory_task = models.OneToOneField("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE)
    start_date = models.DateField("开始日期", null=True, blank=True)
    end_date = models.DateField("结束日期", null=True, blank=True)


class AssetInventoryStatusRange(BaseModel):
    class Meta:
        db_table = "asset_inventory_status_range"
        verbose_name = "资产盘点状态范围"
        verbose_name_plural = "资产盘点范围-资产状态"

    inventory_task = models.ForeignKey("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE)
    assetstatus = models.ForeignKey("baseinfo.AssetStatus", verbose_name="资产状态", null=True, blank=True, on_delete=models.SET_NULL)


class AssetInventoryCompanyRange(BaseModel):
    class Meta:
        db_table = "asset_inventory_company_range"
        verbose_name = "资产盘点公司范围"
        verbose_name_plural = "资产盘点范围-资产所属公司"

    inventory_task = models.ForeignKey("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE)
    company = models.ForeignKey("organization.Company", verbose_name="公司", null=True, blank=True, on_delete=models.SET_NULL)


class AssetInventoryOrganRange(BaseModel):
    class Meta:
        db_table = "asset_inventory_organ_range"
        verbose_name = "资产盘点组织范围"
        verbose_name_plural = "资产盘点范围-资产使用组织"

    inventory_task = models.ForeignKey("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE)
    utilization_organ_id = models.CharField("使用组织ID", max_length=32, null=True, blank=True)
    utilization_organ_type = models.CharField("使用组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)


class AssetInventoryHolderRange(BaseModel):
    class Meta:
        db_table = "asset_inventory_holder_range"
        verbose_name = "资产盘点保管人范围"
        verbose_name_plural = "资产盘点范围-资产保管人"

    inventory_task = models.ForeignKey("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE)
    holder = models.ForeignKey("customAuth.User", verbose_name="保管人", null=True, blank=True, on_delete=models.SET_NULL)


class AssetInventoryCategoryRange(BaseModel):
    class Meta:
        db_table = "asset_inventory_category_range"
        verbose_name = "资产盘点分类范围"
        verbose_name_plural = "资产盘点范围-资产分类"

    inventory_task = models.ForeignKey("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE)
    category = models.ForeignKey("baseinfo.AssetCategory", verbose_name="分类", null=True, blank=True, on_delete=models.SET_NULL)


class AssetInventoryAddressRange(BaseModel):
    class Meta:
        db_table = "asset_inventory_address_range"
        verbose_name = "资产盘点位置范围"
        verbose_name_plural = "资产盘点范围-资产存放位置"

    inventory_task = models.ForeignKey("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE)
    # address = models.ForeignKey("warehouse.Address", verbose_name="存放位置", null=True, blank=True, on_delete=models.SET_NULL)


class AssetInventoryWarehouseRange(BaseModel):
    class Meta:
        db_table = "asset_inventory_warehouse_range"
        verbose_name = "资产盘点仓库范围"
        verbose_name_plural = "资产盘点范围-仓库"

    inventory_task = models.ForeignKey("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE)
    # warehouse = models.ForeignKey("warehouse.Warehouse", verbose_name="仓库", null=True, blank=True, on_delete=models.SET_NULL)


class AssetInventoryDetail(BaseModel):
    class Meta:
        db_table = "asset_inventory_detail"
        verbose_name = "资产盘点明细"
        verbose_name_plural = verbose_name

    inventory_task = models.ForeignKey("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE, related_name="detail_assets")
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)
    inventory_status = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="盘点状态", null=True, blank=True, on_delete=models.SET_NULL)
    inventory_time = models.DateTimeField("盘点时间", null=True, blank=True)
    inventory_personnel = models.ForeignKey("customAuth.User", verbose_name="盘点人", null=True, blank=True, on_delete=models.SET_NULL)
    inventory_note = models.CharField("盘点备注", max_length=200, null=True, blank=True)


class AssetInventoryDetailImage(BaseModel):
    class Meta:
        db_table = "asset_inventory_detail_image"
        verbose_name = "资产盘点明细图片"
        verbose_name_plural = verbose_name

    inventory_detail = models.ForeignKey("AssetInventoryDetail", verbose_name="盘点明细", on_delete=models.CASCADE)
    # img_path = models.CharField("文件路径", max_length=200)
    name = models.CharField("文件名", max_length=200, null=True, blank=True)
    url = models.CharField("文件URL", max_length=400, null=True, blank=True)

class AssetInventoryLog(BaseModel):
    class Meta:
        db_table = "asset_inventory_log"
        verbose_name = "资产盘点日志"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    inventory_task = models.ForeignKey("AssetInventoryTask", verbose_name="盘点任务", on_delete=models.CASCADE)
    asset = models.ForeignKey("Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)
    log_time = models.DateTimeField("日志时间", auto_now_add=True)
    operate_content = models.CharField("操作内容", max_length=200)
    operation_person = models.ForeignKey("customAuth.User", verbose_name="操作人", null=True, blank=True, on_delete=models.SET_NULL)
    log_note = models.CharField("日志备注", max_length=400, null=True, blank=True)