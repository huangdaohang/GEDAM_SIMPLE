import re
import json
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth import get_user_model
from django.conf import settings
from myutils.response import AjaxMsg
from customAuth.jwt_utils import JWTManager


class CustomAuthMiddleware(MiddlewareMixin):
    """
    JWT 认证中间件
    自动为每个认证请求验证 JWT token，并设置用户对象到 request.user 中
    """

    def process_request(self, request):
        """
        处理请求，验证 JWT token
        """
        path = request.path
        if any((re.match(pattern, path)) for pattern in settings.JWT_WHITELISTED_PATHS):
            # request.user = AnonymousUser()
            return
        
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return AjaxMsg(code=401, msg="用户未登录")
        
        token = auth_header.split(' ')[1]
        payload = JWTManager.verify_token(token)
        if not payload or not payload.get("is_valid"):
            return AjaxMsg(code=401, msg="用户登录已过期，请重新登录")
        request.token = token

        user_id = payload.get('user_id')
        if not user_id:
            return AjaxMsg(code=406, msg="用户未登录")

        User = get_user_model()
        try:
            this_user = User.objects.get(id=user_id)
            if not this_user.enabled:
                return AjaxMsg(code=401, msg="用户已被禁用，请联系管理员")
            request.user = this_user
            request.token_payload = payload
        except User.DoesNotExist:
            return AjaxMsg(code=401, msg="用户不存在，请先联系管理员创建账号")
        

class GetJsonDataMiddleware(MiddlewareMixin):
    """
    获取 JSON 数据中间件
    自动将请求体中的 JSON 数据解析为字典，并设置到 request.json_data 中
    """

    def process_request(self, request):
        heards = request.META
        if heards.get('CONTENT_TYPE') == 'application/json':
            try:
                json_data = json.loads(request.body)
            except json.JSONDecodeError:
                return AjaxMsg(code=400, msg="请求数据格式错误")
            request.json = json_data
        else:
            request.json = {}
        return