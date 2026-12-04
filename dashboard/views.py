from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_POST

User = get_user_model()


@staff_member_required
def dashboard_home(request):
    return render(request, "dashboard/home.html")


@staff_member_required
def user_list(request):
    users = (
        User.objects.exclude(is_superuser=True)
        .exclude(pk=request.user.pk)
        .order_by("id")
    )
    return render(request, "dashboard/user_list.html", {"users": users})


@staff_member_required
@require_POST
def change_user_status(request, user_id):
    target_user = get_object_or_404(
        User.objects.exclude(is_superuser=True).exclude(pk=request.user.pk),
        pk=user_id,
    )
    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=["is_active"])

    status_text = "فعال" if target_user.is_active else "غیرفعال"
    messages.success(
        request,
        f"وضعیت حساب «{target_user.username}» به {status_text} تغییر کرد.",
    )
    return redirect("dashboard:users")


def book_sample(request):
    books = [
        {
            "id": 1,
            "title": "مهندسی نرم‌افزار مدرن",
            "author": "یان سامرویل",
            "price": "450,000 تومان",
        },
        {
            "id": 2,
            "title": "طراحی سیستم‌های توزیع‌شده",
            "author": "مارتین کلمن",
            "price": "520,000 تومان",
        },
        {
            "id": 3,
            "title": "اصول پایگاه‌های داده",
            "author": "راماسریشان و گرکه",
            "price": "390,000 تومان",
        },
        {
            "id": 4,
            "title": "شبکه‌های کامپیوتری",
            "author": "اندرو تننباوم",
            "price": "480,000 تومان",
        },
        {
            "id": 5,
            "title": "مفاهیم سیستم‌های عامل",
            "author": "آبراهام سیلبراتز",
            "price": "430,000 تومان",
        },
        {
            "id": 6,
            "title": "ساختمان داده‌ها و الگوریتم‌ها",
            "author": "توماس کورمن",
            "price": "560,000 تومان",
        },
    ]
    return render(request, "dashboard/book_sample.html", {"books": books})


def buy_book(request, book_id):
    if not request.user.is_authenticated:
        messages.warning(
            request,
            "برای خرید کتاب ابتدا باید ثبت‌نام کنید یا وارد حساب کاربری شوید.",
        )
        try:
            return redirect(reverse("accounts:signup"))
        except NoReverseMatch:
            return redirect("dashboard:register_preview")

    messages.info(
        request,
        "شما وارد حساب کاربری خود شده‌اید؛ امکان ادامه خرید به‌زودی در دسترس قرار می‌گیرد.",
    )
    return redirect("dashboard:book_sample")


def register_preview(request):
    return render(request, "dashboard/register_preview.html")
