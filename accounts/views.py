
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from .forms import ProfileUpdateForm, SignUpForm
from .models import User


class SignUpView(CreateView):
    """
    View for registering new bookstore users.
    """

    model = User
    form_class = SignUpForm
    template_name = "accounts/signup.html"
    success_url = reverse_lazy("login")

    def form_valid(self, form):
        messages.success(
            self.request,
            "ثبت‌نام شما با موفقیت انجام شد."
        )

        return super().form_valid(form)


class UserLoginView(LoginView):
    """
    View for logging in bookstore users.
    """

    template_name = "accounts/login.html"
    redirect_authenticated_user = False


class UserLogoutView(LogoutView):
    """
    View for logging out users.
    """

    next_page = "login"


class ProfileView(LoginRequiredMixin, TemplateView):
    """
    View for displaying the authenticated user's profile.
    """

    template_name = "accounts/profile.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["editing"] = False

        return context


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """
    View for updating the authenticated user's profile.
    """

    form_class = ProfileUpdateForm
    template_name = "accounts/profile.html"
    success_url = reverse_lazy("profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(
            self.request,
            "اطلاعات پروفایل شما با موفقیت ویرایش شد."
        )

        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["editing"] = True

        return context
