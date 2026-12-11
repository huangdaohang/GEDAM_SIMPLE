from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from baseinfo.models import ValueDict, ValueDictItem
from maintenance.models import *
from maintenance.signals import maintenance_task_created
# from flow.models import MyApprovals  # flow 模块已移除
from organization.models import Company, Department, Workteam, User2Workteam
from customAuth.models import User
from myutils.response import AjaxMsg
from myutils.tool import generate_id, check_user_is_admin


@require_http_methods(['GET', 'POST'])
@csrf_exempt
def repair_application_order_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_query = RepairApplicationOrder.objects.filter(
        company=request.user.company,
        is_delete=False
    )

    is_machine = request.json.get("is_machine")
    if type(is_machine) == bool:
        data_query = data_query.filter(
            asset_is_machine=is_machine
        )
    else:
        data_query = data_query.filter(
            asset_is_machine=True
        )

    if check_user_is_admin(request.user):
        pass
    else:
        data_query = data_query.filter(
            Q(flow_initiator=request.user)
            # | Q(  # flow.MyApprovals 已移除
            #     Q(approval__id__in=MyApprovals.objects.filter(
            #         user=request.user,
            #         approval__form_name__in=["FaultApplication", "AssetFaultApplication"]
            #     ).values_list("approval_id", flat=True))
            #     & Q(approval__is_delete=False)
            #     # & Q(approval__status__in=["submit", "ing", "refuse", "pass"])
            # )
        )

    start_time = request.json.get("startTime") or None
    end_time = request.json.get("endTime") or None
    if start_time:
        try:
            start_time = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            start_time = datetime.strptime(start_time, "%Y-%m-%d")
        data_query = data_query.filter(
            created_at__gte=start_time
        )
    if end_time:
        try:
            end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_time = datetime.strptime(end_time, "%Y-%m-%d")
            end_time += timedelta(days=1)
        data_query = data_query.filter(
            created_at__lte=end_time
        )

    # 报修进度
    status = request.json.get("status")
    if status:
        data_query = data_query.filter(
            status=status
        )

    # 审批状态（flow.ApprovalRecord 已移除）
    # approval_status = request.json.get("approval_status")
    # if approval_status:
    #     data_query = data_query.filter(
    #         approval__status=approval_status
    #     )

    is_done = request.json.get("is_done")
    if type(is_done) == bool:
        # if is_done:
        #     data_query = data_query.filter(
        #         approval__status__in=["pass", "refuse", "cancel"]
        #     )
        # else:
        #     data_query = data_query.filter(
        #         approval__status__in=["draft", "submit", "ing"]
        #     )
        pass

    name = request.json.get("name")
    if name:
        data_query = data_query.filter(
            name__icontains=name
        )

    code = request.json.get("code")
    if code:
        data_query = data_query.filter(
            code__icontains=code
        )

    emergency_degree_id = request.json.get("emergency_degree_id")
    if emergency_degree_id:
        data_query = data_query.filter(emergency_degree_id=emergency_degree_id)

    fault_category_id = request.json.get("fault_category_id")
    if fault_category_id:
        data_query = data_query.filter(fault_category_id=fault_category_id)

    fault_reason_id = request.json.get("fault_reason_id")
    if fault_reason_id:
        data_query = data_query.filter(fault_reason_id=fault_reason_id)

    repair_method_id = request.json.get("repair_method_id")
    if repair_method_id:
        data_query = data_query.filter(repair_method__id=repair_method_id)

    flow_initiator_id = request.json.get("flow_initiator_id")
    if flow_initiator_id:
        data_query = data_query.filter(flow_initiator_id=flow_initiator_id)

    data_query = data_query.order_by("-created_at").distinct()
    data_count = data_query.count()
    if data_count <= 0:
        return AjaxMsg(data={
            "list": [],
            "total": 0,
            "pageNum": page,
            "pageSize": limit
        })

    data_list = []
    comp_ids = []
    dept_ids = []
    wt_ids = []
    data_ids = []
    for item in Paginator(data_query, limit).get_page(page):
        data_ids.append(item.id)
        data_i = {
            "id": item.id,
            "name": item.name,
            "code": item.code,
            "status": item.status,
            # "approval_id": item.approval_id,  # flow.ApprovalRecord 已移除
            # "approval_status": item.approval.status if item.approval else None,
            "flow_initiator_id": item.flow_initiator.id if item.flow_initiator else None,
            "flow_initiator": item.flow_initiator.nickname if item.flow_initiator else None,
            "applicationDate": datetime.strftime(item.application_date, "%Y-%m-%d") if item.application_date else None,
            "application_organ_id": item.application_organ_id,
            "application_organ_type": item.application_organ_type,
            "emergency_degree_id": item.emergency_degree.id if item.emergency_degree else None,
            "emergency_degree_name": item.emergency_degree.name if item.emergency_degree else None,
            "fault_category_id": item.fault_category.id if item.fault_category else None,
            "fault_category_name": item.fault_category.name if item.fault_category else None,
            "fault_reason_id": item.fault_reason.id if item.fault_reason else None,
            "fault_reason_name": item.fault_reason.name if item.fault_reason else None,
            "fault_reason_solution": item.fault_reason.solution if item.fault_reason else None,
            "repair_method_id": item.repair_method.id if item.repair_method else None,
            "repair_method_label": item.repair_method.label if item.repair_method else None,
            "plan_done_time": datetime.strftime(item.plan_done_time, "%Y-%m-%d %H:%M:%S") if item.plan_done_time else None,
            "actual_done_time": datetime.strftime(item.actual_done_time, "%Y-%m-%d %H:%M:%S") if item.actual_done_time else None,
            "description": item.description,
            "created_at": datetime.strftime(item.created_at, "%Y-%m-%d %H:%M:%S"),
        }
        data_list.append(data_i)
        if item.application_organ_type == "company":
            comp_ids.append(item.application_organ_id)
        elif item.application_organ_type == "department":
            dept_ids.append(item.application_organ_id)
        elif item.application_organ_type == "workteam":
            wt_ids.append(item.application_organ_id)

    comp_query = Company.objects.filter(id__in=comp_ids).all()
    comp_dict = {item.id: item.name for item in comp_query}
    dept_query = Department.objects.filter(id__in=dept_ids).all()
    dept_dict = {item.id: item.name for item in dept_query}
    wt_query = Workteam.objects.filter(id__in=wt_ids).all()
    wt_dict = {item.id: item.name for item in wt_query}
    task_query = RepairTask.objects.filter(
        application_order__id__in=data_ids,
    ).order_by("-created_at").distinct()
    task_dict = {}
    for task in task_query:
        if task.application_order_id not in task_dict:
            task_dict[task.application_order_id] = task
        else:
            continue

    # AI 诊断数据（与报修单一对一）
    diagnosis_query = RepairAIDiagnosis.objects.filter(
        application_order__id__in=data_ids,
    ).all()
    diagnosis_dict = {
        d.application_order_id: d for d in diagnosis_query
    }

    # 向量检索命中记录（一对多，按相似度从高到低排序，只返回最高的一条）
    retrieval_query = RepairRetrievalRecord.objects.filter(
        application_order__id__in=data_ids,
    ).order_by("-similarity").all()
    retrieval_dict = {}
    for rec in retrieval_query:
        retrieval_dict.setdefault(rec.application_order_id, []).append(rec)

    for item in data_list:
        if item["application_organ_id"] is None:
            item["application_organ_name"] = None
        elif item["application_organ_type"] == "company":
            item["application_organ_name"] = comp_dict.get(item["application_organ_id"], "未知")
        elif item["application_organ_type"] == "department":
            item["application_organ_name"] = dept_dict.get(item["application_organ_id"], "未知")
        elif item["application_organ_type"] == "workteam":
            item["application_organ_name"] = wt_dict.get(item["application_organ_id"], "未知")
        else:
            item["application_organ_name"] = "未知"

        task = task_dict.get(item["id"])
        if task:
            item["task_id"] = task.id
        else:
            item["task_id"] = None

        # AI 诊断数据：无诊断记录时各字段为空
        diagnosis = diagnosis_dict.get(item["id"])
        item["ai_fault_reason"] = diagnosis.fault_reason if diagnosis else None
        item["ai_fault_category"] = diagnosis.fault_category if diagnosis else None
        item["ai_solution"] = diagnosis.solution if diagnosis else None
        item["ai_final_fault_reason"] = diagnosis.final_fault_reason if diagnosis else None
        item["ai_final_fault_category"] = diagnosis.final_fault_category if diagnosis else None
        item["ai_final_solution"] = diagnosis.final_solution if diagnosis else None
        item["ai_is_adopted"] = diagnosis.is_adopted if diagnosis else False
        item["ai_knowledge_status"] = diagnosis.knowledge_status if diagnosis else None

        # 向量检索命中记录：按相似度从高到低，只返回最高的一条；无记录时为空列表
        item["retr_records"] = [
            {
                "source_id": rec.source_id,
                "source_type": rec.source_type,
                "fault_reason": rec.fault_reason,
                "fault_category": rec.fault_category,
                "solution": rec.solution,
                "similarity": rec.similarity,
                "created_at": datetime.strftime(rec.created_at, "%Y-%m-%d %H:%M:%S") if rec.created_at else None,
            }
            for rec in retrieval_dict.get(item["id"], [])[:1]
        ]

    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def repair_application_order_dispatch_task(request):
    """
    派单接口：将报修单派发为维修工单
    支持批量派单，多个报修单可指定同一班组或人员
    """
    # 获取参数
    application_order_ids = request.json.get("order_id")
    workteam_id = request.json.get("workteam_id")
    excutor_id = request.json.get("excutor_id")

    # 计划完成时间由派单人员填写，必填
    plan_time = _parse_plan_done_time(request.json.get("plan_done_time"))
    if not plan_time:
        return AjaxMsg(code=406, msg="请填写计划完成时间")

    # 参数校验
    if not application_order_ids:
        return AjaxMsg(code=406, msg="报修单ID不能为空")
    
    if type(application_order_ids) != list:
        application_order_ids = [application_order_ids]

    if not workteam_id:
        return AjaxMsg(code=406, msg="维修班组id不能为空")
    
    orders = RepairApplicationOrder.objects.filter(
        id__in=application_order_ids,
        is_delete=False
    )
    if orders.count() != len(application_order_ids):
        return AjaxMsg(code=406, msg="部分报修单不存在")
    
    orders = orders.filter(
        company=request.user.company,
    )
    if orders.count() != len(application_order_ids):
        return AjaxMsg(code=406, msg="用户只能操作本公司的数据")

    # 仅未派单（no_distribution）的报修单可以派单
    if orders.exclude(status="no_distribution").exists():
        return AjaxMsg(code=406, msg="仅未派单的报修单可以派单")

    # orders = orders.filter(  # flow.ApprovalRecord 已移除
    #     approval__status="pass"
    # )
    # if orders.count() != len(application_order_ids):
    #     return AjaxMsg(code=406, msg="部分报修单未通过审批，不能派单")

    args = {"orders": orders}

    # 查询班组
    try:
        workteam = Workteam.objects.get(
            id=workteam_id,
            company=request.user.company,
            is_delete=False
        )
    except Workteam.DoesNotExist:
        return AjaxMsg(code=406, msg="维修班组不存在")
    if workteam.company != request.user.company:
        return AjaxMsg(code=406, msg="用户只能操作本公司的数据")
    elif not workteam.enabled:
        return AjaxMsg(code=406, msg="维修班组已禁用, 不可选择")
    args["workteam"] = workteam

    # 查询执行人
    if excutor_id:
        try:
            args["excutor"] = User.objects.get(
                id=excutor_id,
                company=request.user.company,
                is_delete=False
            )
        except User.DoesNotExist:
            return AjaxMsg(code=406, msg="维修人员不存在")
        
        u2wt =User2Workteam.objects.filter(
            user=args["excutor"],
            workteam=args["workteam"],
        )
        if not u2wt.exists():
            return AjaxMsg(code=406, msg="执行人与班组不符")
    
    try:
        order_log_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="maintenance_order_log_type"
        )
        order_log_type = ValueDictItem.objects.get(
            value_dict=order_log_dict,
            value="dispatch"
        )
    except ValueDict.DoesNotExist:
        order_log_dict = ValueDict.objects.create(
            company=request.user.company,
            name="维保单日志类型",
            code="maintenance_order_log_type"
        )
        order_log_type = ValueDictItem.objects.create(
            value_dict=order_log_dict,
            label="派单",
            value="dispatch"
        )
    except ValueDictItem.DoesNotExist:
        order_log_dict = ValueDict.objects.get(
            company=request.user.company,
            is_delete=False,
            code="maintenance_order_log_type"
        )
        order_log_type = ValueDictItem.objects.create(
            value_dict=order_log_dict,
            label="派单",
            value="dispatch"
        )

    # 批量创建维修工单
    repair_count = 0
    with transaction.atomic():
        for order in args["orders"]:
            try:
                # 查询报修单的资产明细
                order_details = RepairApplicationOrderDetail.objects.filter(
                    application_order=order
                )
                
                if not order_details.exists():
                    return AjaxMsg(code=406, msg=f"报修单【{order.name}】没有资产明细，无法派单")
                
                # 为每个资产明细创建一个维修工单
                for detail in order_details:
                    # 生成工单编码
                    task_code = f"RT{datetime.now().strftime('%Y%m%d%H%M%S')}{str(generate_id())[:8].upper()}"
                    
                    # 创建维修工单
                    task_obj = RepairTask.objects.create(
                        company=request.user.company,
                        application_order=order,
                        asset=detail.asset,
                        asset_is_machine=order.asset_is_machine,
                        name=f"{order.name}-{detail.asset.name if detail.asset else '未知资产'}-维修工单",
                        code=task_code,
                        workteam=args["workteam"],
                        excutor=args.get("excutor"),
                        fault_reason=request.json.get("fault_reason"),
                        solution=request.json.get("solution"),
                        description=request.json.get("description")
                    )

                    # 触发维保任务创建信号
                    maintenance_task_created.send(
                        sender=RepairTask,
                        task_type="repair",
                        task_id=task_obj.id,
                        task_name=task_obj.name,
                        company=request.user.company,
                        workteam=args["workteam"],
                        execute_user=args.get("excutor"),
                        start_time=task_obj.created_at,
                        end_time=order.plan_done_time,
                        description=task_obj.description
                    )

                    RepairLog.objects.create(
                        company=request.user.company,
                        application_order=order,
                        repair_task=task_obj,
                        operation_type=order_log_type,
                        operate_content=f"派单给{args['workteam'].name}，执行人{args.get('excutor')}，资产：{detail.asset.name if detail.asset else '未知资产'}",
                        operator=request.user,
                        operate_time=datetime.now(),
                    )

                    repair_count += 1

                # 更新报修单状态为"待维修"，并记录派单时填写的计划完成时间
                order.status = "wait_repair"
                order.plan_done_time = plan_time
                order.save()

                # AI 诊断采用反馈（前端显式传 ai_adopted 时处理）：
                # True  → 记录最终采用内容并标记已采纳
                # False → 未采用（手动创建维修工单），标记未采纳
                # （knowledge_status 不动，保持 raw，待后期工单验收通过后再变更为已验证）
                ai_adopted = request.json.get("ai_adopted")
                if ai_adopted is not None:
                    diagnosis = RepairAIDiagnosis.objects.filter(
                        application_order=order
                    ).first()
                    if diagnosis:
                        if ai_adopted:
                            diagnosis.final_fault_reason = request.json.get("ai_final_fault_reason")
                            diagnosis.final_fault_category = request.json.get("ai_final_fault_category")
                            diagnosis.final_solution = request.json.get("ai_final_solution")
                            diagnosis.is_adopted = True
                        else:
                            diagnosis.is_adopted = False
                        diagnosis.save()

                # 派单完成：向量检索命中记录已完成使命（无论是否被采纳），直接删除
                RepairRetrievalRecord.objects.filter(
                    application_order=order
                ).delete()
            except Exception as e:
                return AjaxMsg(code=500, msg=f"派单失败，{e}")
    return AjaxMsg(code=200, msg=f"成功派单{repair_count}个工单")

def _parse_plan_done_time(value):
    """解析计划完成时间，支持前端传的多种格式"""
    if not value:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None

def _generate_order_name(company):
    """生成故障申请名称：故障申请 + 日期(YYYYMMDD) + 4位流水号，流水号为当天单量+1"""
    today = datetime.now()
    today_count = RepairApplicationOrder.objects.filter(
        company=company,
        is_delete=False,
        created_at__date=today.date(),
    ).count()
    return f"故障申请{today.strftime('%Y%m%d')}{today_count + 1:04d}"

@require_http_methods(['GET', 'POST'])
@csrf_exempt
def repair_application_order_next_name(request):
    """获取下一个故障申请名称，供前端新增表单默认填充"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")
    return AjaxMsg(data={"name": _generate_order_name(request.user.company)})

@require_http_methods(['POST'])
@csrf_exempt
def repair_application_order_add(request):
    """故障申请（报修单）登记"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    name = request.json.get("name")
    if not name:
        # 未填名称时自动生成：日期+流水号+故障申请
        name = _generate_order_name(request.user.company)

    code = request.json.get("code")
    if not code:
        # 未填编码时自动生成
        code = f"BX{datetime.now().strftime('%Y%m%d%H%M%S')}{str(generate_id())[:6].upper()}"

    if RepairApplicationOrder.objects.filter(
        company=request.user.company,
        code=code,
        is_delete=False,
    ).exists():
        return AjaxMsg(code=406, msg=f"编码 {code} 已存在")

    machine_ids = request.json.get("machine_ids") or []
    if type(machine_ids) != list:
        machine_ids = [machine_ids]

    try:
        with transaction.atomic():
            this_obj = RepairApplicationOrder(
                company=request.user.company,
                name=name,
                code=code,
                status="no_distribution",
                flow_initiator=request.user,
                application_organ_id=request.json.get("application_organ_id"),
                application_organ_type=request.json.get("application_organ_type"),
                emergency_degree_id=request.json.get("emergency_degree_id"),
                fault_category_id=request.json.get("fault_category_id"),
                fault_reason_id=request.json.get("fault_reason_id"),
                repair_method_id=request.json.get("repair_method_id"),
                description=request.json.get("description"),
                asset_is_machine=True,
            )
            this_obj.save()

            # 报修设备明细
            for mid in machine_ids:
                if not mid:
                    continue
                RepairApplicationOrderDetail.objects.create(
                    company=request.user.company,
                    application_order=this_obj,
                    asset_id=mid,
                )
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=406, msg=f"故障申请登记失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def repair_application_order_edit(request):
    """故障申请（报修单）编辑"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    order_id = request.json.get("id")
    if not order_id:
        return AjaxMsg(code=400, msg="缺少参数id")

    try:
        if request.user.is_superuser:
            this_obj = RepairApplicationOrder.objects.get(
                id=order_id,
                is_delete=False,
            )
        else:
            this_obj = RepairApplicationOrder.objects.get(
                id=order_id,
                company=request.user.company,
                is_delete=False,
            )
    except RepairApplicationOrder.DoesNotExist:
        return AjaxMsg(code=400, msg="数据不存在")

    if this_obj.status != "no_distribution":
        return AjaxMsg(code=406, msg="已派单的故障申请不能编辑")

    name = request.json.get("name")
    code = request.json.get("code")
    if not name or not code:
        return AjaxMsg(code=400, msg="名称和编码不能为空")
    if RepairApplicationOrder.objects.filter(
        company=this_obj.company,
        code=code,
        is_delete=False,
    ).exclude(id=this_obj.id).exists():
        return AjaxMsg(code=406, msg=f"编码 {code} 已存在")

    try:
        with transaction.atomic():
            this_obj.name = name
            this_obj.code = code
            this_obj.emergency_degree_id = request.json.get("emergency_degree_id")
            this_obj.fault_category_id = request.json.get("fault_category_id")
            this_obj.fault_reason_id = request.json.get("fault_reason_id")
            this_obj.repair_method_id = request.json.get("repair_method_id")
            this_obj.description = request.json.get("description")
            this_obj.application_organ_id = request.json.get("application_organ_id")
            this_obj.application_organ_type = request.json.get("application_organ_type")
            this_obj.save()

            # 报修设备明细：仅当请求携带 machine_ids 时更新
            if "machine_ids" in request.json:
                machine_ids = request.json.get("machine_ids") or []
                if type(machine_ids) != list:
                    machine_ids = [machine_ids]
                RepairApplicationOrderDetail.objects.filter(
                    application_order=this_obj
                ).delete()
                for mid in machine_ids:
                    if not mid:
                        continue
                    RepairApplicationOrderDetail.objects.create(
                        company=this_obj.company,
                        application_order=this_obj,
                        asset_id=mid,
                    )
        return AjaxMsg(data={"id": this_obj.id})
    except Exception as e:
        return AjaxMsg(code=406, msg=f"故障申请编辑失败：{e}")

@require_http_methods(['POST'])
@csrf_exempt
def repair_application_order_delete(request):
    """故障申请（报修单）删除"""
    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(code=401, msg="请先登录")

    id_list = request.json.get("id")
    if not id_list:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id_list) != list:
        id_list = [id_list]

    if request.user.is_superuser:
        objs = RepairApplicationOrder.objects.filter(
            id__in=id_list,
            is_delete=False,
        )
    else:
        objs = RepairApplicationOrder.objects.filter(
            id__in=id_list,
            company=request.user.company,
            is_delete=False,
        )
    if objs.count() != len(id_list):
        return AjaxMsg(code=406, msg="当前用户只能删除本公司的数据")

    if objs.exclude(status="no_distribution").exists():
        return AjaxMsg(code=406, msg="已派单的故障申请不能删除")

    with transaction.atomic():
        objs.update(is_delete=True)
    return AjaxMsg()