from django.conf import settings
from django.db import models


class BlogPost(models.Model):
    class Category(models.TextChoices):
        LEARNING = "learning", "学习"
        TRAVEL = "travel", "旅行"
        NOTE = "note", "随记"

    title = models.CharField("标题", max_length=200)
    text = models.TextField("正文")
    category = models.CharField("分类", max_length=12, choices=Category.choices, default=Category.LEARNING)
    date_added = models.DateTimeField("发布时间", auto_now_add=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="作者")

    class Meta:
        ordering = ["-date_added", "-id"]  # 最新的文章排在前面
        verbose_name = verbose_name_plural = "文章"

    def __str__(self):
        return self.title
