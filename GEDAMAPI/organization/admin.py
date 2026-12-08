from django.contrib import admin
from .models import *

# Register your models here.
@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = [
        "name", "parent", "code", "logo", "is_delete"
    ]
    search_fields = ["name", "code"]


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = [
        "name", "code", "company", "parent", "is_delete"
    ]
    list_filter = ["company"]
    search_fields = ["name", "code"]


@admin.register(Workteam)
class WorkteamAdmin(admin.ModelAdmin):
    list_display = [
        "name", "code", "workteam_type", "company", "department", "is_delete"
    ]
    list_filter = ["company"]
    search_fields = ["name", "code"]

admin.site.register(User2Department)
admin.site.register(User2Workteam)