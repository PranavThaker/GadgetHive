from django.urls import path, reverse_lazy
from django.contrib.auth import views as a_views
from . import views

urlpatterns = [
    path("register/",views.register,name="register"),
    path("login/",views.CartMergingLoginView.as_view(template_name="users/login.html"),name="login"),
    path("logout/",a_views.LogoutView.as_view(),name="logout"),
    path("password-reset/", a_views.PasswordResetView.as_view(
        template_name="users/password_reset_form.html",
        email_template_name="users/password_reset_email.txt",
        subject_template_name="users/password_reset_subject.txt",
        success_url=reverse_lazy("users:password_reset_done")), name="password_reset"),
    path("password-reset/done/", a_views.PasswordResetDoneView.as_view(
        template_name="users/password_reset_done.html"), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", a_views.PasswordResetConfirmView.as_view(
        template_name="users/password_reset_confirm.html",
        success_url=reverse_lazy("users:password_reset_complete")), name="password_reset_confirm"),
    path("reset/done/", a_views.PasswordResetCompleteView.as_view(
        template_name="users/password_reset_complete.html"), name="password_reset_complete"),
    path("profile/",views.profile,name="profile"),
    path("profile/edit/",views.profile_edit,name="profile_edit")
]

