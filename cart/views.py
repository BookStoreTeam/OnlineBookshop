from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST

from dashboard.models import Book
from .models import Cart, CartItem


@login_required
def add_to_cart(request, book_id):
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

    return redirect("dashboard:book_list")


@login_required
def view_cart(request):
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
    cart = get_object_or_404(Cart, user=request.user)
    item = get_object_or_404(CartItem, id=item_id, cart=cart)
    item.delete()

    messages.success(request, "کتاب از سبد خرید حذف شد.")
    return redirect("cart:view_cart")


@login_required
@require_POST
def update_quantity(request, item_id):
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
