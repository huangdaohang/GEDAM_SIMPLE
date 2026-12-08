from django.urls import path
from .views import *
from .views.sparePartAllotOrder import spare_part_allot_order_list
from .views.sparePartUsed import spare_part_used_list
from .views.sparePartInventory import spare_part_input_detail_list


urlpatterns = [
    # 设备面板
    path('machine_panel/status', machine_panel_status),
    path('machine_panel/repair', machine_panel_repair),
    path('machine_panel/maintenance', machine_panel_maintenance),
    path('machine_panel/inspection', machine_panel_inspection),

    # 设备管理
    path('machine/list', machine_list),
    path('machine/register', machine_register),
    path("machine/edit", machine_edit),
    path("machine/confirm", machine_confirm),
    path("machine/delete", machine_delete),
    path("machine/selects", machine_selects),
    path("machine/get_logs", machine_get_logs),
    path("machine/detail", machine_detail),

    # 备件管理
    path('sparepart/list', spare_part_list),
    path('sparepart/add', spare_part_add),
    path("sparepart/edit", spare_part_edit),
    path("sparepart/delete", spare_part_delete),
    path("sparepart/selects", spare_part_selects),

    # 备件库存管理
    path('sparepart/inventory/list', spare_part_inventory_list),
    path('sparepart/inventory/add', spare_part_inventory_add),
    path("sparepart/inventory/edit", spare_part_inventory_edit),
    path("sparepart/inventory/delete", spare_part_inventory_delete),
    path("sparepart/inventory/inputdetail/list", spare_part_input_detail_list),

    # 备件入库单
    path("sparepartinputorder/list", spare_part_input_order_list),

    # 备件出库单
    path("sparepartoutputorder/list", spare_part_output_order_list),
    path("sparepartoutputorder/detail/my_list", spare_part_output_detail_my_list),

    # 备件调拨单
    path("sparepartallotorder/list", spare_part_allot_order_list),

    # 备件使用明细
    path("sparepartused/list", spare_part_used_list),
]