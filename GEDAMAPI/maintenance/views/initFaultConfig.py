import os
import json
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from maintenance.models import EmergencyDegree, FaultCategory, FaultReason
from myutils.response import AjaxMsg


@require_http_methods(['POST'])
@csrf_exempt
def fault_config_init(request):
    """
    初始化维修配置数据：
    从 maintenance/data/init_fault_config.json 读取数据，
    为当前用户所属公司生成紧急程度、故障类别（顶级+子级）和故障原因数据。
    幂等：按 (company, code) 匹配，已存在则更新，不存在则创建。
    """
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    json_file_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'data', 'init_fault_config.json'
    )
    if not os.path.exists(json_file_path):
        return AjaxMsg(code=500, msg=f"初始化数据文件不存在：{json_file_path}")

    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        return AjaxMsg(code=500, msg=f"初始化数据文件读取失败：{e}")

    company = request.user.company
    emergency_count = 0
    category_count = 0
    reason_count = 0

    try:
        with transaction.atomic():
            # 紧急程度
            for emg_data in data.get("emergency_degrees", []):
                emg_obj = EmergencyDegree.objects.filter(
                    company=company,
                    code=emg_data.get("code"),
                ).first()
                defaults = {
                    "name": emg_data.get("name"),
                    "order": emg_data.get("order", 0),
                    "description": emg_data.get("description", ""),
                }
                if emg_obj:
                    for k, v in defaults.items():
                        setattr(emg_obj, k, v)
                    emg_obj.save()
                else:
                    EmergencyDegree.objects.create(
                        company=company,
                        code=emg_data.get("code"),
                        **defaults
                    )
                emergency_count += 1

            for cat_data in data.get("fault_categories", []):
                # 顶级类别
                cat_obj, _ = FaultCategory.objects.update_or_create(
                    company=company,
                    code=cat_data.get("code"),
                    defaults={
                        "name": cat_data.get("name"),
                        "order": cat_data.get("order", 0),
                        "description": cat_data.get("description", ""),
                    }
                )
                if cat_obj.basic_parent is None:
                    cat_obj.basic_parent = cat_obj
                    cat_obj.save(update_fields=["basic_parent"])
                category_count += 1

                # 子级类别及其故障原因
                for sub_data in cat_data.get("children", []):
                    sub_obj, _ = FaultCategory.objects.update_or_create(
                        company=company,
                        code=sub_data.get("code"),
                        defaults={
                            "name": sub_data.get("name"),
                            "order": sub_data.get("order", 0),
                            "description": sub_data.get("description", ""),
                            "parent": cat_obj,
                            "basic_parent": cat_obj,
                        }
                    )
                    category_count += 1

                    for reason_data in sub_data.get("fault_reasons", []):
                        reason_obj = FaultReason.objects.filter(
                            company=company,
                            code=reason_data.get("code"),
                        ).first()
                        defaults = {
                            "name": reason_data.get("name"),
                            "standard_time_limit": reason_data.get("standard_time_limit", 120),
                            "fault_category": sub_obj,
                            "content": reason_data.get("content", ""),
                            "solution": reason_data.get("solution", ""),
                            "enabled": reason_data.get("enabled", True),
                            "description": reason_data.get("description", ""),
                        }
                        if reason_obj:
                            for k, v in defaults.items():
                                setattr(reason_obj, k, v)
                            reason_obj.save()
                        else:
                            FaultReason.objects.create(
                                company=company,
                                code=reason_data.get("code"),
                                **defaults
                            )
                        reason_count += 1
        return AjaxMsg(
            msg=f"初始化成功：{emergency_count} 个紧急程度，{category_count} 个故障类别，{reason_count} 个故障原因"
        )
    except Exception as e:
        return AjaxMsg(code=500, msg=f"初始化失败：{e}")
