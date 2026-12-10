from django.urls import path
from .views import *

urlpatterns = [
    # 故障类别接口
    path('faultcategory/list', faultcategory_list),
    path('faultcategory/add', faultcategory_add),
    path('faultcategory/edit', faultcategory_edit),
    path('faultcategory/delete', faultcategory_delete),
    path('faultcategory/selects', faultcategory_selects),
    path('faultcategory/flat_selects', faultcategory_flat_selects),

    # 故障原因接口
    path('faultreason/list', fault_reason_list),
    path('faultreason/add', fault_reason_add),
    path('faultreason/edit', fault_reason_edit),
    path('faultreason/delete', fault_reason_delete),
    path('faultreason/selects', fault_reason_selects),

    # 故障配置初始化接口（按 data/init_fault_config.json 生成故障类别和故障原因）
    path('faultconfig/init', fault_config_init),

    # AI 诊断接口（按报修单 id 直接调用 AI 推理生成诊断记录）
    path('aidiagnosis/by_order', ai_diagnosis_by_order),

    # 紧急程度接口
    path('emergencydegree/list', emergency_degree_list),
    path('emergencydegree/add', emergency_degree_add),
    path('emergencydegree/edit', emergency_degree_edit),
    path('emergencydegree/delete', emergency_degree_delete),
    path('emergencydegree/selects', emergency_degree_selects),

    # 巡检项目接口
    path('inspectionitem/list', inspection_item_list),
    path('inspectionitem/add', inspection_item_add),
    path('inspectionitem/edit', inspection_item_edit),
    path('inspectionitem/delete', inspection_item_delete),
    path('inspectionitem/selects', inspection_item_selects),

    # 保养项目接口
    path('maintenanceitem/list', maintenance_item_list),
    path('maintenanceitem/add', maintenance_item_add),
    path('maintenanceitem/edit', maintenance_item_edit),
    path('maintenanceitem/delete', maintenance_item_delete),
    path('maintenanceitem/selects', maintenance_item_selects),

    # 巡检位置接口
    path("inspectionaddress/list", inspection_address_list),
    path("inspectionaddress/add", inspection_address_add),
    path("inspectionaddress/edit", inspection_address_edit),
    path("inspectionaddress/delete", inspection_address_delete),
    path("inspectionaddress/selects", inspection_address_selects),
    path("inspectionaddress/flat_selects", inspection_address_flat_selects),

    # 巡检处理方式接口
    path('inspectionhandlemethod/list', inspection_handle_method_list),
    path('inspectionhandlemethod/add', inspection_handle_method_add),
    path('inspectionhandlemethod/edit', inspection_handle_method_edit),
    path('inspectionhandlemethod/delete', inspection_handle_method_delete),
    path('inspectionhandlemethod/selects', inspection_handle_method_selects),

    # 巡检点位接口
    path('inspectionpoint/list', inspection_point_list),
    path('inspectionpoint/add', inspection_point_add),
    path('inspectionpoint/edit', inspection_point_edit),
    path('inspectionpoint/delete', inspection_point_delete),
    path('inspectionpoint/selects', inspection_point_selects),

    # 巡检路线接口
    path('inspectionroute/list', inspection_route_list),
    path('inspectionroute/add', inspection_route_add),
    path('inspectionroute/edit', inspection_route_edit),
    path('inspectionroute/delete', inspection_route_delete),
    path('inspectionroute/selects', inspection_route_selects),

    # 资产报修单接口
    path('repairapplicationorder/list', repair_application_order_list),
    path('repairapplicationorder/next_name', repair_application_order_next_name),
    path('repairapplicationorder/add', repair_application_order_add),
    path('repairapplicationorder/edit', repair_application_order_edit),
    path('repairapplicationorder/delete', repair_application_order_delete),
    path('repairapplicationorder/dispatch', repair_application_order_dispatch_task),

    # 维修工单
    path('repairtask/list', repair_task_list),
    path('repairtask/start', repair_task_start),
    path('repairtask/execute', repair_task_execute),
    path('repairtask/end', repair_task_end),
    path('repairtask/accept', repair_task_accept),
    path('repairtask/logs', repair_task_logs),
    path('repairtask/get_logs_by_asset', repair_task_get_logs_by_asset),
    path('repairtask/detail_info', repair_task_detail_info),
    path('repairtask/get_acceptance_order', repair_task_get_acceptance_order),

    # 维修数据统计接口
    path("repairstatistic/task", repair_statistic_report_task),
    path("repairstatistic/last_logs", repair_statistic_report_last_logs),

    # 巡检计划接口
    path('inspectionplan/list', inspection_plan_list),
    path('inspectionplan/add', inspection_plan_add),
    path('inspectionplan/edit', inspection_plan_edit),
    path('inspectionplan/delete', inspection_plan_delete),
    path('inspectionplan/selects', inspection_plan_selects),

    # 巡检任务接口
    path('inspectiontask/list', inspection_task_list),
    path('inspectiontask/edit', inspection_task_edit),
    path('inspectiontask/delete', inspection_task_delete),
    path('inspectiontask/done', inspection_task_done),
    path('inspectiontask/cancel', inspection_task_cancel),
    path('inspectiontask/create_from_plan', inspection_task_create_from_plan),
    path('inspectiontask/detail_info', inspection_task_detail_info),
    path('inspectiontask/detail', inspection_task_detail),
    path('inspectiontask/execute', inspection_task_execute),
    path('inspectiontask/logs', inspection_task_logs),
    path('inspectiontask/get_logs_by_machine', inspection_task_get_logs_by_machine),
    path('inspectiontask/missed_points', inspection_task_missed_points),
    path('inspectiontask/calendars', inspection_task_get_calendars),

    # 巡检异常记录接口
    path('inspectionfaultrecord/list', inspection_fault_record_list),
    path('inspectionfaultrecord/edit', inspection_fault_record_edit),

    # 巡检数据统计接口
    path('inspectionstatistic/task', inspection_statistic_report_task),
    path('inspectionstatistic/fault', inspection_statistic_report_fault),
    path('inspectionstatistic/last_points', inspection_statistic_report_last_points),
    
    # 保养计划接口
    path('maintenanceplan/list', maintenance_plan_list),
    path('maintenanceplan/add', maintenance_plan_add),
    path('maintenanceplan/edit', maintenance_plan_edit),
    path('maintenanceplan/delete', maintenance_plan_delete),
    path('maintenanceplan/selects', maintenance_plan_selects),
    path('maintenanceplan/create_task', maintenance_create_task),

    # 保养任务设备接口
    path('maintenancetaskmachine/list', maintenance_task_machine_list),
    path('maintenancetaskmachine/add', maintenance_task_machine_add),
    path('maintenancetaskmachine/edit', maintenance_task_machine_edit),
    path('maintenancetaskmachine/delete', maintenance_task_machine_delete),
    path('maintenancetaskmachine/detail', maintenance_task_machine_detail),
    path('maintenancetaskmachine/execute', maintenance_task_machine_execute),   
    path('maintenancetaskmachine/execute_item', maintenance_task_machine_execute_item),   
    path('maintenancetaskmachine/done', maintenance_task_machine_done),
    path('maintenancetaskmachine/logs', maintenance_task_machine_logs),
    path('maintenancetaskmachine/get_logs_by_machine', maintenance_task_machine_get_logs_by_machine),

    # 保养数据统计接口
    path('maintenancestatistic/task', maintenance_statistic_report_task),
    path('maintenancestatistic/last_machines', maintenance_statistic_report_last_machines),

    # 我的任务
    path('mytask/list', my_maintenance_task_list),
]