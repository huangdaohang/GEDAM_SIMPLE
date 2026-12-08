"""
URL configuration for GEDAMAPI project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    # 各应用 API 路由（前缀与 settings 中的 JWT/RBAC 白名单保持一致）
    path("api/auth/", include("customAuth.urls")),
    path("api/rbac/", include("rbac.urls")),
    path("api/organization/", include("organization.urls")),
    path("api/baseinfo/", include("baseinfo.urls")),
    path("api/assetManage/", include("assetManage.urls")),
    path("api/machineManage/", include("machineManage.urls")),
    path("api/maintenance/", include("maintenance.urls")),
]
