from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_POST

from .models import Book, Category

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
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    sort = request.GET.get("sort", "").strip()

    books = Book.objects.select_related("category").all()

    # PB04: جستجو بر اساس عنوان یا نویسنده
    if query:
        books = books.filter(
            Q(title__icontains=query) | Q(author__icontains=query)
        )

    # PB04: فیلتر بر اساس دسته‌بندی
    if category_id.isdigit():
        books = books.filter(category_id=int(category_id))

    # PB05: مرتب‌سازی بر اساس قیمت
    if sort == "price_asc":
        books = books.order_by("price", "id")
    elif sort == "price_desc":
        books = books.order_by("-price", "id")
    else:
        books = books.order_by("-created_at", "id")

    categories = Category.objects.all()

    context = {
        "books": books,
        "categories": categories,
        "query": query,
        "selected_category": category_id,
        "selected_sort": sort,
    }
    return render(request, "dashboard/book_sample.html", context)


def book_detail(request, book_id):
    # PB05: مشاهده جزئیات کامل کتاب
    book = get_object_or_404(Book.objects.select_related("category"), pk=book_id)
    return render(request, "dashboard/book_detail.html", {"book": book})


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

