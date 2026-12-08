from django.contrib import admin
from .models import *


# Register your models here.
class ValueDictItemInline(admin.TabularInline):
    model = ValueDictItem
    extra = 0


@admin.register(ValueDict)
class ValueDictAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "company", "order", "enabled", "description", "is_delete"]
    list_filter = ["company"]
    list_search = ["name", "code"]
    inlines = [ValueDictItemInline]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("order", "-created_at")
    

@admin.register(AssetVendor)
class AssetVendorAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "order", "address", "description", "is_delete"]
    list_search = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("order", "-created_at")
    

@admin.register(AssetBrand)
class AssetBrandAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "enabled", "order", "description", "is_delete"]
    list_search = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("order", "-created_at")
    

@admin.register(MaintenanceProvider)
class MaintenanceProviderAdmin(admin.ModelAdmin):
    list_display = ["name", "code","order", "address", "social_credit_code", "is_delete"]
    list_search = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("order", "-created_at")
    
@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "order", "address", "rating", "social_credit_code", "is_delete"]
    list_search = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("order", "-created_at")
    

@admin.register(AssetCategory)
class AssetCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "get_full_name", "code", "asset_value_level", "is_delete"]
    list_search = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("parent__id", "-created_at")
    

@admin.register(AssetStatus)
class AssetStatusAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "order", "status_type", "is_delete"]
    list_search = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("order", "-created_at")
    

@admin.register(AssetDisposalWay)
class AssetDisposalWayAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "status", "enabled", "is_clear", "is_delete"]
    list_search = ["name", "code"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")
    

@admin.register(CalenderHoliday)
class CalenderHolidayAdmin(admin.ModelAdmin):
    list_display = ["date", "company"]

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("date")