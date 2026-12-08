from django.db import models
from myutils.tool import generate_id


class BaseModel(models.Model):
    class Meta:
        abstract = True

    id = models.CharField("ID", max_length=32, primary_key=True, default=generate_id)


class BaseColumnsModel(BaseModel):
    class Meta:
        abstract = True

    is_delete = models.BooleanField("是否删除", default=False)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    created_by = models.CharField("创建人", max_length=32, null=True, blank=True)
    updated_at = models.DateTimeField("修改时间", auto_now=True)
    updated_by = models.CharField("修改人", max_length=32, null=True, blank=True)

    def delete(self, using=None, keep_parents=False):
        self.is_delete = True
        self.save()

    def get_queryset(self, *args, **kwargs):
        return super().get_queryset(*args, **kwargs).filter(is_delete=False)