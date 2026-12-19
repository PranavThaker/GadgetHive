from django.urls import path
from django.contrib.auth import views as a_views
from . import views

urlpatterns = [
    path("register/",views.register,name="register"),
    path("login/",views.CartMergingLoginView.as_view(template_name="users/login.html"),name="login"),
    path("logout/",a_views.LogoutView.as_view(),name="logout"),
    path("profile/",views.profile,name="profile"),
    path("profile/edit/",views.profile_edit,name="profile_edit")
]

