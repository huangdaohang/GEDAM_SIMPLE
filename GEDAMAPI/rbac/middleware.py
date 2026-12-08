import re
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings
from myutils.response import AjaxMsg


class CustomCheckPermissionMiddleware(MiddlewareMixin):
    """
    自定义权限检查中间件
    """

    def process_request(self, request):
        this_user = request.user
        path = request.path
        if any((re.match(pattern, path)) for pattern in settings.JWT_WHITELISTED_PATHS):
            return
        if any((re.match(pattern, path)) for pattern in settings.RBAC_WHITELISTED_PATHS):
            return
        if this_user.has_perm(url=path):
            return
        else:
            return AjaxMsg(code=403, msg='无权限访问')
        