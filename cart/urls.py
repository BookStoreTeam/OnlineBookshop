from django.urls import path
from . import views

app_name = "cart"

urlpatterns = [
    path("add/<int:book_id>/", views.add_to_cart, name="add_to_cart"),
    path("", views.view_cart, name="view_cart"),
    path("remove/<int:item_id>/", views.remove_from_cart, name="remove_from_cart"),
    path("update/<int:item_id>/", views.update_quantity, name="update_quantity"),

    # مسیرهای سفارش
    path("order/create/", views.order_create, name="order_create"),
    path("orders/", views.order_list, name="order_list"),
    path("orders/<int:order_id>/", views.order_detail, name="order_detail"),
    path("orders/<int:order_id>/invoice/", views.order_invoice, name="order_invoice"),
    path("orders/track/<str:tracking_code>/", views.order_tracking, name="order_tracking"),

    # مسیر پرداخت آزمایشی
    path(
        "payment/<int:order_id>/",
        views.mock_payment,
        name="mock_payment"
    ),
    path(
        "payment/<int:order_id>/result/",
        views.payment_result,
        name="payment_result"
    ),
]