import json
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, login, logout
from customAuth.jwt_utils import JWTManager
from django.views.decorators.http import require_http_methods
from myutils.response import AjaxMsg

# from rest_framework.authtoken.models import Token
@require_http_methods(["POST"])
@csrf_exempt
def login_view(request):
    try:
        request_data = json.loads(request.body)
    except Exception as e:
        return AjaxMsg(code=400, msg=f"请求参数格式错误：{e}")
    username = request_data.get('username')
    password = request_data.get('password')
    user = authenticate(username=username, password=password)
    if user is not None:
        if user.is_delete:
            return AjaxMsg(code=406, msg="用户已被注销")
        if not user.enabled:
            return AjaxMsg(code=406, msg='用户已被禁用')
        login(request, user)
        result_data = {
            'id': user.id,
            'username': user.username,
            'nickname': user.nickname,
            'email': user.email,
            'mobile': user.mobile,
            'gender': user.gender,
            'company': {
                'id': user.company.id,
                'name': user.company.name,
            } if user.company else {},
            "isSuperuser": user.is_superuser,
            # "roles": [
            #     {
            #         "id": r.id,
            #         "name": r.name
            #     }
            #     for r in user.roles.filter(is_delete=False, enabled=True).all()
            # ]
            "roles": ",".join(list(user.roles.filter(is_delete=False, enabled=True).values_list('name', flat=True)))
        }

        token = JWTManager.create_tokens(user)
        result_data |= token
        return AjaxMsg(data=result_data)
    else:
        return AjaxMsg(code=406, msg='用户名或密码错误')
 
@require_http_methods(["POST"])
@csrf_exempt
def logout_view(request):
    logout(request)
    request.session.clear()
    return AjaxMsg()