from django import forms
from django.contrib.admin.widgets import FilteredSelectMultiple
from .models import Role, Menu, Permission


class CustomRoleForm(forms.ModelForm):
    class Meta:
        model = Role
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super(CustomRoleForm, self).__init__(*args, **kwargs)
        self.fields['menus'].widget = FilteredSelectMultiple(
            verbose_name='菜单',
            is_stacked=False
        )
        self.fields["menus"].required = False
        self.fields['menus'].queryset = Menu.objects.order_by("-created_at").all()
        self.fields['permissions'].widget = FilteredSelectMultiple(
            verbose_name='权限',
            is_stacked=False
        )
        self.fields['permissions'].queryset = Permission.objects.all()
        self.fields["permissions"].required = False


class CustomMenuForm(forms.ModelForm):
    class Meta:
        model = Menu
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super(CustomMenuForm, self).__init__(*args, **kwargs)
        self.fields['parent'].queryset = Menu.objects.order_by("-created_at").all()