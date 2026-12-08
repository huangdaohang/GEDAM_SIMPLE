import jwt
from datetime import datetime, timedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken
from rest_framework_simplejwt.exceptions import TokenError
import logging

logger = logging.getLogger(__name__)


class CustomAccessToken(AccessToken):
    """
    自定义AccessToken，添加过期时间
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if "exp" not in self.payload:
            self.set_exp(
                from_time=datetime.now(),
                lifetime=settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"]
            )

        exp = datetime.fromtimestamp(self.payload["exp"])
        self.payload["expires"] = datetime.strftime(exp, "%Y/%m/%d %H:%M:%S")
        self.payload["token_type"] = "access"


class CustomRefreshToken(RefreshToken):
    """
    自定义RefreshToken，添加过期时间
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if "exp" not in self.payload:
            self.set_exp(
                from_time=datetime.now(),
                lifetime=settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"]
            )
        exp = datetime.fromtimestamp(self.payload["exp"])
        self.payload["refresh_expires"] = datetime.strftime(exp, "%Y/%m/%d %H:%M:%S")
        self.payload["token_type"] = "refresh"

    @property
    def access_token(self):
        """
        重写access_token属性，返回自定义的AccessToken
        """
        access = CustomAccessToken()
        for claim in ["user_id", "username", "mobile"]:
            if claim in self.payload:
                access[claim] = self.payload[claim]
        return access


class JWTManager:
    """JWT Token管理器"""
    @staticmethod
    def create_tokens(user):
        """
        为用户创建JWT Token
        返回access_token和refresh_token
        """
        refresh = CustomRefreshToken.for_user(user)

        # 添加自定义声明
        refresh["user_id"] = user.id
        refresh["username"] = user.username
        refresh["mobile"] = user.mobile 

        access = refresh.access_token
        return {
            "accessToken": str(refresh.access_token),
            "refreshToken": str(refresh),
            "expires": access.payload["expires"],
            "refresh_expires": refresh.payload["refresh_expires"],
        }
    
    @staticmethod
    def verify_token(token, token_type='access'):
        """
        验证Token
        token_type: access or refresh
        """
        try:
            if token_type == 'access':
                token_obj = CustomAccessToken(token)
            else:
                token_obj = CustomRefreshToken(token)
            
            payload = token_obj.payload

            from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
            if BlacklistedToken.objects.filter(token__jti=payload['jti']).exists():
                return {}
            
            now = datetime.now()
            if token_type == 'access':
                expire_time = datetime.strptime(payload["expires"], "%Y/%m/%d %H:%M:%S")
            else:
                expire_time = datetime.strptime(payload["refresh_expires"], "%Y/%m/%d %H:%M:%S")
            payload["is_valid"] = expire_time > now

            return payload
        except TokenError as e:
            logger.error(f"Token验证失败：{e}")
            return {}
        except Exception as e:
            logger.error(f"Token验证异常：{e}")
            return {}
        
    @staticmethod
    def refresh_token(refresh_token):
        """
        使用 refresh token 获取新的 access token
        """
        try:
            refresh = CustomRefreshToken(refresh_token)
            payload = JWTManager.verify_token(refresh_token, token_type='refresh')
            if not payload or not payload.get("is_valid"):
                return None

            user_id = refresh["user_id"]
            User = get_user_model()

            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return None
            
            new_refresh = CustomRefreshToken.for_user(user)
            new_refresh["user_id"] = user.id
            new_refresh["username"] = user.username
            new_refresh["mobile"] = user.mobile

            new_access = new_refresh.access_token
            try:
                refresh.blacklist()
            except:
                pass
            
            return {
                "accessToken": str(new_refresh.access_token),
                "refresh": str(new_refresh),
                "expires": new_access.payload["expires"],
                "refreshToken": new_refresh.payload["refresh_expires"],
            }
        except TokenError as e:
            logger.error(f"Token刷新失败：{e}")
            return None
        
    @staticmethod
    def get_token_expiry(token, token_type='access'):
        """
        获取Token过期时间
        """
        payload = JWTManager.verify_token(token, token_type=token_type)
        if payload:
            if token_type == 'access':
                return payload.get("expires", payload.get("exp"))
            else:
                return payload.get("refresh_expires", payload.get("exp"))
        return None
        
    @staticmethod
    def get_user_from_token(token):
        """
        从Token中获取用户信息
        """
        try:
            payload = JWTManager.verify_token(token, token_type="access")

            user_id = payload.get("user_id")
            if not user_id:
                return None
            
            User = get_user_model()
            try:
                return User.objects.get(id=user_id)
            except User.DoesNotExist:
                return None
        except jwt.ExpiredSignatureError:
            logger.error("Token已过期")
            return None
        except jwt.InvalidTokenError:
            logger.error("无效的Token")
            return None
        
    @staticmethod
    def blacklist_token(token):
        """
        加入黑名单
        """
        try:
            refresh = CustomRefreshToken(token)
            refresh.blacklist()
            return True
        except TokenError as e:
            logger.error(f"Token加入黑名单失败：{e}")
            return False

    @staticmethod
    def decode_token_without_verify(token):
        """
        解码Token，不验证签名
        """
        try:
            access = CustomAccessToken(token, verify=False)
            payload = access.payload

            if "token_type" not in payload:
                payload["token_type"] = "access"
            return payload
        except:
            try:
                refresh = CustomRefreshToken(token, verify=False)
                payload = refresh.payload

                if "token_type" not in payload:
                    payload["token_type"] = "refresh"
                return payload
            except Exception as e:
                logger.error(f"Token解码失败：{e}")
                return None
    