from django.urls import path
from .views import *

urlpatterns = [
    path("routes", routes),
    path("export", export),
    path("menu/list", menu_list),
    path("role/list", role_list),
    path("role/add", role_add),
    path("role/edit", role_edit),
    path("role/delete", role_delete),
    path("role/edit_permission", role_edit_permission),
    path("role/selects", role_selects)
]