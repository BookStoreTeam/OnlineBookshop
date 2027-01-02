import io
import os

from arabic_reshaper import reshape
from bidi.algorithm import get_display
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from dashboard.models import Book
from .models import Cart, CartItem, Order, OrderItem

FINAL_ORDER_STATUSES = ("confirmed", "canceled")


def _is_staff_user(user):
    return bool(user and (user.is_staff or user.is_superuser))


def _fa(text):
    if text is None:
        return ""
    return get_display(reshape(str(text)))


def _gregorian_to_jalali(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    if gy > 1600:
        jy = 979
        gy -= 1600
    else:
        jy = 0
        gy -= 621
    gy2 = gy + 1 if gm > 2 else gy
    days = (
        (365 * gy)
        + ((gy2 + 3) // 4)
        - ((gy2 + 99) // 100)
        + ((gy2 + 399) // 400)
        - 80
        + gd
        + g_d_m[gm - 1]
    )
    jy += 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + (days // 31)
        jd = 1 + (days % 31)
    else:
        jm = 7 + ((days - 186) // 30)
        jd = 1 + ((days - 186) % 30)
    return jy, jm, jd


def _format_jalali_datetime(dt):
    local_dt = timezone.localtime(dt)
    jy, jm, jd = _gregorian_to_jalali(local_dt.year, local_dt.month, local_dt.day)
    return f"{jy:04d}/{jm:02d}/{jd:02d} - {local_dt:%H:%M}"


def _fmt_money(amount):
    try:
        return f"{int(amount):,}"
    except (TypeError, ValueError):
        return str(amount)


def _draw_fa_line(pdf, text, x, y, font_name="Vazirmatn", size=11, align="right"):
    pdf.setFont(font_name, size)
    rendered = _fa(text)
    if align == "center":
        pdf.drawCentredString(x, y, rendered)
    elif align == "left":
        pdf.drawString(x, y, rendered)
    else:
        pdf.drawRightString(x, y, rendered)


@login_required
def view_cart(request):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    cart, _ = Cart.objects.get_or_create(user=request.user)
    items = list(cart.items.select_related("book"))
    total_amount = sum(item.book.price * item.quantity for item in items)

    return render(
        request,
        "cart/cart_detail.html",
        {
            "cart": cart,
            "items": items,
            "total_amount": total_amount,
            "total_price": total_amount,
            "total": total_amount,
            "cart_total": total_amount,
        },
    )


@login_required
def add_to_cart(request, book_id):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    book = get_object_or_404(Book, pk=book_id)
    cart, _ = Cart.objects.get_or_create(user=request.user)

    item, created = CartItem.objects.get_or_create(
        cart=cart,
        book=book,
        defaults={"quantity": 1},
    )
    if not created:
        item.quantity += 1
        item.save(update_fields=["quantity"])

    messages.success(request, f"«{book.title}» به سبد خرید اضافه شد.")
    return redirect("cart:view_cart")


@login_required
def remove_from_cart(request, item_id):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    cart, _ = Cart.objects.get_or_create(user=request.user)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    item.delete()
    messages.info(request, "آیتم از سبد خرید حذف شد.")
    return redirect("cart:view_cart")


@login_required
def update_quantity(request, item_id):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    cart, _ = Cart.objects.get_or_create(user=request.user)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)

    try:
        qty = int(request.POST.get("quantity", item.quantity))
    except (TypeError, ValueError):
        qty = item.quantity

    if qty <= 0:
        item.delete()
        messages.info(request, "آیتم از سبد خرید حذف شد.")
    else:
        item.quantity = qty
        item.save(update_fields=["quantity"])
        messages.success(request, "تعداد به‌روزرسانی شد.")

    return redirect("cart:view_cart")


@login_required
def order_create(request):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    cart, _ = Cart.objects.get_or_create(user=request.user)
    items = list(cart.items.select_related("book"))
    if not items:
        messages.warning(request, "سبد خرید شما خالی است.")
        return redirect("cart:view_cart")

    total_amount = sum(item.book.price * item.quantity for item in items)
    order = Order.objects.create(
        user=request.user,
        status="pending",
        total_amount=total_amount,
    )

    for item in items:
        OrderItem.objects.create(
            order=order,
            book=item.book,
            book_title=item.book.title,
            unit_price=item.book.price,
            quantity=item.quantity,
            line_total=item.book.price * item.quantity,
        )

    cart.items.all().delete()
    messages.success(request, f"سفارش #{order.id} ثبت شد.")
    return redirect("cart:mock_payment", order_id=order.id)


@login_required
def mock_payment(request, order_id):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    order = get_object_or_404(Order, pk=order_id, user=request.user)

    if order.status in FINAL_ORDER_STATUSES:
        messages.info(request, "وضعیت این سفارش قبلاً نهایی شده و قابل تغییر نیست.")
        return redirect("cart:order_detail", order_id=order.id)

    if request.method == "POST":
        gateway = request.POST.get("payment_gateway") or order.payment_gateway or "mellat"
        order.payment_gateway = gateway
        order.save(update_fields=["payment_gateway"])
        return redirect(f"{reverse('cart:mock_payment', args=[order.id])}?confirm=1")

    step = "confirm" if request.GET.get("confirm") == "1" else "select"
    return render(request, "cart/mock_payment.html", {"order": order, "step": step})


# --- PB19: تأیید یا لغو سفارش بر اساس نتیجه پرداخت ---
@login_required
def payment_result(request, order_id):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    order = get_object_or_404(Order, pk=order_id, user=request.user)

    if order.status in FINAL_ORDER_STATUSES:
        messages.info(request, "وضعیت این سفارش قبلاً نهایی شده و قابل تغییر نیست.")
        return redirect("cart:order_detail", order_id=order.id)

    if request.method == "POST":
        result = request.POST.get("result") or request.POST.get("action")
        if result == "success":
            order.status = "confirmed"
            order.save(update_fields=["status"])
            messages.success(
                request,
                f"پرداخت با موفقیت انجام شد. کد پیگیری: {order.tracking_code}"
            )
        elif result in ("cancel", "canceled", "failed"):
            order.status = "canceled"
            order.save(update_fields=["status"])
            messages.warning(request, "پرداخت لغو شد و سفارش لغو گردید.")
        else:
            messages.error(request, "نتیجه پرداخت نامعتبر است.")
        return redirect("cart:order_detail", order_id=order.id)

    return render(request, "cart/payment_gateway.html", {"order": order})


# --- PB20: تاریخچه و پیگیری سفارش ---
@login_required
def order_list(request):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    orders = Order.objects.filter(user=request.user).order_by("-created_at")
    query = request.GET.get("q", "").strip()
    if query:
        orders = orders.filter(tracking_code__icontains=query) | orders.filter(id__icontains=query)

    return render(request, "cart/order_list.html", {"orders": orders, "query": query})


@login_required
def order_detail(request, order_id):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        pk=order_id,
        user=request.user,
    )
    return render(
        request,
        "cart/order_detail.html",
        {
            "order": order,
            "jalali_created_at": _format_jalali_datetime(order.created_at),
        },
    )


@login_required
def order_tracking(request, tracking_code):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    order = get_object_or_404(Order, tracking_code=tracking_code, user=request.user)
    return render(
        request,
        "cart/order_detail.html",
        {
            "order": order,
            "jalali_created_at": _format_jalali_datetime(order.created_at),
        },
    )


# --- PB21: دانلود فاکتور PDF تمیز ---
@login_required
def order_invoice(request, order_id):
    if _is_staff_user(request.user):
        return redirect("dashboard:dashboard_home")

    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        pk=order_id,
        user=request.user,
    )
    if order.status != "confirmed":
        messages.error(request, "دانلود فاکتور فقط برای سفارش‌های تأییدشده فعال است.")
        return redirect("cart:order_detail", order_id=order.id)

    font_path = os.path.join(settings.BASE_DIR, "static", "fonts", "Vazirmatn-Regular.ttf")
    if not os.path.exists(font_path):
        messages.error(request, "فونت Vazirmatn-Regular.ttf در static/fonts پیدا نشد.")
        return redirect("cart:order_detail", order_id=order.id)

    if "Vazirmatn" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Vazirmatn", font_path))

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    margin_x = 45
    right_x = width - margin_x
    table_left = margin_x
    table_right = width - margin_x

    header_top = height - 45
    header_height = 56
    pdf.setFillColorRGB(0.36, 0.24, 0.18)
    pdf.roundRect(
        margin_x,
        header_top - header_height,
        width - 2 * margin_x,
        header_height,
        8,
        fill=1,
        stroke=0,
    )

    pdf.setFillColorRGB(1, 1, 1)
    _draw_fa_line(
        pdf,
        f"فاکتور سفارش شماره {order.id}",
        right_x - 18,
        header_top - 24,
        size=15,
        align="right",
    )
    _draw_fa_line(
        pdf,
        "فروشگاه آنلاین کتاب",
        margin_x + 18,
        header_top - 24,
        size=11,
        align="left",
    )
    _draw_fa_line(
        pdf,
        f"تاریخ صدور: {_format_jalali_datetime(order.created_at)}",
        right_x - 18,
        header_top - 44,
        size=9.5,
        align="right",
    )

    y = header_top - header_height - 26

    info_box_h = 84
    pdf.setFillColorRGB(0.99, 0.98, 0.96)
    pdf.setStrokeColorRGB(0.88, 0.82, 0.74)
    pdf.setLineWidth(0.8)
    pdf.roundRect(
        margin_x,
        y - info_box_h,
        width - 2 * margin_x,
        info_box_h,
        8,
        fill=1,
        stroke=1,
    )

    buyer = order.user.get_full_name() or order.user.username
    gateway = order.get_payment_gateway_display() or "-"
    status_text = order.get_status_display()

    pdf.setFillColorRGB(0.18, 0.15, 0.13)
    _draw_fa_line(pdf, f"خریدار: {buyer}", right_x - 16, y - 24, size=10.5, align="right")
    _draw_fa_line(pdf, f"وضعیت سفارش: {status_text}", margin_x + 16, y - 24, size=10.5, align="left")
    _draw_fa_line(pdf, f"درگاه پرداخت: {gateway}", right_x - 16, y - 50, size=10.5, align="right")
    _draw_fa_line(pdf, f"کد پیگیری سفارش: {order.tracking_code or order.id}", margin_x + 16, y - 50, size=10.5,
                  align="left")
    _draw_fa_line(
        pdf,
        f"تاریخ ثبت: {_format_jalali_datetime(order.created_at)}",
        right_x - 16,
        y - 72,
        size=10,
        align="right",
    )

    y -= info_box_h + 26

    _draw_fa_line(pdf, "اقلام سفارش", right_x, y, size=12, align="right")
    y -= 12

    col_title_right = table_right - 10
    col_qty_center = table_left + 255
    col_unit_center = table_left + 175
    col_total_left = table_left + 10

    def draw_table_header(pos_y):
        pdf.setFillColorRGB(0.95, 0.92, 0.87)
        pdf.setStrokeColorRGB(0.82, 0.76, 0.68)
        pdf.rect(table_left, pos_y - 26, table_right - table_left, 26, fill=1, stroke=1)
        pdf.setFillColorRGB(0.25, 0.17, 0.13)
        _draw_fa_line(pdf, "نام کتاب", col_title_right, pos_y - 17, size=10, align="right")
        _draw_fa_line(pdf, "تعداد", col_qty_center, pos_y - 17, size=10, align="center")
        _draw_fa_line(pdf, "قیمت واحد", col_unit_center, pos_y - 17, size=10, align="center")
        _draw_fa_line(pdf, "جمع (تومان)", col_total_left, pos_y - 17, size=10, align="left")
        return pos_y - 26

    y = draw_table_header(y)

    row_h = 26
    for idx, item in enumerate(order.items.all()):
        if y - row_h < 120:
            pdf.showPage()
            y = height - 60
            y = draw_table_header(y)

        if idx % 2 == 1:
            pdf.setFillColorRGB(0.985, 0.98, 0.97)
            pdf.rect(table_left, y - row_h, table_right - table_left, row_h, fill=1, stroke=0)

        pdf.setStrokeColorRGB(0.88, 0.84, 0.78)
        pdf.line(table_left, y - row_h, table_right, y - row_h)

        pdf.setFillColorRGB(0.15, 0.15, 0.15)
        title_text = item.book_title
        if len(title_text) > 36:
            title_text = title_text[:35] + "…"
        _draw_fa_line(pdf, title_text, col_title_right, y - 17, size=9.8, align="right")
        _draw_fa_line(pdf, str(item.quantity), col_qty_center, y - 17, size=9.8, align="center")
        _draw_fa_line(pdf, _fmt_money(item.unit_price), col_unit_center, y - 17, size=9.8, align="center")
        _draw_fa_line(pdf, _fmt_money(item.line_total), col_total_left, y - 17, size=9.8, align="left")

        y -= row_h

    y -= 18
    total_box_h = 40
    total_box_w = 270
    total_box_x = table_right - total_box_w
    pdf.setFillColorRGB(0.96, 0.94, 0.90)
    pdf.setStrokeColorRGB(0.36, 0.24, 0.18)
    pdf.setLineWidth(1)
    pdf.roundRect(total_box_x, y - total_box_h, total_box_w, total_box_h, 6, fill=1, stroke=1)

    pdf.setFillColorRGB(0.36, 0.24, 0.18)
    _draw_fa_line(pdf, "مبلغ قابل پرداخت:", total_box_x + total_box_w - 16, y - 26, size=11.5, align="right")
    _draw_fa_line(pdf, f"{_fmt_money(order.total_amount)} تومان", total_box_x + 16, y - 26, size=12, align="left")

    pdf.setFillColorRGB(0.35, 0.32, 0.29)
    _draw_fa_line(pdf, "این فاکتور به‌صورت الکترونیکی صادر شده است.", width / 2, 58, size=9.5, align="center")

    pdf.save()
    buffer.seek(0)

    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="invoice_order_{order.id}.pdf"'
    return response