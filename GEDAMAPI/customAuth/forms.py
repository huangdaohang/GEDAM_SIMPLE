from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.contrib.admin.widgets import FilteredSelectMultiple
from customAuth.models import User
from rbac.models import Role


class CustomUserCreateFrom(UserCreationForm):
    class Meta:
        model = User
        fields = (
            "username", "nickname", "company", "email", "mobile", 
            "gender","enabled", "is_staff", "is_superuser",
            "roles"
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["roles"].widget = FilteredSelectMultiple("角色", is_stacked=False)
        self.fields["roles"].queryset = Role.objects.filter(
            is_delete=False,
            # company=self.initial.get("company"),
            enabled=True
        ).all()


class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = (
            "username", "nickname", "company", "email", "mobile", 
            "gender", "enabled", "is_staff", "is_superuser",
            "roles"
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["roles"].widget = FilteredSelectMultiple("角色", is_stacked=False)
        self.fields["roles"].queryset = Role.objects.filter(
            is_delete=False,
            # company=self.initial.get("company"),
            enabled=True
        ).all()