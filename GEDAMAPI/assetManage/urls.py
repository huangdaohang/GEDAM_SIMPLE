from django.urls import path
from .views import *

urlpatterns = [
    # 资产管理
    path("asset/panel_statistic", asset_panel_statistic),

    # 资产管理
    path("asset/list", asset_list),
    path("asset/register", asset_register),
    path("asset/edit", asset_edit),
    path("asset/confirm", asset_confirm),
    path("asset/delete", asset_delete),
    path("asset/selects", asset_selects),
    path("asset/get_logs", asset_get_logs),
    path("asset/mylist", asset_mylist),
    path("asset/detail", asset_detail),

    # 资产台账
    path("asset/ledger/public", asset_ledger_public),
    path("asset/ledger/employee", asset_ledger_employee),
    path("asset/ledger/manage", asset_ledger_manage),

    # 资产报表
    path("asset/report/category", asset_statistical_report_category),
    path("asset/report/department", asset_statistical_report_department),

    # 资产入库单
    path("assetinputorder/list", assetinputorder_list),

    # 资产派发单
    path("assetdistributionorder/list", assetdistributionorder_list),

    # 资产退库单
    path("assetreturnwarehouseorder/list", assetreturnwarehouseorder_list),

    # 资产借用单
    path("assetborroworder/list", assetborroworder_list),

    # 资产归还单
    path("assetreturnorder/list", assetreturnorder_list),

    # 资产调拨单
    path("assetallotorder/list", assetallotorder_list),

    # 资产转移单
    path("assetrelocationorder/list", assetrelocationorder_list),

    # 资产处置单
    path("assetdisposalorder/list", assetdisposalorder_list),

    # 资产报废单
    path("assetscraporder/list", assetscraporder_list),

    # 资产领用单
    path("assetclaimorder/list", assetclaimorder_list),

    # 资产交接单
    path("assethandoverorder/list", assethandoverorder_list),

    # 资产报失单
    path("assetlossorder/list", assetlossorder_list),

    # 资产基础数据变更
    path("assetbasechangeorder/list", assetbasechangeorder_list),
    path("assetbasechangeorder/add", assetbasechangeorder_add),
    path("assetbasechangeorder/edit", assetbasechangeorder_edit),
    path("assetbasechangeorder/delete", assetbasechangeorder_delete),
    path("assetbasechangeorder/confirm", assetbasechangeorder_confirm),

    # 资产维保数据变更
    path("assetmaintenancechangeorder/list", assetmaintenancechangeorder_list),
    path("assetmaintenancechangeorder/add", assetmaintenancechangeorder_add),
    path("assetmaintenancechangeorder/edit", assetmaintenancechangeorder_edit),
    path("assetmaintenancechangeorder/delete", assetmaintenancechangeorder_delete),
    path("assetmaintenancechangeorder/confirm", assetmaintenancechangeorder_confirm),

    # 资产财务数据变更
    path("assetfinancialchangeorder/list", assetfinancialchangeorder_list),
    path("assetfinancialchangeorder/add", assetfinancialchangeorder_add),
    path("assetfinancialchangeorder/edit", assetfinancialchangeorder_edit),
    path("assetfinancialchangeorder/delete", assetfinancialchangeorder_delete),
    path("assetfinancialchangeorder/confirm", assetfinancialchangeorder_confirm),

    # 资产盘点计划
    path("assetinventoryplan/list", assetinventoryplan_list),
    path("assetinventoryplan/add", assetinventoryplan_add),
    path("assetinventoryplan/edit", assetinventoryplan_edit),
    path("assetinventoryplan/delete", assetinventoryplan_delete),
    path("assetinventoryplan/selects", assetinventoryplan_selects),
    path("assetinventoryplan/apply_template", assetinventoryplan_apply_template),

    # 资产盘点任务
    path("assetinventorytask/list", assetinventorytask_list),
    path("assetinventorytask/add", assetinventorytask_add),
    path("assetinventorytask/edit", assetinventorytask_edit),
    path("assetinventorytask/delete", assetinventorytask_delete),
    path("assetinventorytask/cancel", assetinventorytask_cancel),
    path("assetinventorytask/selects", assetinventorytask_selects),
    path("assetinventorytask/detail/list", assetinventorytask_detail_list),
    path("assetinventorytask/detail/submit", assetinventorytask_detail_submit),
    path("assetinventorytask/add_asset", assetinventorytask_add_asset),
    path("assetinventorytask/remove_asset", assetinventorytask_remove_asset),
    path("assetinventorytask/add_surplus", assetinventorytask_add_surplus),
    path("assetinventorytask/start", assetinventorytask_start),
    path("assetinventorytask/end", assetinventorytask_end),
    path("assetinventorytask/sync_data", assetinventorytask_sync_data),
    path("assetinventorytask/all_personnel", assetinventorytask_all_personnel),

    # 资产预警
    path("earlywarning/maintenance/list", early_warning_asset_maintenance_list),
    path("earlywarning/maintenance/count", early_warning_asset_maintenance_count),
]