from django.contrib import admin
from .models import *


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


@admin.register(Machine)
class MachineAdmin(admin.ModelAdmin):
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