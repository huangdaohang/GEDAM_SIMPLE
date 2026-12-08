from django.db.models import Q
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
from customAuth.models import User
from rbac.models import Role
from organization.models import Company, Department, Workteam, User2Department, User2Workteam
from myutils.response import AjaxMsg
from myutils.tool import check_user_is_admin


# user表数据增删改查接口
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def user_list(request):
    page = request.json.get("pageNum", 1)
    limit = request.json.get("pageSize", 30)

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data={
            "list":[],
            "total":0,
            "pageNum":page,
            "pageSize":limit
        })
    
    data_query = User.objects.filter(
        is_delete=False
    )

    if check_user_is_admin(request.user):
        data_query = data_query.filter(
            Q(company=request.user.company)
            | Q(company__parent=request.user.company)
        )
    else:
        data_query = data_query.filter(
            company=request.user.company
        )
    company_id = request.json.get("company_id")
    if company_id:
        data_query = data_query.filter(company_id=company_id)
    
    department_id = request.json.get("department_id")
    if department_id:
        data_query = data_query.filter(
            id__in=User2Department.objects.filter(
                department__id=department_id
            ).values_list("user__id", flat=True)
        )
    
    name = request.json.get("username")
    if name:
        data_query = data_query.filter(
            Q(username__icontains=name)
            | Q(nickname__icontains=name)
            | Q(email__icontains=name)
            | Q(mobile__icontains=name)
        )
    
    data_count = data_query.count()
    data_query = data_query.order_by("-created_at").all()

    data_list = []
    if data_count > 0:
        uids = []
        for u in Paginator(data_query, limit).get_page(page):
            uids.append(u.id)
            data_list.append({
                "id": u.id,
                "username": u.username,
                "nickname": u.nickname,
                "email": u.email,
                "mobile": u.mobile,
                "gender": u.gender,
                "enabled": u.enabled,
                "created_at": datetime.strftime(u.created_at, "%Y-%m-%d %H:%M:%S"),
                "last_login": datetime.strftime(u.last_login, "%Y-%m-%d %H:%M:%S") \
                    if u.last_login else None,
                "company_id": u.company.id if u.company else None,
                "company": {
                    "id": u.company.id,
                    "name": u.company.name
                } if u.company else None,
                "roles": [
                    {
                        "id": r.id,
                        "name": r.name
                    }
                    for r in u.roles.filter(is_delete=False, enabled=True).all()
                ]
            })
        depts = User2Department.objects.filter(
            user__id__in=uids
        ).all()
        u2ds = {}
        for d in depts:
            if d.user.id not in u2ds:
                u2ds[d.user.id] = []
            u2ds[d.user.id].append({
                "id": d.department.id,
                "name": d.department.name,
                "is_admin": d.is_admin
            })
        workteams = User2Workteam.objects.filter(
            user__id__in=uids,
        )
        u2wt = {}
        for wt in workteams:
            if wt.user.id not in u2wt:
                u2wt[wt.user.id] = []
            u2wt[wt.user.id].append({
                "id": wt.workteam.id,
                "name": wt.workteam.name,
                "is_admin": wt.is_admin
            })
        for d in data_list:
            d["departments"] = u2ds.get(d["id"], [])
            d["workteams"] = u2wt.get(d["id"], [])
    else:
        pass
    return AjaxMsg(data={
        "list": data_list,
        "total": data_count,
        "pageNum": page,
        "pageSize": limit
    })

@require_http_methods(['POST'])
@csrf_exempt
def user_add(request):
    default_args = {
        "is_staff": False,
        "is_superuser": False,
        "enabled": True
    }
    if request.json.get("is_staff", False) or request.json.get("is_superuser", False):
        return AjaxMsg(code=400, msg="后台管理账户请联系运维人员从后台admin页添加")
    
    if not request.user.is_superuser and request.user.company is None:
        return AjaxMsg(code=406, msg="当前用户所属公司不明")
    elif not request.user.is_superuser and request.user.company is not None:
        if "company_id" in request.json and \
            request.json["company_id"] != request.user.company.id:
            return AjaxMsg(code=406, msg="只能添加当前用户所属公司的账号")
        default_args["company"] = request.user.company
        try:
            del request.json["company_id"]
        except KeyError:
            pass
    else:
        if request.json.get("company_id"):
            try:
                company = Company.objects.get(id=request.json.get("company_id"))
            except Company.DoesNotExist:
                return AjaxMsg(code=406, msg="公司不存在")
            else:
                default_args["company"] = company
                del request.json["company_id"]
        else:
            default_args["company"] = request.user.company

    # 取出特定参数检查
    pwd = request.json.get("password") or "111111"
    try:
        del request.json["password"]
    except KeyError:
        pass
    # if not re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d]{8,}$', pwd):
    #     return AjaxMsg(code=400, msg="密码至少8位，至少1个大写字母，1个小写字母，1个数字")
    role_ids = request.json.get("roles", [])
    try:
        del request.json["roles"]
    except KeyError:
        pass
    if role_ids:
        roles = Role.objects.filter(
            id__in=role_ids,
            is_delete=False,
            company=default_args.get("company", None)
        ).all()
        if roles.count() != len(role_ids):
            return AjaxMsg(code=406, msg="某些角色不存在或不属于当前公司")
    else:
        roles = []
    depts = request.json.get("departments", [])
    dept_ids = [d.get("id") for d in depts]
    try:
        del request.json["departments"]
    except KeyError:
        pass
    if dept_ids:
        dept_count = Department.objects.filter(
            id__in=dept_ids,
            company=default_args.get("company", None)
        ).count()
        if dept_count != len(dept_ids):
            return AjaxMsg(code=406, msg="某些部门不存在或不属于当前公司")
    workteams = request.json.get("workteams", [])
    workteam_ids = [wt.get("id") for wt in workteams]
    try:
        del request.json["workteams"]
    except KeyError:
        pass
    if workteam_ids:
        workteam_count = Workteam.objects.filter(
            id__in=workteam_ids,
            is_delete=False,
            company=default_args.get("company", None)
        ).count()
        if workteam_count != len(workteam_ids):
            return AjaxMsg(code=406, msg="某些班组不存在或不属于当前公司")
    
    args = default_args | request.json
    # if User.objects.filter(username=args["username"]).exists():
    #     return AjaxMsg(code=400, msg="用户名已存在")
    # if User.objects.filter(mobile=args["mobile"]).exists():
    #     return AjaxMsg(code=400, msg="手机号已存在")

    try:
        # 如果数据本存在，则更新数据
        user = User.objects.get(
            username=args.get("username")
        )
        if not user.is_delete:
            return AjaxMsg(code=406, msg="用户名已存在")
        else:
            user.is_delete = False
            user.company = default_args["company"]
            user.username = request.json.get("username", user.username)
            user.nickname = request.json.get("nickname", user.nickname)
            user.email = request.json.get("email", user.email)
            user.mobile = request.json.get("mobile", user.mobile)
            user.gender = request.json.get("gender", user.gender)
            user.enabled = request.json.get("enabled", user.enabled)
            user.set_password(pwd)
            user.roles.clear()
            user.roles.set(roles)
            user.save()
    except User.DoesNotExist:
        # 创建用户
        user = User.objects.create(**args)
        user.set_password(pwd)
        if roles:
            user.roles.set(roles)
        user.save()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"创建用户失败：{e}")
    # 关联部门和班组
    try:
        for d in depts:
            User2Department.objects.create(
                user=user,
                department_id=d.get("id"),
                is_admin=d.get("is_admin", False)
            )
        for wt in workteams:
            User2Workteam.objects.create(
                user=user,
                workteam_id=wt.get("id"),
                is_admin=wt.get("is_admin", False)
            )
    except Exception as e:
        user.roles.clear()
        user.delete()
        return AjaxMsg(code=500, msg=f"关联部门或班组失败：{e}")
    return AjaxMsg(data={"id":user.id})

@require_http_methods(['POST'])
@csrf_exempt
def user_edit(request):
    if request.json.get("is_staff", False) or request.json.get("is_superuser", False):
        return AjaxMsg(code=400, msg="后台管理账户请联系运维人员从后台admin页添加")
    
    try:
        user = User.objects.get(id=request.json.get("id"))
    except User.DoesNotExist:
        return AjaxMsg(code=400, msg="用户不存在")
    if request.user.is_superuser:
        pass
    elif user.company is None:
        return AjaxMsg(code=406, msg="用户所属公司不明, 请联系运维人员从后台admin页修改")
    elif check_user_is_admin(request.user):
        if user.company != request.user.company and user.company.parent != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司或子公司的数据")
    else:
        if user.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的数据")

    if not request.user.is_superuser:
        if user.company != request.user.company:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的数据")
        if "company_id" in request.json and \
            request.json.get("company_id") != request.user.company.id:
            return AjaxMsg(code=406, msg="只能修改当前用户所属公司的数据")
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
            request.json["company"] = user.company

    # 取出特定参数检查
    pwd = request.json.get("password")
    try:
        del request.json["password"]
    except KeyError:
        pass
    # if not re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d]{8,}$', pwd):
    #     return AjaxMsg(code=400, msg="密码至少8位，至少1个大写字母，1个小写字母，1个数字")
    role_ids = request.json.get("roles", [])
    try:
        del request.json["roles"]
    except KeyError:
        pass
    if role_ids:
        roles = Role.objects.filter(
            id__in=role_ids,
            is_delete=False,
            company=user.company
        ).all()
        if roles.count() != len(role_ids):
            return AjaxMsg(code=406, msg="某些角色不存在或不属于当前公司")
    else:
        roles = []
    depts = request.json.get("departments", [])
    dept_ids = [d.get("id") for d in depts]
    try:
        del request.json["departments"]
    except KeyError:
        pass
    if dept_ids:
        dept_count = Department.objects.filter(
            id__in=dept_ids,
            company=user.company
        ).count()
        if dept_count != len(dept_ids):
            return AjaxMsg(code=406, msg="某些部门不存在或不属于当前公司")
    workteams = request.json.get("workteams", [])
    workteam_ids = [wt.get("id") for wt in workteams]
    try:
        del request.json["workteams"]
    except KeyError:
        pass
    if workteam_ids:
        workteam_count = Workteam.objects.filter(
            id__in=workteam_ids,
            is_delete=False,
            company=user.company
        ).count()
        if workteam_count != len(workteam_ids):
            return AjaxMsg(code=406, msg="某些班组不存在或不属于当前公司")
    
    try:
        with transaction.atomic():
            if request.json.get("username", user.username) != user.username or request.json.get("mobile", user.mobile) != user.mobile:
                try:
                    other_user = User.objects.get(
                        username=request.json.get("username")
                    )
                    if not other_user.is_delete:
                        return AjaxMsg(code=406, msg="用户名已存在")
                    else:
                        other_user.username = f"deleted{other_user.username}"
                        other_user.mobile = f"13000000000"
                        other_user.save()
                except User.DoesNotExist:
                    pass
            user.company = request.json.get("company", user.company)
            user.username = request.json.get("username", user.username)
            user.nickname = request.json.get("nickname", user.nickname)
            user.email = request.json.get("email", user.email)
            user.mobile = request.json.get("mobile", user.mobile)
            user.gender = request.json.get("gender", user.gender)
            user.enabled = request.json.get("enabled", user.enabled)
            if pwd:
                user.set_password(pwd)
            user.roles.clear()
            user.roles.set(roles)
            user.save()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改用户失败：{e}")
    # 关联部门和班组
    try:
        for d in depts:
            User2Department.objects.update_or_create(
                user=user,
                department_id=d.get("id"),
                defaults={"is_admin": d.get("is_admin", False)}
            )
        for wt in workteams:
            User2Workteam.objects.update_or_create(
                user=user,
                workteam_id=wt.get("id"),
                defaults={"is_admin": wt.get("is_admin", False)}
            )
    except Exception as e:
        return AjaxMsg(code=500, msg=f"关联部门或班组失败：{e}")
    return AjaxMsg()

@require_http_methods(['POST'])
@csrf_exempt
def user_delete(request):
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    if request.user.is_superuser:
        users = User.objects.filter(
            id__in=id,
        )
    else:
        users = User.objects.filter(
            id__in=id,
            company=request.user.company
        )
    if users.count() != len(id):
        return AjaxMsg(code=406, msg="某些用户不存在或不属于当前公司")
    
    try:
        for u in users.all():
            u.is_delete = True
            u.roles.clear()
            u.save()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除用户失败：{e}")
    try:
        User2Department.objects.filter(
            user__in=users
        ).delete()
        User2Workteam.objects.filter(
            user__in=users
        ).delete()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"删除部门或班组关联失败：{e}")
    return AjaxMsg()

@require_http_methods(['POST'])
@csrf_exempt
def user_reset_pwd(request):
    """
    重置用户密码
    """
    id = request.json.get("id")
    if id is None:
        return AjaxMsg(code=400, msg="缺少参数id")
    if type(id) != list:
        id = [id]
    if request.user.is_superuser:
        users = User.objects.filter(
            id__in=id,
        )
    elif check_user_is_admin(request.user):
        users = User.objects.filter(
            Q(id__in=id)
            & Q(
                Q(company=request.user.company)
                | Q(company__parent=request.user.company)
            )
        )
    else:
        users = User.objects.filter(
            id__in=id,
            company=request.user.company
        )
    if users.count() != len(id):
        return AjaxMsg(code=406, msg="某些用户不存在或不属于当前公司")
    
    try:
        for u in users.all():
            u.set_password("111111")
            u.save()
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"重置密码失败：{e}")
    
@require_http_methods(['POST'])
@csrf_exempt
def user_edit_self(request):
    """
    修改当前用户信息
    """
    try:
        user = User.objects.get(id=request.user.id)
    except User.DoesNotExist:
        return AjaxMsg(code=400, msg="用户不存在")
    if request.json.get("username") and request.json.get("username") != user.username:
        if User.objects.filter(username=request.json.get("username")).exists():
            return AjaxMsg(code=400, msg="用户名已存在")
    if request.json.get("mobile") and request.json.get("mobile") != user.mobile:
        if User.objects.filter(mobile=request.json.get("mobile")).exists():
            return AjaxMsg(code=400, msg="手机号已存在")
    try:
        user.username = request.json.get("username", user.username)
        user.nickname = request.json.get("nickname", user.nickname)
        user.email = request.json.get("email", user.email)
        user.mobile = request.json.get("mobile", user.mobile)
        user.gender = request.json.get("gender", user.gender)
        if request.json.get("password") is not None:
            user.set_password(request.json.get("password"))
        user.save()
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改用户信息失败：{e}")
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def user_self_info(request):
    """
    获取当前用户信息
    """
    if request.user.is_delete:
        return AjaxMsg(code=406, msg="用户已被注销")
    if not request.user.enabled:
        return AjaxMsg(code=406, msg='用户已被禁用')
    result = {
        'nickname': request.user.nickname,
        'email': request.user.email,
        'mobile': request.user.mobile,
        'gender': request.user.gender,
    }
    return AjaxMsg(data=result)

@require_http_methods(['POST'])
@csrf_exempt
def user_change_pwd(request):
    """
    修改当前用户密码
    """
    username = request.json.get("username", request.user.username)
    try:
        this_user = User.objects.get(username=username)
    except User.DoesNotExist:
        return AjaxMsg(code=400, msg="用户不存在")
    is_admin = check_user_is_admin(request.user)
    if not is_admin and this_user.id != request.user.id:
        return AjaxMsg(code=406, msg="无权限修改其他用户密码")

    if this_user.is_delete:
        return AjaxMsg(code=406, msg="用户已被注销")
    if not this_user.enabled:
        return AjaxMsg(code=406, msg='用户已被禁用')
    old_pwd = request.json.get("old_pwd")
    new_pwd = request.json.get("new_pwd")
    new_pwd2 = request.json.get("new_pwd2")
    if not this_user.check_password(old_pwd):
        return AjaxMsg(code=406, msg="旧密码错误")
    # if not re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d]{8,}$', new_pwd):
    #     return AjaxMsg(code=400, msg="密码至少8位，至少1个大写字母，1个小写字母，1个数字")
    if new_pwd != new_pwd2:
        return AjaxMsg(code=406, msg="两次密码输入不一致")
    try:
        this_user.set_password(new_pwd)
        this_user.save()
        return AjaxMsg()
    except Exception as e:
        return AjaxMsg(code=500, msg=f"修改密码失败：{e}")
    
@require_http_methods(['GET', 'POST'])
@csrf_exempt
def user_selects(request):
    """用户下拉选项框"""

    if request.user.is_anonymous or request.user.company is None:
        return AjaxMsg(data=[])
    
    company_id = request.json.get("company_id") or request.user.company.id
    name = request.json.get("name")
    data_query = User.objects.filter(
        # is_superuser=False,
        # is_staff=False,
        is_delete=False,
        company__id=company_id,
    )
    if name:
        data_query = data_query.filter(
            Q(username__icontains=name) |
            Q(nickname__icontains=name) |
            Q(email__icontains=name) |
            Q(mobile__icontains=name)
        )
    department_id = request.json.get("department_id")
    if department_id:
        data_query = data_query.filter(
            id__in=User2Department.objects.filter(
                department__id=department_id,
            ).values_list("user__id", flat=True)
        )
    workteam_id = request.json.get("workteam_id")
    if workteam_id:
        data_query = data_query.filter(
            id__in=User2Workteam.objects.filter(
                workteam__id=workteam_id,
            ).values_list("user__id", flat=True)
        )
    data_query = data_query.order_by("-created_at").all()
    result_data = [
        {
            "id": data.id,
            "username": data.username,
            "nickname": data.nickname,
            "email": data.email,
            "mobile": data.mobile,
        }
        for data in data_query
    ]
    return AjaxMsg(data=result_data)
