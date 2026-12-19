from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home, name="home"),
    path("period/", views.period_detail, name="period"),
    path("orders/", views.orders, name="orders"),
    path("orders/<str:ref>/", views.order_detail, name="order_detail"),
    path("products/", views.products, name="products"),
    path("products/new/", views.product_create, name="product_create"),
    path("products/<int:pk>/toggle/", views.product_toggle, name="product_toggle"),
    path("products/<int:pk>/delete/", views.product_delete, name="product_delete"),
    path("users/", views.users, name="users"),
    path("users/<int:pk>/", views.user_detail, name="user_detail"),
    path("users/<int:pk>/active/", views.user_toggle_active, name="user_toggle_active"),
    path("users/<int:pk>/staff/", views.user_toggle_staff, name="user_toggle_staff"),
    path("users/<int:pk>/delete/", views.user_delete, name="user_delete"),
]
