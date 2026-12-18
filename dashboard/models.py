from django.db import models
from django.conf import settings

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="نام دسته‌بندی")

    class Meta:
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"
        ordering = ["name"]

    def str(self):
        return self.name


class Book(models.Model):
    title = models.CharField(max_length=200, verbose_name="عنوان کتاب")
    author = models.CharField(max_length=150, verbose_name="نویسنده")
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="books",
        verbose_name="دسته‌بندی",
    )
    price = models.PositiveIntegerField(verbose_name="قیمت (تومان)")
    stock = models.PositiveIntegerField(default=5, verbose_name="موجودی")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "کتاب"
        verbose_name_plural = "کتاب‌ها"
        ordering = ["-created_at", "id"]

    def str(self):
        return f"{self.title} - {self.author}"

class Order(models.Model):
    STATUS_CHOICES = [
        ("pending", "در انتظار پرداخت / ثبت‌شده"),
        ("confirmed", "تأیید شده"),
        ("cancelled", "لغو شده"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="کاربر",
    )
    total_amount = models.PositiveIntegerField(default=0, verbose_name="مبلغ کل (تومان)")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="confirmed",
        verbose_name="وضعیت سفارش",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت")

    class Meta:
        verbose_name = "سفارش"
        verbose_name_plural = "سفارش‌ها"
        ordering = ["-created_at", "-id"]

    def str(self):
        return f"سفارش #{self.id} - {self.total_amount} تومان"

class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="سفارش",
    )
    book = models.ForeignKey(
        Book,
        on_delete=models.PROTECT,
        related_name="order_items",
        verbose_name="کتاب",
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name="تعداد")
    unit_price = models.PositiveIntegerField(verbose_name="قیمت واحد (تومان)")

    class Meta:
        verbose_name = "آیتم سفارش"
        verbose_name_plural = "آیتم‌های سفارش"

    @property
    def subtotal(self):
        return self.quantity * self.unit_price

    def str(self):
        return f"{self.book.title} × {self.quantity}"

