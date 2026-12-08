from django import forms
from django.contrib.admin.widgets import FilteredSelectMultiple
from .models import InspectionItem, InspectionPoint, InspectionRoute


class CustomInspectionPointForm(forms.ModelForm):
    class Meta:
        model = InspectionPoint
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["items"].widget = FilteredSelectMultiple(
            verbose_name="巡检项目", 
            is_stacked=False
        )
        self.fields["items"].required = False
        self.fields['items'].queryset = InspectionItem.objects.order_by("-created_at").all()


class CustomInspectionRouteForm(forms.ModelForm):
    class Meta:
        model = InspectionRoute
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["points"].widget = FilteredSelectMultiple(
            verbose_name="巡检点", 
            is_stacked=False
        )
        self.fields["points"].required = False
        self.fields['points'].queryset = InspectionPoint.objects.order_by("-created_at").all()