from django.contrib import admin
from .models import *
from .forms import CustomInspectionPointForm, CustomInspectionRouteForm


# Register your models here.
@admin.register(FaultCategory)
class FaultCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "get_full_name", "code", "order", "description", "company", "is_delete"]
    search_fields = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

@admin.register(EmergencyDegree)
class EmergencyDegreeAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "order", "description", "company", "is_delete"]
    search_fields = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")


class FaultInReasonFileInline(admin.TabularInline):
    model = FaultInReasonFile
    extra = 0


@admin.register(FaultReason)
class FaultReasonAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "fault_category", "content", "standard_time_limit", "company", "is_delete"]
    search_fields = ["name", "code"]
    inlines = [FaultInReasonFileInline]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

@admin.register(InspectionItem)
class InspectionItemAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "description", "enabled", "widget_type", "company", "is_delete"]
    search_fields = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

@admin.register(InspectionPoint)
class InspectionPointAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "order", "address", "machine", "company", "is_delete"]
    search_fields = ["name", "code"]
    form = CustomInspectionPointForm

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

@admin.register(InspectionHandleMethod)
class InspectionHandleMethodAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "category", "description", "company", "is_delete"]
    search_fields = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")


@admin.register(InspectionRoute)
class InspectionRouteAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "order", "description", "company", "is_delete"]
    search_fields = ["name", "code"]
    form = CustomInspectionRouteForm

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

class MaintenanceFileInline(admin.TabularInline):
    model = MaintenanceFile
    extra = 0


@admin.register(MaintenanceItem)
class MaintenanceItemAdmin(admin.ModelAdmin):
    list_display = [
        "name", "code", "maintenance_type", "work_hours", "content", "description",
        "company", "is_delete"
    ]
    search_fields = ["name", "code"]
    inlines = [MaintenanceFileInline]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")


class RepairApplicationOrderDetailInline(admin.TabularInline):
    model = RepairApplicationOrderDetail
    extra = 0


@admin.register(RepairApplicationOrder)
class RepairApplicationOrderAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "status", "description", "company", "is_delete"]  # "approval" 已随 flow 模块移除
    search_fields = ["name", "code"]
    inlines = [RepairApplicationOrderDetailInline]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")


class RepairTaskImageInline(admin.TabularInline):
    model = RepairTaskImage
    extra = 0


class RepairTaskMaterialInline(admin.TabularInline):
    model = RepairTaskMaterial
    extra = 0


@admin.register(RepairTask)
class RepairTaskAdmin(admin.ModelAdmin):
    list_display = [
        "name", "code", "application_order", "fault_reason", "workteam", "start_time", "end_time", "excutor",
        "company"
    ]
    search_fields = ["name", "code", "workteam", "excutor"]
    inlines = [RepairTaskImageInline, RepairTaskMaterialInline]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

class RepairAcceptanceOrderImageInline(admin.TabularInline):
    model = RepairAcceptanceOrderImage
    extra = 0


@admin.register(RepairAcceptanceOrder)
class RepairAcceptanceOrderAdmin(admin.ModelAdmin):
    list_display = [
        "repair_result", "application_order", "repair_task", "is_pass", "acceptance_time", 
        "actual_fault_reason", "actual_cost", "company"
    ]
    search_fields = ["name", "code"]
    inlines = [RepairAcceptanceOrderImageInline]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

@admin.register(RepairLog)
class RepairLogAdmin(admin.ModelAdmin):
    list_display = [
        "application_order", "repair_task", "operation_type", "operate_content", "operate_time", 
        "operator", "company"
    ]
    search_fields = ["application_order", "repair_task"]
    list_filter = ["company"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-operate_time")


class InspectionPlanPointInline(admin.TabularInline):
    model = InspectionPlanPoint
    extra = 0


@admin.register(InspectionPlan)
class InspectionPlanAdmin(admin.ModelAdmin):
    list_display = [
        "name", "status", "start_time", "end_time", "last_execute_time", "next_execute_time",
        "company", "is_delete"
    ]
    search_fields = ["name", "code"]
    inlines = [InspectionPlanPointInline]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

class InspectionTaskPointInline(admin.TabularInline):
    model = InspectionTaskPoint
    extra = 0


@admin.register(InspectionTask)
class InspectionTaskAdmin(admin.ModelAdmin):
    list_display = [
        "name", "plan", "status", "start_time", "end_time", "wait_count", "normal_count", "fault_count",
        "company", "is_delete"
    ]
    search_fields = ["name", "code"]
    inlines = [InspectionTaskPointInline]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-start_time")
    

@admin.register(InspectionTaskLog)
class InspectionTaskLogAdmin(admin.ModelAdmin):
    list_display = [
        "task", "point", "machine", "operation_type", "operate_content", "operator", "operate_time", "description"
    ]
    search_fields = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-operate_time")
    

class MaintenancePlanMachineInline(admin.TabularInline):
    model = MaintenancePlanMachine
    extra = 0


class MaintenancePlanItemInline(admin.TabularInline):
    model = MaintenancePlanItem
    extra = 0


@admin.register(MaintenancePlan)
class MaintenancePlanAdmin(admin.ModelAdmin):
    list_display = [
        "name", "status", "start_time", "end_time", "last_execute_time", "next_execute_time",
        "company", "is_delete"
    ]
    search_fields = ["name", "code"]
    inlines = [MaintenancePlanMachineInline, MaintenancePlanItemInline]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

class MaintenanceTaskMachineItemInline(admin.TabularInline):
    model = MaintenanceTaskMachineItem
    extra = 0
    

@admin.register(MaintenanceTaskMachine)
class MaintenanceTaskMachineAdmin(admin.ModelAdmin):
    list_display = [
        "name", "status", "task__name", "machine__name", "total_count", "wait_count",
    ]
    search_fields = ["name", "code", "machine__name"]
    list_filter = ["company", "task"]
    inlines = [MaintenanceTaskMachineItemInline]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-start_time")


@admin.register(MaintenanceTaskLog)
class MaintenanceTaskLogAdmin(admin.ModelAdmin):
    list_display = [
        "task", "machine", "operation_type", "operate_content", "operator", "operate_time", "description"
    ]
    list_filter = ["task__name", "machine__name"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-operate_time")