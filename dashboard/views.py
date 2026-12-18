from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_POST

from .forms import BookForm, CategoryForm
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


@staff_member_required
def category_manage(request):
    categories = Category.objects.all().order_by("id")

    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(
                request,
                f"دسته‌بندی «{category.name}» با موفقیت ایجاد شد.",
            )
            return redirect("dashboard:categories")
    else:
        form = CategoryForm()

    return render(
        request,
        "dashboard/category_manage.html",
        {
            "form": form,
            "categories": categories,
        },
    )


@staff_member_required
def book_manage(request):
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()

    books_qs = Book.objects.select_related("category").order_by("-id")

    if query:
        books_qs = books_qs.filter(
            Q(title__icontains=query) | Q(author__icontains=query)
        )

    if category_id.isdigit():
        books_qs = books_qs.filter(category_id=int(category_id))

    paginator = Paginator(books_qs, 10)
    page_number = request.GET.get("page")
    books = paginator.get_page(page_number)

    categories = Category.objects.all().order_by("name")

    return render(
        request,
        "dashboard/book_manage.html",
        {
            "books": books,
            "categories": categories,
            "query": query,
            "selected_category": category_id,
        },
    )


@staff_member_required
def book_add(request):
    if request.method == "POST":
        form = BookForm(request.POST)
        if form.is_valid():
            book = form.save()
            messages.success(
                request,
                f"کتاب «{book.title}» با موفقیت اضافه شد.",
            )
            return redirect("dashboard:books")
    else:
        form = BookForm()

    return render(
        request,
        "dashboard/book_add.html",
        {
            "form": form,
        },
    )


@staff_member_required
def book_edit(request, book_id):
    book = get_object_or_404(Book, pk=book_id)

    if request.method == "POST":
        form = BookForm(request.POST, instance=book)
        if form.is_valid():
            updated_book = form.save()
            messages.success(
                request,
                f"اطلاعات کتاب «{updated_book.title}» با موفقیت ویرایش شد.",
            )
            return redirect("dashboard:books")
    else:
        form = BookForm(instance=book)

    return render(
        request,
        "dashboard/book_edit.html",
        {
            "form": form,
            "book": book,
        },
    )


@staff_member_required
@require_POST
def book_delete(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    title = book.title
    book.delete()
    messages.success(request, f"کتاب «{title}» حذف شد.")
    return redirect("dashboard:books")


@staff_member_required
def stock_manage(request):
    books = Book.objects.select_related("category").order_by("stock", "title")
    return render(request, "dashboard/stock_manage.html", {"books": books})


@staff_member_required
@require_POST
def stock_update(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    action = request.POST.get("action", "").strip()

    if action == "increment":
        book.stock += 1
        book.save(update_fields=["stock"])
        messages.success(
            request,
            f"موجودی کتاب «{book.title}» به {book.stock} عدد افزایش یافت.",
        )
    elif action == "decrement":
        if book.stock > 0:
            book.stock -= 1
            book.save(update_fields=["stock"])
            messages.success(
                request,
                f"موجودی کتاب «{book.title}» به {book.stock} عدد کاهش یافت.",
            )
        else:
            messages.warning(
                request,
                f"موجودی کتاب «{book.title}» در حال حاضر ۰ است و نمی‌تواند کمتر شود.",
            )
    else:
        raw_stock = request.POST.get("stock", "").strip()
        try:
            new_stock = int(raw_stock)
            if new_stock < 0:
                raise ValueError
        except ValueError:
            messages.error(
                request,
                "لطفاً یک عدد صحیح و غیرمنفی برای موجودی وارد کنید.",
            )
            return redirect("dashboard:stock")

        book.stock = new_stock
        book.save(update_fields=["stock"])
        messages.success(
            request,
            f"موجودی کتاب «{book.title}» روی {book.stock} عدد تنظیم شد.",
        )

    return redirect("dashboard:stock")


def book_sample(request):
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    sort = request.GET.get("sort", "").strip()

    books = Book.objects.select_related("category").all()

    if query:
        books = books.filter(
            Q(title__icontains=query) | Q(author__icontains=query)
        )

    if category_id.isdigit():
        books = books.filter(category_id=int(category_id))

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
