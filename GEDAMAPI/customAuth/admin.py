from django.contrib import admin
from django.urls import path, reverse
from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.forms import AdminPasswordChangeForm
from django.contrib import messages
from django.template.response import TemplateResponse
from .models import User
from .forms import *


# Register your models here.
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = [
        "username", "nickname", "company", "email", "mobile", "gender", "enabled",
        "is_staff", "is_superuser", "created_at", "last_login",
    ]
    search_fields = ["username", "nickname", "email", "mobile"]
    list_filter = ["gender", "enabled", "is_staff", "is_superuser"]
    add_form = CustomUserCreateFrom
    form = CustomUserChangeForm

    def get_form(self, request, obj=None, **kwargs):
        defaults = {}
        if obj is None:
            defaults.update({
                'form': self.add_form,
            })
        else:
            defaults.update({
                'form': self.form,
            })
        defaults.update(kwargs)
        return super().get_form(request, obj, **defaults)
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("<id>/password/", self.admin_site.admin_view(self.user_change_password), name="customauth_user_change")
        ]
        return custom_urls + urls
    
    def user_change_password(self, request, id, form_url=""):
        user = get_object_or_404(User, id=id)
        if request.method == "POST":
            form = AdminPasswordChangeForm(user, request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "密码修改成功")
                return redirect(reverse("admin:customauth_user_change", args=(user.pk,)))
        else:
            form = AdminPasswordChangeForm(user)
            opts = self.model._meta
            app_label = opts.app_label
            
            context = {
                **self.admin_site.each_context(request),
                "opts": opts,
                "app_label": app_label,
                "title": "修改密码",
                "form": form,
                "user": user,
                "form_url": form_url,
                "original": user
            }
            return TemplateResponse(request, "admin/auth/user/change_password.html", context)