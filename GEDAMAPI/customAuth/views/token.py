from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView
from customAuth.models import User
from customAuth.jwt_utils import JWTManager
from myutils.response import AjaxMsg


class RefreshTokenView(TokenRefreshView):
    """
    Token 刷新视图
    支持刷新 token 并返回新的token
    """
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.json)
        try:
            serializer.is_valid(raise_exception=True)
        except Exception as e:
            return AjaxMsg(code=400, msg=f"token刷新失败: {e}")
        
        data = serializer.validated_data
        refresh_token = request.json.get('refresh')
        payload = JWTManager.decode_token_without_verify(refresh_token)

        if payload and 'user_id' in payload:
            try:
                user = User.objects.get(id=payload['user_id'])
                user_data = {
                    "id": user.id,
                    "username": user.username,
                    "nickname": user.nickname,
                    "mobile": user.mobile,
                    "is_superuser": user.is_superuser,
                    "is_staff": user.is_staff
                }
            except User.DoesNotExist:
                user_data = {}
        else:
            user_data = {}

        # 计算过期时间
        from datetime import datetime
        from django.conf import settings

        now = datetime.now()
        access_expires = now + settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"]
        refresh_expires = now + settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"]
        response_data = {
            "accessToken": data["access"],
            "refreshToken": data.get("refresh", ""),
            "expires": datetime.strftime(access_expires, "%Y-%m-%d %H:%M:%S"),
            "refresh_expires": datetime.strftime(refresh_expires, "%Y-%m-%d %H:%M:%S"),
            "user": user_data
        }
        return AjaxMsg(data=response_data)
    

class VertifyTokenView(APIView):
    """
    验证 token 视图
    """

    def post(self, request):
        payload = JWTManager.decode_token_without_verify(request.token)
        if payload:
            user_id = payload.get('user_id')
            try:
                user = User.objects.get(id=user_id)
                user_data = {
                    "id": user.id,
                    "username": user.username,
                    "nickname": user.nickname,
                    "mobile": user.mobile,
                }
            except User.DoesNotExist:
                user_data = {}

            return AjaxMsg(data={
                "vaild": True,
                "payload": payload,
                "user": user_data
            })
        else:
            return AjaxMsg(data={
                "vaild": False,
                "detail": "token无效或已过期"
            })
        
    