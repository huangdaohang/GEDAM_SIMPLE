from django.urls import path
from .views import *

urlpatterns = [
    # 登录登出
    path("login", login_view),
    path("logout", logout_view),

    # token刷新 验证
    path("token/refresh", RefreshTokenView.as_view()),
    path("token/verify", VertifyTokenView.as_view()),

    # 用户管理
    path("user/list", user_list),
    path("user/add", user_add),
    path("user/edit", user_edit),
    path("user/delete", user_delete),
    path("user/reset_pwd", user_reset_pwd),
    path("user/edit_self", user_edit_self),
    path("user/self_info", user_self_info),
    path("user/change_pwd", user_change_pwd),
    path("user/selects", user_selects),
]