from django.urls import path
from . import views

urlpatterns = [
    path("",views.order_list,name="list"),
    path("checkout/",views.checkout,name="checkout"),
    path("<int:pk>/",views.order_detail,name="detail"),
    path("<int:pk>/cancel/",views.order_cancel,name="cancel"),
    path("success/<int:pk>/",views.order_success,name="success")
]
