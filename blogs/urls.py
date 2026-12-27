from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("posts/<int:pk>/", views.detail, name="detail"),
    path("random/", views.random_post, name="random"),
    path("posts/new/", views.new_post, name="new_post"),
    path("posts/<int:pk>/edit/", views.edit_post, name="edit_post"),
]
