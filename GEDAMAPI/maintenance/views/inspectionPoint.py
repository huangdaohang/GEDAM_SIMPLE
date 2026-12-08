from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from machineManage.models import Machine
from maintenance.models import InspectionPoint, InspectionItem, InspectionPointImage
from organization.models import Company
from myutils.response import AjaxMsg
from myutils.tool import generate_id


# 巡检点位增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_point_list(request):
    """
    巡检点位列表接口
    """
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_query = InspectionPoint.objects.filter(
        is_delete=False,
    ).prefetch_related('items')
    if not request.user.is_superuser:
        data_query = data_query.filter(company=request.user.company)

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )

    address_id = request.json.get("address_id")
    if address_id:
        data_query = data_query.filter(address_id=address_id)

    machine_id = request.json.get("machine_id")
    if machine_id:
        data_query = data_query.filter(machine_id=machine_id)

    # 是否包含图片
    include_images = request.json.get("include_images", False)
    if include_images:
        data_query = data_query.prefetch_related('inspectionpointimage_set')

    data_query = data_query.order_by("order", "-created_at").distinct()
    data_count = data_query.count()
    
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_list = []
    for item in Paginator(data_query, limit).get_page(page):
        # 获取关联的巡检项目
        items_list = []
        item_ids = []
        unenable_item_count = 0
        if item.items.exists():
            for inspection_item in item.items.all():
                item_ids.append(inspection_item.id)
                items_list.append({
                    "id": inspection_item.id,
                    "name": inspection_item.name,
                    "code": inspection_item.code,
                    "enabled": inspection_item.enabled,
                    "widget_type": inspection_item.widget_type,
                })
                if not inspection_item.enabled:
                    unenable_item_count += 1

        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "rfid": item.rfid,
            "order": item.order,
            "enabled": item.enabled,
            "address_id": item.address.id if item.address else None,
            "address_name": item.address.full_name if item.address else None,
            "longi": item.longi,
            "lati": item.lati,
            "detail_address": item.detail_address,
            "content": item.content,
            "description": item.description,
            "machine_id": item.machine.id if item.machine else None,
            "machine_name": item.machine.name if item.machine else None,
            "items": items_list,
            "item_ids": item_ids,
            "item_count": len(item_ids),
            "unenable_item_count": unenable_item_count,
            "company_id": item.company.id if item.company else None,
            "company_name": item.company.name if item.company else None,
            "created_at": datetime.strftime(item.created_at, '%Y-%m-%d %H:%M:%S'),
            "updated_at": datetime.strftime(item.updated_at, '%Y-%m-%d %H:%M:%S') \
                if item.updated_at else None
        }

        # 如果需要包含图片
        if include_images:
            images_list = []
            if item.inspectionpointimage_set.exists():
                for point_image in item.inspectionpointimage_set.all():
                    images_list.append({
                        "name": point_image.name,
                        "url": point_image.url,
                    })
            data_i["images"] = images_list

        data_list.append(data_i)
    
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def inspection_point_add(request):
    """
    添加巡检点位接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    default_args = {
        "created_by": request.user.id,
        "code": generate_id()
    }

    if not request.user.is_superuser:
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的巡检点位")
        else:
            default_args["company"] = request.user.company
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                default_args["company"] = company
                del request.json["company_id"]
        else:
            default_args["company"] = request.user.company

    # 提取巡检项目ID列表
    item_ids = request.json.get("item_ids", [])
    if "item_ids" in request.json:
        del request.json["item_ids"]

    # 提取图片列表
    images = request.json.get("images", [])
    if "images" in request.json:
        del request.json["images"]

    # 处理machine_id
    if request.json.get("machine_id"):
        try:
            machine = Machine.objects.get(
                id=request.json.get("machine_id"),
                is_delete=False
            )
        except Machine.DoesNotExist:
            return AjaxMsg(code=406, msg="设备不存在")
        else:
            default_args["machine"] = machine
            del request.json["machine_id"]

    try:
        args = default_args | request.json
        obj = InspectionPoint.objects.create(**args)
        
        # 添加巡检项目关联
        if item_ids:
            items = InspectionItem.objects.filter(
                id__in=item_ids,
                is_delete=False
            )
            if items.count() > 0:
                obj.items.add(*items)

        # 添加图片
        if images:
            for img_data in images:
                if isinstance(img_data, dict):
                    file_name = img_data.get("name")
                    file_url = img_data.get("url")
                else:
                    # 兼容旧格式，从字符串中提取文件名
                    file_name = img_data.split("/")[-1] if img_data else None
                    file_url = img_data
                InspectionPointImage.objects.create(
                    company=obj.company,
                    point=obj,
                    name=file_name,
                    url=file_url
                )

        return AjaxMsg(data={"id": obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"添加失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def inspection_point_edit(request):
    """
    修改巡检点位接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    try:
        this_obj = InspectionPoint.objects.get(
            id=request.json.get("id"),
            is_delete=False
        )
    except InspectionPoint.DoesNotExist:
        return AjaxMsg(code=400, msg="巡检点位不存在")

    if not request.user.is_superuser:
        if this_obj.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的巡检点位")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的巡检点位")
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=400, msg="公司不存在")
            else:
                request.json["company"] = company
                del request.json["company_id"]
        else:
            request.json["company"] = this_obj.company

    # 提取巡检项目ID列表
    item_ids = request.json.get("item_ids", [])
    if "item_ids" in request.json:
        del request.json["item_ids"]

    # 提取图片列表
    images = request.json.get("images", [])
    if "images" in request.json:
        del request.json["images"]

    # 处理machine_id
    if request.json.get("machine_id"):
        try:
            machine = Machine.objects.get(
                id=request.json.get("machine_id"), 
                is_delete=False
            )
        except Machine.DoesNotExist:
            return AjaxMsg(code=400, msg="设备不存在")
        else:
            request.json["machine"] = machine
            del request.json["machine_id"]

    try:
        with transaction.atomic():
            for key, value in request.json.items():
                if key in ["id", "created_at", "updated_at", "created_by", "is_delete", "code"]:
                    continue
                setattr(this_obj, key, value)
            
            this_obj.save()
            
            # 更新巡检项目关联
            if item_ids is not None:
                this_obj.items.clear()
                if item_ids:
                    items = InspectionItem.objects.filter(
                        id__in=item_ids,
                        is_delete=False
                    )
                    if items.count() > 0:
                        this_obj.items.add(*items)

            # 更新图片
            if images:
                # 删除现有图片
                this_obj.inspectionpointimage_set.all().delete()

                for img_data in images:
                    if isinstance(img_data, dict):
                        file_name = img_data.get("name")
                        file_url = img_data.get("url")
                    else:
                        # 兼容旧格式，从字符串中提取文件名
                        file_name = img_data.split("/")[-1] if img_data else None
                        file_url = img_data
                    InspectionPointImage.objects.create(
                        company=this_obj.company,
                        point=this_obj,
                        name=file_name,
                        url=file_url
                    )

        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def inspection_point_delete(request):
    """
    删除巡检点位接口
    """
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    
    if request.user.is_superuser:
        objs = InspectionPoint.objects.filter(
            id__in=id
        )
    else:
        objs = InspectionPoint.objects.filter(
            id__in=id,
            company=request.user.company
        )
    
    if objs.count() != len(id):
        return AjaxMsg(code=400, msg="当前用户只能删除所属公司的巡检点位")
    
    try:
        objs.update(is_delete=True)
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除失败：{e}")

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def inspection_point_selects(request):
    """
    巡检点位下拉选项框接口
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])

    data_query = InspectionPoint.objects.filter(
        company=request.user.company,
        is_delete=False,
    )
    
    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            Q(name__icontains=name)
            | Q(code__icontains=name)
        )
    
    address_id = request.json.get("address_id")
    if address_id:
        data_query = data_query.filter(address_id=address_id)

    machine_id = request.json.get("machine_id")
    if machine_id:
        data_query = data_query.filter(machine_id=machine_id)

    data_query = data_query.prefetch_related('items')

    # 是否包含图片
    include_images = request.json.get("include_images", False)
    if include_images:
        data_query = data_query.prefetch_related('inspectionpointimage_set')
    
    data_query = data_query.order_by("order", "-created_at").distinct()

    result_data = []
    for item in data_query:
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "rfid": item.rfid,
            "order": item.order,
            "address_id": item.address.id if item.address else None,
            "address_name": item.address.full_name if item.address else None,
            "longi": item.longi,
            "lati": item.lati,
            "detail_address": item.detail_address,
            "content": item.content,
            "description": item.description,
            "machine_id": item.machine.id if item.machine else None,
            "machine_name": item.machine.name if item.machine else None,
        }
        
        items_list = []
        item_ids = []
        unenable_item_count = 0
        if item.items.exists():
            for inspection_item in item.items.all():
                item_ids.append(inspection_item.id)
                items_list.append({
                    "id": inspection_item.id,
                    "name": inspection_item.name,
                    "code": inspection_item.code,
                    "enabled": inspection_item.enabled,
                    "widget_type": inspection_item.widget_type,
                })
                if not inspection_item.enabled:
                    unenable_item_count += 1
        data_i["item_ids"] = item_ids
        data_i["unenable_item_count"] = unenable_item_count
        data_i["items"] = items_list

        # 如果需要包含图片
        if include_images:
            images_list = []
            if item.inspectionpointimage_set.exists():
                for point_image in item.inspectionpointimage_set.all():
                    images_list.append({
                        "name": point_image.name,
                        "url": point_image.url,
                    })
            data_i["images"] = images_list

        result_data.append(data_i)

    return AjaxMsg(data=result_data)