from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core import exceptions as djnago_exceptions
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    """
    用户序列化器
    """
    class Meta:
        model = User
        fields = [
            "id", "username", "name", "mobile", "gender",
            "enabled", "status", "last_login"
        ]
        read_only_fields = [
            "id", "last_login", "is_superuser", "is_staff"
        ]


class UserCreateSerializer(serializers.ModelSerializer):
    """
    用户创建序列化器
    """
    class Meta:
        model = User
        fields = [
            "username", "name", "mobile", "gender",
            "password", "enabled", "status"
        ]

    def validate(self, attrs):
        # 验证密码强度
        password = attrs.get("password")
        try:
            validate_password(password)
        except djnago_exceptions.ValidationError as e:
            raise serializers.ValidationError({"password": list(e.messages)})
        
        if User.objects.filter(username=attrs.get("username")).exists():
            raise serializers.ValidationError({"username": "用户名已存在"})
        if User.objects.filter(mobile=attrs.get("mobile")).exists():
            raise serializers.ValidationError({"mobile": "手机号码已存在"})

        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user
    

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    自定义token获取序列化器
    添加额外的用户信息到响应中
    """
    def validate(self, attrs):
        data = super().validate(attrs)

        user = self.user
        user.save()
        
        data["user"] = {
            "id": user.id,
            "username": user.username,
            "name": user.name,
            "mobile": user.mobile,
            "is_superuser": user.is_superuser,
            "is_staff": user.is_staff
        }
        return data


class TokenRefreshResponseSerializer(serializers.Serializer):
    """
    Token 刷新响应序列化器
    """
    access = serializers.CharField()
    refresh = serializers.CharField()
    acess_expires = serializers.DateTimeField()
    refresh_expires = serializers.DateTimeField()
    user = serializers.DictField()