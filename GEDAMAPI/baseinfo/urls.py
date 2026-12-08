from django.urls import path
from .views import *

urlpatterns = [
    # 数据字典
    path("valuedict/list", valuedict_list),
    path("valuedict/add", valuedict_add),
    path("valuedict/edit", valuedict_edit),
    path("valuedict/delete", valuedict_delete),
    path("valuedict/get_items", valuedict_get_items),
    
    # 资产厂商
    path("assetvendor/list", assetvendor_list),
    path("assetvendor/add", assetvendor_add),
    path("assetvendor/edit", assetvendor_edit),
    path("assetvendor/delete", assetvendor_delete),
    path("assetvendor/selects", assetvendor_selects),

    # 资产品牌
    path("assetbrand/list", assetbrand_list),
    path("assetbrand/add", assetbrand_add),
    path("assetbrand/edit", assetbrand_edit),
    path("assetbrand/delete", assetbrand_delete),
    path("assetbrand/selects", assetbrand_selects),

    # 维保厂商
    path("maintenanceprovider/list", maintenanceprovider_list),
    path("maintenanceprovider/add", maintenanceprovider_add),
    path("maintenanceprovider/edit", maintenanceprovider_edit),
    path("maintenanceprovider/delete", maintenanceprovider_delete),
    path("maintenanceprovider/selects", maintenanceprovider_selects),

    # 供应厂商
    path("supplier/list", supplier_list),
    path("supplier/add", supplier_add),
    path("supplier/edit", supplier_edit),
    path("supplier/delete", supplier_delete),
    path("supplier/selects", supplier_selects),

    # 资产分类
    path("assetcategory/list", assetcategory_list),
    path("assetcategory/add", assetcategory_add),
    path("assetcategory/edit", assetcategory_edit),
    path("assetcategory/delete", assetcategory_delete),
    path("assetcategory/selects", assetcategory_selects),
    path("assetcategory/flat_selects", assetcategory_flat_selects),

    # 资产状态
    path("assetstatus/list", assetstatus_list),
    path("assetstatus/add", assetstatus_add),
    path("assetstatus/edit", assetstatus_edit),
    path("assetstatus/delete", assetstatus_delete),
    path("assetstatus/selects", assetstatus_selects),

    # 资产处置方式
    path("assetdisposalway/list", assetdisposalway_list),
    path("assetdisposalway/add", assetdisposalway_add),
    path("assetdisposalway/edit", assetdisposalway_edit),
    path("assetdisposalway/delete", assetdisposalway_delete),
    path("assetdisposalway/selects", assetdisposalway_selects),

    # 节假日管理
    path("calenderholiday/init", calenderholiday_init),
    path("calenderholiday/list", calenderholiday_list),
    path("calenderholiday/adjust", calenderholiday_adjust),
]