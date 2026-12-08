from django.contrib import admin
from .models import *
from organization.models import Company, Department, Workteam


# Register your models here.
class AssetFileTabularInline(admin.TabularInline):
    model = AssetFile
    extra = 0


class AssetImageTabularInline(admin.TabularInline):
    model = AssetImage
    extra = 0

class AssetUtilizationCompanyTabularInline(admin.TabularInline):
    model = AssetUtilizationCompany
    extra = 0


class AssetUtilizationDepartmentTabularInline(admin.TabularInline):
    model = AssetUtilizationDepartment
    extra = 0


class AssetUtilizationWorkteamTabularInline(admin.TabularInline):
    model = AssetUtilizationWorkteam
    extra = 0


class AssetUtilizationPeopleTabularInline(admin.TabularInline):
    model = AssetUtilizationPeople
    extra = 0

class AssetManagerTabularInline(admin.TabularInline):
    model = AssetManager
    extra = 0


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = [
        "name", "code", "company", "assetstatus", "rfid",
        "description", "assetcategory",  # "iteminformation" 已随 warehouse 模块移除
        "assetvendor", "assetbrand", "asset_value_level", "is_delete"
    ]
    list_filter = ["company", "assetstatus", "is_delete"]
    search_fields = ["name", "code", "rfid"]
    inlines = [
        AssetFileTabularInline, AssetImageTabularInline, 
        AssetUtilizationCompanyTabularInline, AssetUtilizationDepartmentTabularInline, 
        AssetUtilizationWorkteamTabularInline, AssetUtilizationPeopleTabularInline,
        AssetManagerTabularInline
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")

class GetApprovalStatusMixin:
    status_dict = {
        "draft": "草稿",
        "submit": "提交",
        "ing": "审批中",
        "refuse": "驳回",
        "pass": "通过",
    }

    def get_approval_status(self, obj):
        return self.status_dict.get(obj.approval.status, "未知")
    
    get_approval_status.short_description = "审批状态"


class AssetOrderBaseAdmin:
    """资产操作单据的通用方法"""
    def get_application_organ(self, obj):
        """根据申请组织类型和ID获取组织名称"""
        if obj.application_organ_id is None:
            return "-"
        
        organ_type_dict = {
            "company": Company,
            "department": Department,
            "workteam": Workteam,
        }
        OrganModel = organ_type_dict.get(obj.application_organ_type)
        if OrganModel is None:
            return "未知"
        
        try:
            organ = OrganModel.objects.get(id=obj.application_organ_id)
            return str(organ)
        except OrganModel.DoesNotExist:
            return "未知"
    
    get_application_organ.short_description = "申请组织"

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")


@admin.register(AssetBaseChangeOrder)
class AssetBaseChangeOrderAdmin(admin.ModelAdmin):
    list_display = [
        "name", "code", "initiator", "change_date", "description", "is_done",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_done", "is_delete"]
    search_fields = ["name", "code"]


@admin.register(AssetMaintenanceChangeOrder)
class AssetMaintenanceChangeOrderAdmin(admin.ModelAdmin):
    list_display = [
        "name", "code", "initiator", "change_date", "description", "is_done",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_done", "is_delete"]
    search_fields = ["name", "code"]


@admin.register(AssetFinancialChangeOrder)
class AssetFinancialChangeOrderAdmin(admin.ModelAdmin):
    list_display = [
        "name", "code", "initiator", "change_date", "description", "is_done",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_done", "is_delete"]
    search_fields = ["name", "code"]


@admin.register(AssetInputOrder)
class AssetInputOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin):
    list_display = [
        "name", "code", "flow_initiator", "manager",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")


@admin.register(AssetDistributionOrder)
class AssetDistributionOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin, AssetOrderBaseAdmin):
    list_display = [
        "name", "code", "flow_initiator", "get_application_organ",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]

    AssetOrderBaseAdmin.get_application_organ.short_description = "领用组织"
    

@admin.register(AssetReturnWarehouseOrder)
class AssetReturnWarehouseOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin, AssetOrderBaseAdmin):
    list_display = [
        "name", "code", "flow_initiator", "get_application_organ",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]

    AssetOrderBaseAdmin.get_application_organ.short_description = "退库组织"


@admin.register(AssetBorrowOrder)
class AssetBorrowOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin):
    list_display = [
        "name", "code", "flow_initiator", "borrow_pepole",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

@admin.register(AsssetReturnOrder)
class AssetReturnOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin, AssetOrderBaseAdmin):
    list_display = [
        "name", "code", "flow_initiator", "get_application_organ",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]

    AssetOrderBaseAdmin.get_application_organ.short_description = "使用组织"


@admin.register(AssetAllotOrder)
class AssetAllotOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin):
    list_display = [
        "name", "code", "flow_initiator", "to_company",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")


@admin.register(AssetRelocationOrder)
class AssetScrapOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin, AssetOrderBaseAdmin):
    list_display = [
        "name", "code", "flow_initiator", "get_application_organ",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]

    AssetOrderBaseAdmin.get_application_organ.short_description = "调入组织"


@admin.register(AssetDisposalOrder)
class AssetDisposalOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin):
    list_display = [
        "name", "code", "flow_initiator", "disposal_type",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete", "disposal_type"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

@admin.register(AssetScrapOrder)
class AssetScrapOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin):
    list_display = [
        "name", "code", "flow_initiator", "scrap_method",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete", "scrap_method"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")


@admin.register(AssetClaimOrder)
class AssetClaimOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin, AssetOrderBaseAdmin):
    list_display = [
        "name", "code", "flow_initiator", "get_application_organ",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]


@admin.register(AssetHandoverOrder)
class AssetHandoverOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin, AssetOrderBaseAdmin):
    list_display = [
        "name", "code", "flow_initiator", "get_application_organ",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]


@admin.register(AssetLossOrder)
class AssetLossOrderAdmin(admin.ModelAdmin, GetApprovalStatusMixin, AssetOrderBaseAdmin):
    list_display = [
        "name", "code", "flow_initiator", "get_application_organ",
        "company", "is_delete"
    ]
    list_filter = ["company", "is_delete"]  # approval__status 已随 flow 模块移除
    search_fields = ["name", "code"]