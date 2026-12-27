from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import PostForm, RegisterForm
from .models import BlogPost


def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    if not settings.FLOW_ALLOW_REGISTRATION:
        return render(request, "blogs/register.html", {"registration_closed": True}, status=403)
    form = RegisterForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()  # UserCreationForm calls set_password(); no plaintext is saved.
        except IntegrityError:
            # A concurrent request may have registered this username since validation.
            form.add_error("username", "这个用户名已被使用，请换一个。")
        else:
            messages.success(request, "注册成功，请使用你的用户名和密码登录。")
            return redirect("login")
    return render(request, "blogs/register.html", {"form": form})


def home(request):
    posts = BlogPost.objects.select_related("owner").all()
    return render(request, "blogs/home.html", {"posts": posts, "featured": list(posts)[:6], "categories": BlogPost.Category.choices})


def detail(request, pk):
    post = get_object_or_404(BlogPost, pk=pk)
    older = BlogPost.objects.filter(date_added__lt=post.date_added).first()
    newer = BlogPost.objects.filter(date_added__gt=post.date_added).last()
    return render(request, "blogs/detail.html", {"post": post, "older": older, "newer": newer})


def random_post(request):
    pool = BlogPost.objects.all()
    current = request.GET.get("skip", "")
    if current.isascii() and current.isdigit() and len(current) < 19 and pool.count() > 1:
        pool = pool.exclude(pk=int(current))
    post = pool.order_by("?").first()
    return redirect("detail", pk=post.pk) if post else redirect("home")



@login_required
def new_post(request):
    form = PostForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)  # 先得到文章对象，填好作者再写入数据库
        post.owner = request.user
        post.save()
        return redirect("detail", pk=post.pk)

    return render(request, "blogs/form.html", {"form": form})


@login_required
def edit_post(request, pk):
    post = get_object_or_404(BlogPost, pk=pk)

    # 打开编辑页和提交修改都必须先验证作者。
    if post.owner_id != request.user.id:
        return render(request, "blogs/forbidden.html", {"post": post}, status=403)

    # instance 指定要更新的原记录，不会新增一篇文章。
    form = PostForm(request.POST if request.method == "POST" else None, instance=post)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("detail", pk=post.pk)

    return render(request, "blogs/form.html", {"form": form, "post": post})
