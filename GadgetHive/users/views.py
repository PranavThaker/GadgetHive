from django.shortcuts import render, redirect
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from cart.utils import merge_guest_cart, sync_cart_count
from .forms import CustomUserCreationForm, ProfileForm
from .models import UserProfile


class CartMergingLoginView(LoginView):
    """Login view that carries a guest's cart over to the account."""

    def form_valid(self, form):
        guest_key = self.request.session.session_key  # login() cycles the key
        response = super().form_valid(form)
        merge_guest_cart(self.request.user, guest_key)
        sync_cart_count(self.request)
        return response


def register(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created successfully! Please log in to continue.')
            return redirect("users:login")
        messages.error(request, 'Please correct the errors below.')
    else:
        form = CustomUserCreationForm()
    return render(request, "users/register.html", {"form": form})


@login_required
def profile(request):
    return render(request, "users/profile.html")


@login_required
def profile_edit(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated.')
            return redirect("users:profile")
        messages.error(request, 'Please correct the errors below.')
    else:
        form = ProfileForm(instance=profile)
    return render(request, "users/profile_edit.html", {"form": form})
