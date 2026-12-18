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
    path("categories/", views.category_manage, name="categories"),
    path("books/", views.book_manage, name="books"),
    path("books/add/", views.book_add, name="book_add"),
    path("books/<int:book_id>/edit/", views.book_edit, name="book_edit"),
    path("books/<int:book_id>/delete/", views.book_delete, name="book_delete"),
    path("stock/", views.stock_manage, name="stock"),
    path("stock/<int:book_id>/update/", views.stock_update, name="stock_update"),
    path("book-sample/", views.book_sample, name="book_sample"),
    path("book-sample/<int:book_id>/", views.book_detail, name="book_detail"),
    path("book-sample/<int:book_id>/buy/", views.buy_book, name="buy_book"),
    path("register/", views.register_preview, name="register_preview"),
    path("orders/", views.order_list, name="order_list"),
    path("orders/<int:order_id>/", views.order_detail, name="order_detail"),
    path("book-sample/<int:book_id>/order/", views.create_order, name="create_order"),


]
