from django.urls import path
from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.dashboard_home, name="dashboard_home"),
    path("users/", views.user_list, name="users"),
    path(
        "users/<int:user_id>/change-status/",
        views.change_user_status,
        name="change_user_status",
    ),
    path("book-sample/", views.book_sample, name="book_sample"),
    path("book-sample/<int:book_id>/", views.book_detail, name="book_detail"),
    path("book-sample/<int:book_id>/buy/", views.buy_book, name="buy_book"),
    path("register/", views.register_preview, name="register_preview"),
]
