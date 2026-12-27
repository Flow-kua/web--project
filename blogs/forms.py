from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import BlogPost


class PostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        fields = ["title", "category", "text"]  # 作者和时间由服务器填写


class RegisterForm(UserCreationForm):
    """Django validates the username/password and stores a password hash on save."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "用户名"
        self.fields["username"].help_text = "登录时使用，也会作为你的公开作者名。"
        self.fields["password1"].label = "密码"
        self.fields["password1"].help_text = "至少 8 个字符，避免常见密码、纯数字或与用户名过于相似。"
        self.fields["password2"].label = "确认密码"
        self.fields["password2"].help_text = ""
