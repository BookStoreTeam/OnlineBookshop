from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class SignUpForm(UserCreationForm):
    """
    Form for registering new bookstore users.
    """

    username = forms.CharField(
        max_length=150,
        required=True,
        label="نام کاربری",
    )

    first_name = forms.CharField(
        max_length=150,
        required=True,
        label="نام",
    )

    last_name = forms.CharField(
        max_length=150,
        required=True,
        label="نام خانوادگی",
    )

    email = forms.EmailField(
        required=True,
        label="ایمیل",
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
        )

    def clean_email(self):
        email = self.cleaned_data.get("email")

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "این ایمیل قبلاً ثبت شده است."
            )

        return email


class ProfileUpdateForm(forms.ModelForm):
    """
    Form for updating the authenticated user's profile.
    """

    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "email",
        )

        labels = {
            "first_name": "نام",
            "last_name": "نام خانوادگی",
            "email": "ایمیل",
        }

    def clean_email(self):
        email = self.cleaned_data.get("email")

        existing_users = User.objects.filter(
            email__iexact=email
        ).exclude(pk=self.instance.pk)

        if existing_users.exists():
            raise forms.ValidationError(
                "این ایمیل قبلاً توسط کاربر دیگری ثبت شده است."
            )

        return email
