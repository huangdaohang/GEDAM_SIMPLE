from django.db import models
from django.utils import timezone
from GEDAMAPI.models import BaseModel, BaseColumnsModel


# Create your models here.
# ######################### 维保基础数据配置 #########################
class FaultCategory(BaseColumnsModel):
    class Meta:
        db_table = "fault_category"
        verbose_name = "故障类别"
        verbose_name_plural = "维修配置-故障类别"
        unique_together = (("company", "code"),)
    
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=False, blank=False)
    code = models.CharField("代码", max_length=128)
    order = models.IntegerField("排序", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    parent = models.ForeignKey("self", verbose_name="父级", null=True, blank=True, on_delete=models.SET_NULL, related_name="direct_children")
    basic_parent = models.ForeignKey("self", verbose_name="顶级", null=True, blank=True, on_delete=models.SET_NULL, related_name="all_children")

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
    

class EmergencyDegree(BaseColumnsModel):
    class Meta:
        db_table = "emergency_degree"
        verbose_name = "紧急程度"
        verbose_name_plural = "维修配置-紧急程度"
    
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=False, blank=False)
    code = models.CharField("代码", max_length=128)
    order = models.IntegerField("排序", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    def __str__(self):
        return self.name


class FaultReason(BaseColumnsModel):
    class Meta:
        db_table = "fault_reason"
        verbose_name = "故障缺陷档案"
        verbose_name_plural = "维修配置-故障原因"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=False, blank=False)
    code = models.CharField("代码", max_length=128)
    standard_time_limit = models.IntegerField("标准耗时（分）", default=120)
    fault_category = models.ForeignKey("FaultCategory", verbose_name="故障类别", null=True, blank=True, on_delete=models.SET_NULL)
    content = models.CharField("内容", max_length=200, null=True, blank=True)
    solution = models.TextField("解决方案", null=True, blank=True)
    enabled = models.BooleanField("是否启用", default=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)


class FaultInReasonFile(BaseModel):
    class Meta:
        db_table = "fault_reason_file"
        verbose_name = "故障缺陷档案附件"
        verbose_name_plural = "维修配置-故障原因附件"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    fault_information = models.ForeignKey("FaultReason", verbose_name="故障缺陷档案", null=False, blank=False, on_delete=models.CASCADE)
    # file_path = models.CharField("文件路径", max_length=200)
    name = models.CharField("文件名", max_length=200, null=True, blank=True)
    url = models.CharField("文件URL", max_length=400, null=True, blank=True)


class InspectionItem(BaseColumnsModel):
    class Meta:
        db_table = "inspection_item"
        verbose_name = "巡检项目"
        verbose_name_plural = "巡检配置-巡检项目"
        unique_together = (("company", "code"),)

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=True, blank=True)
    code = models.CharField("代码", max_length=128)
    enabled = models.BooleanField("是否启用", default=True)
    widget_type = models.CharField("控件类型", max_length=10, default="input")
    widget_config = models.CharField("控件配置", max_length=255, null=True, blank=True)
    widget_default_value = models.CharField("控件默认值", max_length=128, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    note = models.CharField("备注", max_length=200, null=True, blank=True)

    def __str__(self):
        return self.name


class InspetionAddress(BaseColumnsModel):
    class Meta:
        db_table = "inspection_address"
        verbose_name = "巡检位置"
        verbose_name_plural = "巡检配置-巡检位置"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=False, blank=False)
    code = models.CharField("代码", max_length=128)
    lati_longi = models.CharField("经纬度", max_length=50, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    parent = models.ForeignKey("self", verbose_name="上级", null=True, blank=True, on_delete=models.SET_NULL, related_name="direct_children")
    basic_parent = models.ForeignKey("self", verbose_name="顶级", null=True, blank=True, on_delete=models.SET_NULL, related_name="all_children")

    def get_full_name(self):
        if self.parent is None:
            return self.name
        else:
            return self.parent.get_full_name() + "/" + self.name
        
    @property
    def full_name(self):
        return self.get_full_name()
    
    def __str__(self):
        return self.name
    
    get_full_name.short_description = "全路径"


class InspectionPoint(BaseColumnsModel):
    class Meta:
        db_table = "inspection_point"
        verbose_name = "巡检点位"
        verbose_name_plural = "巡检配置-巡检点位"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=False, blank=False)
    code = models.CharField("代码", max_length=128)
    rfid = models.CharField("RFID", max_length=128, null=True, blank=True)
    order = models.IntegerField("排序", default=0)
    enabled = models.BooleanField("是否启用", default=True)
    address = models.ForeignKey("InspetionAddress", verbose_name="巡检位置", null=True, blank=True, on_delete=models.SET_NULL)
    longi = models.CharField("经度", max_length=50, null=True, blank=True)
    lati = models.CharField("纬度", max_length=50, null=True, blank=True)
    detail_address = models.CharField("详细位置", max_length=200, null=True, blank=True)
    content = models.TextField("巡检内容", null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    machine = models.ForeignKey("machineManage.Machine", verbose_name="设备", null=True, blank=True, on_delete=models.SET_NULL)
    items = models.ManyToManyField("InspectionItem", verbose_name="巡检项目", related_name="inspection_points")

    def __str__(self):
        return self.name
    

class InspectionPointImage(BaseModel):
    class Meta:
        db_table = "inspection_point_image"
        verbose_name = "巡检点位图片"
        verbose_name_plural = "巡检配置-巡检点位图片"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    point = models.ForeignKey("InspectionPoint", verbose_name="巡检点位", on_delete=models.CASCADE)
    # img_path = models.CharField("文件路径", max_length=200)
    name = models.CharField("文件名", max_length=200, null=True, blank=True)
    url = models.CharField("文件URL", max_length=400, null=True, blank=True)


class InspectionHandleMethod(BaseColumnsModel):
    class Meta:
        db_table = "inspection_handle_method"
        verbose_name = "巡检处理方式"
        verbose_name_plural = "巡检配置-巡检处理方式"
        unique_together = (("company", "code"),)

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=True, blank=True)
    code = models.CharField("代码", max_length=128)
    category = models.CharField("处理类别", max_length=100, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)


class InspectionRoute(BaseColumnsModel):
    class Meta:
        db_table = "inspection_route"
        verbose_name = "巡检路线"
        verbose_name_plural = "巡检配置-巡检路线"
        unique_together = (("company", "code"),)

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=False, blank=False)
    code = models.CharField("代码", max_length=128)
    order = models.IntegerField("排序", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)
    points = models.ManyToManyField("InspectionPoint", verbose_name="巡检点位", related_name="inspection_routes")


class MaintenanceItem(BaseColumnsModel):
    class Meta:
        db_table = "maintenance_item"
        verbose_name = "保养项目"
        verbose_name_plural = "保养配置-保养项目"
        unique_together = (("company", "code"),)

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=True, blank=True)
    code = models.CharField("代码", max_length=128)
    enabled = models.BooleanField("是否启用", default=True)
    maintenance_type = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="保养类型", null=True, blank=True, on_delete=models.SET_NULL, related_name="maintenance_item_maintenance_type")
    work_hours = models.FloatField("工时", default=1)
    content = models.TextField("内容", null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    def __str__(self):
        return self.name


class MaintenanceFile(BaseModel):
    class Meta:
        db_table = "maintenance_file"
        verbose_name = "保养手册"
        verbose_name_plural = "保养配置-保养手册"
    
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    item = models.ForeignKey("MaintenanceItem", verbose_name="保养项目", null=False, blank=False, on_delete=models.CASCADE, related_name="files")
    # file_path = models.CharField("文件路径", max_length=200)
    name = models.CharField("文件名", max_length=200, null=True, blank=True)
    url = models.CharField("文件URL", max_length=400, null=True, blank=True)


# ######################### 维保业务逻辑 #########################

# 报修单状态
REPAIR_ORDER_STATUS_CHOICES = (
    ("no_distribution", "未派单"),
    ("wait_repair", "待维修"),
    ("repairing", "维修中"),
    ("wait_accept", "待验收"),
    ("accept_not_pass", "验收未通过"),
    ("done", "完成"),
)

# AI 诊断知识沉淀状态
AI_KNOWLEDGE_STATUS_CHOICES = (
    ("raw", "原始"),
    ("verified", "已验证"),
    ("promoted", "已晋升"),
)

class RepairApplicationOrder(BaseColumnsModel):
    class Meta:
        db_table = "repair_application_order"
        verbose_name = "资产（含设备）报修单"
        verbose_name_plural = "维修业务逻辑-报修单"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["application_date"]),
            models.Index(fields=["plan_done_time"]),
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    # approval = models.ForeignKey("flow.ApprovalRecord", verbose_name="审批记录", null=False, blank=False, on_delete=models.CASCADE)  # flow 模块已移除
    name = models.CharField("名称", max_length=128)
    code = models.CharField("编码", max_length=128)
    # status = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="状态", null=True, blank=True, on_delete=models.SET_NULL, related_name="repair_application_order_status")
    status = models.CharField("状态", max_length=20, choices=REPAIR_ORDER_STATUS_CHOICES, default="no_distribution")
    flow_initiator = models.ForeignKey("customAuth.User", verbose_name="发起人", null=True, blank=True, on_delete=models.SET_NULL, related_name="initiated_repair_application_order")
    application_date = models.DateField("申请日期", auto_now_add=True)
    application_organ_id = models.CharField("申请组织ID", max_length=32, null=True, blank=True)
    application_organ_type = models.CharField("申请组织类型", max_length=10, choices=(("company", "公司"), ("department", "部门"), ("workteam", "班组")), null=True, blank=True)
    emergency_degree = models.ForeignKey("EmergencyDegree", verbose_name="紧急程度", null=True, blank=True, on_delete=models.SET_NULL)
    fault_category = models.ForeignKey("FaultCategory", verbose_name="故障类别", null=True, blank=True, on_delete=models.SET_NULL)
    fault_reason = models.ForeignKey("FaultReason", verbose_name="故障原因", null=True, blank=True, on_delete=models.SET_NULL)
    repair_method = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="维修方式", null=True, blank=True, on_delete=models.SET_NULL, related_name="repair_application_order_repair_method")
    plan_done_time = models.DateTimeField("计划完成时间", null=True, blank=True)
    actual_done_time = models.DateTimeField("实际完成时间", null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    # 区分报修的是资产还是设备
    asset_is_machine = models.BooleanField("是否为设备", default=True)

    def __str__(self):
        return self.name
    

class RepairApplicationOrderDetail(BaseModel):
    class Meta:
        db_table = "repair_application_order_detail"
        verbose_name = "资产（含设备）报修单明细"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    application_order = models.ForeignKey("RepairApplicationOrder", verbose_name="报修单", null=False, blank=False, on_delete=models.CASCADE)
    asset = models.ForeignKey("assetManage.Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)


class RepairRetrievalRecord(BaseModel):
    """
    故障申请向量检索命中记录
    专门存放根据故障申请向量检索到的已有故障原因或已验证诊断知识，
    不写入/覆盖诊断记录（RepairAIDiagnosis）
    """
    class Meta:
        db_table = "repair_retrieval_record"
        verbose_name = "检索命中记录"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    application_order = models.ForeignKey("RepairApplicationOrder", verbose_name="报修单", on_delete=models.CASCADE, related_name="retrieval_records")
    query_text = models.CharField("检索文本", max_length=500, null=True, blank=True)
    machine_name = models.CharField("设备名称", max_length=128, null=True, blank=True)
    machine_model = models.CharField("设备型号", max_length=128, null=True, blank=True)
    source_type = models.CharField(
        "来源类型",
        max_length=20,
        choices=(("fault_reason", "故障原因"), ("verified_diagnosis", "已验证诊断")),
        null=True, blank=True
    )
    source_id = models.CharField("来源记录ID", max_length=64, null=True, blank=True)
    fault_reason = models.TextField("故障原因", null=True, blank=True)
    fault_category = models.CharField("故障归类", max_length=128, null=True, blank=True)
    solution = models.TextField("解决方案", null=True, blank=True)
    similarity = models.FloatField("相似度", null=True, blank=True)
    created_at = models.DateTimeField("创建时间", default=timezone.now)

    def __str__(self):
        return f"{self.application_order.name} 的检索命中记录"


class RepairAIDiagnosis(BaseModel):
    """
    AI 诊断记录
    与报修单一对一，存放 AI 直接输出的故障原因文本和解决方案，
    并将报修单关联设备的名称、型号复制一份到本表，为后期 RAG 项目做数据沉淀
    """
    class Meta:
        db_table = "repair_ai_diagnosis"
        verbose_name = "AI诊断记录"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    application_order = models.OneToOneField("RepairApplicationOrder", verbose_name="报修单", on_delete=models.CASCADE, related_name="ai_task_draft")
    machine_name = models.CharField("设备名称", max_length=128, null=True, blank=True)
    machine_model = models.CharField("设备型号", max_length=128, null=True, blank=True)
    fault_reason = models.TextField("故障原因", null=True, blank=True)
    fault_category = models.CharField("故障归类", max_length=128, null=True, blank=True)
    solution = models.TextField("解决方案", null=True, blank=True)
    # 反馈信息：人工复核后最终采用的诊断结论
    final_fault_reason = models.TextField("最终采用原因", null=True, blank=True)
    final_fault_category = models.CharField("最终原因归类", max_length=128, null=True, blank=True)
    final_solution = models.TextField("最终采用的解决方案", null=True, blank=True)
    is_adopted = models.BooleanField("是否已被采纳", default=False)
    # 知识沉淀状态：原始 -> 已验证 -> 已晋升
    knowledge_status = models.CharField(
        "知识状态",
        max_length=20,
        choices=AI_KNOWLEDGE_STATUS_CHOICES,
        default="raw"
    )

    def __str__(self):
        return f"{self.application_order.name} 的AI诊断"


class RepairTask(BaseColumnsModel):
    class Meta:
        db_table = "repair_task"
        verbose_name = "维修工单"
        verbose_name_plural = "维修业务逻辑-维修工单"
        indexes = [
            models.Index(fields=["start_time"]),
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    application_order = models.ForeignKey("RepairApplicationOrder", verbose_name="报修单", null=False, blank=False, on_delete=models.CASCADE)
    name = models.CharField("名称", max_length=128)
    code = models.CharField("编码", max_length=128)
    workteam = models.ForeignKey("organization.WorkTeam", verbose_name="班组", null=True, blank=True, on_delete=models.SET_NULL)
    start_time = models.DateTimeField("开始时间", null=True, blank=True)
    end_time = models.DateTimeField("结束时间", null=True, blank=True)
    excutor = models.ForeignKey("customAuth.User", verbose_name="执行人", null=True, blank=True, on_delete=models.SET_NULL)
    fault_reason = models.CharField("故障原因", max_length=500, null=True, blank=True)
    solution = models.TextField("解决方案", null=True, blank=True)
    # 实际故障原因与解决方案：维修工执行工单时填写
    actual_fault_reason = models.CharField("实际故障原因", max_length=500, null=True, blank=True)
    actual_solution = models.TextField("实际解决方案", null=True, blank=True)
    cost = models.FloatField("费用", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    # 区分报修的是资产还是设备
    asset = models.ForeignKey("assetManage.Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)
    asset_is_machine = models.BooleanField("是否为设备", default=True)


class RepairTaskImage(BaseModel):
    class Meta:
        db_table = "repair_task_image"
        verbose_name = "维修工单图片"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    repair_task = models.ForeignKey("RepairTask", verbose_name="维修工单", null=False, blank=False, on_delete=models.CASCADE)
    # img_path = models.CharField("文件路径", max_length=200)
    name = models.CharField("文件名", max_length=200, null=True, blank=True)
    url = models.CharField("文件URL", max_length=400, null=True, blank=True)


class RepairTaskMaterial(BaseModel):
    class Meta:
        db_table = "repair_task_material"
        verbose_name = "维修工单物料"
        verbose_name_plural = verbose_name
    
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    repair_task = models.ForeignKey("RepairTask", verbose_name="维修工单", null=False, blank=False, on_delete=models.CASCADE)
    asset = models.ForeignKey("assetManage.Asset", verbose_name="资产", null=True, blank=True, on_delete=models.SET_NULL)
    asset_is_machine = models.BooleanField("是否为设备", default=True)
    # material = models.ForeignKey("assetManage.Asset", verbose_name="物料", null=True, blank=True, on_delete=models.SET_NULL)
    spare_part = models.ForeignKey("machineManage.SparePart", verbose_name="备件", null=True, blank=True, on_delete=models.SET_NULL)
    # output_detail_id = models.CharField("备件出库明细ID",max_length=32, null=True, blank=True)
    output_detail = models.ForeignKey("machineManage.SparePartOutputDetail", verbose_name="备件出库明细", null=True, blank=True, on_delete=models.SET_NULL)
    quantity = models.IntegerField("数量", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)


class RepairAcceptanceOrder(BaseColumnsModel):
    class Meta:
        db_table = "repair_acceptance_order"
        verbose_name = "维修验收单"
        verbose_name_plural = "维修业务逻辑-维修验收单"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    application_order = models.ForeignKey("RepairApplicationOrder", verbose_name="报修单", null=False, blank=False, on_delete=models.CASCADE)
    repair_task = models.ForeignKey("RepairTask", verbose_name="维修工单", null=False, blank=False, on_delete=models.CASCADE)
    is_pass = models.BooleanField("验收是否通过", default=True)
    repair_result = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="维修结果", null=True, blank=True, on_delete=models.SET_NULL, related_name="repair_task_result")
    acceptance_time = models.DateTimeField("验收时间", null=True, blank=True)
    acceptance_person = models.ForeignKey("customAuth.User", verbose_name="验收人", null=True, blank=True, on_delete=models.SET_NULL)
    actual_fault_reason = models.CharField("实际故障原因", max_length=500, null=True, blank=True)
    actual_solution = models.TextField("实际解决方案", null=True, blank=True)
    actual_cost = models.FloatField("实际费用", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)


class RepairAcceptanceOrderImage(BaseModel):
    class Meta:
        db_table = "repair_acceptance_order_image"
        verbose_name = "维修验收单图片"
        verbose_name_plural = verbose_name

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    application_order = models.ForeignKey("RepairApplicationOrder", verbose_name="报修单", null=False, blank=False, on_delete=models.CASCADE)
    acceptance_order = models.ForeignKey("RepairAcceptanceOrder", verbose_name="维修验收单", null=False, blank=False, on_delete=models.CASCADE)
    # img_path = models.CharField("文件路径", max_length=200)
    name = models.CharField("文件名", max_length=200, null=True, blank=True)
    url = models.CharField("文件URL", max_length=400, null=True, blank=True)


class RepairLog(BaseModel):
    class Meta:
        db_table = "repair_log"
        verbose_name = "维修日志"
        verbose_name_plural = "维修业务逻辑-维修日志"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    application_order = models.ForeignKey("RepairApplicationOrder", verbose_name="报修单", null=True, blank=True, on_delete=models.SET_NULL)
    repair_task = models.ForeignKey("RepairTask", verbose_name="维修工单", null=True, blank=True, on_delete=models.SET_NULL)
    operation_type = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="操作类型", null=True, blank=True, on_delete=models.SET_NULL)
    operate_content = models.CharField("操作内容", max_length=500, null=True, blank=True)
    operator = models.ForeignKey("customAuth.User", verbose_name="操作人", null=True, blank=True, on_delete=models.SET_NULL)
    operate_time = models.DateTimeField("操作时间", auto_now_add=True)
    description = models.CharField("备注", max_length=200, null=True, blank=True)


class InspectionPlan(BaseColumnsModel):
    class Meta:
        db_table = "inspection_plan"
        verbose_name = "巡检计划"
        verbose_name_plural = "巡检业务逻辑-巡检计划"
        indexes = [
            models.Index(fields=["status"]),
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=False, blank=False)
    code = models.CharField("编码", max_length=128, default="--")
    enabled = models.BooleanField("是否启用", default=True)
    status = models.CharField("状态", max_length=10, choices=(("unabeled", "未启用"), ("ing", "运行中"), ("done", "已完成"), ("outtime", "已过期")), default="ing")
    # 计划有效期
    start_time = models.DateTimeField("开始时间", null=False, blank=False)
    end_time = models.DateTimeField("结束时间", null=True, blank=True)
    first_start_time = models.DateTimeField("首次开始时间", null=True, blank=True)
    # 巡检周期
    cycle_value = models.IntegerField("巡检周期", default=1)
    cycle_type = models.IntegerField("巡检周期类型", choices=((1, "天"), (2, "周"), (3, "月"), (4, "年")), default=1)
    lead_time = models.IntegerField("提前提醒时间", default=1, help_text="提前提醒时间，单位 小时")
    use_time = models.IntegerField("巡检预计用时", default=1, help_text="巡检预计用时，单位 小时")
    is_sequence = models.BooleanField("是否按顺序", default=False)
    outtime_handle = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="超时处理", null=True, blank=True, on_delete=models.SET_NULL)
    address_range = models.CharField("位置范围", max_length=200, null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    # 巡检对象
    workteam = models.ForeignKey("organization.WorkTeam", verbose_name="巡检班组", null=True, blank=True, on_delete=models.SET_NULL, related_name="inspection_plans")

    # 最近两次执行时间
    last_execute_time = models.DateTimeField("最近一次执行时间", null=True, blank=True)
    next_execute_time = models.DateTimeField("下次执行时间", null=True, blank=True)


class InspectionPlanPoint(BaseModel):
    class Meta:
        db_table = "inspection_plan_detail"
        verbose_name = "巡检计划详情"
        verbose_name_plural = "巡检业务逻辑-巡检计划详情"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    plan = models.ForeignKey("InspectionPlan", verbose_name="巡检计划", null=False, blank=False, on_delete=models.CASCADE)
    point = models.ForeignKey("InspectionPoint", verbose_name="巡检点", null=False, blank=False, on_delete=models.CASCADE)
    sequence = models.IntegerField("序号", default=1)


class InspectionTask(BaseColumnsModel):
    class Meta:
        db_table = "inspection_task"
        verbose_name = "巡检任务"
        verbose_name_plural = "巡检业务逻辑-巡检任务"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["start_time"]),
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    plan = models.ForeignKey("InspectionPlan", verbose_name="巡检计划", null=False, blank=False, on_delete=models.CASCADE)
    lead_time = models.IntegerField("提前提醒时间", default=1, help_text="提前提醒时间，单位 小时")
    outtime_handle = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="超时处理", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=False, blank=False)
    code = models.CharField("编码", max_length=128, default="--")
    status = models.CharField("状态", max_length=10, choices=(("wait", "待检"), ("ing", "进行中"), ("done", "完成"), ("cancel", "取消")), default="wait")
    start_time = models.DateTimeField("开始时间", null=False, blank=False)
    end_time = models.DateTimeField("结束时间", null=False, blank=False)
    actual_start_time = models.DateTimeField("实际开始时间", null=True, blank=True)
    actual_end_time = models.DateTimeField("实际结束时间", null=True, blank=True)
    actual_use_time = models.FloatField("实际用时", default=0, help_text="实际用时，单位 小时")
    total_count = models.IntegerField("总点数", default=0)
    wait_count = models.IntegerField("等待点数", default=0)
    normal_count = models.IntegerField("正常完成点数", default=0)
    fault_count = models.IntegerField("异常完成点数", default=0)
    is_sequence = models.BooleanField("是否按顺序", default=False)
    have_missed = models.BooleanField("是否有漏检", default=False)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    # 巡检对象
    workteam = models.ForeignKey("organization.WorkTeam", verbose_name="巡检班组", null=True, blank=True, on_delete=models.SET_NULL, related_name="inspection_tasks")
    

class InspectionTaskPoint(BaseModel):
    class Meta:
        db_table = "inspection_task_point"
        verbose_name = "巡检任务详情"
        verbose_name_plural = "巡检业务逻辑-巡检任务具体点位"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["execute_time"]),
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    task = models.ForeignKey("InspectionTask", verbose_name="巡检任务", null=False, blank=False, on_delete=models.CASCADE)
    point = models.ForeignKey("InspectionPoint", verbose_name="巡检点", null=False, blank=False, on_delete=models.CASCADE)
    machine = models.ForeignKey("machineManage.Machine", verbose_name="设备", null=True, blank=True, on_delete=models.SET_NULL)
    sequence = models.IntegerField("序号", default=1)
    status = models.CharField("状态", max_length=10, choices=(("wait", "待检"), ("normal", "正常"), ("fault", "异常"), ("skip", "不检查")), default="wait")
    is_done = models.BooleanField("是否完成", default=False)
    is_fault = models.BooleanField("是否异常", default=False)
    handle_method = models.ForeignKey("InspectionHandleMethod", verbose_name="处理方法", null=True, blank=True, on_delete=models.SET_NULL)
    execute_time = models.DateTimeField("执行时间", null=True, blank=True)
    execute_user = models.ForeignKey("customAuth.User", verbose_name="执行人",  null=True, blank=True, on_delete=models.SET_NULL)
    result = models.TextField("结果", null=True, blank=True)


class InspectionTaskPointItem(BaseModel):
    class Meta:
        db_table = "inspection_task_point_item"
        verbose_name = "巡检任务点检项"
        verbose_name_plural = "巡检业务逻辑-巡检任务点检项"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    task_point = models.ForeignKey("InspectionTaskPoint", verbose_name="巡检任务详情", null=False, blank=False, on_delete=models.CASCADE, related_name="items")
    item = models.ForeignKey("InspectionItem", verbose_name="点检项", null=True, blank=True, on_delete=models.SET_NULL)
    execute_value = models.CharField("执行项值", max_length=200, null=True, blank=True)


class InspectionFaultRecord(BaseModel):
    class Meta:
        db_table = "inspection_fault_record"
        verbose_name = "巡检异常记录"
        verbose_name_plural = "巡检业务逻辑-巡检异常记录"
        indexes = [
            models.Index(fields=["fault_time"]),
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, default="--")
    code = models.CharField("编码", max_length=128, default="--")
    task = models.ForeignKey("InspectionTask", verbose_name="巡检任务", null=False, blank=False, on_delete=models.CASCADE)
    point = models.ForeignKey("InspectionPoint", verbose_name="巡检点", null=False, blank=False, on_delete=models.CASCADE)
    machine = models.ForeignKey("machineManage.Machine", verbose_name="设备", null=True, blank=True, on_delete=models.SET_NULL)
    status = models.CharField("状态", max_length=10, choices=(("wait", "待处理"), ("done", "已处理")), default="wait")
    fault_time = models.DateTimeField("异常时间", null=False, blank=False)
    content = models.CharField("异常内容", max_length=200, null=True, blank=True)
    
    handle_time = models.DateTimeField("处理时间", null=True, blank=True)
    handle_user = models.ForeignKey("customAuth.User", verbose_name="处理人", null=True, blank=True, on_delete=models.SET_NULL)
    handle_method = models.ForeignKey("InspectionHandleMethod", verbose_name="处理方法", null=True, blank=True, on_delete=models.SET_NULL)
    description = models.CharField("描述", max_length=200, null=True, blank=True)


class InspectionTaskLog(BaseModel):
    class Meta:
        db_table = "inspection_task_log"
        verbose_name = "巡检任务日志"
        verbose_name_plural = "巡检业务逻辑-巡检任务日志"
    
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    task = models.ForeignKey("InspectionTask", verbose_name="巡检任务", null=False, blank=False, on_delete=models.CASCADE)
    point = models.ForeignKey("InspectionPoint", verbose_name="巡检点", null=True, blank=True, on_delete=models.SET_NULL)
    machine = models.ForeignKey("machineManage.Machine", verbose_name="设备", null=True, blank=True, on_delete=models.SET_NULL)
    operation_type = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="操作类型", null=True, blank=True, on_delete=models.SET_NULL)
    operate_content = models.CharField("操作内容", max_length=500, null=True, blank=True)
    operator = models.ForeignKey("customAuth.User", verbose_name="操作人", null=True, blank=True, on_delete=models.SET_NULL)
    operate_time = models.DateTimeField("操作时间", auto_now_add=True)
    description = models.CharField("备注", max_length=200, null=True, blank=True)


class MaintenancePlan(BaseColumnsModel):
    class Meta:
        db_table = "maintenance_plan"
        verbose_name = "保养计划"
        verbose_name_plural = "保养业务逻辑-保养计划"
        indexes = [
            models.Index(fields=["status"]),
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=False, blank=False)
    code = models.CharField("编码", max_length=128, default="--")
    enabled = models.BooleanField("是否启用", default=True)
    status = models.CharField("状态", max_length=10, choices=(("unabeled", "未启用"), ("ing", "运行中"), ("done", "已完成"), ("outtime", "已过期")), default="ing")
    maintenance_type = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="保养类型", null=True, blank=True, on_delete=models.SET_NULL, related_name="maintenance_plan_type")
    # 计划有效期
    start_time = models.DateTimeField("开始时间", null=False, blank=False)
    end_time = models.DateTimeField("结束时间", null=True, blank=True)
    first_start_time = models.DateTimeField("首次开始时间", null=True, blank=True)
    # 保养周期
    cycle_value = models.IntegerField("保养周期", default=1)
    cycle_type = models.IntegerField("保养周期类型", choices=((1, "天"), (2, "周"), (3, "月"), (4, "年")), default=1)
    lead_time = models.IntegerField("提前提醒时间", default=1, help_text="提前提醒时间，单位 小时")
    use_time = models.FloatField("保养预计用时", default=1, help_text="保养预计用时，单位 小时")
    outtime_handle = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="超时处理", null=True, blank=True, on_delete=models.SET_NULL, related_name="maintenance_plan_outtime_handle")
    instruction = models.TextField("方案说明", null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    # 保养对象
    workteam = models.ForeignKey("organization.WorkTeam", verbose_name="保养班组", null=True, blank=True, on_delete=models.SET_NULL, related_name="maintenance_plans")

    # 最近两次执行时间
    last_execute_time = models.DateTimeField("最近一次执行时间", null=True, blank=True)
    next_execute_time = models.DateTimeField("下次执行时间", null=True, blank=True)


class MaintenancePlanMachine(BaseModel):
    class Meta:
        db_table = "maintenance_plan_machine"
        verbose_name = "保养计划设备"
        verbose_name_plural = "保养业务逻辑-保养计划设备"
    
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    plan = models.ForeignKey("MaintenancePlan", verbose_name="保养计划", null=False, blank=False, on_delete=models.CASCADE)
    machine = models.ForeignKey("machineManage.Machine", verbose_name="设备", null=True, blank=True, on_delete=models.SET_NULL)


class MaintenancePlanItem(BaseModel):
    class Meta:
        db_table = "maintenance_plan_item"
        verbose_name = "保养计划项"
        verbose_name_plural = "保养业务逻辑-保养计划项"
    
    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    plan = models.ForeignKey("MaintenancePlan", verbose_name="保养计划", null=False, blank=False, on_delete=models.CASCADE)
    item = models.ForeignKey("MaintenanceItem", verbose_name="保养项", null=True, blank=True, on_delete=models.SET_NULL)


class MaintenanceTask(BaseColumnsModel):
    class Meta:
        db_table = "maintenance_task"
        verbose_name = "保养任务"
        verbose_name_plural = "保养业务逻辑-保养任务"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    plan = models.ForeignKey("MaintenancePlan", verbose_name="保养计划", null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField("名称", max_length=128, null=False, blank=False)
    code = models.CharField("编码", max_length=128, default="--")
    start_time = models.DateTimeField("开始时间", null=True, blank=True)
    end_time = models.DateTimeField("结束时间", null=True, blank=True)
    status = models.CharField("状态", max_length=10, choices=(("wait", "待执行"), ("ing", "进行中"), ("done", "完成"), ("cancel", "取消")), default="wait")

    def __str__(self):
        return self.name
    

class MaintenanceTaskMachine(BaseColumnsModel):
    class Meta:
        db_table = "maintenance_task_machine"
        verbose_name = "保养任务设备"
        verbose_name_plural = "保养业务逻辑-保养任务设备"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["start_time"]),
            models.Index(fields=["actual_start_time"]),
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    task = models.ForeignKey("MaintenanceTask", verbose_name="保养任务", null=False, blank=False, on_delete=models.CASCADE)
    name = models.CharField("名称", max_length=128, null=False, blank=False)
    code = models.CharField("编码", max_length=128, default="--")
    machine = models.ForeignKey("machineManage.Machine", verbose_name="设备", null=True, blank=True, on_delete=models.SET_NULL)

    lead_time = models.IntegerField("提前提醒时间", default=1, help_text="提前提醒时间，单位 小时")
    use_time = models.FloatField("保养预计用时", default=1, help_text="保养预计用时，单位 小时")
    outtime_handle = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="超时处理", null=True, blank=True, on_delete=models.SET_NULL, related_name="maintenance_task_outtime_handle")
    status = models.CharField("状态", max_length=10, choices=(("wait", "待执行"), ("ing", "进行中"), ("done", "完成"), ("cancel", "取消")), default="wait")
    maintenance_type = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="保养类型", null=True, blank=True, on_delete=models.SET_NULL, related_name="maintenance_task_type")
    start_time = models.DateTimeField("开始时间", null=False, blank=False)
    end_time = models.DateTimeField("结束时间", null=False, blank=False)
    actual_start_time = models.DateTimeField("实际开始时间", null=True, blank=True)
    actual_end_time = models.DateTimeField("实际结束时间", null=True, blank=True)
    actual_use_time = models.FloatField("实际用时", null=True, blank=True)
    cost = models.FloatField("费用", default=0)
    description = models.CharField("描述", max_length=200, null=True, blank=True)

    total_count = models.IntegerField("总保养项目数", default=0)
    wait_count = models.IntegerField("待保养项目数", default=0)

    # 保养对象
    workteam = models.ForeignKey("organization.WorkTeam", verbose_name="保养班组", null=True, blank=True, on_delete=models.SET_NULL, related_name="maintenance_tasks")
    execute_user = models.ForeignKey("customAuth.User", verbose_name="执行人",  null=True, blank=True, on_delete=models.SET_NULL)
    result = models.TextField("结果", null=True, blank=True)


class MaintenanceTaskMachineItem(BaseModel):
    class Meta:
        db_table = "maintenance_task_machine_item"
        verbose_name = "保养任务设备项"
        verbose_name_plural = "保养业务逻辑-保养任务设备项"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    task_machine = models.ForeignKey("MaintenanceTaskMachine", verbose_name="保养任务", null=False, blank=False, on_delete=models.CASCADE, related_name="items")
    item = models.ForeignKey("MaintenanceItem", verbose_name="保养项", null=True, blank=True, on_delete=models.SET_NULL)
    status = models.CharField("状态", max_length=10, choices=(("wait", "待执行"), ("done", "完成"), ("skip", "不保养")), default="wait")


class MaintenanceTaskLog(BaseModel):
    class Meta:
        db_table = "maintenance_task_log"
        verbose_name = "保养任务日志"
        verbose_name_plural = "保养业务逻辑-保养任务日志"

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    task = models.ForeignKey("MaintenanceTask", verbose_name="保养任务", null=False, blank=False, on_delete=models.CASCADE)
    machine = models.ForeignKey("machineManage.Machine", verbose_name="设备", null=True, blank=True, on_delete=models.SET_NULL)
    operation_type = models.ForeignKey("baseinfo.ValueDictItem", verbose_name="操作类型", null=True, blank=True, on_delete=models.SET_NULL)
    operate_content = models.CharField("操作内容", max_length=500, null=True, blank=True)
    operator = models.ForeignKey("customAuth.User", verbose_name="操作人", null=True, blank=True, on_delete=models.SET_NULL)
    operate_time = models.DateTimeField("操作时间", auto_now_add=True)
    description = models.CharField("备注", max_length=200, null=True, blank=True)


# ######################### 维保数据统计查询相关 #########################
# 维保任务类型
MAINTENANCE_TASK_TYPE_CHOICES = (
    ("maintenance", "保养任务"),
    ("inspection", "巡检任务"),
    ("repair", "维修任务"),
)


class MyMaintenanceTask(BaseModel):
    class Meta:
        db_table = "my_maintenance_task"
        verbose_name = "我的维保任务"
        verbose_name_plural = "我的维保任务"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["task_id"]),
            models.Index(fields=["start_time"]),
        ]

    company = models.ForeignKey("organization.Company", verbose_name="所属公司", null=True, blank=True, on_delete=models.SET_NULL)
    user = models.ForeignKey("customAuth.User", verbose_name="用户", null=False, blank=False, on_delete=models.CASCADE)
    task_id = models.CharField("任务id", max_length=32, null=False, blank=False)
    task_type = models.CharField("任务类型", max_length=15, choices=MAINTENANCE_TASK_TYPE_CHOICES, default="repair")
    task_name = models.CharField("任务名称", max_length=128, null=True, blank=True)
    status = models.CharField("状态", max_length=10, choices=(("wait", "待执行"), ("ing", "进行中"), ("done", "完成"), ("cancel", "取消")), default="wait")
    start_time = models.DateTimeField("任务开始时间", null=True, blank=True)
    end_time = models.DateTimeField("任务结束时间", null=True, blank=True)
    actual_start_time = models.DateTimeField("实际开始时间", null=True, blank=True)
    actual_end_time = models.DateTimeField("实际结束时间", null=True, blank=True)
    description = models.CharField("描述", max_length=200, null=True, blank=True)