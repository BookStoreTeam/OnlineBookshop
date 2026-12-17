from django import forms

from .models import Book, Category


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "نام دسته‌بندی جدید...",
                }
            )
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("نام دسته‌بندی نمی‌تواند خالی باشد.")
        qs = Category.objects.filter(name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("این دسته‌بندی قبلاً ثبت شده است.")
        return name


class BookForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].empty_label = "انتخاب دسته‌بندی"

    class Meta:
        model = Book
        fields = ["title", "author", "category", "price", "stock", "description"]
        widgets = {
            "title": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "عنوان کتاب"}
            ),
            "author": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "نام نویسنده"}
            ),
            "category": forms.Select(attrs={"class": "form-select"}),
            "price": forms.NumberInput(
                attrs={"class": "form-control", "min": "0", "placeholder": "قیمت به تومان"}
            ),
            "stock": forms.NumberInput(
                attrs={"class": "form-control", "min": "0", "placeholder": "تعداد موجودی"}
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "توضیحات کتاب (اختیاری)",
                }
            ),
        }
