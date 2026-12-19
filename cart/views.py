from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.views.decorators.http import require_POST

from dashboard.models import Book
from .models import Cart, CartItem, Order, OrderItem


def _is_staff_user(user):
    return bool(user.is_staff or user.is_superuser)


@login_required
def add_to_cart(request, book_id):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    if request.method == "POST":
        book = get_object_or_404(Book, id=book_id)

        cart, created = Cart.objects.get_or_create(user=request.user)

        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            book=book,
            defaults={"quantity": 1}
        )

        if not created:
            cart_item.quantity += 1
            cart_item.save()

        messages.success(request, "کتاب به سبد خرید اضافه شد.")
        return redirect("cart:view_cart")

    return redirect("dashboard:book_sample")


@login_required
def view_cart(request):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    cart, created = Cart.objects.get_or_create(user=request.user)
    items = cart.items.select_related("book").all()

    total = sum(item.book.price * item.quantity for item in items)

    return render(request, "cart/cart_detail.html", {
        "cart": cart,
        "items": items,
        "total": total,
    })


@login_required
@require_POST
def remove_from_cart(request, item_id):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    cart = get_object_or_404(Cart, user=request.user)
    item = get_object_or_404(CartItem, id=item_id, cart=cart)
    item.delete()

    messages.success(request, "کتاب از سبد خرید حذف شد.")
    return redirect("cart:view_cart")


@login_required
@require_POST
def update_quantity(request, item_id):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    cart = get_object_or_404(Cart, user=request.user)
    item = get_object_or_404(CartItem, id=item_id, cart=cart)

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        item.delete()
        messages.success(request, "کتاب از سبد خرید حذف شد.")
    elif quantity > item.book.stock:
        messages.error(request, "تعداد درخواستی بیشتر از موجودی انبار است.")
    else:
        item.quantity = quantity
        item.save()
        messages.success(request, "تعداد کتاب به‌روزرسانی شد.")

    return redirect("cart:view_cart")


# ==========================================
# PB13, PB14, PB15: ثبت سفارش، محاسبه مبلغ کل، کاهش موجودی
# ==========================================

@login_required
@require_POST
def order_create(request):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    cart, created = Cart.objects.get_or_create(user=request.user)
    items = list(cart.items.select_related("book").all())

    if not items:
        messages.error(request, "سبد خرید شما خالی است.")
        return redirect("cart:view_cart")

    # PB14: محاسبه مبلغ کل
    total_amount = sum(item.book.price * item.quantity for item in items)

    # بررسی موجودی قبل از ثبت
    for item in items:
        if item.quantity > item.book.stock:
            messages.error(
                request,
                f"موجودی کتاب «{item.book.title}» کافی نیست. "
                f"(موجودی: {item.book.stock})"
            )
            return redirect("cart:view_cart")

    # PB13 + PB15 با تراکنش اتمیک
    with transaction.atomic():
        order = Order.objects.create(
            user=request.user,
            total_amount=total_amount,
            status="pending"
        )

        for item in items:
            OrderItem.objects.create(
                order=order,
                book=item.book,
                book_title=item.book.title,
                unit_price=item.book.price,
                quantity=item.quantity,
                line_total=item.book.price * item.quantity
            )

            # PB15: کاهش موجودی کتاب
            item.book.stock -= item.quantity
            item.book.save(update_fields=["stock"])

        # خالی کردن سبد خرید بعد از ثبت
        cart.items.all().delete()

    messages.success(
        request,
        f"سفارش شماره {order.id} با موفقیت ثبت شد. "
        f"مبلغ کل: {total_amount} تومان"
    )
    return redirect("cart:order_detail", order_id=order.id)


@login_required
def order_detail(request, order_id):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        pk=order_id,
        user=request.user
    )
    return render(request, "cart/order_detail.html", {"order": order})


@login_required
def order_list(request):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    orders = Order.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "cart/order_list.html", {"orders": orders})
