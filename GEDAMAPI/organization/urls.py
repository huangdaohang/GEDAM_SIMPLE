from django.urls import path
from .views import *

urlpatterns = [
    path("tree", organization_tree),
    path("all_organ", all_organization),
    path("super_sub_company", super_sub_company),
    path("flat_selects", organization_flat_selects),
    path("company/list", company_list),
    path("company/add", company_add),
    path("company/edit", company_edit),
    path("company/delete", company_delete),
    path("company/selects", company_selects),
    path("department/list", department_list),
    path("department/add", department_add),
    path("department/edit", department_edit),
    path("department/delete", department_delete),
    path("department/selects", department_selects),
    path("workteam/list", workteam_list),
    path("workteam/add", workteam_add),
    path("workteam/edit", workteam_edit),
    path("workteam/delete", workteam_delete),
    path("workteam/selects", workteam_selects),
]