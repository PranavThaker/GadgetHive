from django.urls import path
from . import views

urlpatterns = [
    path("",views.order_list,name="list"),
    path("checkout/",views.checkout,name="checkout"),
    path("<str:ref>/",views.order_detail,name="detail"),
    path("<str:ref>/cancel/",views.order_cancel,name="cancel"),
    path("success/<str:ref>/",views.order_success,name="success")
]
